#!/usr/bin/env python3
"""把 CV 教程 Markdown 构建成纯前端网站（site/）。

用法：python tools/build_site.py   （需 pip install markdown pygments）
产物：site/index.html / style.css / app.js 为手写源文件；
      site/content.js 与 site/pygments.css、figures/PROMPTS.md 由本脚本生成。

章节源文件约定（与 agent-from-zero 同款机制）：
  - "> 🎨 **配图 N-M《标题》** → 保存为 `figures/xxx.png`（16:9）..." 配图卡
    → 自动拆成「配图占位卡 + 文生图 PROMPT 卡」，复制时自动拼接统一画风/小视设定
  - "- [ ] N.M 标题" → 可打卡关卡（进度存 localStorage，跨页同步）
  - :::tip / :::warning ... ::: → 提示框
  - ```mermaid flowchart LR ... ``` → 构建期静态渲染为 HTML/CSS 流程条
"""
import html
import json
import re
import shutil
import time
from pathlib import Path

import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

CH_SLUGS = [
    (1, "01_overview"), (2, "02_neural_network"), (3, "03_cnn"),
    (4, "04_traditional_ip"), (5, "05_rnn"), (6, "06_image_classification"),
    (7, "07_optimization"), (8, "08_env_setup"), (9, "09_classic_cnn_pytorch"),
    (10, "10_datasets"), (11, "11_image_recognition"), (12, "12_object_detection"),
    (13, "13_semantic_segmentation"), (14, "14_video_understanding"),
    (15, "15_3d_perception"), (16, "16_visualization"), (17, "17_gan"),
    (18, "18_reinforcement_learning"), (19, "19_transfer_learning"),
    (20, "20_attention"), (21, "21_transformer"), (22, "22_model_optimization"),
    (23, "23_vision_language"), (24, "24_image_restoration"),
    (25, "25_final_project"), (26, "26_task_survey"),
]

# 章节模块元数据（与"给小视装零件"的叙事一一对应）
CH_META = {
    1: ("", "任务地图", "CV 概述"), 2: ("", "脑细胞", "神经网络"),
    3: ("", "视觉皮层", "卷积"), 4: ("", "传统功夫", "图像处理"),
    5: ("", "记忆环", "RNN"), 6: ("", "认物三件套", "图像分类"),
    7: ("", "学习引擎", "优化"), 8: ("", "训练厨房", "环境"),
    9: ("", "眼睛 v1", "经典 CNN"), 10: ("", "数据食堂", "数据集"),
    11: ("", "认物开口", "图像识别"), 12: ("", "定位之手", "目标检测"),
    13: ("", "像素剪刀", "语义分割"), 14: ("", "动态视觉", "视频"),
    15: ("", "空间之尺", "3D"), 16: ("", "自省之窗", "可视化"),
    17: ("", "想象引擎", "生成模型"), 18: ("", "决策中枢", "强化学习"),
    19: ("", "巨人肩膀", "迁移学习"), 20: ("", "聚光灯", "Attention"),
    21: ("", "万物积木", "Transformer"), 22: ("", "轻装上阵", "压缩部署"),
    23: ("", "图文之桥", "视觉-语言"), 24: ("", "修复之镜", "图像复原"),
    25: ("", "毕业设计", "综合项目"), 26: ("", "版图巡礼", "任务巡礼"),
}

STAGES = [
    ("第一阶段", "认识世界", [1]),
    ("第二阶段", "修炼内功", [2, 3, 4, 5, 6, 7]),
    ("第三阶段", "项目实战", [8, 9, 10, 11, 12, 13, 14, 15]),
    ("第四阶段", "进阶升华", [16, 17, 18, 19, 20, 21, 22, 23, 24]),
    ("结课", "毕业", [25]),
    ("附录", "广博", [26]),
]

