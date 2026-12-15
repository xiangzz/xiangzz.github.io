#!/usr/bin/env python3
"""把《现代软件工程与实践》课程 Markdown 构建成纯前端网站（仓库根目录）。

用法：.venv/bin/python tools/build_site.py   （需 markdown + pygments）
产物：index.html / content.js / pygments.css 由本脚本生成到仓库根目录；
     app.js 与 style.css 为手写源文件，同样位于根目录。

课程事实来源：
  tutorial/第NN讲-*.md   16 篇理论讲义（学习主线，含自测题=打卡关卡）
  docs/教学大纲.md docs/自学指南.md tutorial/README.md materials/README.md
"""
import html
import json
import re
import time
from pathlib import Path

import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT

# ---------------------------------------------------------------- 元数据

STAGES = [
    {"key": "s1", "name": "阶段一", "label": "工程与 AI 素养", "weeks": [1, 2, 3, 4, 5],
     "color": "#5CC8FF"},
    {"key": "s2", "name": "阶段二", "label": "AI 辅助设计与实现", "weeks": [6, 7, 8, 9, 10],
     "color": "#B08CFF"},
    {"key": "s3", "name": "阶段三", "label": "质量、交付与责任", "weeks": [11, 12, 13, 14, 15, 16],
     "color": "#41E296"},
]

# 每周短名（侧边栏 / 卡片）与英文站名标签
WEEK_META = {
    1: ("软件工程概论", "WHY SE"), 2: ("过程与敏捷", "PROCESS"),
    3: ("需求工程", "REQUIREMENTS"), 4: ("用户故事与优先级", "USER STORIES"),
    5: ("软件建模", "MODELING"), 6: ("计划与估算", "PLANNING"),
    7: ("软件架构", "ARCHITECTURE"), 8: ("API 与数据设计", "API & DATA"),
    9: ("AI 编程工作流", "AI WORKFLOW"), 10: ("设计与重构", "REFACTOR"),
    11: ("软件测试", "TESTING"), 12: ("缺陷管理", "DEFECTS"),
    13: ("Git 与持续集成", "GIT & CI"), 14: ("安全与负责任开发", "SECURITY"),
    15: ("部署与可观测性", "DEPLOY & OBSERVE"), 16: ("演化·复盘·职业", "RETRO & CAREER"),
}

# 里程碑（枢纽站）：周次 -> (代号, 名称)
MILESTONES = {
    4: ("M1a", "章程与待办列表"),
    5: ("M1b", "提案演讲"),
    10: ("M2", "中期演示"),
    15: ("M3", "部署验收"),
}
TERMINUS = (16, "v1.0", "最终答辩")

QTYPE_RE = re.compile(r"^\*\*(概念|判断|计算|简答|分析|应用|情景|设计|辨析|论述)\*\*[：:]")
NUM_RE = re.compile(r"^(\d+)[.、]\s+(.*)$")
TODO_RE = re.compile(r"^(?:-|\d+[.、])\s*\[([xX ])\]\s+(.*)$")
FENCE_RE = re.compile(r"^(`{3,})([\w:+-]*)\s*$")
H1_RE = re.compile(r"^#\s+(.+?)\s*$")

formatter = HtmlFormatter(style="nord", classprefix="pg-")

CODE_LABEL = {"bash": "终端", "text": "示例", "markdown": "模板", "json": "JSON",
              "yaml": "YAML", "dockerfile": "Dockerfile", "js": "JavaScript"}


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def first_h1(raw: str) -> str:
    for line in raw.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def clean_lecture_title(h1: str) -> str:
    """「第 01 讲｜现代软件工程概论（理论讲义）」→「现代软件工程概论」"""
    t = h1.split("｜", 1)[1] if "｜" in h1 else h1
    return re.sub(r"（[^）]*）\s*$", "", t).strip()


# ---------------------------------------------------------------- 代码卡

def code_card(code: str, lang: str) -> str:
    label = CODE_LABEL.get(lang, lang or "文本")
    try:
        body = highlight(code, get_lexer_by_name(lang or "text"), formatter)
    except Exception:
        body = f"<pre>{esc(code)}</pre>"
    shell = " data-shell" if lang in ("bash", "text") else ""
    return (
        f'<figure class="codecard"{shell}>'
        '<figcaption>'
        f'<span class="lang">{esc((lang or "text").upper())}</span>'
        f'<span class="fname muted">{esc(label)}</span>'
        '<button class="copy-btn" type="button">复制</button></figcaption>'
        f'<div class="codebody">{body}</div></figure>'
    )


