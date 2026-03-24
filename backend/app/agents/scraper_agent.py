from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from httpx import HTTPError
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import Page, TimeoutError as PlaywrightTimeoutError

from app.agents.base_agent import BaseAgent
from app.core.exceptions import LoginError, RobotsBlockedError, ScrapingError
from app.core.logging import get_logger
from app.core.retry import RetryConfig, retry_with_config
from app.scraper.browser import BrowserManager
from app.scraper.login_handler import LoginHandler
from app.scraper.rate_limiter import RateLimiter
from app.scraper.robots_checker import RobotsChecker
from app.storage.manager import StorageManager


logger = get_logger("app.agents.scraper_agent")


class ScraperAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(agent_name="scraper_agent")
        self.browser_manager = BrowserManager()
        self.login_handler = LoginHandler()
        self.robots_checker = RobotsChecker()
        self.rate_limiter = RateLimiter()
        self.storage_manager = StorageManager()

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        validation_error = self.validate_required_fields(input_data, ["url"])
        if validation_error:
            return self._failure_payload(url=input_data.get("url", ""), error=validation_error)

        url = input_data["url"]
        config = input_data.get("config") or {}
        credentials = input_data.get("credentials") or {}
        run_id = str(input_data.get("run_id") or uuid4())
        try:
            self.rate_limiter.set_delay(float(config.get("rate_limit_delay", config.get("delay", 1.0))))

            if config.get("respect_robots_txt", True):
                allowed = await self.robots_checker.is_allowed(url)
                if not allowed:
                    raise RobotsBlockedError("Target URL is blocked by robots.txt.", details={"url": url})

            page_payload = await self._scrape_with_retry(
                url=url,
                run_id=run_id,
                credentials=credentials,
                config=config,
            )

            page_payload["pages"] = [
                {
                    "url": page_payload["url"],
                    "final_url": page_payload["final_url"],
                    "title": page_payload["title"],
                    "html_path": page_payload["html_path"],
                    "screenshot_path": page_payload["screenshot_path"],
                }
            ]
            return self._success_payload(page_payload)
        except (RobotsBlockedError, LoginError, ScrapingError, PlaywrightError, HTTPError) as exc:
            self.logger.error(
                "Scraper agent failed.",
                agent=self.agent_name,
                url=url,
                error=str(exc),
            )
            return self._failure_payload(url=url, error=str(exc))
        except Exception as exc:
            self.logger.error(
                "Unexpected scraper agent failure.",
                agent=self.agent_name,
                url=url,
                error=str(exc),
                exc_info=True,
            )
            return self._failure_payload(url=url, error=f"Unexpected scraping error: {exc}")

    @retry_with_config(
        RetryConfig(
            max_retries=2,
            delay=1.0,
            backoff_factor=2.0,
            exceptions=(PlaywrightTimeoutError, PlaywrightError, HTTPError, ScrapingError),
            jitter=False,
        )
    )
    async def _scrape_with_retry(
        self,
        *,
        url: str,
        run_id: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> dict[str, str]:
        await self.rate_limiter.wait()

        async with self.browser_manager.create_page(
            viewport_width=int(config.get("viewport_width", 1440)),
            viewport_height=int(config.get("viewport_height", 900)),
            user_agent=config.get("user_agent"),
            timeout_ms=int(config.get("timeout_ms", 0)) or None,
        ) as page:
            await self._prepare_page(page)

            if credentials.get("username") and credentials.get("password"):
                login_ok = await self.login_handler.login(
                    page=page,
                    login_url=credentials.get("login_url"),
                    username=credentials["username"],
                    password=credentials["password"],
                    username_selectors=credentials.get("username_selectors"),
                    password_selectors=credentials.get("password_selectors"),
                    submit_selectors=credentials.get("submit_selectors"),
                    success_selectors=credentials.get("success_selectors"),
                    wait_until=config.get("wait_until", "networkidle"),
                )
                if not login_ok:
                    raise LoginError("Failed to authenticate with the provided credentials.")

            try:
                await page.goto(url, wait_until=config.get("wait_until", "networkidle"))
                await page.wait_for_load_state(config.get("post_navigation_wait_until", "networkidle"))
            except PlaywrightTimeoutError as exc:
                raise ScrapingError(
                    "Page navigation timed out.",
                    details={"url": url, "timeout_ms": config.get("timeout_ms")},
                ) from exc
            except PlaywrightError as exc:
                raise ScrapingError(
                    "Page navigation failed.",
                    details={"url": url, "reason": str(exc)},
                ) from exc

            if config.get("wait_for_selector"):
                selector_timeout = int(
                    config.get("wait_for_selector_timeout_ms", config.get("timeout_ms", 0)) or 0
                )
                wait_kwargs: dict[str, Any] = {}
                if selector_timeout > 0:
                    wait_kwargs["timeout"] = selector_timeout
                await page.wait_for_selector(config["wait_for_selector"], **wait_kwargs)

            final_url = page.url
            title = await page.title()
            html = await page.content()
            screenshot_bytes = await page.screenshot(full_page=True, type="png")

            html_path = self.storage_manager.save_raw_html(run_id, final_url, html)
            screenshot_path = self.storage_manager.save_screenshot(run_id, final_url, screenshot_bytes)

            logger.info(
                "Scrape capture completed.",
                url=url,
                final_url=final_url,
                title=title,
                html_path=html_path,
                screenshot_path=screenshot_path,
            )

            return {
                "url": url,
                "final_url": final_url,
                "title": title,
                "html_path": html_path,
                "screenshot_path": screenshot_path,
            }

    async def _prepare_page(self, page: Page) -> None:
        def handle_request_failed(request: Any) -> None:
            logger.warning(
                "Network request failed during scraping.",
                url=request.url,
                method=request.method,
                failure=request.failure,
            )

        page.on("requestfailed", handle_request_failed)

    def _success_payload(self, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "success",
            "data": {
                "url": data["url"],
                "final_url": data["final_url"],
                "title": data["title"],
                "html_path": data["html_path"],
                "screenshot_path": data["screenshot_path"],
                **({"pages": data["pages"]} if "pages" in data else {}),
            },
            "error": None,
            "metadata": {
                "agent": self.agent_name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }

    def _failure_payload(self, *, url: str, error: str) -> dict[str, Any]:
        return {
            "status": "fail",
            "data": {
                "url": url,
                "final_url": "",
                "title": "",
                "html_path": "",
                "screenshot_path": "",
            },
            "error": error,
            "metadata": {
                "agent": self.agent_name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }


async def example_usage() -> dict[str, Any]:
    agent = ScraperAgent()
    return await agent.safe_execute(
        {
            "url": "https://example.com",
            "run_id": "example-run",
            "config": {
                "respect_robots_txt": True,
                "rate_limit_delay": 1.0,
                "wait_until": "domcontentloaded",
            },
        }
    )