STYLE_PREFIX = (
    "扁平风科技插画，蓝色系配色（深蓝 #1E3A8A、亮蓝 #3B82F6、浅蓝 #BFDBFE），"
    "干净的纯白色背景，简洁圆润的线条，柔和的浅色阴影，少量橙色 #F97316 用于点缀强调重点元素，"
    "构图居中简洁，画面留白充足，元素不超过 8 个，高清矢量插画质感，无文字，无水印"
)
MASCOT_DESC = (
    "主角小视：一只可爱的小机器人，白色圆角方形脑袋，正面是发光的浅蓝色屏幕脸，"
    "脸上有两只圆圆的黑色大眼睛，身体小巧圆润，漂浮离地，胸前有一个六边形模块插槽，"
    "皮克斯动画风格，造型简洁可爱"
)

CP_RE = re.compile(r"^- \[( |x)\] (\d+\.\d+) (.+?)\s*$")
TODO_RE = re.compile(r"^- \[( |x)\] (.+?)\s*$")
IMG_RE = re.compile(r"^!\[([^\]]*)\]\((?:\.\./)?figures/([\w\-]+\.png)\)\s*$")
FENCE_RE = re.compile(r"^```([\w:+-]*)\s*$")
FILE_MARK_RE = re.compile(r"^<!-- file: (.+?) -->\s*$")
SAVE_RE = re.compile(r"^\*\*保存到\*\*：`([^`]+)`")
ART_HEAD_RE = re.compile(
    r"^> 🎨 \*\*配图 (\d+)-(\d+)《(.*?)》\*\* → 保存为 `([^`]+)`(?:（([^）]*)）)?(.*)$")
PROMPT_LINE_RE = re.compile(r"\*\*Prompt\*\*：`([^`]*)`")
DOCSTRING_RE = re.compile(r'^"""([\w./]+?\.\w+)[ \u200b]*?[-—\u2014\u2013 ]?')
ASIDE_RE = re.compile(r"^:::(\w+)(?:\s+(.+?))?\s*$")
ASIDE_CLOSE_RE = re.compile(r"^:::\s*$")

formatter = HtmlFormatter(style="nord", classprefix="pg-")

PROMPTS: list = []          # 所有收集到的配图 prompt：{ord,title,fname,ratio,text,chapter}
MATH_STORE: list = []       # LaTeX 数学片段暂存（防止 markdown 破坏 $...$）
MATH_TOKEN_RE = re.compile(r"QQMATHQQ(\d+)QQMATHQQ")
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u20E3]")


def protect_math_line(line: str) -> str:
    """把行内 $...$ 与块级 $$...$$ 换成占位符，避开 markdown 解析。"""
    def repl(m):
        MATH_STORE.append(m.group(0))
        return f"QQMATHQQ{len(MATH_STORE) - 1}QQMATHQQ"
    line = re.sub(r"\$\$.+?\$\$", repl, line)
    line = re.sub(r"\$([^$\n]+?)\$", repl, line)
    return line


def restore_math(html_text: str) -> str:
    return MATH_TOKEN_RE.sub(lambda m: MATH_STORE[int(m.group(1))], html_text)


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def expanded_prompt(content: str, needs_style: bool, needs_mascot: bool, ratio: str) -> str:
    parts = [content.rstrip("。")]
    if needs_style:
        parts.append(STYLE_PREFIX)
    if needs_mascot:
        parts.append(MASCOT_DESC)
    text = "。".join(p for p in parts if p) + "。"
    if ratio:
        text += f"画面比例 {ratio}。"
    return text


def code_card(code: str, lang: str, fname: str | None, kind: str = "code",
              full: bool = False) -> str:
    label = fname or {"bash": "终端", "shell": "终端", "text": "运行结果", "json": "JSON",
                      "prompt": "文生图 PROMPT", "python": "示例代码"}.get(lang, lang or "代码")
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

    fname_html = f'<span class="fname">{esc(fname)}</span>' if fname else \
                 f'<span class="fname muted">{esc(label)}</span>'
    shell = " data-shell" if lang in ("bash", "shell", "text") else ""
    return (
        f'<figure class="codecard"{shell}>'
        '<figcaption>'
        f'<span class="lang">{esc((lang or "code").upper())}</span>'
        f'{fname_html}<button class="copy-btn" type="button">复制</button></figcaption>'
        f'<div class="codebody">{body}</div></figure>'
    )


