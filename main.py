"""
AI Obsidian Collector — 主入口

用法:
    python main.py              # 执行一次完整采集
    python main.py --web        # 启动 Web 管理面板 (默认 http://localhost:8501)
    python main.py --schedule   # 启动 CLI 定时调度（后台常驻）
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

import yaml

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("collector")


def load_yaml(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def main():
    parser = argparse.ArgumentParser(
        description="AI Obsidian Collector - AI 资讯自动采集与知识图谱构建",
    )
    parser.add_argument("--once", action="store_true", help="执行一次采集后退出（默认行为）")
    parser.add_argument("--schedule", action="store_true", help="启动 CLI 定时调度，持续运行")
    parser.add_argument("--web", action="store_true", help="启动 Web 管理面板")
    parser.add_argument("--host", default="127.0.0.1", help="Web 服务监听地址 (默认 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8501, help="Web 服务端口 (默认 8501)")
    parser.add_argument("--config", default=None, help="配置文件路径")
    args = parser.parse_args()

    if args.web:
        import uvicorn
        logger.info(f"启动 Web 管理面板: http://{args.host}:{args.port}")
        uvicorn.run(
            "web.app:app",
            host=args.host,
            port=args.port,
            reload=False,
            log_level="warning",
        )
        return

    config_dir = Path(__file__).parent / "config"
    config_path = args.config or str(config_dir / "settings.yaml")
    sources_path = str(config_dir / "sources.yaml")
    settings = load_yaml(config_path)
    sources_data = load_yaml(sources_path)
    sources = sources_data.get("sources", [])
    logger.info(f"已加载 {len(sources)} 个信息源")

    if args.schedule:
        from scheduler.jobs import start_scheduler
        from pipeline import run_collection
        start_scheduler(settings, sources, run_collection)
    else:
        from pipeline import run_collection
        asyncio.run(run_collection(settings, sources))


if __name__ == "__main__":
    main()