# ---------------------------------------------------------------- 自测题 → 打卡关卡

def split_checkpoints(md_text: str, week_no: int):
    """定位「## …自测题…」小节，把编号题列表改写为打卡 <li>。
    返回 (改写后 md, checkpoints)。答案段原样保留。"""
    lines = md_text.split("\n")
    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^##\s+.*自测题", ln):
            start = i + 1
            break
    if start is None:
        return md_text, []

    end = len(lines)
    for j in range(start, len(lines)):
        if re.match(r"^##\s+", lines[j]):
            end = j
            break

    questions, cur = [], None
    for ln in lines[start:end]:
        m = NUM_RE.match(ln.strip()) if ln.strip() else None
        if m:
            if cur:
                questions.append(cur)
            cur = {"n": int(m.group(1)), "text": m.group(2).strip()}
        elif cur is not None and ln.strip() and not ln.strip().startswith("**参考答案**"):
            cur["text"] += " " + ln.strip()          # 多行题干并入上一题
        if ln.strip().startswith("**参考答案**"):
            break
    if cur:
        questions.append(cur)

    if not questions:
        return md_text, []

    cps = []
    for q in questions[:10]:
        cid = f"w{week_no:02d}q{q['n']}"
        tm = QTYPE_RE.match(q["text"])
        qtype = tm.group(1) if tm else ""
        plain = re.sub(r"\*\*([^*]+)\*\*", r"\1", q["text"])
        cps.append({"id": cid, "n": q["n"], "type": qtype,
                    "title": plain if len(plain) <= 44 else plain[:42] + "…"})

    # 原地替换题干列表为打卡 li（答案段不动）
    lis = [
        f'<li class="cp" id="q-{cp["id"]}" data-cp="{cp["id"]}"><label>'
        f'<input type="checkbox" data-cp="{cp["id"]}">'
        f'<span class="cp-id">Q{cp["n"]}</span>'
        + (f'<span class="cp-type">{esc(cp["type"])}</span>' if cp["type"] else "")
        + f'<span class="cp-title">{esc(re.sub(r"\*\*([^*]+)\*\*", r"\1", q["text"]))}</span>'
        "</label></li>"
        for q, cp in zip(questions, cps)]
    out, replaced = lines[:start], False
    i2 = start
    while i2 < end:
        ln = lines[i2]
        if ln.strip().startswith("**") and "参考答案" in ln:
            # 折叠答案：学生先自己作答，再点开对答案
            out.append('<details class="answers" markdown="1">'
                       "<summary>参考答案 · 先自己作答，再点开对照</summary>\n")
            out.extend(lines[i2 + 1:end])
            out.append("\n</details>")
            out.extend(lines[end:])
            return "\n".join(out), cps
        if NUM_RE.match(ln.strip()):
            if not replaced:                        # 首个编号行处输出全部打卡项
                out.extend(lis)
                replaced = True
            i2 += 1
            continue
        if replaced:
            if not ln.strip():
                i2 += 1
                continue                            # 吞掉题间空行，保证 li 连续可包裹
            replaced = False                        # 题间说明行原样放行
        out.append(ln)
        i2 += 1
    out.extend(lines[end:])
    return "\n".join(out), cps


# ---------------------------------------------------------------- 链接改写

def gh_key(text: str) -> str:
    t = re.sub(r"\s+", "-", text.strip().lower())
    t = re.sub(r"[^\w\-]", "", t, flags=re.UNICODE)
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


ROUTE_MAP = [   # (正则, 路由)。按顺序匹配，先去掉 ../ 前缀
    (r"第(\d{2})讲-[^/)]*\.md", lambda m: "#/w%d" % int(m.group(1))),
    # papers 深度总结页（文件名首段即 arXiv ID）→ arXiv 摘要页
    (r"papers/[A-Z]+/(\d{4}\.\d{4,5})_[^/)]*\.md", lambda m: "https://arxiv.org/abs/%s" % m.group(1)),
    (r"研究证据索引\.md$", lambda m: "#/about"),
    (r"(?:tutorial/)?README\.md$", lambda m: "#/about"),
    (r"materials/(?:week[\w-]*\.md|README\.md)$", lambda m: "#/materials"),
    (r"教学大纲\.md$", lambda m: "#/syllabus"),
    (r"自学指南\.md$", lambda m: "#/guide"),
]


