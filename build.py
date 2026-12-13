#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""南窗 —— 一个很小很安静的静态博客生成器。

用法:
    python build.py             # 生成整站到 public/
    python build.py --serve     # 生成后顺手起一个本地预览服务器

依赖: PyYAML, Jinja2, Mistune, Pygments（见 requirements.txt）
"""

from __future__ import annotations

import argparse
import hashlib
import html
import math
import re
import shutil
import sys
import webbrowser
from dataclasses import dataclass, field
from datetime import date, datetime, time
from pathlib import Path

import mistune
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pygments import highlight as pygments_highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
TEMPLATES_DIR = ROOT / "templates"
STATIC_DIR = ROOT / "static"
OUTPUT_DIR = ROOT / "public"

FRONT_MATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.S)
CODE_BLOCK_RE = re.compile(r'<pre><code(?: class="language-([^"]+)")?>(.*?)</code></pre>', re.S)
TAG_RE = re.compile(r"<[^>]+>")
CJK_RE = re.compile(r"[\u3400-\u9fff]")
WORD_RE = re.compile(r"[A-Za-z0-9_]+")


# --------------------------------------------------------------------------- #
# 数据模型
# --------------------------------------------------------------------------- #


@dataclass
class Post:
    slug: str
    title: str
    date: date
    tags: list[str]
    summary: str
    content: str
    cover: str | None = None
    draft: bool = False
    source: Path | None = None
    read_minutes: int = 1
    words: int = 0
    _tag_slugs: dict[str, str] = field(default_factory=dict)

    @property
    def url(self) -> str:
        return f"/{self.slug}/"

    @property
    def date_cn(self) -> str:
        return f"{self.date.year}年{self.date.month}月{self.date.day}日"

    @property
    def date_iso(self) -> str:
        return self.date.isoformat()

    @property
    def tag_links(self) -> list[tuple[str, str]]:
        return [(t, f"/tags/{self._tag_slugs[t]}/") for t in self.tags]


@dataclass
class Page:
    slug: str
    title: str
    content: str
    summary: str = ""

    @property
    def url(self) -> str:
        return f"/{self.slug}/"


# --------------------------------------------------------------------------- #
# 工具函数
# --------------------------------------------------------------------------- #


def read_config() -> dict:
    with (ROOT / "site.yaml").open(encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    cfg.setdefault("base_path", "")
    cfg["base_path"] = cfg["base_path"].rstrip("/")
    cfg.setdefault("page_size", 6)
    cfg.setdefault("tag_slugs", {})
    cfg.setdefault("social", [])
    cfg.setdefault("nav", [])
    cfg.setdefault("comments_note", "")
    return cfg


def base_url(cfg: dict, path: str = "/") -> str:
    """把站内绝对路径拼上 base_path（GitHub Pages 子目录部署时用）。"""
    path = "/" + path.lstrip("/")
    return cfg["base_path"] + path


def tag_slug(name: str, cfg: dict) -> str:
    mapping = cfg.get("tag_slugs") or {}
    if name in mapping:
        return str(mapping[name])
    ascii_slug = re.sub(r"[^\w]+", "-", name).strip("-").lower()
    if ascii_slug:
        return ascii_slug
    return "tag-" + hashlib.md5(name.encode("utf-8")).hexdigest()[:6]


def strip_tags(value: str) -> str:
    return html.unescape(TAG_RE.sub("", value)).strip()


def truncate(value: str, limit: int = 110) -> str:
    value = re.sub(r"\s+", " ", value).strip()
    if len(value) <= limit:
        return value
    return value[:limit].rstrip() + "…"


# --------------------------------------------------------------------------- #
# Markdown
# --------------------------------------------------------------------------- #

md = mistune.create_markdown(
    escape=False,
    plugins=["strikethrough", "table", "footnotes", "task_lists", "url"],
    hard_wrap=False,
)


def _render_code(match: re.Match) -> str:
    lang = (match.group(1) or "").strip()
    code = html.unescape(match.group(2))
    try:
        lexer = get_lexer_by_name(lang) if lang else TextLexer()
    except Exception:
        lexer = TextLexer()
    formatter = HtmlFormatter(cssclass="highlight", nowrap=False)
    rendered = pygments_highlight(code, lexer, formatter)
    label = f'<span class="code-lang">{html.escape(lang)}</span>' if lang else ""
    return f'<div class="code-block">{label}{rendered}</div>'


def render_markdown(text: str) -> str:
    rendered = md(text)
    return CODE_BLOCK_RE.sub(_render_code, rendered)


def count_read(text: str) -> tuple[int, int]:
    cjk = len(CJK_RE.findall(text))
    words = len(WORD_RE.findall(text))
    total = cjk + words
    return total, max(1, math.ceil(total / 350))


# --------------------------------------------------------------------------- #
# 内容加载
# --------------------------------------------------------------------------- #


def split_front_matter(raw: str) -> tuple[dict, str]:
    match = FRONT_MATTER_RE.match(raw)
    if not match:
        return {}, raw
    meta = yaml.safe_load(match.group(1)) or {}
    return meta, raw[match.end():]


def load_posts(cfg: dict) -> list[Post]:
    posts: list[Post] = []
    for path in sorted((CONTENT_DIR / "posts").glob("*.md")):
        meta, body = split_front_matter(path.read_text(encoding="utf-8"))
        if meta.get("draft"):
            continue
        raw_date = meta.get("date")
        if isinstance(raw_date, datetime):
            pub_date = raw_date.date()
        elif isinstance(raw_date, date):
            pub_date = raw_date
        else:
            pub_date = date.fromisoformat(str(raw_date)[:10])

        tags = meta.get("tags") or []
        if isinstance(tags, str):
            tags = [tags]
        tag_map = {t: tag_slug(t, cfg) for t in tags}

        content = render_markdown(body)
        words, minutes = count_read(body)
        summary = meta.get("summary") or truncate(strip_tags(md(body).split("</p>")[0]))

        posts.append(
            Post(
                slug=meta.get("slug") or path.stem,
                title=str(meta.get("title") or path.stem),
                date=pub_date,
                tags=list(tags),
                summary=summary,
                content=content,
                cover=meta.get("cover"),
                source=path,
                read_minutes=minutes,
                words=words,
                _tag_slugs=tag_map,
            )
        )
    posts.sort(key=lambda p: (p.date, p.title), reverse=True)
    return posts


def load_page(slug: str) -> Page:
    path = CONTENT_DIR / "pages" / f"{slug}.md"
    meta, body = split_front_matter(path.read_text(encoding="utf-8"))
    return Page(
        slug=slug,
        title=str(meta.get("title") or slug),
        content=render_markdown(body),
        summary=str(meta.get("summary") or ""),
    )


# --------------------------------------------------------------------------- #
# 渲染
# --------------------------------------------------------------------------- #


def make_env(cfg: dict) -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )

    def url(path: str = "/") -> str:
        return base_url(cfg, path)

    env.globals["url"] = url
    env.globals["site"] = cfg
    env.globals["today"] = date.today()
    return env


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def nav_for(cfg: dict, active: str) -> list[dict]:
    items = []
    for item in cfg["nav"]:
        url = item["url"]
        key = "home" if url == "/" else url.strip("/")
        items.append({**item, "key": key, "current": key == active})
    return items


def paginate(posts: list[Post], page_size: int) -> list[list[Post]]:
    if not posts:
        return [[]]
    chunks = [posts[i:i + page_size] for i in range(0, len(posts), page_size)]
    return chunks


def build_tag_index(posts: list[Post], cfg: dict) -> list[dict]:
    counts: dict[str, int] = {}
    for post in posts:
        for tag in post.tags:
            counts[tag] = counts.get(tag, 0) + 1
    tags = [
        {
            "name": name,
            "slug": tag_slug(name, cfg),
            "count": count,
            "url": f"/tags/{tag_slug(name, cfg)}/",
        }
        for name, count in counts.items()
    ]
    tags.sort(key=lambda t: (-t["count"], t["name"]))
    return tags


def build(serve: bool = False) -> None:
    cfg = read_config()
    env = make_env(cfg)
    posts = load_posts(cfg)
    pages = {slug: load_page(slug) for slug in ("about", "links")}
    tags = build_tag_index(posts, cfg)
    tag_names = [t["name"] for t in tags]

    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True)

    # 静态资源
    shutil.copytree(STATIC_DIR, OUTPUT_DIR, dirs_exist_ok=True)

    # 代码高亮配色
    pygments_css = (
        HtmlFormatter(style="tango").get_style_defs("html.theme--light .highlight")
        + "\n"
        + HtmlFormatter(style="github-dark").get_style_defs("html.theme--dark .highlight")
    )
    write(OUTPUT_DIR / "pygments.css", pygments_css)

    page_size = int(cfg["page_size"])
    chunks = paginate(posts, page_size)
    total_pages = len(chunks)

    common = {
        "site": cfg,
        "tags": tags,
        "post_count": len(posts),
    }

    # ---- 首页与分页 ----
    for index, chunk in enumerate(chunks, start=1):
        page_url = "/" if index == 1 else f"/page/{index}/"
        prev_url = None if index == 1 else ("/" if index == 2 else f"/page/{index - 1}/")
        next_url = None if index >= total_pages else f"/page/{index + 1}/"
        html_out = env.get_template("index.html").render(
            **common,
            posts=chunk,
            page=index,
            total_pages=total_pages,
            prev_url=prev_url,
            next_url=next_url,
            title=None if index == 1 else f"第 {index} 页",
            nav=nav_for(cfg, "home"),
            active="home",
            current_url=page_url,
        )
        target = OUTPUT_DIR / "index.html" if index == 1 else OUTPUT_DIR / f"page/{index}/index.html"
        write(target, html_out)

    # ---- 文章 ----
    for position, post in enumerate(posts):
        newer = posts[position - 1] if position > 0 else None
        older = posts[position + 1] if position + 1 < len(posts) else None
        html_out = env.get_template("post.html").render(
            **common,
            post=post,
            newer=newer,
            older=older,
            nav=nav_for(cfg, "post"),
            active="post",
            current_url=post.url,
            title=post.title,
            description=post.summary,
        )
        write(OUTPUT_DIR / post.slug / "index.html", html_out)

    # ---- 普通页面 ----
    for slug, page in pages.items():
        html_out = env.get_template("page.html").render(
            **common,
            page=page,
            nav=nav_for(cfg, slug),
            active=slug,
            current_url=page.url,
            title=page.title,
            description=page.summary or page.title,
        )
        write(OUTPUT_DIR / slug / "index.html", html_out)

    # ---- 标签总览 ----
    write(
        OUTPUT_DIR / "tags" / "index.html",
        env.get_template("tags.html").render(
            **common,
            nav=nav_for(cfg, "tags"),
            active="tags",
            current_url="/tags/",
            title="标签",
            description="按标签浏览全部文章",
        ),
    )

    # ---- 单个标签 ----
    for tag in tags:
        tagged = [p for p in posts if tag["name"] in p.tags]
        write(
            OUTPUT_DIR / "tags" / tag["slug"] / "index.html",
            env.get_template("tag.html").render(
                **common,
                tag=tag,
                posts=tagged,
                all_tags=tag_names,
                nav=nav_for(cfg, "tags"),
                active="tags",
                current_url=tag["url"],
                title=f"标签：{tag['name']}",
                description=f"关于「{tag['name']}」的文章",
            ),
        )

    # ---- 归档 ----
    by_year: dict[int, list[Post]] = {}
    for post in posts:
        by_year.setdefault(post.date.year, []).append(post)
    years = [
        {"year": year, "posts": sorted(items, key=lambda p: p.date, reverse=True)}
        for year, items in sorted(by_year.items(), reverse=True)
    ]
    write(
        OUTPUT_DIR / "archive" / "index.html",
        env.get_template("archive.html").render(
            **common,
            years=years,
            nav=nav_for(cfg, "archive"),
            active="archive",
            current_url="/archive/",
            title="归档",
            description="文章归档",
        ),
    )

    # ---- 404 ----
    write(
        OUTPUT_DIR / "404.html",
        env.get_template("404.html").render(
            **common,
            nav=nav_for(cfg, ""),
            active="404",
            current_url="/404.html",
            title="页面走丢了",
        ),
    )

    # ---- RSS ----
    rss_posts = [
        {
            "title": p.title,
            "url": cfg["url"].rstrip("/") + p.url,
            "summary": p.summary,
            "date": datetime.combine(p.date, time.min).strftime("%a, %d %b %Y %H:%M:%S +0800"),
        }
        for p in posts[:20]
    ]
    write(
        OUTPUT_DIR / "rss.xml",
        env.get_template("rss.xml").render(
            site=cfg,
            posts=rss_posts,
            build_date=datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0800"),
        ),
    )

    # ---- sitemap ----
    urls = [("/", 1.0), ("/archive/", 0.7), ("/tags/", 0.7)]
    urls += [(post.url, 0.9) for post in posts]
    urls += [("/about/", 0.5), ("/links/", 0.5)]
    urls += [(tag["url"], 0.4) for tag in tags]
    urls += [(f"/page/{i}/", 0.3) for i in range(2, total_pages + 1)]
    sitemap_items = "\n".join(
        "  <url>\n"
        f"    <loc>{html.escape(cfg['url'].rstrip('/') + u)}</loc>\n"
        f"    <priority>{p:.1f}</priority>\n"
        "  </url>"
        for u, p in urls
    )
    write(
        OUTPUT_DIR / "sitemap.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{sitemap_items}\n</urlset>\n",
    )

    write(
        OUTPUT_DIR / "robots.txt",
        f"User-agent: *\nAllow: /\nSitemap: {cfg['url'].rstrip('/')}/sitemap.xml\n",
    )

    print(f"完成：{len(posts)} 篇文章 · {len(tags)} 个标签 · {total_pages} 页首页")
    print(f"  输出目录：{OUTPUT_DIR}")

    if serve:
        start_server(OUTPUT_DIR)


# --------------------------------------------------------------------------- #
# 本地预览
# --------------------------------------------------------------------------- #


def start_server(directory: Path, port: int = 8000) -> None:
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *args):  # noqa: D401
            pass

    handler = partial(QuietHandler, directory=str(directory))
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    except OSError:
        port += 1
        httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)

    url = f"http://127.0.0.1:{port}/"
    print(f"  本地预览：{url}  (Ctrl+C 停止)")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  已停止。")
    finally:
        httpd.server_close()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="生成南窗博客")
    parser.add_argument("--serve", action="store_true", help="生成后启动本地预览服务器")
    args = parser.parse_args()
    try:
        build(serve=args.serve)
    except FileNotFoundError as exc:
        print(f"找不到文件：{exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