def mermaid_card(code: str) -> str:
    """把 flowchart LR 流程图渲染成纯 HTML/CSS 流程条（构建期静态化，运行时零依赖）。"""
    nodes: dict = {}
    edges: list = []
    edge_res = [
        re.compile(r'^(\w+)\["(.+?)"\]\s*-->\s*(\w+)\["(.+?)"\]\s*$'),
        re.compile(r'^(\w+)\["(.+?)"\]\s*-->\s*(\w+)\s*$'),
        re.compile(r'^(\w+)\s*-->\s*(\w+)\["(.+?)"\]\s*$'),
        re.compile(r'^(\w+)\s*-->\s*(\w+)\s*$'),
    ]
    node_re = re.compile(r'^(\w+)\["(.+?)"\]\s*$')
    for line in code.splitlines():
        line = line.strip()
        for rx in edge_res:
            m = rx.match(line)
            if m:
                if rx is edge_res[0]:
                    nodes.setdefault(m.group(1), m.group(2))
                    nodes.setdefault(m.group(3), m.group(4))
                elif rx is edge_res[1]:
                    nodes.setdefault(m.group(1), m.group(2))
                elif rx is edge_res[2]:
                    nodes.setdefault(m.group(2), m.group(3))
                edges.append((m.group(1), m.group(3) if rx in (edge_res[0], edge_res[2])
                              else m.group(2)))
                break
        else:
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
        label = (esc(EMOJI_RE.sub("", nodes.get(nid, nid)).strip())
                 .replace("&lt;br/&gt;", "<br>").replace("&lt;br&gt;", "<br>"))
        parts.append(f'<span class="mf-node">{label}</span>')
    return ('<div class="mermaid-flow" role="img" aria-label="学习路线流程图">'
            + "".join(parts) + "</div>")


def fig_card(title: str, fname: str, ratio: str, labelled: bool) -> str:
    img = SITE / "images" / Path(fname).name
    meta = []
    if ratio:
        meta.append(ratio)
    if labelled:
        meta.append("建议后期加标注")
    meta_html = f'<code>{" · ".join(meta)}</code>' if meta else ""
    if img.exists():
        inner = f'<img src="images/{Path(fname).name}" alt="{esc(title)}" loading="lazy">'
        cls = "figcard has-img"
    else:
        inner = ('<div class="fig-stage"><span class="fig-mark">🖼️</span>'
                 '<span class="fig-note">配图待生成 · Prompt 见下方卡片</span></div>')
        cls = "figcard"
    return (f'<figure class="{cls}"><figcaption><span>{esc(title)}</span>{meta_html}'
            f'<code>{esc(fname)}</code></figcaption>{inner}</figure>')


def prompt_card(fname: str, text: str) -> str:
    return (
        '<figure class="promptcard">'
        '<figcaption><span class="tag">文生图 PROMPT</span>'
        f'<span class="fname">{esc(fname)}</span>'
        '<span class="pnote">已自动拼接统一画风（含小视设定则一并拼入）· 可直接使用</span>'
        '<button class="copy-btn" type="button">复制 Prompt</button></figcaption>'
        f"<pre>{esc(text)}</pre></figure>"
    )


def parse_art_card(lines: list, start: int) -> tuple[str | None, int, dict | None]:
    """解析 "> 🎨 ..." 配图卡引用块。返回 (替换HTML, 结束行号, prompt数据)。"""
    m = ART_HEAD_RE.match(lines[start])
    if not m:
        return None, start, None
    a, b, title, fname, ratio, tail = m.groups()
    ratio = (ratio or "").strip()
    labelled = "建议后期加标注" in (tail + lines[start])
    block = [lines[start]]
    j = start + 1
    while j < len(lines) and lines[j].lstrip().startswith(">"):
        block.append(lines[j])
        j += 1
    blob = "\n".join(block)
    pm = PROMPT_LINE_RE.search(blob)
    if not pm:
        return None, start, None
    content = pm.group(1).strip()
    needs_style = "【统一风格】" in blob
    needs_mascot = "【小视】" in blob
    full_title = f"配图 {a}-{b} · {title}"
    text = expanded_prompt(content, needs_style, needs_mascot, ratio)
    out = (fig_card(full_title, fname, ratio, labelled)
           + prompt_card(fname, text))
    data = {"ord": f"{a}-{b}", "title": title, "fname": fname, "ratio": ratio,
            "text": text}
    return out, j, data


