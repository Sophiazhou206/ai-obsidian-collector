"""
FastAPI Web 应用 —— 提供管理面板 API 与前端页面。
包含：状态管理、调度控制、信息源 CRUD、采集触发、日志查看。
"""

import asyncio
import collections
import logging
import sys
from datetime import datetime
from pathlib import Path

import yaml
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# ──────────────────────────────────────────────
# 日志捕获器 —— 把日志写入内存环形缓冲区供前端读取
# ──────────────────────────────────────────────

class LogCapture(logging.Handler):
    def __init__(self, maxlen: int = 2000):
        super().__init__()
        self.records: collections.deque = collections.deque(maxlen=maxlen)

    def emit(self, record):
        self.records.append({
            "time": datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S"),
            "level": record.levelname,
            "msg": self.format(record),
        })


log_capture = LogCapture()
log_capture.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
logging.basicConfig(level=logging.INFO, handlers=[logging.StreamHandler(sys.stdout)])
logging.getLogger().addHandler(log_capture)

logger = logging.getLogger("web")

# ──────────────────────────────────────────────
# 应用状态
# ──────────────────────────────────────────────

class AppState:
    def __init__(self):
        self.config_dir = PROJECT_ROOT / "config"
        self.settings: dict = self._load_yaml("settings.yaml")
        self.sources: list[dict] = self._load_yaml("sources.yaml").get("sources", [])

        self.scheduler = None
        self.scheduler_running = False
        self.is_collecting = False
        self.should_stop = False
        self._task: asyncio.Task | None = None
        self.last_run: str | None = None
        self.last_run_count: int = 0
        self.current_progress: str = ""

    # --- YAML 读写 ---

    def _load_yaml(self, filename: str) -> dict:
        path = self.config_dir / filename
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def _save_yaml(self, filename: str, data):
        path = self.config_dir / filename
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    def save_settings(self):
        self._save_yaml("settings.yaml", self.settings)

    def save_sources(self):
        self._save_yaml("sources.yaml", {"sources": self.sources})

    # --- 采集控制 ---

    async def start_collection(self):
        if self.is_collecting:
            return False
        self.should_stop = False
        self.is_collecting = True
        self._task = asyncio.create_task(self._run_collection())
        return True

    def stop_collection(self):
        self.should_stop = True

    async def _run_collection(self):
        from pipeline import run_collection
        try:
            result = await run_collection(
                self.settings,
                self.sources,
                stop_check=lambda: self.should_stop,
            )
            self.last_run = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.last_run_count = len(result)
        except Exception as e:
            logger.error(f"采集出错: {e}")
        finally:
            self.is_collecting = False
            self.should_stop = False

    # --- 调度器 ---

    def start_scheduler(self):
        if self.scheduler_running:
            return False
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.interval import IntervalTrigger

        interval = self.settings.get("schedule", {}).get("rss_interval_hours", 2)
        self.scheduler = AsyncIOScheduler()
        self.scheduler.add_job(
            self.start_collection,
            IntervalTrigger(hours=interval),
            id="rss_collect",
            name=f"RSS 定时采集 (每{interval}h)",
        )
        self.scheduler.start()
        self.scheduler_running = True
        logger.info(f"定时调度已启动: 每 {interval} 小时采集一次")
        return True

    def stop_scheduler(self):
        if not self.scheduler_running:
            return False
        if self.scheduler:
            self.scheduler.shutdown(wait=False)
            self.scheduler = None
        self.scheduler_running = False
        logger.info("定时调度已停止")
        return True

    # --- 统计 ---

    def get_article_count(self) -> int:
        from obsidian.index import CollectorIndex
        try:
            idx = CollectorIndex(self.settings["vault"]["path"])
            return idx.total_count
        except Exception:
            return 0


# ──────────────────────────────────────────────
# FastAPI 应用
# ──────────────────────────────────────────────

