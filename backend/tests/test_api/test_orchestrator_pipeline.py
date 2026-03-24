from pathlib import Path

import pytest

from app.orchestrator.graph import run_pipeline
from app.orchestrator import smart_orchestrator as smart_module
from app.orchestrator.smart_orchestrator import SmartOrchestrator
from app.storage.manager import StorageManager

pytestmark = pytest.mark.asyncio


async def test_run_pipeline_completes_and_generates_exports(isolated_storage, sample_site):
    result = await run_pipeline(
        {
            "job_id": "job-e2e",
            "run_id": sample_site["run_id"],
            "user_id": "user-1",
            "url": sample_site["page_url"],
            "scrape_type": "general",
            "config": {
                "respect_robots_txt": False,
                "wait_until": "domcontentloaded",
            },
        }
    )

    assert result["status"] == "completed"
    assert result["processed_data"]["summary"]
    assert result["analysis_data"]["status"] == "success"
    assert result["analysis_data"]["analysis_mode"] == "basic"
    assert result["vector_data"]["optional"] is True
    assert "intake" in result["node_timings"]
    assert "export" in result["node_timings"]
    assert set(result["export_paths"]).issuperset({"excel_path", "pdf_path", "word_path"})

    storage = StorageManager()
    expected_extensions = {
        "excel_path": ".xlsx",
        "pdf_path": ".pdf",
        "word_path": ".docx",
    }
    for key, extension in expected_extensions.items():
        export_path = result["export_paths"][key]
        assert export_path
        assert storage.file_exists(export_path)
        assert storage.get_file_size(export_path) > 0
        assert Path(export_path).suffix.lower() == extension
        assert Path(export_path).parts[0] == "exports"


async def test_run_pipeline_stops_when_scraper_fails(monkeypatch, isolated_storage):
    from app.orchestrator import nodes

    class FailingScraperAgent:
        browser_manager = type("BrowserManager", (), {"close": staticmethod(lambda: _noop())})()

        async def safe_execute(self, input_data):
            return {
                "status": "fail",
                "data": {},
                "error": "scraper boom",
                "metadata": {
                    "agent": "scraper_agent",
                    "timestamp": "2026-01-01T00:00:00+00:00",
                    "source": input_data["url"],
                    "type": "scraper_agent",
                    "execution_time": "0.000001",
                },
            }

    async def _noop():
        return None

    monkeypatch.setattr(nodes, "_create_scraper_agent", lambda: FailingScraperAgent())

    result = await run_pipeline(
        {
            "job_id": "job-fail",
            "run_id": "run-fail",
            "user_id": "user-1",
            "url": "https://example.com",
            "scrape_type": "general",
        }
    )

    assert result["status"] == "failed"
    assert any("Scraper failed: scraper boom" in error for error in result["errors"])
    assert result["export_paths"] == {}


async def test_run_pipeline_degrades_when_analysis_fails(monkeypatch, isolated_storage, sample_site):
    from app.orchestrator import nodes

    class FailingAnalysisAgent:
        async def safe_execute(self, input_data):
            return {
                "status": "fail",
                "data": {},
                "error": "analysis boom",
                "metadata": {
                    "agent": "analysis_agent",
                    "timestamp": "2026-01-01T00:00:00+00:00",
                    "source": sample_site["page_url"],
                    "type": "analysis_agent",
                    "execution_time": "0.000001",
                },
            }

    monkeypatch.setattr(nodes, "_create_analysis_agent", lambda: FailingAnalysisAgent())

    result = await run_pipeline(
        {
            "job_id": "job-analysis-fail",
            "run_id": sample_site["run_id"],
            "user_id": "user-1",
            "url": sample_site["page_url"],
            "scrape_type": "general",
            "config": {
                "respect_robots_txt": False,
                "wait_until": "domcontentloaded",
            },
        }
    )

    assert result["status"] == "completed"
    assert result["analysis_data"]["status"] == "failed"
    assert result["analysis_data"]["optional"] is True
    assert any("Analysis failed: analysis boom" in error for error in result["errors"])
    assert result["export_paths"]["pdf_path"]