def rewrite_links(md_text: str) -> str:
    def file_link(m):
        target = m.group(1).replace("../", "").split("#")[0]
        for pat, fn in ROUTE_MAP:
            rm = re.search(pat, target)
            if rm:
                return "](%s)" % fn(rm)
        return m.group(0)

    md_text = re.sub(r"\]\(([^)]+\.md[^)]*)\)", file_link, md_text)

    # 页内锚点 → #h-<slug>；解析不到则还原为纯文本
    keys = _heading_keys(md_text)

    def anchor(m):
        frag = m.group(1)
        if not frag or frag.startswith("/"):
            return m.group(0)
        k = gh_key(frag.replace("-", ""))
        hit = keys.get(k)
        if hit is None and len(k) >= 6:
            scored = sorted(((_cpl(key, k), v) for key, v in keys.items()),
                            key=lambda t: t[0], reverse=True)
            top = scored[0][0]
            second = scored[1][0] if len(scored) > 1 else 0
            if top >= max(6, int(len(k) * 0.6)) and top > second:
                hit = scored[0][1]
        return "](#h-%s)" % hit if hit else "](#)"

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


def convert(raw: str, week_no: int = 0):
    """md → (html, checkpoints)。代码围栏先出卡，自测题先出打卡项。"""
    if week_no:
        raw, cps = split_checkpoints(raw, week_no)
    else:
        cps = []
    lines, out, i = raw.split("\n"), [], 0
    while i < len(lines):                              # 围栏 → 代码卡
        m = FENCE_RE.match(lines[i])
        if m:
            closer_len = len(m.group(1))
            j = i + 1
            while j < len(lines) and not (
                    (fm := FENCE_RE.match(lines[j])) and len(fm.group(1)) >= closer_len):
                j += 1
            out += ["", code_card("\n".join(lines[i + 1:j]), m.group(2) or "text"), ""]
            i = j + 1
            continue
        m = TODO_RE.match(lines[i])                    # - [ ] 任务清单 → 样式化条目
        if m:
            done = m.group(1) != " "
            out.append('<li class="todo' + (' done' if done else "") + '">'
                       '<span class="todo-box" aria-hidden="true"></span>'
                       f"<span>{esc(m.group(2))}</span></li>")
            i += 1
            continue
        out.append(lines[i])
        i += 1
    md_text = rewrite_links("\n".join(out))
    md_text = re.sub(
        r'((?:<li class="cp"[^>]*>.*?</li>\n?)+)',
        '<ul class="checklist">\n\\1</ul>', md_text)
    md_text = re.sub(
        r'((?:<li class="todo[^>]*>.*?</li>\n?)+)',
        '<ul class="todolist">\n\\1</ul>', md_text)
    body = markdown.markdown(md_text, extensions=["tables", "md_in_html"],
                             output_format="html5")
    body = add_heading_ids(body)
    body = re.sub(r"<h1[^>]*>.*?</h1>\n?", "", body, count=1)  # 页头由模板渲染
    toc = [(m.group(1), re.sub(r"<[^>]+>", "", m.group(2)))
           for m in re.finditer(r'<h2 id="h-([^"]+)">(.*?)</h2>', body)]
    return body, cps, toc


# ---------------------------------------------------------------- 术语总表

