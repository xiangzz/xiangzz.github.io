#!/usr/bin/env python3
"""扫描 chapters/*.md 中的全部文生图 Prompt，列出每张配图：
  - 对应图片应放在什么位置（保存路径）
  - 生成的图片叫什么名字（文件名 + 比例）
  - 可直接复制使用的完整 Prompt（已拼接统一画风 / 小视设定 / 画面比例）
  - 该图是否已生成

解析规则与 tools/build_site.py 的配图卡（"> 🎨 ..."）保持一致；
画风前缀、小视设定优先从 build_site.py 导入，保证两处永远同步。

用法：
  python tools/scan_prompts.py                 # 终端列出全部
  python tools/scan_prompts.py --missing-only  # 只看还没生成的
  python tools/scan_prompts.py --md 批量出图清单.md --json prompts.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS = ROOT / "chapters"
FIGURES = ROOT / "figures"
SITE_IMAGES = ROOT / "site" / "images"

# 与 build_site.py 完全相同的解析正则
ART_HEAD_RE = re.compile(
    r"^> 🎨 \*\*配图 (\d+)-(\d+)《(.*?)》\*\* → 保存为 `([^`]+)`(?:（([^）]*)）)?(.*)$")
PROMPT_LINE_RE = re.compile(r"\*\*Prompt\*\*：`([^`]*)`")

try:  # 画风常量以 build_site.py 为准
    sys.path.insert(0, str(ROOT / "tools"))
    from build_site import MASCOT_DESC, STYLE_PREFIX  # noqa: E402
except Exception:  # 环境缺 markdown/pygments 时退回内置副本
    STYLE_PREFIX = (
        "扁平风科技插画，蓝色系配色（深蓝 #1E3A8A、亮蓝 #3B82F6、浅蓝 #BFDBFE），"
        "干净的纯白色背景，简洁圆润的线条，柔和的浅色阴影，"
        "少量橙色 #F97316 用于点缀强调重点元素，构图居中简洁，画面留白充足，"
        "元素不超过 8 个，高清矢量插画质感，无文字，无水印"
    )
    MASCOT_DESC = (
        "主角小视：一只可爱的小机器人，白色圆角方形脑袋，正面是发光的浅蓝色屏幕脸，"
        "脸上有两只圆圆的黑色大眼睛，身体小巧圆润，漂浮离地，胸前有一个六边形模块插槽，"
        "皮克斯动画风格，造型简洁可爱"
    )


def expanded_prompt(content: str, needs_style: bool, needs_mascot: bool,
                    ratio: str) -> str:
    """与 build_site.expanded_prompt 同款拼接逻辑。"""
    parts = [content.rstrip("。")]
    if needs_style:
        parts.append(STYLE_PREFIX)
    if needs_mascot:
        parts.append(MASCOT_DESC)
    text = "。".join(p for p in parts if p) + "。"
    if ratio:
        text += f"画面比例 {ratio}。"
    return text


def scan(root: Path = ROOT) -> tuple[list[dict], list[str]]:
    """返回 (prompt 条目列表, 警告列表)。条目按章节文件顺序排列。"""
    entries: list[dict] = []
    warnings: list[str] = []
    seen: set[tuple[str, str]] = set()

    for md in sorted((root / "chapters").glob("*.md")):
        lines = md.read_text(encoding="utf-8").split("\n")
        i = 0
        while i < len(lines):
            if not lines[i].startswith("> 🎨 "):
                i += 1
                continue
            head = ART_HEAD_RE.match(lines[i])
            if not head:
                warnings.append(f"{md.name}:{i + 1} 配图卡格式异常，已跳过：{lines[i][:60]}…")
                i += 1
                continue
            a, b, title, fname, ratio, _tail = head.groups()
            ratio = (ratio or "").strip()

            block = [lines[i]]
            j = i + 1
            while j < len(lines) and lines[j].lstrip().startswith(">"):
                block.append(lines[j])
                j += 1
            blob = "\n".join(block)

            pm = PROMPT_LINE_RE.search(blob)
            if not pm:
                warnings.append(f"{md.name}:{i + 1} 配图 {a}-{b} 没有 **Prompt** 行，已跳过")
                i = j
                continue

            text = expanded_prompt(pm.group(1).strip(),
                                   "【统一风格】" in blob, "【小视】" in blob, ratio)
            key = (fname, text)
            if key in seen:
                warnings.append(f"{md.name}:{i + 1} 配图 {a}-{b} 与之前的条目完全重复"
                                f"（{fname}），已去重")
                i = j
                continue
            seen.add(key)

            rel = Path(fname)
            entries.append({
                "chapter": int(a),
                "ord": f"{a}-{b}",
                "title": title,
                "source": f"chapters/{md.name}",
                "line": i + 1,
                "path": fname,                      # 保存位置（相对项目根）
                "filename": rel.name,               # 图片文件名
                "ratio": ratio,
                "needs_mascot": "【小视】" in blob,
                "labelled": "建议后期加标注" in blob,
                "prompt": text,
                "exists": (root / fname).exists(),
                "in_site": (root / "site" / "images" / rel.name).exists(),
            })
            i = j
    return entries, warnings


def print_report(entries: list[dict], warnings: list[str], missing_only: bool) -> None:
    for w in warnings:
        print(f"⚠️  {w}")
    if warnings:
        print()

    shown = 0
    cur = None
    for e in entries:
        if missing_only and e["exists"] and e["in_site"]:
            continue
        if e["chapter"] != cur:
            cur = e["chapter"]
            print(f"\n━━━ 第 {cur} 章 " + "━" * 46)
        status = "✅ 已生成" if e["exists"] else "⬜ 待生成"
        if e["exists"] and not e["in_site"]:
            status += "（site/images 缺副本）"
        shown += 1
        print(f"\n配图 {e['ord']}  {e['title']}   [{status}]")
        print(f"  保存位置 : {e['path']}")
        print(f"  图片名字 : {e['filename']}"
              + (f"（{e['ratio']}）" if e["ratio"] else "（比例未标注）")
              + ("  + 后期补文字标注" if e["labelled"] else ""))
        print("  Prompt   :")
        for ln in textwrap.wrap(e["prompt"], width=88):
            print(f"    {ln}")

    total = len(entries)
    done = sum(1 for e in entries if e["exists"])
    print(f"\n—— 共 {total} 条 prompt，已生成 {done}，待生成 {total - done}"
          + (f"（当前显示 {shown} 条）" if missing_only else "") + " ——")


def write_markdown(entries: list[dict], path: Path) -> None:
    lines = ["# 文生图 Prompt 扫描清单", "",
             f"> 由 `tools/scan_prompts.py` 生成，共 {len(entries)} 条，"
             "Prompt 已拼接统一画风，可直接使用。", ""]
    cur = None
    for e in entries:
        if e["chapter"] != cur:
            cur = e["chapter"]
            lines += [f"## 第 {cur} 章", ""]
        status = "已生成 ✅" if e["exists"] else "待生成 ⬜"
        lines += [
            f"### 配图 {e['ord']} {e['title']}（{status}）",
            "",
            f"- **图片名字**：`{e['filename']}`"
            + (f"（{e['ratio']}）" if e["ratio"] else ""),
            f"- **保存位置**：`{e['path']}`",
            f"- **来源**：`{e['source']}` 第 {e['line']} 行",
            "",
            "```text",
            e["prompt"],
            "```",
            "",
        ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="扫描教程中的全部文生图 Prompt")
    ap.add_argument("--missing-only", action="store_true",
                    help="只列出尚未生成的配图")
    ap.add_argument("--md", metavar="FILE", help="额外导出 Markdown 清单")
    ap.add_argument("--json", metavar="FILE", help="额外导出 JSON")
    args = ap.parse_args()

    entries, warnings = scan()
    print_report(entries, warnings, args.missing_only)

    if args.md:
        write_markdown(entries, Path(args.md))
        print(f"\n📝 Markdown 清单已写入 {args.md}")
    if args.json:
        Path(args.json).write_text(
            json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"📝 JSON 已写入 {args.json}")


if __name__ == "__main__":
    main()