app = FastAPI(title="AI Obsidian Collector")
state: AppState | None = None


@app.on_event("startup")
async def on_startup():
    global state
    state = AppState()
    logger.info("Web 管理面板已启动")


# ─── 页面 ───

@app.get("/", response_class=HTMLResponse)
async def index_page():
    html = (PROJECT_ROOT / "web" / "templates" / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(content=html)


# ─── 状态 API ───

@app.get("/api/status")
async def api_status():
    return {
        "scheduler_running": state.scheduler_running,
        "is_collecting": state.is_collecting,
        "article_count": state.get_article_count(),
        "source_count": len(state.sources),
        "active_source_count": sum(1 for s in state.sources if s.get("enabled", True)),
        "last_run": state.last_run,
        "last_run_count": state.last_run_count,
        "schedule": state.settings.get("schedule", {}),
    }


# ─── 采集 API ───

@app.post("/api/collect")
async def api_collect_start():
    ok = await state.start_collection()
    return {"started": ok, "msg": "采集已启动" if ok else "已有采集任务在运行"}


@app.post("/api/collect/stop")
async def api_collect_stop():
    state.stop_collection()
    return {"stopped": True, "msg": "正在停止采集…"}


# ─── 调度 API ───

@app.post("/api/scheduler/start")
async def api_scheduler_start():
    ok = state.start_scheduler()
    return {"started": ok}


@app.post("/api/scheduler/stop")
async def api_scheduler_stop():
    ok = state.stop_scheduler()
    return {"stopped": ok}


@app.put("/api/scheduler/config")
async def api_scheduler_config(request: Request):
    data = await request.json()
    schedule = state.settings.setdefault("schedule", {})
    schedule.update(data)
    state.save_settings()
    if state.scheduler_running:
        state.stop_scheduler()
        state.start_scheduler()
    return {"ok": True, "schedule": schedule}


# ─── 信息源 API ───

@app.get("/api/sources")
async def api_sources_list():
    return {"sources": state.sources}


@app.post("/api/sources")
async def api_sources_add(request: Request):
    source = await request.json()
    source.setdefault("enabled", True)
    source.setdefault("max_items", 20)
    state.sources.append(source)
    state.save_sources()
    return {"ok": True, "index": len(state.sources) - 1}


@app.put("/api/sources/{idx}")
async def api_sources_update(idx: int, request: Request):
    source = await request.json()
    if 0 <= idx < len(state.sources):
        state.sources[idx] = source
        state.save_sources()
        return {"ok": True}
    return {"ok": False, "error": "索引无效"}


@app.delete("/api/sources/{idx}")
async def api_sources_delete(idx: int):
    if 0 <= idx < len(state.sources):
        removed = state.sources.pop(idx)
        state.save_sources()
        return {"ok": True, "removed": removed.get("name", "")}
    return {"ok": False, "error": "索引无效"}


# ─── 设置 API ───

@app.get("/api/settings")
async def api_settings_get():
    safe = dict(state.settings)
    return safe


@app.put("/api/settings")
async def api_settings_update(request: Request):
    data = await request.json()
    for key, value in data.items():
        if isinstance(value, dict) and isinstance(state.settings.get(key), dict):
            state.settings[key].update(value)
        else:
            state.settings[key] = value
    state.save_settings()
    return {"ok": True}


# ─── 日志 API ───

@app.get("/api/logs")
async def api_logs():
    return {"logs": list(log_capture.records)}


# ─── 文章 API ───

@app.get("/api/articles")
async def api_articles():
    from obsidian.index import CollectorIndex
    try:
        idx = CollectorIndex(state.settings["vault"]["path"])
        urls = idx._data.get("urls", {})
        articles = sorted(
            [{"url": k, **v} for k, v in urls.items()],
            key=lambda x: x.get("collected", ""),
            reverse=True,
        )[:100]
        return {"articles": articles}
    except Exception:
        return {"articles": []}
