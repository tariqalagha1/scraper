from __future__ import annotations

import time
from typing import Any, Awaitable, Callable
from uuid import uuid4

from app.core.logger import safe_set_pipeline_id
from app.core.logging import get_logger
from app.orchestrator.state import WorkflowState
from app.scraper.extractor import ContentExtractor
from app.storage.manager import StorageManager


logger = get_logger("app.orchestrator.nodes")

extractor = ContentExtractor()
storage_manager = StorageManager()


def _create_intake_agent():
    from app.agents.intake_agent import IntakeAgent

    return IntakeAgent()


def _create_scraper_agent():
    from app.agents.scraper_agent import ScraperAgent

    return ScraperAgent()


def _create_processing_agent():
    from app.agents.processing_agent import ProcessingAgent

    return ProcessingAgent()


def _create_vector_agent():
    from app.agents.vector_agent import VectorAgent

    return VectorAgent()


def _create_analysis_agent():
    from app.agents.analysis_agent import AnalysisAgent

    return AnalysisAgent()


def _create_export_agent():
    from app.agents.export_agent import ExportAgent

    return ExportAgent()


async def _run_logged_node(
    state: WorkflowState,
    node_name: str,
    operation: Callable[[], Awaitable[WorkflowState]],
) -> WorkflowState:
    pipeline_id = str(
        (state.config or {}).get("pipeline_id")
        or state.run_id
        or state.job_id
        or uuid4()
    )
    state.config = {**(state.config or {}), "pipeline_id": pipeline_id}
    safe_set_pipeline_id(pipeline_id)
    state.mark_started(node_name)
    started_at = time.perf_counter()
    logger.info("Node started.", node=node_name, job_id=state.job_id, url=state.url, pipeline_id=pipeline_id)
    try:
        updated_state = await operation()
        updated_state.config = {**(updated_state.config or {}), "pipeline_id": pipeline_id}
        elapsed = round(time.perf_counter() - started_at, 6)
        updated_state.node_timings[node_name] = elapsed
        logger.info(
            "Node completed.",
            node=node_name,
            job_id=updated_state.job_id,
            status=updated_state.status,
            execution_time=elapsed,
            errors=updated_state.errors,
            pipeline_id=pipeline_id,
        )
        return updated_state
    except Exception as exc:
        elapsed = round(time.perf_counter() - started_at, 6)
        state.node_timings[node_name] = elapsed
        state.add_error(f"{node_name} failed: {exc}")
        logger.error(
            "Node failed.",
            node=node_name,
            job_id=state.job_id,
            execution_time=elapsed,
            error=str(exc),
            exc_info=True,
            pipeline_id=pipeline_id,
        )
        return state


async def intake_node(state: WorkflowState) -> WorkflowState:
    async def operation() -> WorkflowState:
        intake_agent = _create_intake_agent()
        result = await intake_agent.safe_execute(
            {
                "url": state.url,
                "scrape_type": state.scraping_type,
                "credentials": state.credentials,
                "config": state.config,
                "pipeline_id": (state.config or {}).get("pipeline_id"),
            }
        )
        if result["status"] == "success":
            payload = result.get("data", {})
            state.strategy = payload.get("strategy", {})
            state.config = payload.get("config", state.config)
        else:
            state.add_error(f"Intake failed: {result.get('error', 'Unknown error')}")
            state.status = "failed"
        return state

    return await _run_logged_node(state, "intake", operation)


async def scraper_node(state: WorkflowState) -> WorkflowState:
    async def operation() -> WorkflowState:
        scraper_agent = _create_scraper_agent()
        try:
            result = await scraper_agent.safe_execute(
                {
                    "url": state.url,
                    "credentials": state.credentials,
                    "strategy": state.strategy,
                    "config": state.config,
                    "run_id": state.run_id or state.job_id or "pipeline",
                    "pipeline_id": (state.config or {}).get("pipeline_id"),
                }
            )
            if result["status"] == "success":
                state.raw_data = result.get("data", {})
            else:
                state.add_error(f"Scraper failed: {result.get('error', 'Unknown error')}")
                state.status = "failed"
        finally:
            await scraper_agent.browser_manager.close()
        return state

    return await _run_logged_node(state, "scraper", operation)


async def processing_node(state: WorkflowState) -> WorkflowState:
    async def operation() -> WorkflowState:
        processing_agent = _create_processing_agent()
        raw_data = state.raw_data or {}
        html_path = raw_data.get("html_path", "")
        final_url = raw_data.get("final_url") or state.url
        if not html_path:
            state.add_error("Processing failed: missing html_path from scraper output.")
            state.status = "failed"
            return state

        raw_html = storage_manager.get_file_text(html_path)
        extracted = extractor.extract(
            raw_html=raw_html,
            url=final_url,
            scraping_type=state.scraping_type,
            selectors=(state.strategy or {}).get("selectors"),
        )
        result = await processing_agent.safe_execute(
            {
                "extracted": extracted,
                "url": final_url,
                "pipeline_id": (state.config or {}).get("pipeline_id"),
            }
        )
        if result["status"] == "success":
            state.processed_data = result.get("data", {})
        else:
            state.add_error(f"Processing failed: {result.get('error', 'Unknown error')}")
            state.status = "failed"
        return state

    return await _run_logged_node(state, "processing", operation)