def render_aside(kind: str, title: str | None, inner_lines: list) -> str:
    inner = [protect_math_line(ln) for ln in inner_lines]
    body = markdown.markdown("\n".join(inner), extensions=["tables"],
                             output_format="html5")
    body = restore_math(body)
    t = title or {"tip": "TIP", "warning": "注意", "important": "重要"}.get(kind, kind)
    return (f'<div class="aside aside-{esc(kind)}">'
            f'<div class="aside-title">{esc(t.upper())}</div>{body}</div>')


def preprocess(text: str, *, prompts_page: bool = False, chap_no: int = 0,
               collect: list | None = None):
    """逐行处理：配图卡 / 代码围栏 / 复选框 / ::: 提示框。
    返回 (剩余 markdown, checkpoints list)。"""
    lines = text.split("\n")
    out, checkpoints, i = [], [], 0
    pending_file = None
    pending_save = None
    while i < len(lines):
        line = lines[i]

        m = FILE_MARK_RE.match(line)
        if m:
            pending_file = m.group(1).strip()
            i += 1
            continue

        if line.startswith("> 🎨 "):
            repl, j, data = parse_art_card(lines, i)
            if repl is not None:
                out += ["", repl, ""]
                if data and collect is not None:
                    data["chapter"] = chap_no
                    collect.append(data)
                i = j
                continue

        ma = ASIDE_RE.match(line)
        if ma:
            kind, title = ma.group(1), ma.group(2)
            j = i + 1
            inner = []
            while j < len(lines) and not ASIDE_CLOSE_RE.match(lines[j]):
                inner.append(lines[j])
                j += 1
            out += ["", render_aside(kind, title, inner), ""]
            i = j + 1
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
                card = mermaid_card(code)
            elif lang == "prompt" or (prompts_page and lang in ("text", "")):
                first, _, rest = code.strip().partition("\n")
                hm = re.match(r"#\s*img:\s*(\S+?)\s*\|\s*(.+)", first)
                fname = hm.group(1) if hm else pending_save
                fname = Path(fname).name if fname else ""
                card = code_card(rest.strip() if hm else code.strip(), "prompt",
                                 fname, kind="prompt", full=prompts_page)
            else:
                fname = None
                if lang == "python":
                    fname = pending_file
                    if not fname:
                        dm = DOCSTRING_RE.match(code.strip())
                        if dm:
                            fname = dm.group(1)
                card = code_card(code, lang, fname)
            pending_file = None
            pending_save = None
            out += ["", card, ""]
            continue

        msave = SAVE_RE.match(line)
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
            out += ["", fig_card(m.group(1), m.group(2), "", False), ""]
            i += 1
            continue

        out.append(protect_math_line(line))
        i += 1

    html_text = "\n".join(out)
    html_text = re.sub(
        r'((?:<li class="cp"[^>]*>.*?</li>\n?)+)',
        '<ul class="checklist">\n\\1</ul>', html_text)
    html_text = re.sub(
        r'((?:<li class="todo">.*?</li>\n?)+)',
        '<ul class="todolist">\n\\1</ul>', html_text)
    return html_text, checkpoints


def gh_key(text: str) -> str:
    t = re.sub(r"\s+", "-", text.strip().lower())
    t = re.sub(r"[^\w\-]", "", t)
    return t.strip("-")


def _heading_keys(md_text: str) -> dict:
    keys = {}
    for line in md_text.split("\n"):
        m = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if m:
            slug = gh_key(m.group(1))
            if slug:
                keys.setdefault(slug.replace("-", ""), slug)
    return keys


