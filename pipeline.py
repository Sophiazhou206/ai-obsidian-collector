"""
核心采集流水线 —— 供 CLI 和 Web 共用。
支持 stop_check 回调实现中途停止，支持 max_items 限制每源条数。
"""

import logging

from collectors.rss_collector import RSSCollector
from obsidian.daily_generator import DailyGenerator
from obsidian.index import CollectorIndex
from obsidian.note_renderer import NoteRenderer
from obsidian.vault_manager import VaultManager
from processors.ai_processor import AIProcessor
from processors.deduplicator import Deduplicator

logger = logging.getLogger("collector")


async def run_collection(
    settings: dict,
    sources: list,
    stop_check=None,
):
    """
    执行一次完整的 采集 → AI处理 → 写入Vault 流程。

    Args:
        settings:   全局配置 dict
        sources:    信息源列表
        stop_check: 可选回调，返回 True 时中止采集
    Returns:
        处理成功的文章列表
    """
    vault = VaultManager(settings["vault"])
    vault.ensure_structure()

    index = CollectorIndex(settings["vault"]["path"])
    renderer = NoteRenderer()
    threshold = settings.get("dedup", {}).get("title_similarity_threshold", 0.85)
    dedup = Deduplicator(index, threshold=threshold)
    ai_proc = AIProcessor(settings["ai"])

    all_new: list[dict] = []
    active_sources = [
        s for s in sources
        if s.get("type") == "rss" and s.get("enabled", True)
    ]

    collector = RSSCollector()

    for source in active_sources:
        if stop_check and stop_check():
            logger.info("采集已被用户中止")
            break

        logger.info(f"采集: {source['name']}")
        try:
            articles = await collector.collect(source)

            max_items = source.get("max_items", 0)
            if max_items and max_items > 0:
                articles = articles[:max_items]

            new_articles = [a for a in articles if not dedup.is_duplicate(a)]
            logger.info(f"  获取 {len(articles)} 条, 新增 {len(new_articles)} 条")

            for article in new_articles:
                if stop_check and stop_check():
                    logger.info("采集已被用户中止")
                    break
                try:
                    processed = await ai_proc.process(article)
                    md = renderer.render_article(processed)
                    vault.write_article(processed, md)
                    index.add(processed)
                    all_new.append(processed)
                    imp = processed.get("importance", "?")
                    logger.info(f"  [OK] [{imp}/10] {processed['title'][:60]}")
                except Exception as e:
                    logger.error(f"  [FAIL] {article.get('title', '?')[:40]} - {e}")

        except Exception as e:
            logger.error(f"  采集异常: {source['name']} - {e}")

    if all_new:
        daily = DailyGenerator(vault, renderer)
        daily.generate(all_new)

    index.save()
    await collector.close()
    logger.info(f"采集完成 | 新增 {len(all_new)} 条 | 索引总计 {index.total_count} 条")
    return all_new
