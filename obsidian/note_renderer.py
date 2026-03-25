from pathlib import Path

from jinja2 import Environment, FileSystemLoader


class NoteRenderer:
    """使用 Jinja2 模板渲染 Obsidian Markdown 笔记"""

    def __init__(self, templates_dir: str | None = None):
        if templates_dir is None:
            templates_dir = str(Path(__file__).parent.parent / "templates")
        self.env = Environment(
            loader=FileSystemLoader(templates_dir),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )

    def render_article(self, article: dict) -> str:
        tpl = self.env.get_template("article.md.j2")
        return tpl.render(**article)

    def render_daily(self, data: dict) -> str:
        tpl = self.env.get_template("daily.md.j2")
        return tpl.render(**data)
