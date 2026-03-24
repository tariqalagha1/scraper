import pytest

from app.agents.scraper_agent import ScraperAgent
from app.storage.manager import StorageManager

pytestmark = pytest.mark.asyncio


async def test_scraper_agent_captures_local_page(isolated_storage, sample_site):
    agent = ScraperAgent()

    result = await agent.safe_execute(
        {
            "url": sample_site["page_url"],
            "run_id": sample_site["run_id"],
            "config": {
                "respect_robots_txt": False,
                "wait_until": "domcontentloaded",
            },
        }
    )

    await agent.browser_manager.close()

    assert result["status"] == "success"
    assert result["data"]["html_path"]
    assert result["data"]["screenshot_path"]
    assert result["metadata"]["agent"] == "scraper_agent"
    assert result["metadata"]["source"] == sample_site["page_url"]
    assert result["metadata"]["type"] == "scraper_agent"
    assert result["metadata"]["execution_time"]

    storage = StorageManager()
    assert storage.file_exists(result["data"]["html_path"])
    assert storage.file_exists(result["data"]["screenshot_path"])
