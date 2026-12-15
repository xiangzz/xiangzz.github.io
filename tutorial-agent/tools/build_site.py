#!/usr/bin/env python3
"""把教程 Markdown 构建成纯前端网站（site/）。

用法：/tmp/afz-venv/bin/python tools/build_site.py   （或任意装有 markdown+pygments 的解释器）
产物：site/index.html / style.css / app.js 为手写源文件；site/content.js 与 site/pygments.css 由本脚本生成。
"""
import html
import json
import re
import shutil
from pathlib import Path

import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

CH_SLUGS = [
    (1, "01-hello-llm"), (2, "02-system-prompt"), (3, "03-structured-output"),
    (4, "04-conversation-memory"), (5, "05-function-calling"), (6, "06-toolbox"),
    (7, "07-react-loop"), (8, "08-long-term-memory"), (9, "09-planning"),
    (10, "10-robustness"), (11, "11-capstone"), (12, "12-beyond"),
]

# 章节器官元数据（与教程"进化"叙事一一对应）
CH_META = {
    1: ("🧠", "大脑", "第一次对话"), 2: ("🎭", "人格", "系统提示词"),
    3: ("📐", "读取格式", "结构化输出"), 4: ("💾", "短期记忆", "对话记忆"),
    5: ("✋", "双手", "函数调用"), 6: ("🧰", "工具箱", "多工具注册表"),
    7: ("🔄", "思考循环", "ReAct"), 8: ("🐘", "长期记忆", "跨会话记忆"),
    9: ("🗺️", "规划", "先谋后动"), 10: ("🛡️", "免疫系统", "健壮性"),
    11: ("🤖", "合体", "毕业设计"), 12: ("👥", "分身", "多智能体"),
}

STAGES = [
    ("第一阶段", "会说话", [1, 2]),
    ("第二阶段", "能读会记", [3, 4]),
    ("第三阶段", "能动手", [5, 6]),
    ("第四阶段", "会思考", [7, 8, 9]),
    ("第五阶段", "可靠成熟", [10, 11, 12]),
]

STYLE_PREFIX = (
    "赛博军事风矢量信息图插画，近黑色背景（#08090C）带极细淡网格，硬朗直线与直角边框，无圆角无柔和阴影，"
    "主色调：机体紫 #A78BFA、荧光绿 #B8FF33、警戒琥珀 #FFB000、警报红 #E5484D，线稿与文字用白色，"
    "等宽字体小标签与细直线箭头表示流程方向，画面冷静克制、信息密度偏高，居中构图，16:9 横版。"
)

CP_RE = re.compile(r"^- \[( |x)\] (\d+\.\d+) (.+?)\s*$")
TODO_RE = re.compile(r"^- \[( |x)\] (.+?)\s*$")
IMG_RE = re.compile(r"^!\[([^\]]*)\]\(\.\./images/([\w\-]+\.png)\)\s*$")
FENCE_RE = re.compile(r"^```([\w:+-]*)\s*$")
FILE_MARK_RE = re.compile(r"^<!-- file: (.+?) -->\s*$")

formatter = HtmlFormatter(style="nord", classprefix="pg-")