async def test_smart_orchestrator_returns_normalized_contract_and_legacy_fields(monkeypatch):
    async def fake_executor(input_data):
        return {
            "status": "completed",
            "job_id": "job-123",
            "run_id": "run-123",
            "user_id": "user-123",
            "url": input_data["url"],
            "scraping_type": "structured",
            "credentials": {
                "login_url": "https://example.com/login",
                "username": "demo@example.com",
                "password": "super-secret",
            },
            "raw_data": {"html_path": "raw/run-123/page.html"},
            "processed_data": {
                "summary": "Captured products",
                "page_type": "list",
                "items": [
                    {"title": "Item One", "price": "10"},
                    {"title": "Item Two", "price": "20"},
                ],
            },
            "vector_data": {"optional": True},
            "analysis_data": {"status": "success"},
            "export_paths": {"pdf_path": "exports/run-123.pdf"},
            "errors": [],
            "config": {"mode": "test"},
            "strategy": {"use_javascript": True},
            "current_step": "export",
            "started_at": "2026-03-24T12:00:00+00:00",
            "finished_at": "2026-03-24T12:00:01+00:00",
            "node_timings": {"scraper": 1.25},
        }

    monkeypatch.setattr(smart_module, "get_domain_memory", lambda *args, **kwargs: None)
    monkeypatch.setattr(smart_module, "is_memory_usable", lambda *args, **kwargs: False)
    monkeypatch.setattr(smart_module, "save_domain_memory", lambda *args, **kwargs: None)

    result = await SmartOrchestrator(executor=fake_executor).run(
        {
            "url": "https://books.toscrape.com/catalogue/category/books/travel_2/index.html",
            "scrape_type": "structured",
            "config": {},
        }
    )

    assert result["status"] == "completed"
    assert result["processed_data"]["items"][0]["title"] == "Item One"
    assert result["request"]["url"] == "https://books.toscrape.com/catalogue/category/books/travel_2/index.html"
    assert result["request"]["scrape_type"] == "structured"
    assert result["request"]["credentials"]["login_url"] == "https://example.com/login"
    assert result["request"]["credentials"]["password"] == "***REDACTED***"
    assert result["result"]["data"] == [
        {"title": "Item One", "price": "10"},
        {"title": "Item Two", "price": "20"},
    ]
    assert result["result"]["processed"]["summary"] == "Captured products"
    assert result["execution"]["decision"]["page_type"] == "list"
    assert result["execution"]["validation"]["status"] == "pass"
    assert result["execution"]["retry"]["attempted"] is False
    assert result["execution"]["memory"]["used"] is False
    assert result["metadata"]["job_id"] == "job-123"
    assert result["metadata"]["run_id"] == "run-123"
    assert result["metadata"]["duration_ms"] == 1000


async def test_smart_orchestrator_normalizes_failed_payloads_without_user_facing_data(monkeypatch):
    calls = {"count": 0}

    async def fake_executor(input_data):
        calls["count"] += 1
        return {
            "status": "failed",
            "job_id": "job-failed",
            "run_id": "run-failed",
            "user_id": "user-failed",
            "url": input_data["url"],
            "scraping_type": "structured",
            "credentials": {},
            "raw_data": {},
            "processed_data": {},
            "vector_data": {},
            "analysis_data": {},
            "export_paths": {},
            "errors": ["No extracted data was found."],
            "config": {},
            "strategy": {},
            "current_step": "scraper",
            "started_at": "2026-03-24T12:00:00+00:00",
            "finished_at": "2026-03-24T12:00:02+00:00",
            "node_timings": {"scraper": 2.0},
        }

    monkeypatch.setattr(smart_module, "get_domain_memory", lambda *args, **kwargs: None)
    monkeypatch.setattr(smart_module, "is_memory_usable", lambda *args, **kwargs: False)
    monkeypatch.setattr(smart_module, "save_domain_memory", lambda *args, **kwargs: None)

    result = await SmartOrchestrator(executor=fake_executor).run(
        {
            "url": "https://books.toscrape.com/catalogue/category/books/travel_2/index.html",
            "scrape_type": "structured",
            "config": {},
        }
    )

    assert calls["count"] == 2
    assert result["status"] == "failed"
    assert result["result"]["data"] == []
    assert result["result"]["processed"] == {}
    assert result["execution"]["validation"]["status"] == "fail"
    assert result["execution"]["retry"]["attempted"] is True
    assert result["execution"]["retry"]["result"] is False
    assert result["execution"]["steps"]["current"] == "scraper"
    assert result["metadata"]["duration_ms"] == 2000
