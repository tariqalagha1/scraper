from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from urllib.parse import parse_qs, urlparse
from typing import Any, Awaitable, Callable
import uuid

from app.core.logging import get_logger
from app.orchestrator.graph import run_pipeline
from app.orchestrator.memory_service import (
    get_domain_memory,
    is_memory_usable,
    save_domain_memory,
)

logger = get_logger("app.orchestrator.smart_orchestrator")


async def classify_page(input_data: dict[str, Any]) -> dict[str, Any]:
    """Classify a page using fast URL-based heuristics only.

    The classifier is intentionally lightweight:
    - it never performs network I/O
    - it never raises outward
    - it only inspects the incoming URL/config payload
    """
    try:
        url = str(input_data.get("url") or "").strip()
        config = input_data.get("config") or {}

        if not url:
            return _unknown_classification("No URL was provided.")

        parsed = urlparse(url)
        path = (parsed.path or "/").lower()
        query_params = parse_qs(parsed.query, keep_blank_values=True)
        path_segments = [segment for segment in path.split("/") if segment]
        path_depth = len(path_segments)

        # Optional config keywords can gently steer classification later without
        # changing the current orchestrator flow.
        hints = _normalize_keywords(config.get("page_hints"))
        path_tokens = set(path_segments)
        query_keys = {key.lower() for key in query_params}

        if _matches_any(path_tokens | hints, {"category", "categories", "collection", "collections", "listing", "list"}):
            return _classification("list", 0.92, "URL path contains list-style collection keywords.")

        if _matches_any(path_tokens | hints, {"product", "products", "item", "items", "sku", "detail", "details"}):
            return _classification("detail", 0.9, "URL path contains detail-style item keywords.")

        if _matches_any(path_tokens | hints, {"blog", "news", "article", "post", "story"}):
            return _classification("article", 0.88, "URL path contains article-style content keywords.")

        if _matches_any(path_tokens | query_keys | hints, {"table", "report", "reports", "dataset", "datasets", "csv"}):
            return _classification("table", 0.86, "URL suggests tabular or report-style content.")

        # Real-world listing patterns common in commerce/content sites.
        list_path_markers = {
            "category",
            "catalogue",
            "collections",
            "shop",
            "products",
            "books",
        }
        if _matches_any(path_tokens, list_path_markers):
            return _classification("list", 0.82, "Path matches common listing markers (category/catalogue/collections/shop/products/books).")

        if path.endswith("index.html") and path_depth >= 2:
            return _classification("list", 0.8, "Index-style path with multiple segments is likely a listing page.")

        if {"page", "sort", "filter", "category", "q", "search"} & query_keys:
            return _classification("list", 0.74, "Query parameters suggest pagination, filters, or listing navigation.")

        if _matches_any(path_tokens, {"search", "results"}):
            return _classification("list", 0.72, "URL path suggests a search or listing results page.")

        if path_depth >= 3 and not parsed.query:
            return _classification("detail", 0.64, "Deeper URL path without query parameters looks like a detail page.")

        if path_depth <= 1 and parsed.query:
            return _classification("list", 0.58, "Shallow path with query parameters suggests a list or search view.")

        # Fallback list heuristic:
        # medium-depth paths with no query params are often category/list pages
        # when no stronger detail/article/table signal was matched.
        if 2 <= path_depth <= 4 and not parsed.query:
            return _classification("list", 0.62, "Medium-depth path without query params is likely a listing page.")

        return _unknown_classification("URL pattern did not strongly match a known page type.")
    except Exception:
        return _unknown_classification("Page classification failed safely.")


