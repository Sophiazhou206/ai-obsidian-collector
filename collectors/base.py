from abc import ABC, abstractmethod


class BaseCollector(ABC):
    """采集器基类，所有信息源采集器继承此类"""

    @abstractmethod
    async def collect(self, source: dict) -> list[dict]:
        """
        采集单个信息源，返回原始文章列表。
        每篇文章是一个 dict，至少包含: title, url, content, published, source
        """
        ...

    async def close(self):
        """释放资源（HTTP client 等）"""
        pass
