import json
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class CollectorIndex:
    """
    基于 JSON 文件的本地索引，用于：
    - URL 去重（精确匹配）
    - 标题去重（近似匹配时提供历史标题）
    - 追踪已采集文章的元信息
    """

    INDEX_FILENAME = ".collector_index.json"
    MAX_TITLES = 5000
    TRIM_TO = 3000

    def __init__(self, vault_path: str):
        self.index_file = Path(vault_path) / self.INDEX_FILENAME
        self._data = self._load()
        self._dirty = False

    def _load(self) -> dict:
        if self.index_file.exists():
            try:
                raw = self.index_file.read_text(encoding="utf-8")
                data = json.loads(raw)
                if "urls" in data and "titles" in data:
                    return data
            except Exception as e:
                logger.warning(f"索引文件损坏，将重建: {e}")
        return {"urls": {}, "titles": []}

    def has_url(self, url: str) -> bool:
        return url in self._data["urls"]

    def get_recent_titles(self, limit: int = 500) -> list[str]:
        return self._data["titles"][-limit:]

    def add(self, article: dict):
        url = article["url"]
        self._data["urls"][url] = {
            "title": article["title"],
            "source": article.get("source", ""),
            "collected": article.get("collected", datetime.now().isoformat()),
            "filename": article.get("_filename", ""),
        }
        self._data["titles"].append(article["title"])

        if len(self._data["titles"]) > self.MAX_TITLES:
            self._data["titles"] = self._data["titles"][-self.TRIM_TO:]

        self._dirty = True

    def save(self):
        if not self._dirty:
            return
        self.index_file.parent.mkdir(parents=True, exist_ok=True)
        self.index_file.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        total = len(self._data["urls"])
        logger.info(f"索引已保存: {total} 条记录 → {self.index_file}")
        self._dirty = False

    @property
    def total_count(self) -> int:
        return len(self._data["urls"])