# TypeScript 对照代码：TS_MAP[(章目录名, 文件名.ts)] -> 源码
TS_MAP: dict = {}


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def code_card(code: str, lang: str, fname: str | None, kind: str = "code",
              full: bool = False, ts_code: str | None = None) -> str:
    label = fname or {"bash": "终端", "text": "运行结果", "json": "JSON",
                      "prompt": "文生图 PROMPT", "python": "示例代码",
                      "typescript": "示例代码"}.get(lang, lang or "代码")
    if kind == "prompt":
        cls = "promptcard full" if full else "promptcard"
        note = "" if full else '<span class="pnote">复制时会自动拼上全局风格前缀</span>'
        return (
            f'<figure class="{cls}">'
            '<figcaption><span class="tag">文生图 PROMPT</span>'
            f'<span class="fname">{esc(fname or "")}</span>{note}'
            '<button class="copy-btn" type="button">复制 Prompt</button></figcaption>'
            f"<pre>{esc(code)}</pre></figure>"
        )
    try:
        body = highlight(code, get_lexer_by_name(lang or "text"), formatter)
    except Exception:
        body = f"<pre>{esc(code)}</pre>"

    if ts_code is not None and fname:
        # Python / TypeScript 双版本卡：由顶栏语言开关切换显示
        try:
            ts_body = highlight(ts_code, get_lexer_by_name("typescript"), formatter)
        except Exception:
            ts_body = f"<pre>{esc(ts_code)}</pre>"
        ts_name = fname.replace(".py", ".ts")
        return (
            '<figure class="codecard dual">'
            '<figcaption>'
            '<span class="lang lang-chip-py">PYTHON</span>'
            '<span class="lang lang-chip-ts">TYPESCRIPT</span>'
            f'<span class="fname fname-py">{esc(fname)}</span>'
            f'<span class="fname fname-ts">{esc(ts_name)}</span>'
            '<button class="copy-btn" type="button">复制</button></figcaption>'
            f'<div class="codebody lang-py">{body}</div>'
            f'<div class="codebody lang-ts">{ts_body}</div></figure>'
        )

    fname_html = f'<span class="fname">{esc(fname)}</span>' if fname else \
                 f'<span class="fname muted">{esc(label)}</span>'
    shell = " data-shell" if lang in ("bash", "text") else ""
    return (
        f'<figure class="codecard"{shell}>'
        '<figcaption>'
        f'<span class="lang">{esc((lang or "code").upper())}</span>'
        f'{fname_html}<button class="copy-btn" type="button">复制</button></figcaption>'
        f'<div class="codebody">{body}</div></figure>'
    )


def mermaid_card(code: str) -> str:
    """把 flowchart LR 流程图渲染成纯 HTML/CSS 流程条（构建期静态化，运行时零依赖）。"""
    nodes: dict = {}          # 节点 id -> 标签
    edges: list = []          # (起点, 终点)
    edge_res = [
        re.compile(r'^(\w+)\["(.+?)"\]\s*-->\s*(\w+)\["(.+?)"\]\s*$'),
        re.compile(r'^(\w+)\["(.+?)"\]\s*-->\s*(\w+)\s*$'),
        re.compile(r'^(\w+)\s*-->\s*(\w+)\["(.+?)"\]\s*$'),
        re.compile(r'^(\w+)\s*-->\s*(\w+)\s*$'),
    ]
    node_re = re.compile(r'^(\w+)\["(.+?)"\]\s*$')
    for line in code.splitlines():
        line = line.strip()
        m = edge_res[0].match(line)
        if m:
            a, la, b, lb = m.groups()
            nodes.setdefault(a, la)
            nodes.setdefault(b, lb)
            edges.append((a, b))
            continue
        m = edge_res[1].match(line)
        if m:
            a, la, b = m.groups()
            nodes.setdefault(a, la)
            edges.append((a, b))
            continue
        m = edge_res[2].match(line)
        if m:
            a, la, b = m.groups()
            nodes.setdefault(a, la)
            edges.append((a, b))
            continue
        m = edge_res[3].match(line)
        if m:
            edges.append((m.group(1), m.group(2)))
            continue
        m = node_re.match(line)
        if m:
            nodes.setdefault(m.group(1), m.group(2))
    if not nodes:
        return (f'<figure class="codecard"><figcaption><span class="lang">MERMAID</span>'
                f"</figcaption><pre>{esc(code)}</pre></figure>")
    if edges:
        seq = [edges[0][0]] + [b for _, b in edges]
    else:
        seq = list(nodes)
    parts = []
    for i, nid in enumerate(seq):
        if i:
            parts.append('<span class="mf-arrow" aria-hidden="true">→</span>')
        label = (esc(nodes.get(nid, nid))
                 .replace("&lt;br/&gt;", "<br>").replace("&lt;br&gt;", "<br>"))
        parts.append(f'<span class="mf-node">{label}</span>')
    return ('<div class="mermaid-flow" role="img" aria-label="学习路线流程图">'
            + "".join(parts) + "</div>")


