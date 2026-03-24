from __future__ import annotations

import re
from html import unescape
from typing import Any
from urllib.parse import urljoin


def clean_text(value: str) -> str:
    text = unescape(value or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def deduplicate_by_url(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    normalized: list[dict[str, Any]] = []
    for item in items:
        url = clean_text(item.get("url", ""))
        if not url or url in seen:
            continue
        seen.add(url)
        normalized.append(item)
    return normalized


def normalize_link_item(item: dict[str, Any], base_url: str) -> dict[str, Any]:
    url = urljoin(base_url, clean_text(item.get("url", "")))
    return {
        "url": url,
        "text": clean_text(item.get("text", "")),
        "confidence": float(item.get("confidence", 0.0)),
    }


def normalize_file_item(item: dict[str, Any], base_url: str) -> dict[str, Any]:
    url = urljoin(base_url, clean_text(item.get("url", "")))
    return {
        "url": url,
        "name": clean_text(item.get("name", "")) or url.split("/")[-1],
        "type": clean_text(item.get("type", "")).lower(),
        "confidence": float(item.get("confidence", 0.0)),
    }


def normalize_table_item(item: dict[str, Any]) -> dict[str, Any]:
    rows = item.get("rows", [])
    if not isinstance(rows, list):
        rows = []

    cleaned_rows: list[list[str]] = []
    for row in rows:
        if isinstance(row, list):
            cleaned_rows.append([clean_text(cell) for cell in row])

    columns = cleaned_rows[0] if cleaned_rows else []
    data_rows = cleaned_rows[1:] if len(cleaned_rows) > 1 else []

    return {
        "columns": columns,
        "rows": data_rows,
        "confidence": float(item.get("confidence", 0.0)),
    }


def classify_page_type(
    *,
    title: str,
    cleaned_text: str,
    files: list[dict[str, Any]],
    images: list[dict[str, Any]],
    tables: list[dict[str, Any]],
    links: list[dict[str, Any]],
) -> str:
    lowered = f"{title} {cleaned_text}".lower()
    if files:
        file_types = {file.get("type", "") for file in files}
        if "pdf" in file_types:
            return "document_repository"
        if "word" in file_types or "excel" in file_types:
            return "file_listing"
    if tables:
        return "structured_data_page"
    if images and len(images) >= max(3, len(links) // 2):
        return "media_gallery"
    if any(keyword in lowered for keyword in ("product", "price", "buy", "cart")):
        return "product_page"
    if any(keyword in lowered for keyword in ("article", "blog", "news", "posted")):
        return "article_page"
    if links and not cleaned_text:
        return "link_directory"
    return "general_page"


def build_summary(
    *,
    title: str,
    cleaned_text: str,
    page_type: str,
    files: list[dict[str, Any]],
    images: list[dict[str, Any]],
    tables: list[dict[str, Any]],
    links: list[dict[str, Any]],
) -> str:
    lead = clean_text(title) or "Untitled page"
    body = clean_text(cleaned_text)
    snippet = " ".join(body.split()[:40])
    parts = [
        lead,
        f"Type: {page_type.replace('_', ' ')}.",
        f"Links: {len(links)}.",
        f"Files: {len(files)}.",
        f"Images: {len(images)}.",
        f"Tables: {len(tables)}.",
    ]
    if snippet:
        parts.append(snippet)
    return clean_text(" ".join(parts))
