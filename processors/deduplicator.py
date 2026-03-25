import logging
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


class Deduplicator:
    """基于 URL 精确匹配 + 标题相似度的去重器"""

    def __init__(self, index, threshold: float = 0.85):
        self.index = index
        self.threshold = threshold

    def is_duplicate(self, article: dict) -> bool:
        url = article.get("url", "")
        if self.index.has_url(url):
            return True

        title = article.get("title", "")
        for existing_title in self.index.get_recent_titles(limit=500):
            ratio = SequenceMatcher(None, title.lower(), existing_title.lower()).ratio()
            if ratio >= self.threshold:
                logger.debug(f"标题重复 ({ratio:.2f}): {title[:40]}...")
                return True

        return False
