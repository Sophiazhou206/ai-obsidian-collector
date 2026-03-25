# AI Obsidian Collector

自动采集 AI 领域资讯，经 LLM 智能处理后写入 Obsidian Vault，自动构建知识图谱。

## 功能

- **RSS 自动采集**: 支持 20+ 个 AI 相关信息源（arXiv、公司博客、科技媒体、社区）
- **AI 智能处理**: 调用 LLM 生成中文摘要、分类、标签、重要性评分、实体抽取
- **Obsidian 写入**: 自动生成带 `[[双链]]` 的 Markdown 笔记，构建知识图谱
- **每日简报**: 自动汇总当日资讯，按重要性排序
- **去重机制**: URL 精确匹配 + 标题相似度双重去重
- **定时调度**: 支持后台常驻，按配置周期自动采集

## 快速开始

### 1. 安装依赖

```bash
cd ai-obsidian-collector
pip install -r requirements.txt
```

### 2. 配置

编辑 `config/settings.yaml`:

- `vault.path`: 设置为你的 Obsidian Vault 绝对路径
- `ai.api_key`: 填入 OpenAI API Key（或设置环境变量 `OPENAI_API_KEY`）
- `ai.base_url`: 如使用 API 代理或兼容接口，填入地址
- `ai.model`: 默认 `gpt-4o-mini`，可换为其他兼容模型

编辑 `config/sources.yaml`:

- 按需增减 RSS 信息源

### 3. 运行

```bash
# 单次采集
python main.py

# 定时调度（后台常驻）
python main.py --schedule
```

## 项目结构

```
ai-obsidian-collector/
├── config/
│   ├── settings.yaml        # 全局配置
│   └── sources.yaml         # 信息源列表
├── collectors/
│   ├── base.py              # 采集器基类
│   └── rss_collector.py     # RSS 采集器
├── processors/
│   ├── ai_processor.py      # AI 处理（摘要/分类/实体抽取）
│   └── deduplicator.py      # 去重
├── obsidian/
│   ├── vault_manager.py     # Vault 目录与文件管理
│   ├── note_renderer.py     # Jinja2 模板渲染
│   ├── daily_generator.py   # 每日简报生成
│   └── index.py             # 本地去重索引
├── templates/
│   ├── article.md.j2        # 文章笔记模板
│   └── daily.md.j2          # 每日简报模板
├── scheduler/
│   └── jobs.py              # APScheduler 定时任务
├── main.py                  # 主入口
├── requirements.txt
└── .env.example
```

## Obsidian Vault 结构

运行后会在指定 Vault 路径下创建以下目录结构:

```
AI-Knowledge-Vault/
├── 00-MOC/              # 导航中枢
├── 01-Articles/         # 资讯笔记（按年/月归档）
│   └── 2026/03/
├── 02-Papers/           # 论文笔记
├── 03-Entities/         # 实体节点
│   ├── Companies/
│   ├── People/
│   ├── Technologies/
│   ├── Models/
│   └── Products/
├── 04-Topics/           # 主题聚合
└── 05-Dailies/          # 每日简报
```

## 推荐 Obsidian 插件

| 插件 | 用途 |
|------|------|
| **Dataview** | 动态查询聚合文章 |
| **Calendar** | 日历视图关联日报 |
| **Tag Wrangler** | 标签管理 |
| **Graph View** (内置) | 知识图谱可视化 |

## 后续扩展

- Reddit / Twitter / GitHub Trending 采集器
- 实体笔记自动创建与管理
- 向量数据库 + 语义搜索
- 微信公众号采集
- 本地 LLM 替代方案 (Ollama)
