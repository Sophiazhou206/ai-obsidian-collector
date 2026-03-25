import logging
import re
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class VaultManager:
    """管理 Obsidian Vault 的目录结构与文件写入"""

    ENTITY_SUBDIRS = ["Companies", "People", "Technologies", "Models", "Products"]

    def __init__(self, config: dict):
        self.vault_path = Path(config["path"])
        self.dirs = {
            "articles": config.get("articles_dir", "01-Articles"),
            "papers": config.get("papers_dir", "02-Papers"),
            "entities": config.get("entities_dir", "03-Entities"),
            "topics": config.get("topics_dir", "04-Topics"),
            "dailies": config.get("dailies_dir", "05-Dailies"),
            "moc": config.get("moc_dir", "00-MOC"),
        }

    def ensure_structure(self):
        """创建 Vault 完整目录结构"""
        for dirname in self.dirs.values():
            (self.vault_path / dirname).mkdir(parents=True, exist_ok=True)

        entities_base = self.vault_path / self.dirs["entities"]
        for sub in self.ENTITY_SUBDIRS:
            (entities_base / sub).mkdir(parents=True, exist_ok=True)

        logger.info(f"Vault 结构就绪: {self.vault_path}")

    def write_article(self, article: dict, content: str) -> Path:
        """将文章写入 Vault，返回文件路径"""
        dt = self._parse_date(article.get("published", ""))
        year_month = dt.strftime("%Y/%m")
        date_prefix = dt.strftime("%Y-%m-%d")

        safe_title = self._safe_filename(article["title"])
        filename = f"{date_prefix}_{safe_title}.md"

        target_dir = self.vault_path / self.dirs["articles"] / year_month
        target_dir.mkdir(parents=True, exist_ok=True)

        filepath = target_dir / filename
        filepath.write_text(content, encoding="utf-8")

        article["_filename"] = str(filepath.relative_to(self.vault_path))
        article["_stem"] = filepath.stem
        return filepath

    def write_daily(self, date_str: str, content: str) -> Path:
        """写入每日简报"""
        filepath = self.vault_path / self.dirs["dailies"] / f"{date_str}.md"
        filepath.parent.mkdir(parents=True, exist_ok=True)
        filepath.write_text(content, encoding="utf-8")
        return filepath

    def get_entity_dir(self, entity_type: str) -> Path:
        type_map = {
            "companies": "Companies",
            "people": "People",
            "technologies": "Technologies",
            "models": "Models",
            "products": "Products",
        }
        subdir = type_map.get(entity_type, "Companies")
        return self.vault_path / self.dirs["entities"] / subdir

    def _parse_date(self, date_str: str) -> datetime:
        if not date_str:
            return datetime.now()
        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        except ValueError:
            return datetime.now()

    def _safe_filename(self, title: str, max_len: int = 80) -> str:
        title = re.sub(r'[<>:"/\\|?*\n\r\t]', "", title)
        title = re.sub(r"\s+", "-", title.strip())
        title = re.sub(r"-+", "-", title)
        if len(title) > max_len:
            title = title[:max_len].rstrip("-")
        return title or "untitled"