async def decision_layer(input_data: dict[str, Any]) -> dict[str, Any]:
    """Build a lightweight execution decision before calling the real pipeline."""
    classification = await classify_agent(input_data)
    raw_classification = dict(classification)
    domain = extract_domain(str(input_data.get("url") or ""))
    boosted_confidence = raw_classification["confidence"]
    selector_strategy = selector_agent(raw_classification["page_type"])
    selector_source = "generated"
    decision_id = str(uuid.uuid4())
    trace = {
        "classification": {
            "page_type": raw_classification["page_type"],
            "confidence": raw_classification["confidence"],
            "reason": raw_classification["reason"],
        },
        "memory_used": False,
        "selector_source": "generated",
        "memory_success_rate": None,
        "decision_confidence": boosted_confidence,
    }

    logger.info(
        "Decision completed.",
        decision_id=decision_id,
        domain=domain,
        page_type=raw_classification["page_type"],
        confidence=boosted_confidence,
        reason=raw_classification["reason"],
    )
    logger.info(
        "Decision layer memory evaluation completed.",
        decision_id=decision_id,
        domain=domain,
        memory_used=False,
        selector_source="generated",
        memory_success_rate=None,
    )

    return {
        "strategy": "default",
        "selectors": selector_strategy,
        "page_type": raw_classification["page_type"],
        "confidence": boosted_confidence,
        "reason": raw_classification["reason"],
        "source": selector_source,
        "decision_id": decision_id,
        "trace": trace,
    }


async def classify_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    """Classification agent: infer the page type from the incoming URL payload."""
    return await classify_page(input_data)


def selector_agent(page_type: str) -> dict[str, Any] | None:
    """Selector agent: return deterministic selector hints for the page type."""
    return generate_selector_strategy(page_type)


def generate_selector_strategy(page_type: str) -> dict[str, Any] | None:
    """Return deterministic selector presets for the detected page type.

    These selectors are intentionally generic and act as hints for future
    extraction layers. Unknown pages return ``None`` to keep the system safe.
    """
    try:
        normalized = str(page_type or "unknown").strip().lower()

        if normalized == "list":
            return {
                "container": "article, li, .item, .product, .card, .listing-item",
                "fields": {
                    "title": "h1, h2, h3, .title, .name, [data-title]",
                    "link": "a[href]",
                },
                "fallbacks": [
                    ".results > *",
                    ".grid > *",
                    ".list > *",
                ],
            }

        if normalized == "detail":
            return {
                "container": "main, article, .product-detail, .detail, .content",
                "fields": {
                    "title": "h1, .title, .product-title, [itemprop='name']",
                    "price": ".price, [itemprop='price'], .product-price, .amount",
                    "description": ".description, .summary, [itemprop='description'], .content p",
                },
                "fallbacks": [
                    "#main",
                    ".page",
                ],
            }

        if normalized == "article":
            return {
                "container": "article, main, .post, .article, .entry-content",
                "fields": {
                    "title": "h1, .headline, .post-title, [itemprop='headline']",
                    "content": "article p, .content p, .entry-content p, main p",
                    "date": "time, .date, .published, [itemprop='datePublished']",
                },
                "fallbacks": [
                    ".story",
                    ".post-body",
                ],
            }

        if normalized == "table":
            return {
                "container": "table tbody tr, table tr",
                "fields": {
                    "columns": "td, th",
                },
                "fallbacks": [
                    "[role='row']",
                    ".table-row",
                ],
            }

        return None
    except Exception:
        return None


def _classification(page_type: str, confidence: float, reason: str) -> dict[str, Any]:
    return {
        "page_type": page_type,
        "confidence": max(0.0, min(1.0, float(confidence))),
        "reason": reason,
    }


def _unknown_classification(reason: str) -> dict[str, Any]:
    return _classification("unknown", 0.0, reason)


def _normalize_keywords(value: Any) -> set[str]:
    if isinstance(value, str):
        return {value.strip().lower()} if value.strip() else set()
    if isinstance(value, Iterable):
        normalized = {
            str(item).strip().lower()
            for item in value
            if str(item).strip()
        }
        return normalized
    return set()


def _matches_any(values: set[str], candidates: set[str]) -> bool:
    return bool(values & candidates)


