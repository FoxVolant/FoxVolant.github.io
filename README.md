# 南窗 · NANCHUANG

一个安静的个人博客模板：左侧固定书签式侧栏、右侧细导航与阅读栏、大标题、克制的动画，带浅色 / 深色两套配色。

版式参考了 [longfangsong.github.io](https://longfangsong.github.io/) 的极简双栏风格，代码、模板、插画与文章均为本仓库原创。没有前端框架，没有构建工具链，只有一个 Python 脚本把 Markdown 编译成静态页面。

## 先看效果

```powershell
pip install -r requirements.txt
python build.py --serve
```

浏览器会自动打开 `http://127.0.0.1:8000/`。之后每次改完内容，重新运行 `python build.py` 即可；产物在 `public/` 目录。

## 目录

```
.
├─ site.yaml              # 站点配置：名字、简介、导航、社交链接、每页篇数
├─ build.py               # 生成器：Markdown → HTML / RSS / sitemap
├─ content/
│  ├─ posts/              # 文章，一篇一个 .md
│  └─ pages/              # 独立页面（about、links）
├─ templates/             # Jinja2 模板（base、首页、文章、标签、归档…）
├─ static/                # CSS、JS、SVG 插画，原样复制到 public/
├─ .github/workflows/     # GitHub Pages 自动部署
└─ public/                # 生成结果（被 .gitignore 忽略）
```

## 写一篇新文章

在 `content/posts/` 下新建 `my-post.md`，文件名就是网址：`/my-post/`。

```markdown
---
title: 文章标题
date: 2025-12-01
tags: [随笔, 生活]
summary: 首页卡片里显示的一两句话。
---

正文从这里开始，支持标题、列表、表格、引用、脚注、任务列表和代码高亮。
```

可选的 front matter 字段：

| 字段 | 说明 |
| --- | --- |
| `slug` | 自定义网址，默认取文件名 |
| `draft: true` | 草稿，不参与生成 |
| `cover` | 文章头图地址，例如 `/images/cover.jpg` |
| `summary` | 不写则自动截取第一段 |

## 改站点信息

所有面向读者的配置集中在 `site.yaml`：

- `title` / `subtitle` / `tagline` / `description`：站点名、小字英文名、一句话简介、SEO 描述；
- `author` / `email`：作者与联系邮箱（文章底部“写信”按钮）；
- `url`：部署后的完整地址，用于 RSS、sitemap 和分享卡片；
- `logo` / `avatar` / `favicon`：三处图片，换成自己的即可；
- `nav`：顶部导航，顺序即显示顺序；
- `social`：侧栏图标，支持 `github` / `mail` / `rss` / `x`；
- `page_size`：首页每页文章数；
- `tag_slugs`：中文标签 → 英文网址。没配置的标签会用拼音兜底；
- `comments_note`：文章底部留言区的一段提示，留空则整块不显示。

## 部署到 GitHub Pages

不想买域名也完全可以：GitHub 免费送 `<用户名>.github.io`，不需要任何 DNS 配置或域名验证。仓库名取 `<用户名>.github.io` 就得到根地址 `https://<用户名>.github.io/`；仓库取其他名字，则是子路径 `https://<用户名>.github.io/<仓库名>/`（需要配 `base_path`）。自定义域名（如 `gedaonanfeng.com`）是可选项，只有用它才需要买域名并做 TXT 验证。

第一次上线：

```powershell
git init
git add .
git commit -m "init: 南窗博客"
git branch -M main
git remote add origin https://github.com/<用户名>/<仓库名>.git
git push -u origin main
```

推送之前先改好 `site.yaml`：

1. 把 `url` 改成真实地址，例如 `https://yourname.github.io`；
2. 在仓库 **Settings → Pages → Build and deployment** 里把 Source 选为 **GitHub Actions**；
3. push 之后，Actions 会自动构建并发布，通常 1–2 分钟。

如果站点放在子路径（`https://yourname.github.io/blog/`），再补一行：

```yaml
url: https://yourname.github.io/blog
base_path: /blog
```

### 日常更新

```powershell
# 1. 写：在 content/posts/ 新增或修改 Markdown，或改 site.yaml
python build.py --serve       # 2. 本地预览，确认没问题
git add .
git commit -m "post: 文章标题"
git push                      # 3. 自动构建并上线
```

GitHub Pages 有几分钟 CDN 缓存，刷新没变化时用 `Ctrl+F5` 强刷。可以随时在仓库的 **Actions** 页看构建日志；构建失败时点开报错步骤，本地跑一遍 `python build.py` 通常能复现同样的问题。

`public/` 是生成产物（已忽略），不要手改，也不要提交。

### 绑定自己的域名

先做域名验证（建议）：个人 **Settings → Pages → Add a domain**，按提示添加 TXT 记录，等解析生效后点 **Verify**。验证记录不要删，GitHub 会定期复查；验证是账号级的，一个域名验一次即可。

然后：

1. 仓库 **Settings → Pages → Custom domain** 填域名并 **Save**（先填 GitHub，再改 DNS，避免被别人抢绑）；
2. 到 DNS 服务商配置记录：
   - 根域名 `@`：`A` 记录指向 `185.199.108.153`、`185.199.109.153`、`185.199.110.153`、`185.199.111.153`；需要 IPv6 再加 `AAAA`：`2606:50c0:8000::153`、`2606:50c0:8001::153`、`2606:50c0:8002::153`、`2606:50c0:8003::153`；
   - `www` 子域：`CNAME` 指向 `<用户名>.github.io`；
3. 等解析生效（几分钟到 24 小时），GitHub 自动签发证书，之后再勾选 **Enforce HTTPS**；
4. 把 `site.yaml` 的 `url` 改成 `https://你的域名`，`base_path` 留空，重新构建、推送。

用 GitHub Actions 部署时不需要 `CNAME` 文件，域名以仓库 Pages 设置为准；只有“从分支发布”的方式才会用到 `CNAME`。

### 部署常见问题

- **样式和链接全丢**：`base_path` 与 `url` 没配对。项目页要两个都带子路径，用户页（`<username>.github.io`）则都留空；
- **私有仓库发不了**：免费账号的 GitHub Pages 只支持公开仓库；
- **只想先看效果**：把 `public/` 目录直接拖到 Netlify Drop 也能得到一个临时网址。

Netlify、Cloudflare Pages、Vercel 等静态托管也可以：构建命令 `python build.py`，发布目录 `public`。

## 日常维护

- **备份**：站点全部内容就是 `content/`、`site.yaml`、`templates/`、`static/`，都在 Git 里；换电脑 clone 下来、装依赖、`python build.py` 即可继续写。
- **回滚**：`git log --oneline` 找到上一个正常版本，`git revert <commit>` 后推送，或 `git reset --hard <commit>` 强制回到旧版。
- **草稿**：文章 front matter 加 `draft: true`，构建时会跳过，适合写一半先提交。
- **图片**：放进 `static/images/`，Markdown 里写 `![说明](/images/xxx.jpg)`；构建时原样复制到 `public/`。
- **评论**：目前 `#comments` 只是提示文案。想接 [giscus](https://giscus.app/)，把 `templates/post.html` 里那段替换成它生成的 `<script>`，再把 `site.yaml` 的 `comments_note` 留空。
- **统计**：把 Umami、Plausible 等轻量统计脚本粘到 `templates/base.html` 的 `</body>` 前即可。

## 已经处理好的细节

- 浅色 / 深色主题，跟随系统并记住手动选择；也可用 `?theme=dark` 直接预览；
- 手机端侧栏变为顶部封面，导航吸顶，代码块横向滚动不撑破页面；
- 代码块带语言标签、悬停复制按钮和 Pygments 高亮（明暗两套配色）；
- 标题悬停出现锚点，可复制某一节的链接；
- 标签页、标签详情、归档、分页、404、RSS、sitemap、robots.txt 一应俱全；
- 语义化标签、跳转到正文的 skip link、`prefers-reduced-motion`、打印样式。

## 想改样式

`static/style.css` 顶部是两套主题变量，颜色、栏宽、字体都在那里；布局结构在 `templates/base.html`。重新构建即可看到变化，不需要任何编译步骤。

