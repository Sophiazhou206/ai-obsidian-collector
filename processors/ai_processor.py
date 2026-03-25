import json
import logging
import os

from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是一位专业的 AI 资讯分析师。请分析下面的文章，并严格按 JSON 格式返回结果。

要求：
1. **摘要**：2-3 句中文摘要（即使原文是英文也用中文总结）
2. **关键要点**：提炼 3-5 条要点，每条一句话
3. **分类**：从以下选项中选一个 → 论文 / 产品发布 / 行业新闻 / 开源项目 / 教程 / 观点评论
4. **标签**：3-5 个中文标签
5. **重要性**：1-10 整数，综合考虑影响力、新颖性、实用性
6. **实体提取**：识别文中提到的公司、人物、技术概念、AI 模型、产品
7. **主题归属**：判断 1-3 个所属主题领域

严格返回以下 JSON（不要包含其他文字）：
{
  "summary": "中文摘要",
  "key_points": ["要点1", "要点2", "要点3"],
  "category": "分类",
  "tags": ["标签1", "标签2", "标签3"],
  "importance": 7,
  "entities": {
    "companies": [{"name": "标准英文名", "role": "在文中的角色"}],
    "people": [{"name": "标准姓名", "role": "身份或行为"}],
    "technologies": [{"name": "技术名称", "context": "上下文"}],
    "models": [{"name": "模型名称", "context": "上下文"}],
    "products": [{"name": "产品名称", "context": "上下文"}]
  },
  "topics": ["主题1", "主题2"]
}"""


class AIProcessor:
    """使用 LLM 对文章进行摘要、分类、实体抽取"""

    def __init__(self, config: dict):
        api_key = config.get("api_key") or os.environ.get("OPENAI_API_KEY", "")
        base_url = config.get("base_url") or None
        self.model = config.get("model", "gpt-4o-mini")
        self.max_content = config.get("max_content_length", 3000)
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url if base_url else None,
        )

    async def process(self, article: dict) -> dict:
        content = (article.get("content") or "")[:self.max_content]
        user_msg = (
            f"标题: {article['title']}\n"
            f"来源: {article['source']}\n"
            f"语言: {article.get('language', 'en')}\n\n"
            f"正文:\n{content}"
        )

        try:
            resp = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
            )
            result = json.loads(resp.choices[0].message.content)
            article.update({
                "summary": result.get("summary", ""),
                "key_points": result.get("key_points", []),
                "ai_category": result.get("category", article.get("category", "")),
                "tags": result.get("tags", []),
                "importance": result.get("importance", 5),
                "entities": self._normalize_entities(result.get("entities", {})),
                "topics": result.get("topics", []),
            })
        except Exception as e:
            logger.error(f"AI 处理失败: {e}")
            article.update(self._fallback_result(article))

        return article

    def _normalize_entities(self, entities: dict) -> dict:
        default = {"companies": [], "people": [], "technologies": [], "models": [], "products": []}
        for key in default:
            if key in entities and isinstance(entities[key], list):
                default[key] = entities[key]
        return default

    def _fallback_result(self, article: dict) -> dict:
        return {
            "summary": "",
            "key_points": [],
            "ai_category": article.get("category", "未分类"),
            "tags": [],
            "importance": 5,
            "entities": {"companies": [], "people": [], "technologies": [], "models": [], "products": []},
            "topics": [],
        }
