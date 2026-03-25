import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class DailyGenerator:
    """生成每日 AI 资讯简报笔记"""

    def __init__(self, vault_manager, renderer):
        self.vault = vault_manager
        self.renderer = renderer

    def generate(self, articles: list[dict], date_str: str | None = None):
        if not date_str:
            date_str = datetime.now().strftime("%Y-%m-%d")

        high = sorted(
            [a for a in articles if a.get("importance", 0) >= 7],
            key=lambda a: a.get("importance", 0),
            reverse=True,
        )
        normal = [a for a in articles if a.get("importance", 0) < 7]

        all_tags: dict[str, int] = {}
        all_entities: set[str] = set()
        for a in articles:
            for tag in a.get("tags", []):
                all_tags[tag] = all_tags.get(tag, 0) + 1
            for cat in ("companies", "people", "technologies", "models", "products"):
                for e in a.get("entities", {}).get(cat, []):
                    name = e.get("name", "")
                    if name:
                        all_entities.add(name)

        top_tags = sorted(all_tags.items(), key=lambda x: x[1], reverse=True)[:15]

        data = {
            "date": date_str,
            "total_count": len(articles),
            "entity_count": len(all_entities),
            "high_importance": high,
            "normal_articles": normal,
            "top_tags": top_tags,
        }

        content = self.renderer.render_daily(data)
        filepath = self.vault.write_daily(date_str, content)
        logger.info(f"每日简报已生成: {filepath}")
        return filepath