def _cpl(a: str, b: str) -> int:
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def rewrite_links(md_text: str) -> str:
    """把教程里的相对链接改写成站点路由。必须在 markdown() 之前执行。"""
    md_text = re.sub(
        r"\]\((?:\.\./)?(?:chapters/)?(\d{2})_[\w\-]+\.md(?:#[^)]*)?\)",
        lambda m: "](#/ch%d)" % int(m.group(1)), md_text)
    md_text = re.sub(r"\]\((?:\.\./)?README\.md(?:#[^)]*)?\)", "](#/readme)", md_text)
    md_text = re.sub(r"\]\((?:\.\./)?roadmap\.html?(?:#[^)]*)?\)", "](#/roadmap)", md_text)
    md_text = re.sub(r"\]\((?:\.\./)?roadmap\.md(?:#[^)]*)?\)", "](#/roadmap)", md_text)
    md_text = re.sub(r"\]\((?:\.\./)?figures/style-guide\.md(?:#[^)]*)?\)",
                     "](#/prompts)", md_text)
    md_text = re.sub(r"\]\((?:\.\./)?figures/PROMPTS\.md(?:#[^)]*)?\)", "](#/prompts)", md_text)

    keys = _heading_keys(md_text)

    def anchor(m):
        frag = m.group(1)
        if not frag or frag.startswith("/"):
            return m.group(0)
        k = gh_key(frag).replace("-", "")
        hit = keys.get(k)
        if hit is None and len(k) >= 6:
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
    md_text = re.sub(r"\[([^\]]+)\]\(#\)", r"\1", md_text)
    return md_text


H_TAG_RE = re.compile(r"<h([1-6])>(.*?)</h\1>", re.S)


def add_heading_ids(body: str) -> str:
    def repl(m):
        inner = m.group(2)
        text = html.unescape(re.sub(r"<[^>]+>", "", inner))
        slug = gh_key(text)
        if not slug:
            return m.group(0)
        return '<h%s id="h-%s">%s</h%s>' % (m.group(1), slug, inner, m.group(1))

    return H_TAG_RE.sub(repl, body)


def convert(raw: str, **kw) -> tuple[str, list, list]:
    cards: list = []
    MATH_STORE.clear()
    md_text, cps = preprocess(raw, collect=cards, **kw)
    md_text = rewrite_links(md_text)
    body = markdown.markdown(md_text, extensions=["tables"], output_format="html5")
    body = add_heading_ids(body)
    body = restore_math(body)
    return body, cps, cards