async def vector_node(state: WorkflowState) -> WorkflowState:
    async def operation() -> WorkflowState:
        items = state.processed_data.get("items", [])
        if not items:
            state.vector_data = {
                "status": "skipped",
                "optional": True,
                "reason": "no_items",
                "embeddings_generated": 0,
                "embeddings": [],
            }
            return state

        try:
            vector_agent = _create_vector_agent()
        except Exception as exc:
            state.add_error(f"Vector unavailable: {exc}")
            state.vector_data = {
                "status": "failed",
                "optional": True,
                "reason": str(exc),
                "embeddings_generated": 0,
                "embeddings": [],
            }
            return state

        embed_result = await vector_agent.safe_execute(
            {
                "operation": "embed",
                "items": items,
                "pipeline_id": (state.config or {}).get("pipeline_id"),
            }
        )
        if embed_result["status"] != "success":
            state.add_error(f"Vector embedding failed: {embed_result.get('error', 'Unknown error')}")
            state.vector_data = {
                "status": "failed",
                "optional": True,
                "reason": embed_result.get("error", "Unknown error"),
                "embeddings_generated": 0,
                "embeddings": [],
            }
            return state

        embeddings = embed_result.get("data", {})
        state.vector_data = embeddings
        embedding_items = embeddings.get("embeddings", [])
        if not embedding_items:
            logger.warning(
                "Skipping vector indexing because no embeddings were produced.",
                node="vector",
                job_id=state.job_id,
            )
            state.vector_data["status"] = "skipped"
            state.vector_data["optional"] = True
            return state

        index_result = await vector_agent.safe_execute(
            {
                "operation": "index",
                "items": embedding_items,
                "user_id": state.user_id,
                "pipeline_id": (state.config or {}).get("pipeline_id"),
            }
        )
        if index_result["status"] != "success":
            state.add_error(f"Vector indexing failed: {index_result.get('error', 'Unknown error')}")
            state.vector_data["status"] = "failed"
            state.vector_data["optional"] = True
            state.vector_data["index_error"] = index_result.get("error", "Unknown error")
        else:
            state.vector_data["index"] = index_result.get("data", {})
            state.vector_data["status"] = "success"
            state.vector_data["optional"] = True
        return state

    return await _run_logged_node(state, "vector", operation)


async def analysis_node(state: WorkflowState) -> WorkflowState:
    async def operation() -> WorkflowState:
        items = state.processed_data.get("items", [])
        if not items:
            state.analysis_data = {
                "status": "skipped",
                "optional": True,
                "reason": "no_items",
            }
            return state

        analysis_agent = _create_analysis_agent()
        result = await analysis_agent.safe_execute(
            {
                "items": items,
                "analysis_type": "both",
                "pipeline_id": (state.config or {}).get("pipeline_id"),
            }
        )
        if result["status"] == "success":
            state.analysis_data = {
                "status": "success",
                "optional": True,
                **result.get("data", {}),
            }
        else:
            state.add_error(f"Analysis failed: {result.get('error', 'Unknown error')}")
            state.analysis_data = {
                "status": "failed",
                "optional": True,
                "reason": result.get("error", "Unknown error"),
            }
        return state

    return await _run_logged_node(state, "analysis", operation)


async def export_node(state: WorkflowState) -> WorkflowState:
    async def operation() -> WorkflowState:
        if not state.processed_data:
            state.export_paths = {}
            state.status = "failed"
            state.add_error("Export failed: missing processed data.")
            return state

        export_agent = _create_export_agent()
        result = await export_agent.safe_execute(
            {
                "processed": {
                    "status": "success",
                    "data": state.processed_data,
                    "metadata": {"source_url": state.raw_data.get("final_url") or state.url},
                },
                "analysis": state.analysis_data,
                "export_id": state.run_id or state.job_id or None,
                "source_url": state.raw_data.get("final_url") or state.url,
                "title": state.processed_data.get("summary", "")[:80] or "Processed Web Data Export",
                "pipeline_id": (state.config or {}).get("pipeline_id"),
            }
        )
        if result["status"] == "success":
            state.export_paths = result.get("data", {})
            if state.status != "failed":
                state.status = "completed"
        else:
            state.add_error(f"Export failed: {result.get('error', 'Unknown error')}")
            state.export_paths = {}
            state.status = "completed" if state.processed_data else "failed"
        state.mark_finished()
        return state

    return await _run_logged_node(state, "export", operation)


def route_after_intake(state: WorkflowState) -> str:
    return "end" if state.status == "failed" else "scraper"


def route_after_scraper(state: WorkflowState) -> str:
    return "end" if state.status == "failed" else "processing"


def route_after_processing(state: WorkflowState) -> str:
    return "end" if state.status == "failed" else "vector"


def route_after_vector(state: WorkflowState) -> str:
    return "analysis"


def route_after_analysis(state: WorkflowState) -> str:
    return "export"
