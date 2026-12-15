#!/usr/bin/env python3
"""扫描 images/PROMPTS.md 中的文生图 prompt，调用图像生成 API 填充对应配图。

PROMPTS.md 由 tools/extract.py 从各章 `# img:` 标记生成，格式为：

    ### 配图 1-1 文字接龙的大脑
    **保存到**：`images/ch01-01-text-completion.png`
    ```text
    <完整 prompt，含全局风格前缀>
    ```

脚本逐条检查目标图片是否已存在（有效 PNG 即视为已生成，跳过），
只对缺失的条目调用 API，生成结果写入 PROMPTS.md 中标注的路径。
已生成记录追加写入 images/.fill_manifest.json，便于审计与 --force 重生成。

用法示例：
    python tools/scan_prompt_then_fill.py --dry-run        # 只列出待生成条目，不调用 API
    python tools/scan_prompt_then_fill.py --limit 1        # 只生成第一张缺失的图（测试）
    python tools/scan_prompt_then_fill.py --only ch03      # 只处理文件名含 ch03 的条目
    python tools/scan_prompt_then_fill.py                  # 补齐全部缺失图片
    python tools/scan_prompt_then_fill.py --force --only ch01-01  # 强制重新生成某张

API 配置解析顺序：命令行参数 > 环境变量 IMAGE_* > .env.local（不被 git 跟踪）> 内置默认值。
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROMPTS_MD = ROOT / "images" / "PROMPTS.md"
MANIFEST_PATH = ROOT / "images" / ".fill_manifest.json"
ENV_FILES = [ROOT / ".env.local", ROOT / ".env"]

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

DEFAULT_BASE_URL = "https://www.aiartmirror.com/v1"
DEFAULT_MODEL = "gpt-image-2"
DEFAULT_SIZE = "auto"  # 可选："1024x1024" / "1024x1536" / "1536x1024" / "auto"
DEFAULT_QUALITY = "high"
DEFAULT_TIMEOUT = 120.0


@dataclass
class PromptEntry:
    title: str
    rel_path: str  # 相对于仓库根目录，如 images/ch01-01-text-completion.png
    prompt: str

    @property
    def prompt_sha1(self) -> str:
        return hashlib.sha1(self.prompt.encode("utf-8")).hexdigest()[:12]


def load_env_files() -> dict[str, str]:
    """读取 .env.local / .env 中的 KEY=VALUE；不覆盖已有的进程环境变量。"""
    values: dict[str, str] = {}
    for path in ENV_FILES:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key, val = key.strip(), val.strip().strip("'\"")
            if key and key not in values and key not in os.environ:
                values[key] = val
    return values


def parse_prompts(md_path: Path) -> list[PromptEntry]:
    """从 PROMPTS.md 解析 (标题, 保存路径, prompt) 三元组列表。"""
    entries: list[PromptEntry] = []
    title: str | None = None
    rel_path: str | None = None
    in_text_block = False
    block_lines: list[str] = []

    def flush() -> None:
        nonlocal title, rel_path
        if title and rel_path and block_lines:
            prompt = "\n".join(block_lines).strip()
            if prompt:
                entries.append(PromptEntry(title=title, rel_path=rel_path, prompt=prompt))
        title, rel_path = None, None

    for line in md_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not in_text_block:
            m = re.match(r"^###\s+(.+)$", stripped)
            if m:
                flush()  # 新标题开始；上一条若不完整则丢弃
                title = m.group(1).strip()
                continue
            m = re.match(r"^\*\*保存到\*\*[:：]\s*`([^`]+)`", stripped)
            if m and title:
                rel_path = m.group(1).strip()
                continue
            if stripped.startswith("```text"):
                in_text_block = True
                block_lines = []
                continue
        else:
            if stripped.startswith("```"):  # text 块结束
                in_text_block = False
                flush()
            else:
                block_lines.append(line)
    flush()  # 文件末尾收尾
    return entries


def png_size(data: bytes) -> tuple[int, int] | None:
    """从 PNG 字节流解析 IHDR 中的宽高，解析失败返回 None。"""
    if len(data) < 24 or not data.startswith(PNG_MAGIC) or data[12:16] != b"IHDR":
        return None
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    return width, height


def is_filled(path: Path) -> bool:
    """图片槽位是否已填充：文件存在且是有效 PNG。"""
    try:
        head = path.read_bytes()
    except OSError:
        return False
    return head.startswith(PNG_MAGIC) and len(head) > 100


def load_manifest() -> dict:
    if MANIFEST_PATH.is_file():
        try:
            return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print(f"警告：{MANIFEST_PATH} 损坏，忽略已有记录", file=sys.stderr)
    return {"generated": {}}


def generate_image(prompt: str, args: argparse.Namespace, api_key: str) -> bytes:
    """调用图像生成 API，返回图片二进制。优先取 b64_json，回退到 url 下载。"""
    from openai import OpenAI

    client = OpenAI(
        base_url=args.base_url,
        api_key=api_key,
        timeout=args.timeout,
        max_retries=0,  # 关闭 SDK 内置重试，调用次数完全由本脚本控制
    )
    resp = client.images.generate(
        model=args.model,
        prompt=prompt,
        n=1,
        size=args.size,
        quality=args.quality,
    )
    item = resp.data[0]
    b64 = getattr(item, "b64_json", None)
    if b64:
        return base64.b64decode(b64)
    url = getattr(item, "url", None)
    if url:
        with urllib.request.urlopen(url, timeout=args.timeout) as r:
            return r.read()
    raise RuntimeError("API 响应中既没有 b64_json 也没有 url")


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="扫描 PROMPTS.md 并用图像 API 填充缺失配图")
    p.add_argument("--prompts", type=Path, default=DEFAULT_PROMPTS_MD, help="PROMPTS.md 路径")
    p.add_argument("--out-root", type=Path, default=ROOT, help="保存路径的基准目录（默认仓库根）")
    p.add_argument("--api-key", default=None, help="图像 API key（默认读 IMAGE_API_KEY / .env.local）")
    p.add_argument("--base-url", default=None, help="API base URL（默认读 IMAGE_BASE_URL）")
    p.add_argument("--model", default=None, help="图像模型（默认读 IMAGE_MODEL）")
    p.add_argument("--size", default=DEFAULT_SIZE,
                   help='图片尺寸："1024x1024"/"1024x1536"/"1536x1024"/"auto"（默认 %(default)s）')
    p.add_argument("--quality", default=DEFAULT_QUALITY, help="图片质量（默认 %(default)s）")
    p.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="单次请求超时秒数")
    p.add_argument("--limit", type=int, default=None, help="本次最多生成几张（按 PROMPTS.md 顺序）")
    p.add_argument("--only", action="append", default=[], metavar="SUBSTR",
                   help="只处理文件名或标题含该子串的条目，可多次指定")
    p.add_argument("--force", action="store_true", help="已存在的图片也重新生成（覆盖）")
    p.add_argument("--dry-run", action="store_true", help="只打印计划，不调用 API")
    p.add_argument("--list", action="store_true", help="列出全部条目及填充状态后退出")
    return p


def main() -> int:
    args = build_arg_parser().parse_args()
    env = load_env_files()
    base_url = args.base_url or env.get("IMAGE_BASE_URL") or DEFAULT_BASE_URL
    model = args.model or env.get("IMAGE_MODEL") or DEFAULT_MODEL
    api_key = args.api_key or env.get("IMAGE_API_KEY") or ""
    # 让 OpenAI(base_url=...) 等拿到最终值
    args.base_url, args.model = base_url, model

    if not args.prompts.is_file():
        print(f"找不到 prompt 清单：{args.prompts}", file=sys.stderr)
        return 1
    entries = parse_prompts(args.prompts)
    if not entries:
        print("PROMPTS.md 中没有解析到任何条目", file=sys.stderr)
        return 1

    out_root = args.out_root.resolve()
    selected: list[tuple[PromptEntry, Path]] = []
    for e in entries:
        if args.only and not any(s in e.rel_path or s in e.title for s in args.only):
            continue
        target = (out_root / e.rel_path).resolve()
        if not str(target).startswith(str(out_root) + os.sep):
            print(f"跳过越界路径：{e.rel_path}", file=sys.stderr)
            continue
        selected.append((e, target))

    if args.list or args.dry_run:
        print(f"{'状态':<6} {'目标文件':<42} 标题")
        todo = 0
        for e, target in selected:
            done = is_filled(target)
            mark = "已存在" if done else "缺失"
            if not done:
                todo += 1
            if args.list or not done:
                print(f"{mark:<6} {e.rel_path:<42} {e.title}")
        print(f"\n共 {len(selected)} 条，待生成 {todo} 条"
              + (f"（本次 limit={args.limit}）" if args.limit else ""))
        if args.list:
            return 0

    todo_all = [(e, t) for e, t in selected if args.force or not is_filled(t)]
    skipped_existing = len(selected) - len(todo_all)
    todo = todo_all[: args.limit] if args.limit is not None else todo_all

    if args.dry_run:
        print("\ndry-run：以上缺失条目将被生成，未实际调用 API。")
        return 0
    if not todo:
        print("所有选中的图片槽位均已填充，无需生成。")
        return 0
    if not api_key:
        print("未配置图像 API key：请设置 IMAGE_API_KEY 环境变量、"
              "写入 .env.local，或用 --api-key 传入。", file=sys.stderr)
        return 1

    manifest = load_manifest()
    ok, fail = 0, 0
    for i, (e, target) in enumerate(todo, 1):
        print(f"[{i}/{len(todo)}] 生成 {e.rel_path}  （{e.title}）…", flush=True)
        try:
            data = generate_image(e.prompt, args, api_key)
        except Exception as exc:  # noqa: BLE001 —— 单条失败不中断整批
            print(f"    失败：{exc}", file=sys.stderr)
            fail += 1
            continue
        size_info = png_size(data)
        if size_info is None:
            print("    失败：返回内容不是有效 PNG", file=sys.stderr)
            fail += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        manifest["generated"][e.rel_path] = {
            "title": e.title,
            "prompt_sha1": e.prompt_sha1,
            "model": args.model,
            "size": args.size,
            "quality": args.quality,
            "bytes": len(data),
            "pixel": f"{size_info[0]}x{size_info[1]}",
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        MANIFEST_PATH.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"    完成：{size_info[0]}x{size_info[1]}，{len(data) / 1024:.0f} KiB")
        ok += 1

    not_run = len(todo_all) - len(todo)
    print(f"\n结束：成功 {ok}，失败 {fail}，跳过（已存在）{skipped_existing}，"
          f"未执行（limit/only 截断）{not_run}。")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