def first_h1(raw: str) -> str:
    for line in raw.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def write_prompts_md():
    """生成 figures/PROMPTS.md（可脱离网站单独使用的批量出图清单）。"""
    lines = [
        "# 配图文生图 Prompt 汇总",
        "",
        "> 本文件由 `tools/build_site.py` 从各章自动生成，可直接批量制作配图。",
        "> 每条 Prompt 已自动拼接「统一画风」（涉及小视的已拼入角色设定），整段复制即可使用。",
        "> 文生图模型对中文文字渲染不稳：建议生成无文字版后用 PPT/Figma 补标注。",
        "",
        "## 全局风格前缀",
        "",
        "```text",
        STYLE_PREFIX + "。",
        "```",
        "",
        "## 小视角色设定（仅带【小视】标记的配图需要）",
        "",
        "```text",
        MASCOT_DESC,
        "```",
        "",
        "## 负面提示词（Stable Diffusion 等工具使用）",
        "",
        "```text",
        "文字, 水印, 照片写实, 复杂杂乱背景, 暗色调, 低分辨率, 模糊",
        "```",
        "",
    ]
    cur = None
    for p in PROMPTS:
        if p["chapter"] != cur:
            cur = p["chapter"]
            lines += [f"## 第 {cur} 章", ""]
        lines += [
            f"### 配图 {p['ord']} {p['title']}",
            "",
            f"**保存到**：`figures/{Path(p['fname']).name}`"
            + (f"（{p['ratio']}）" if p["ratio"] else ""),
            "",
            "```text",
            p["text"],
            "```",
            "",
        ]
    (ROOT / "figures" / "PROMPTS.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    (SITE / "images").mkdir(parents=True, exist_ok=True)
    for png in (ROOT / "figures").glob("*.png"):
        shutil.copy(png, SITE / "images" / png.name)

    chapters = []
    for num, slug in CH_SLUGS:
        raw = (ROOT / "chapters" / f"{slug}.md").read_text(encoding="utf-8")
        body, cps, cards = convert(raw, chap_no=num)
        PROMPTS.extend(cards)
        body = re.sub(r"<h1[^>]*>.*?</h1>\n?", "", body, count=1)
        emoji, organ, short = CH_META[num]
        chapters.append({
            "num": num, "slug": slug, "organ": organ, "emoji": emoji, "short": short,
            "title": first_h1(raw), "checkpoints": cps, "html": body,
        })

    readme_raw = (ROOT / "README.md").read_text(encoding="utf-8")
    readme_html, _, _ = convert(readme_raw)
    readme_html = re.sub(r"<h1[^>]*>.*?</h1>\n?", "", readme_html, count=1)

    roadmap_raw = (ROOT / "roadmap.md").read_text(encoding="utf-8")
    roadmap_html, _, _ = convert(roadmap_raw)
    roadmap_html = re.sub(r"<h1[^>]*>.*?</h1>\n?", "", roadmap_html, count=1)

    guide_raw = (ROOT / "figures" / "style-guide.md").read_text(encoding="utf-8")
    guide_html, _, _ = convert(guide_raw)
    guide_html = re.sub(r"<h1[^>]*>.*?</h1>\n?", "", guide_html, count=1)

    # 配图工坊页 = 风格指南 + 全部 Prompt 卡（full 卡复制原文，不再拼前缀）
    write_prompts_md()
    by_ch = {}
    for p in PROMPTS:
        by_ch.setdefault(p["chapter"], []).append(p)
    parts = ['<div class="aside aside-tip"><div class="aside-title">如何使用</div>'
             "<p>每张配图卡下方就是可直接复制的 Prompt（已拼好统一画风；含小视的已拼入角色设定）。"
             "生成后按卡片上的文件名保存到 <code>figures/</code>，网站会自动显示。"
             "批量出图可使用 <code>figures/PROMPTS.md</code>。</p></div>"]
    for num, _slug in CH_SLUGS:
        if num not in by_ch:
            continue
        emoji, organ, short = CH_META[num]
        parts.append(f"<h2>第 {num} 章 · {organ}（{short}）</h2>")
        for p in by_ch[num]:
            parts.append(code_card(p["text"], "prompt",
                                   Path(p["fname"]).name, kind="prompt", full=True))
    prompts_html = guide_html + "\n" + "\n".join(parts)

    data = {
        "stylePrefix": STYLE_PREFIX,
        "mascot": MASCOT_DESC,
        "stages": [{"name": n, "label": l, "chapters": c} for n, l, c in STAGES],
        "chapters": chapters,
        "readme": readme_html,
        "roadmap": roadmap_html,
        "prompts": prompts_html,
        "promptsCount": len(PROMPTS),
        "builtAt": time.strftime("%Y-%m-%d"),
    }
    (SITE / "content.js").write_text(
        "window.CVT_CONTENT = " + json.dumps(data, ensure_ascii=False) + ";\n",
        encoding="utf-8")
    (SITE / "pygments.css").write_text(formatter.get_style_defs(".codebody"),
                                       encoding="utf-8")

    stamp = "b" + str(int(time.time()))
    idx = SITE / "index.html"
    if idx.exists():
        s = idx.read_text(encoding="utf-8")
        s = re.sub(r"(app\.js|content\.js|style\.css|pygments\.css)\?v=[\w-]+",
                   r"\1?v=" + stamp, s)
        idx.write_text(s, encoding="utf-8")

    n_cps = sum(len(c["checkpoints"]) for c in chapters)
    print(f"✅ site/content.js：{len(chapters)} 章 · {n_cps} 关卡 · "
          f"{len(PROMPTS)} 条配图 Prompt · "
          f"{sum(len(c['html']) for c in chapters) // 1024}KB 正文")


if __name__ == "__main__":
    main()