def validate_result(result: dict[str, Any]) -> dict[str, Any]:
    """Validate pipeline output without changing the original result shape.

    Rules:
    - pass when data exists and at least half of inspected fields are filled
    - fail when data is empty, effectively null, or dominated by duplicates
    """
    try:
        records = _extract_records(result)
        if not records:
            return {
                "status": "fail",
                "confidence": 0.0,
                "issues": ["No extracted data was found."],
                "metrics": {
                    "records": 0,
                    "fill_ratio": 0.0,
                    "duplicate_ratio": 0.0,
                },
                "should_retry": True,
            }

        total_records = len(records)
        duplicate_ratio = _duplicate_ratio(records)
        fill_ratio = _field_fill_ratio(records)
        issues: list[str] = []

        if fill_ratio <= 0.0:
            issues.append("All inspected fields are empty.")
        elif fill_ratio < 0.5:
            issues.append("Less than half of inspected fields are filled.")

        if duplicate_ratio > 0.8:
            issues.append("More than 80% of extracted records appear to be duplicates.")

        status = "pass" if not issues else "fail"
        confidence = _validation_confidence(
            total_records=total_records,
            fill_ratio=fill_ratio,
            duplicate_ratio=duplicate_ratio,
            passed=status == "pass",
        )

        return {
            "status": status,
            "confidence": confidence,
            "issues": issues,
            "metrics": {
                "records": total_records,
                "fill_ratio": round(fill_ratio, 2),
                "duplicate_ratio": round(duplicate_ratio, 2),
            },
            "should_retry": status == "fail",
        }
    except Exception:
        return {
            "status": "fail",
            "confidence": 0.0,
            "issues": ["Validation could not be completed safely."],
            "metrics": {
                "records": 0,
                "fill_ratio": 0.0,
                "duplicate_ratio": 0.0,
            },
            "should_retry": True,
        }


def _extract_records(result: dict[str, Any]) -> list[dict[str, Any]]:
    processed_data = result.get("processed_data")
    if isinstance(processed_data, list):
        return [item for item in processed_data if isinstance(item, dict)]
    if isinstance(processed_data, dict):
        list_candidates = [
            value
            for value in processed_data.values()
            if isinstance(value, list) and value and all(isinstance(item, dict) for item in value)
        ]
        if list_candidates:
            largest = max(list_candidates, key=len)
            return list(largest)
        if processed_data:
            return [processed_data]
    return []


def _field_fill_ratio(records: list[dict[str, Any]]) -> float:
    total_fields = 0
    filled_fields = 0

    for record in records:
        if not isinstance(record, dict):
            continue
        for value in record.values():
            total_fields += 1
            if _is_filled(value):
                filled_fields += 1

    if total_fields == 0:
        return 0.0
    return filled_fields / total_fields


def _duplicate_ratio(records: list[dict[str, Any]]) -> float:
    if not records:
        return 0.0

    signatures = [_record_signature(record) for record in records]
    unique_count = len(set(signatures))
    duplicate_count = len(signatures) - unique_count
    return duplicate_count / len(signatures)


def _record_signature(record: dict[str, Any]) -> str:
    try:
        normalized = {
            str(key): record[key]
            for key in sorted(record)
        }
        return repr(normalized)
    except Exception:
        return repr(record)