def build_glossary(weeks):
    """聚合 16 讲的「术语表」小节 → 一页速查表（含周次出处 + 客户端过滤数据属性）。"""
    rows = []
    for w in weeks:
        path = next((ROOT / "tutorial").glob(f"第{w['num']:02}讲-*.md"), None)
        if path is None:
            continue
        text = path.read_text(encoding="utf-8")
        lines = text.split("\n")
        start = end = None
        for i, ln in enumerate(lines):
            if re.match(r"^##\s+.*术语表", ln):
                start = i + 1
            elif start is not None and re.match(r"^##\s+", ln):
                end = i
                break
        if start is None:
            continue
        for ln in lines[start:end if end else len(lines)]:
            if not ln.startswith("|"):
                continue
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) < 3 or cells[0] in ("中文", "") or set(cells[0]) <= {"-", ":"}:
                continue
            rows.append((w["num"], w["short"], cells[0], cells[1], cells[2]))

    trs = "\n".join(
        f'<tr data-g="{esc(zh + " " + en + " " + note).lower()}">'
        f'<td><a href="#/w{num}">W{num:02d}</a></td>'
        f'<td><b>{esc(zh)}</b></td><td>{esc(en)}</td><td>{esc(note)}</td></tr>'
        for num, short, zh, en, note in rows)
    html = (
        "<p>全课程 16 讲的术语表合并于此，共 " + str(len(rows)) +
        " 条。在下方输入框过滤（匹配中文 / 英文 / 解释），点 W 编号可跳到出处讲义。</p>"
        '<p><input id="glossFilter" type="search" placeholder="过滤术语，如：ADR / 故事点 / 幻觉…" '
        'aria-label="过滤术语"></p>\n'
        '<table><thead><tr><th>出处</th><th>中文</th><th>英文</th><th>一句话解释</th></tr></thead>'
        f"<tbody>\n{trs}\n</tbody></table>")
    return html, len(rows)


# ---------------------------------------------------------------- 主流程

def find_file(folder: Path, prefix: str) -> Path:
    hits = sorted(folder.glob(prefix + "*.md"))
    if not hits:
        raise SystemExit(f"找不到 {folder}/{prefix}*.md")
    return hits[0]


def main():
    weeks = []
    for n in range(1, 17):
        short, en = WEEK_META[n]
        stage = next(s for s in STAGES if n in s["weeks"])
        ms = MILESTONES.get(n)

        lec_raw = find_file(ROOT / "tutorial", f"第{n:02}讲-").read_text(encoding="utf-8")
        lec_html, cps, lec_toc = convert(lec_raw, week_no=n)
        weeks.append({
            "num": n, "short": short, "en": en, "stage": stage["key"],
            "milestone": ms[0] if ms else "", "milestoneName": ms[1] if ms else "",
            "title": clean_lecture_title(first_h1(lec_raw)),
            "checkpoints": cps, "toc": lec_toc, "html": lec_html,
        })

    pages = {}
    for key, path in (("syllabus", ROOT / "docs" / "教学大纲.md"),
                      ("guide", ROOT / "docs" / "自学指南.md"),
                      ("about", ROOT / "tutorial" / "README.md"),
                      ("materials", ROOT / "materials" / "README.md")):
        pages[key], _, _ = convert(path.read_text(encoding="utf-8"))

    pages["glossary"], n_terms = build_glossary(weeks)

    data = {
        "stages": STAGES,
        "milestones": {str(k): {"tag": v[0], "name": v[1]} for k, v in MILESTONES.items()},
        "terminus": {"week": TERMINUS[0], "tag": TERMINUS[1], "name": TERMINUS[2]},
        "weeks": weeks,
        "pages": pages,
        "builtAt": time.strftime("%Y-%m-%d"),
    }
    SITE.mkdir(parents=True, exist_ok=True)
    (SITE / "content.js").write_text(
        "window.SE_CONTENT = " + json.dumps(data, ensure_ascii=False) + ";\n",
        encoding="utf-8")
    (SITE / "pygments.css").write_text(formatter.get_style_defs(".codebody"), encoding="utf-8")

    stamp = "b" + str(int(time.time()))
    idx = SITE / "index.html"
    if idx.exists():
        s = idx.read_text(encoding="utf-8")
        s = re.sub(r'(app\.js|content\.js|style\.css|pygments\.css)\?v=[\w-]+',
                   r"\1?v=" + stamp, s)
        idx.write_text(s, encoding="utf-8")

    n_q = sum(len(w["checkpoints"]) for w in weeks)
    size = (SITE / "content.js").stat().st_size // 1024
    print(f"✅ content.js（仓库根目录）：16 讲 · {n_q} 道自测打卡题 · "
          f"{n_terms} 条术语 · {size}KB")


if __name__ == "__main__":
    main()