def fig_card(alt: str, fname: str) -> str:
    img = SITE / "images" / fname
    title = alt or fname
    if img.exists():
        inner = f'<img src="images/{fname}" alt="{esc(title)}" loading="lazy">'
        cls = "figcard has-img"
    else:
        inner = (f'<div class="fig-stage"><span class="fig-mark">🖼️</span>'
                 f'<span class="fig-note">配图待生成 · Prompt 见下方卡片</span></div>')
        cls = "figcard"
    return (f'<figure class="{cls}"><figcaption><span>{esc(title)}</span>'
            f'<code>{esc(fname)}</code></figcaption>{inner}</figure>')


def preprocess(text: str, *, prompts_page: bool = False, chap_no: int = 0):
    """逐行处理：代码围栏 → 卡片 HTML；复选框 → 关卡 li；图片 → 配图卡。
    返回 (剩余 markdown, checkpoints list)。"""
    lines = text.split("\n")
    out, checkpoints, i = [], [], 0
    pending_file = None
    pending_save = None
    while i < len(lines):
        line = lines[i]

        m = FILE_MARK_RE.match(line)
        if m:  # 文件标记：记下来，留给下一个代码围栏
            pending_file = m.group(1).strip()
            i += 1
            continue

        m = FENCE_RE.match(line)
        if m:
            lang = m.group(1) or "text"
            j = i + 1
            body = []
            while j < len(lines) and not FENCE_RE.match(lines[j]):
                body.append(lines[j])
                j += 1
            code = "\n".join(body)
            i = j + 1
            if lang == "mermaid":
                # 流程图在构建期静态渲染为 HTML/CSS，运行时无需 mermaid.js
                card = mermaid_card(code)
            elif lang == "prompt" or (prompts_page and lang in ("text", "")):
                # prompt 围栏 / 配图工坊页的 text 围栏 → Prompt 卡
                first, _, rest = code.strip().partition("\n")
                hm = re.match(r"#\s*img:\s*(\S+?)\s*\|\s*(.+)", first)
                fname = hm.group(1) if hm else pending_save
                card = code_card(rest.strip() if hm else code.strip(), "prompt",
                                 fname, kind="prompt", full=prompts_page)
            else:
                fname = pending_file if lang == "python" else None
                ts_code = None
                if lang == "python" and fname:
                    ts_code = TS_MAP.get((f"ch{chap_no:02d}", fname.replace(".py", ".ts")))
                card = code_card(code, lang, fname, ts_code=ts_code)
            pending_file = None
            pending_save = None
            out += ["", card, ""]
            continue

        msave = re.match(r"^\*\*保存到\*\*：`([^`]+)`", line)
        if msave:
            pending_save = msave.group(1)
            out.append(line)
            i += 1
            continue

        m = CP_RE.match(line)
        if m:
            checked, cid, title = m.group(1) == "x", m.group(2), m.group(3)
            checkpoints.append({"id": cid, "title": title})
            out.append(f'<li class="cp" data-cp="{cid}"><label>'
                       f'<input type="checkbox" data-cp="{cid}"{" checked" if checked else ""}>'
                       f'<span class="cp-id">{cid}</span>'
                       f'<span class="cp-title">{esc(title)}</span></label></li>')
            i += 1
            continue

        m = TODO_RE.match(line)
        if m:
            out.append(f'<li class="todo"><span class="todo-box" aria-hidden="true"></span>'
                       f'<span>{esc(m.group(2))}</span></li>')
            i += 1
            continue

        m = IMG_RE.match(line)
        if m:
            out += ["", fig_card(m.group(1), m.group(2)), ""]
            i += 1
            continue

        out.append(line)
        i += 1

    # 把连续的 checkpoint li 包进 ul.checklist
    html_text = "\n".join(out)
    html_text = re.sub(
        r'((?:<li class="cp"[^>]*>.*?</li>\n?)+)',
        '<ul class="checklist">\n\\1</ul>', html_text)
    html_text = re.sub(
        r'((?:<li class="todo">.*?</li>\n?)+)',
        '<ul class="todolist">\n\\1</ul>', html_text)
    return html_text, checkpoints


