import logging
import uuid
from datetime import datetime

import feedparser
import httpx
from bs4 import BeautifulSoup

from .base import BaseCollector

logger = logging.getLogger(__name__)


class RSSCollector(BaseCollector):
    """RSS / Atom 订阅源采集器"""

    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=30,
            follow_redirects=True,
            headers={"User-Agent": "AI-Obsidian-Collector/1.0"},
        )

    async def collect(self, source: dict) -> list[dict]:
        url = source["url"]
        try:
            resp = await self.client.get(url)
            resp.raise_for_status()
            feed = feedparser.parse(resp.text)
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP {e.response.status_code}: {url}")
            return []
        except Exception as e:
            logger.error(f"获取 RSS 失败: {url} - {e}")
            return []

        if feed.bozo and not feed.entries:
            logger.warning(f"RSS 解析异常: {url} - {feed.bozo_exception}")
            return []

        articles = []
        for entry in feed.entries:
            article = self._parse_entry(entry, source)
            if article:
                articles.append(article)

        max_items = source.get("max_items", 0)
        if max_items and max_items > 0:
            articles = articles[:max_items]

        return articles

    def _parse_entry(self, entry, source: dict) -> dict | None:
        title = (entry.get("title") or "").strip()
        link = (entry.get("link") or "").strip()
        if not title or not link:
            return None

        content = self._extract_content(entry)
        published = self._parse_time(entry)
        author = entry.get("author", "") or source.get("name", "")

        return {
            "id": str(uuid.uuid4()),
            "title": title,
            "url": link,
            "source": source.get("name", ""),
            "source_type": "rss",
            "author": author,
            "published": published,
            "collected": datetime.now().isoformat(),
            "content": content,
            "language": source.get("language", "en"),
            "category": source.get("category", ""),
        }

    def _extract_content(self, entry) -> str:
        raw = ""
        if "content" in entry and entry.content:
            raw = entry.content[0].get("value", "")
        elif "summary" in entry:
            raw = entry.get("summary", "")
        elif "description" in entry:
            raw = entry.get("description", "")

        if not raw:
            return ""

        soup = BeautifulSoup(raw, "lxml")
        return soup.get_text(separator="\n", strip=True)

    def _parse_time(self, entry) -> str:
        for field in ("published_parsed", "updated_parsed", "created_parsed"):
            parsed = entry.get(field)
            if parsed:
                try:
                    return datetime(*parsed[:6]).isoformat()
                except Exception:
                    continue

        for field in ("published", "updated", "created"):
            raw = entry.get(field)
            if raw:
                return raw

        return datetime.now().isoformat()

    async def close(self):
        await self.client.aclose()
