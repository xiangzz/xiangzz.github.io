#!/usr/bin/env python3
"""从教程 Markdown 中提取：
1. 标注了 `<!-- file: xxx.py -->` 的完整代码块 → code/chNN/xxx.py（并做语法检查）
2. ```prompt 代码块（首行 `# img: 路径 | 标题`）→ images/PROMPTS.md（自动拼接全局风格前缀）

用法：python tools/extract.py
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS = ROOT / "chapters"
CODE = ROOT / "code"
IMAGES = ROOT / "images"

# 全书统一的全局风格前缀（生成配图时拼在每条 Prompt 前面，保证风格统一）
STYLE_PREFIX = (
    "赛博军事风矢量信息图插画，近黑色背景（#08090C）带极细淡网格，硬朗直线与直角边框，无圆角无柔和阴影，"
    "主色调：机体紫 #A78BFA、荧光绿 #B8FF33、警戒琥珀 #FFB000、警报红 #E5484D，线稿与文字用白色，"
    "等宽字体小标签与细直线箭头表示流程方向，画面冷静克制、信息密度偏高，居中构图，16:9 横版。"
)

CODE_RE = re.compile(r"<!-- file: (.+?) -->\s*\n```python\n(.*?)```", re.S)
PROMPT_RE = re.compile(r"```prompt\n(.*?)```", re.S)


def main() -> int:
    ok = True
    prompts = []   # (chapter_no, title, img_path, body)

    for md in sorted(CHAPTERS.glob("*.md")):
        chap_no = re.match(r"(\d+)", md.stem).group(1)
        out_dir = CODE / f"ch{chap_no}"
        out_dir.mkdir(parents=True, exist_ok=True)

        text = md.read_text(encoding="utf-8")

        # ---- 提取代码并做语法检查 ----
        for m in CODE_RE.finditer(text):
            name, body = m.group(1).strip(), m.group(2)
            target = out_dir / name
            target.write_text(body, encoding="utf-8")
            try:
                compile(body, str(target), "exec")
            except SyntaxError as e:
                ok = False
                print(f"❌ 语法错误 {target.relative_to(ROOT)}:{e.lineno} {e.msg}")
            else:
                print(f"✅ {target.relative_to(ROOT)}")

        # ---- 提取配图 Prompt ----
        for m in PROMPT_RE.finditer(text):
            block = m.group(1).strip()
            first, _, rest = block.partition("\n")
            head = re.match(r"#\s*img:\s*(\S+?)\s*\|\s*(.+)", first)
            if not head:
                ok = False
                print(f"❌ prompt 块缺少 `# img: 路径 | 标题` 首行：{md.name}")
                continue
            prompts.append((chap_no, head.group(2).strip(), head.group(1), rest.strip()))

    # ---- 生成 images/PROMPTS.md ----
    lines = [
        "# 配图文生图 Prompt 汇总",
        "",
        "> 本文件由 `tools/extract.py` 从各章自动生成，可直接批量制作配图。",
        "> 每条 Prompt 已自动拼接「全局风格前缀」，整段复制即可使用。",
        "> 文生图模型对中文文字渲染不稳，若标签出现乱码：生成无文字版后用 PPT/Figma 补字。",
        "",
        "## 全局风格前缀",
        "",
        "```text",
        STYLE_PREFIX,
        "```",
        "",
        "---",
        "",
    ]
    last_chap = None
    for chap, title, img_path, body in prompts:
        if chap != last_chap:
            lines += [f"## 第 {int(chap)} 章", ""]
            last_chap = chap
        lines += [f"### {title}", "", f"**保存到**：`{img_path}`", "",
                  "```text", STYLE_PREFIX + "\n" + body, "```", ""]
    IMAGES.mkdir(exist_ok=True)
    (IMAGES / "PROMPTS.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"\n共 {len(prompts)} 条配图 Prompt → images/PROMPTS.md")

    # ---- llm.py 分发 + 累积快照：每章目录包含此前章节的全部依赖文件 ----
    src = CODE / "ch01" / "llm.py"
    if src.exists():
        for d in sorted(CODE.iterdir()):
            if d.is_dir() and not (d / "llm.py").exists():
                (d / "llm.py").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
                print(f"✅ {d.name}/llm.py（复制自 ch01）")

    dirs = sorted([d for d in CODE.iterdir() if d.is_dir()],
                  key=lambda d: int(re.match(r"ch(\d+)", d.name).group(1)))
    seen = {}
    for d in dirs:
        for f in sorted(d.glob("*.py")):
            seen.setdefault(f.name, f)  # 记录首次出现的同名文件
        for name, srcf in seen.items():
            target = d / name
            if not target.exists():
                shutil.copy(srcf, target)
    print("✅ 各章目录已做累积快照（含此前章节的依赖文件，教学里的 import 开箱即用）")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