def gh_key(text: str) -> str:
    """GitHub 风格标题 slug：小写、空白→连字符、仅保留字母数字/下划线/连字符。"""
    t = re.sub(r"\s+", "-", text.strip().lower())
    t = re.sub(r"[^\w\-]", "", t)
    return t.strip("-")


def _heading_keys(md_text: str) -> dict:
    """收集本页标题的 {去连字符键: slug}，供页内锚点解析。"""
    keys = {}
    for line in md_text.split("\n"):
        m = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if m:
            slug = gh_key(m.group(1))
            if slug:
                keys.setdefault(slug.replace("-", ""), slug)
    return keys


def _cpl(a: str, b: str) -> int:
    """两字符串最长公共前缀长度。"""
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def rewrite_links(md_text: str) -> str:
    """把教程里的相对链接/页内锚点改写成站点路由。必须在 markdown() 之前执行——
    转换后括号语法已变成 <a href>，旧版在这里改写因此从未生效。"""
    # 章节 / README / 配图工坊 → 站点路由
    md_text = re.sub(
        r"\]\((?:\.\./)?(?:chapters/)?(\d{2})-[\w\-]+\.md(?:#[^)]*)?\)",
        lambda m: "](#/ch%d)" % int(m.group(1)), md_text)
    md_text = re.sub(r"\]\((?:\.\./)?README\.md(?:#[^)]*)?\)", "](#/readme)", md_text)
    md_text = re.sub(r"\]\((?:\.\./)?images/PROMPTS\.md(?:#[^)]*)?\)", "](#/prompts)", md_text)
    md_text = re.sub(
        r"\]\((?:\.\./)?(?:chapters/)?appendix-answers\.md\)", "](#/answers)", md_text)
    md_text = re.sub(
        r"\]\((?:\.\./)?(?:chapters/)?appendix-glossary\.md\)", "](#/glossary)", md_text)

    # 页内锚点 → #h-<标题slug>；解析不到则降级为纯文本
    keys = _heading_keys(md_text)

    def anchor(m):
        frag = m.group(1)
        if not frag or frag.startswith("/"):
            return m.group(0)                       # 已是站点路由（#/...）
        k = gh_key(frag).replace("-", "")
        hit = keys.get(k)
        if hit is None and len(k) >= 6:
            # 源文件锚点可能与标题有出入（标题改名后没同步），按最长公共前缀唯一匹配兜底
            scored = sorted(((_cpl(key, k), v) for key, v in keys.items()),
                            key=lambda t: t[0], reverse=True)
            top = scored[0][0]
            second = scored[1][0] if len(scored) > 1 else 0
            if top >= max(6, int(len(k) * 0.6)) and top > second:
                hit = scored[0][1]
        if hit:
            return "](#h-%s)" % hit
        return "](#)"

    md_text = re.sub(r"\]\(#([^)]*)\)", anchor, md_text)
    md_text = re.sub(r"\[([^\]]+)\]\(#\)", r"\1", md_text)   # 死链还原成纯文本
    return md_text


H_TAG_RE = re.compile(r"<h([1-6])>(.*?)</h\1>", re.S)


def add_heading_ids(body: str) -> str:
    """给标题补 id="h-<slug>"，与 rewrite_links 生成的锚点对应。"""

    def repl(m):
        inner = m.group(2)
        text = html.unescape(re.sub(r"<[^>]+>", "", inner))
        slug = gh_key(text)
        if not slug:
            return m.group(0)
        return '<h%s id="h-%s">%s</h%s>' % (m.group(1), slug, inner, m.group(1))

    return H_TAG_RE.sub(repl, body)