def _is_filled(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return len(value) > 0
    return True


def _validation_confidence(
    *,
    total_records: int,
    fill_ratio: float,
    duplicate_ratio: float,
    passed: bool,
) -> float:
    if not passed:
        return max(0.0, min(0.49, fill_ratio * (1.0 - duplicate_ratio)))

    volume_bonus = min(0.15, total_records / 1000)
    confidence = 0.55 + (fill_ratio * 0.25) + ((1.0 - duplicate_ratio) * 0.05) + volume_bonus
    return max(0.0, min(1.0, confidence))


def repair_strategy(decision: dict[str, Any]) -> dict[str, Any]:
    """Build a single repaired decision using selector fallbacks when available."""
    try:
        repaired = dict(decision)
        selectors = repaired.get("selectors")
        if not isinstance(selectors, dict):
            repaired["repaired"] = True
            return repaired

        updated_selectors = dict(selectors)
        fallbacks = updated_selectors.get("fallbacks")
        if isinstance(fallbacks, list) and fallbacks:
            fallback_container = next(
                (str(item).strip() for item in fallbacks if str(item).strip()),
                None,
            )
            if fallback_container:
                updated_selectors["container"] = fallback_container

        repaired["selectors"] = updated_selectors
        repaired["repaired"] = True
        return repaired
    except Exception:
        return {
            **dict(decision),
            "repaired": True,
        }


def _extract_structured_result_data(processed_data: Any) -> list[dict[str, Any]]:
    """Return UI/API-safe structured records without exposing mixed debug payloads."""
    if isinstance(processed_data, list):
        return [item for item in processed_data if isinstance(item, dict)]

    if not isinstance(processed_data, dict) or not processed_data:
        return []

    candidates: list[list[dict[str, Any]]] = []

    direct_items = processed_data.get("items")
    if isinstance(direct_items, list) and all(isinstance(item, dict) for item in direct_items):
        candidates.append(list(direct_items))

    for value in processed_data.values():
        if isinstance(value, list) and value and all(isinstance(item, dict) for item in value):
            candidates.append(list(value))

    if not candidates:
        return []

    return max(candidates, key=len)


def _ensure_dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _ensure_list(value: Any) -> list[Any]:
    return list(value) if isinstance(value, list) else []


def _coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _coerce_iso_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None


def _compute_duration_ms(started_at: Any, finished_at: Any) -> int:
    started = _coerce_iso_datetime(started_at)
    finished = _coerce_iso_datetime(finished_at)
    if not started or not finished:
        return 0
    return max(0, int((finished - started).total_seconds() * 1000))


def _mask_credentials(value: Any) -> Any:
    if isinstance(value, dict):
        masked: dict[str, Any] = {}
        for key, item in value.items():
            normalized_key = str(key).strip().lower()
            if normalized_key.endswith("_url"):
                masked[str(key)] = item
            elif isinstance(item, (dict, list)):
                masked[str(key)] = _mask_credentials(item)
            elif item in (None, ""):
                masked[str(key)] = item
            else:
                masked[str(key)] = "***REDACTED***"
        return masked
    if isinstance(value, list):
        return [_mask_credentials(item) for item in value]
    return "***REDACTED***"


def build_final_output(payload: dict[str, Any], *, include_legacy: bool = True) -> dict[str, Any]:
    """Normalize the final orchestrator response while preserving legacy fields."""
    legacy_payload = dict(payload) if include_legacy else {}
    processed_data = payload.get("processed_data")
    validation = _ensure_dict(payload.get("validation"))
    trace = _ensure_dict(payload.get("trace"))
    classification = _ensure_dict(trace.get("classification"))
    retry_attempted = bool(trace.get("retry_attempted", payload.get("retry", False)))
    normalized_status = str(payload.get("status") or "failed")
    masked_credentials = _mask_credentials(_ensure_dict(payload.get("credentials")))
    request_section: dict[str, Any] = {
        "url": str(payload.get("url") or ""),
        "scrape_type": str(payload.get("scraping_type") or payload.get("scrape_type") or ""),
        "config": _ensure_dict(payload.get("config")),
        "strategy": _ensure_dict(payload.get("strategy")),
    }
    if masked_credentials:
        request_section["credentials"] = masked_credentials

    final_output = {
        **legacy_payload,
        "status": normalized_status,
        "request": request_section,
        "result": {
            "data": _extract_structured_result_data(processed_data),
            "raw": _ensure_dict(payload.get("raw_data")),
            "processed": processed_data if isinstance(processed_data, (dict, list)) else {},
            "analysis": _ensure_dict(payload.get("analysis_data")),
            "vector": _ensure_dict(payload.get("vector_data")),
            "exports": _ensure_dict(payload.get("export_paths")),
        },
        "execution": {
            "decision": {
                "page_type": str(classification.get("page_type") or "unknown"),
                "confidence": _coerce_float(classification.get("confidence")),
                "reason": str(classification.get("reason") or ""),
            },
            "validation": {
                "status": str(validation.get("status") or "fail"),
                "confidence": _coerce_float(validation.get("confidence")),
                "issues": _ensure_list(validation.get("issues")),
                "metrics": _ensure_dict(validation.get("metrics")),
                "should_retry": bool(validation.get("should_retry", False)),
            },
            "retry": {
                "attempted": retry_attempted,
                "result": retry_attempted and normalized_status == "completed",
            },
            "memory": {
                "used": bool(trace.get("memory_used", False)),
                "selector_source": str(trace.get("selector_source") or "generated"),
                "success_rate": trace.get("memory_success_rate"),
            },
            "timing": _ensure_dict(payload.get("node_timings")),
            "steps": {
                "current": str(payload.get("current_step") or ""),
            },
            "trace": trace,
        },
        "errors": [str(item) for item in _ensure_list(payload.get("errors"))],
        "metadata": {
            "job_id": str(payload.get("job_id") or ""),
            "run_id": str(payload.get("run_id") or ""),
            "user_id": str(payload.get("user_id") or ""),
            "started_at": str(payload.get("started_at") or ""),
            "finished_at": str(payload.get("finished_at") or ""),
            "duration_ms": _compute_duration_ms(payload.get("started_at"), payload.get("finished_at")),
        },
    }
    return final_output


def extract_domain(url: str) -> str:
    try:
        parsed = urlparse(str(url).strip())
        domain = (parsed.netloc or parsed.path or "").strip().lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain
    except Exception:
        return ""


class SmartOrchestrator:
    """Thin wrapper that enriches orchestrator input without changing execution logic.

    Flow:
    1. Accept the original orchestrator input.
    2. Build a lightweight decision payload before execution.
    3. Pass the decision payload into the existing pipeline input.
    4. Return the underlying orchestrator result unchanged.
    """

    def __init__(
        self,
        executor: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]] = run_pipeline,
    ) -> None:
        self._executor = executor

    async def run(self, input_data: dict[str, Any]) -> dict[str, Any]:
        # Copy the caller input so we do not mutate existing execution payloads.
        payload = dict(input_data)
        domain = extract_domain(str(payload.get("url") or ""))

        # The decision layer is intentionally simple for now and can be upgraded later.
        payload["decision"] = await decision_layer(payload)
        decision_id = payload["decision"].get("decision_id")
        memory = get_domain_memory(domain, payload["decision"].get("page_type"))
        if is_memory_usable(memory):
            payload["decision"] = {
                **payload["decision"],
                "selectors": dict(memory["selectors"]),
                "memory_applied": True,
                "source": "memory",
                "confidence": min(1.0, float(payload["decision"].get("confidence", 0.0)) + 0.2),
                "trace": {
                    **payload["decision"].get("trace", {}),
                    "memory_used": True,
                    "selector_source": "memory",
                    "memory_success_rate": memory.get("success_rate"),
                    "decision_confidence": min(1.0, float(payload["decision"].get("confidence", 0.0)) + 0.2),
                },
            }
        else:
            logger.info(
                "No usable persistent memory found.",
                decision_id=decision_id,
                domain=domain,
                page_type=payload["decision"].get("page_type"),
            )

        # Existing orchestrator logic remains the source of truth.
        result = await self._executor(payload)
        validation = validate_result(result)
        logger.info(
            "Validation completed.",
            decision_id=decision_id,
            status=validation["status"],
            confidence=validation["confidence"],
            metrics=validation.get("metrics"),
            should_retry=validation.get("should_retry"),
        )

        if validation["status"] != "fail":
            logger.info(
                "Saving memory after successful validation.",
                decision_id=decision_id,
                domain=domain,
                page_type=payload["decision"].get("page_type"),
                source=payload["decision"].get("source"),
            )
            save_domain_memory(domain, payload["decision"], validation)
            return build_final_output({
                **result,
                "validation": validation,
                "retry": False,
                "trace": {
                    **payload["decision"].get("trace", {}),
                    "retry_attempted": False,
                },
            })

        try:
            logger.warning(
                "Validation failed. Triggering bounded retry.",
                decision_id=decision_id,
                domain=domain,
                page_type=payload["decision"].get("page_type"),
                issues=validation.get("issues"),
            )
            payload["decision"] = repair_strategy(payload["decision"])
            result_retry = await self._executor(payload)
            validation_retry = validate_result(result_retry)
            logger.info(
                "Retry validation completed.",
                decision_id=decision_id,
                status=validation_retry["status"],
                confidence=validation_retry["confidence"],
                metrics=validation_retry.get("metrics"),
                should_retry=validation_retry.get("should_retry"),
            )
            if validation_retry["status"] == "pass":
                logger.info(
                    "Saving memory after successful retry validation.",
                    decision_id=decision_id,
                    domain=domain,
                    page_type=payload["decision"].get("page_type"),
                    source=payload["decision"].get("source"),
                )
                save_domain_memory(domain, payload["decision"], validation_retry)
            return build_final_output({
                **result_retry,
                "validation": validation_retry,
                "retry": True,
                "trace": {
                    **payload["decision"].get("trace", {}),
                    "retry_attempted": True,
                },
            })
        except Exception:
            return build_final_output({
                **result,
                "validation": validation,
                "retry": False,
                "trace": {
                    **payload["decision"].get("trace", {}),
                    "retry_attempted": True,
                },
            })