def convert(raw: str, **kw) -> tuple[str, list]:
    md_text, cps = preprocess(raw, **kw)
    md_text = rewrite_links(md_text)
    body = markdown.markdown(md_text, extensions=["tables"],
                             output_format="html5")
    body = add_heading_ids(body)
    return body, cps


def first_h1(raw: str) -> str:
    for line in raw.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def main():
    (SITE / "images").mkdir(parents=True, exist_ok=True)
    for png in (ROOT / "images").glob("*.png"):
        shutil.copy(png, SITE / "images" / png.name)

    # 载入 TypeScript 对照代码
    ts_dir = ROOT / "typescript"
    if ts_dir.exists():
        for ts in sorted(ts_dir.glob("ch*/*.ts")):
            TS_MAP[(ts.parent.name, ts.name)] = ts.read_text(encoding="utf-8")

    chapters = []
    for num, slug in CH_SLUGS:
        raw = (ROOT / "chapters" / f"{slug}.md").read_text(encoding="utf-8")
        body, cps = convert(raw, chap_no=num)
        body = re.sub(r"<h1[^>]*>.*?</h1>\n?", "", body, count=1)  # 页头由模板渲染
        emoji, organ, short = CH_META[num]
        chapters.append({
            "num": num, "slug": slug, "organ": organ, "emoji": emoji, "short": short,
            "title": first_h1(raw), "checkpoints": cps, "html": body,
        })

    readme_raw = (ROOT / "README.md").read_text(encoding="utf-8")
    readme_html, _ = convert(readme_raw)
    readme_html = re.sub(r"<h1[^>]*>.*?</h1>\n?", "", readme_html, count=1)

    prompts_raw = (ROOT / "images" / "PROMPTS.md").read_text(encoding="utf-8")
    prompts_html, _ = convert(prompts_raw, prompts_page=True)
    prompts_html = re.sub(r"<h1[^>]*>.*?</h1>\n?", "", prompts_html, count=1)

    appendix_html = {}
    for key, fname in (("answers", "appendix-answers.md"),
                       ("glossary", "appendix-glossary.md")):
        raw = (ROOT / "chapters" / fname).read_text(encoding="utf-8")
        html_body, _ = convert(raw)
        appendix_html[key] = re.sub(r"<h1[^>]*>.*?</h1>\n?", "", html_body, count=1)

    data = {
        "stylePrefix": STYLE_PREFIX,
        "stages": [{"name": n, "label": l, "chapters": c} for n, l, c in STAGES],
        "chapters": chapters,
        "readme": readme_html,
        "prompts": prompts_html,
        "answers": appendix_html["answers"],
        "glossary": appendix_html["glossary"],
        "builtAt": "2026-08-30",
    }
    (SITE / "content.js").write_text(
        "window.AFZ_CONTENT = " + json.dumps(data, ensure_ascii=False) + ";\n",
        encoding="utf-8")
    (SITE / "pygments.css").write_text(formatter.get_style_defs(".codebody"), encoding="utf-8")

    # 缓存穿透：每次构建更新 index.html 里的资源版本戳
    stamp = "b" + str(int(__import__("time").time()))
    idx = SITE / "index.html"
    if idx.exists():
        s = idx.read_text(encoding="utf-8")
        s = re.sub(r'(app\.js|content\.js|style\.css|pygments\.css)\?v=[\w-]+',
                   r"\1?v=" + stamp, s)
        idx.write_text(s, encoding="utf-8")

    n_cps = sum(len(c["checkpoints"]) for c in chapters)
    print(f"✅ site/content.js：{len(chapters)} 章 · {n_cps} 关卡 · "
          f"{sum(len(c['html']) for c in chapters) // 1024}KB 正文")


if __name__ == "__main__":
    main()
