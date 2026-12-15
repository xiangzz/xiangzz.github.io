#!/usr/bin/env python3
"""逐章运行教程全部 Python 示例代码。

用法（项目根目录）：
    source .venv/bin/activate
    python tools/test_examples.py            # 全部 26 章
    python tools/test_examples.py 2 17       # 只测指定章

说明：
  - 各章代码块按出现顺序在独立命名空间中执行，文件系统产物（data/、checkpoints/）
    在章节间自然复用，与学生学习路径一致。
  - smoke 模式：自动压缩长训练（epoch/episode），验证代码正确性而非刷精度。
  - 依赖 fixtures：ch12 的 street.jpg、ch11 的 model.py、ch25 的 ch25_game.py
    由本脚本自动生成。
"""
import re
import sys
import time
import traceback
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS = [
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
TRANSFORMS = {
    "09_classic_cnn_pytorch": [("for epoch in range(3):", "for epoch in range(1):")],
    "11_image_recognition": [("for epoch in range(15):", "for epoch in range(1):"),
                             ("num_workers=2", "num_workers=0")],   # macOS 下 worker 进程偶发崩溃，测试时改单进程
    "17_gan": [("for epoch in range(10):", "for epoch in range(1):"),
               ("for step in range(6000):", "for step in range(1500):")],
    "18_reinforcement_learning": [("for ep in range(300):", "for ep in range(30):")],
    "19_transfer_learning": [("for epoch in range(5):", "for epoch in range(1):")],
    "23_vision_language": [("for step in range(1500):", "for step in range(150):")],
    "24_image_restoration": [
        ("for epoch in range(10):", "for epoch in range(1):"),
        ("for epoch in range(3):", "for epoch in range(1):"),
    ],
    "25_final_project": [
        ("EPISODES, GAMMA = 400, 0.95", "EPISODES, GAMMA = 2, 0.95"),
        ("while steps < 600:", "while steps < 120:"),
        ("for _ in range(600):", "for _ in range(120):"),
    ],
}
REPL = re.compile(r"^\s*>>>", re.M)


def chapter_blocks(slug):
    text = (ROOT / "chapters" / f"{slug}.md").read_text(encoding="utf-8")
    out = []
    for b in re.findall(r"```python\n(.*?)```", text, re.S):
        if REPL.search(b):
            continue
        for old, new in TRANSFORMS.get(slug, []):
            b = b.replace(old, new)
        out.append(b.replace("plt.show()", "plt.close()"))
    return out


def prepare_fixtures():
    """生成章节间共享的测试夹具。"""
    (ROOT / "checkpoints").mkdir(exist_ok=True)
    (ROOT / "data").mkdir(exist_ok=True)
    sys.path.insert(0, str(ROOT / "code" / "recognition"))   # 让 `from model import ...` 可用
    # ch12 YOLO 需要一张 street.jpg；ch13 DeepLab 需要一张 photo.jpg
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(0)
    for name in ("street.jpg", "photo.jpg"):
        if not (ROOT / name).exists():
            arr = (rng.random((96, 128, 3)) * 255).astype("uint8")
            Image.fromarray(arr).save(ROOT / name)
    # ch23 验收需要 data/cat.jpg
    (ROOT / "data").mkdir(exist_ok=True)
    if not (ROOT / "data" / "cat.jpg").exists():
        arr = (rng.random((64, 64, 3)) * 255).astype("uint8")
        Image.fromarray(arr).save(ROOT / "data" / "cat.jpg")
    # ch16/ch22 需要 code/recognition/model.py（内容即第 11 章第一块代码）
    rec = ROOT / "code" / "recognition"
    rec.mkdir(parents=True, exist_ok=True)
    f = rec / "model.py"
    if not f.exists():
        text = (ROOT / "chapters" / "11_image_recognition.md").read_text(encoding="utf-8")
        m = re.search(r"# ---- recognition/model\.py ----\n(.*?)```", text, re.S)
        f.write_text(m.group(1), encoding="utf-8")
    # ch25 VisionKit 会 import ch25_game（第 25 章前两个代码块合并写入）
    g = ROOT / "ch25_game.py"
    if not g.exists():
        blocks = chapter_blocks("25_final_project")[:2]
        g.write_text("\n\n".join(blocks), encoding="utf-8")


def main():
    sys.path.insert(0, str(ROOT))                # 让 `from ch25_game import ...` 可用
    only = {int(a) for a in sys.argv[1:]} or None
    prepare_fixtures()
    results = []
    for num, slug in CHAPTERS:
        if only and num not in only:
            continue
        ns: dict = {}
        bs = chapter_blocks(slug)
        t0 = time.time()
        fails = []
        for i, b in enumerate(bs, 1):
            try:
                exec(compile(b, f"{slug}#block{i}", "exec"), ns)
            except Exception as e:
                tb = traceback.format_exc()
                fails.append((i, f"{type(e).__name__}: {e}", tb[-600:]))
        dt = time.time() - t0
        status = "PASS" if not fails else "FAIL"
        results.append((num, slug, status, dt, len(bs), fails))
        print(f"[{status}] ch{num:02d} {slug:<28} {dt:6.1f}s  ({len(bs)} blocks)", flush=True)
        for i, err, tb in fails:
            print(f"    ✗ block#{i}: {err}", flush=True)
            print(tb, flush=True)

    print("\n==== SUMMARY ====")
    npass = sum(1 for r in results if r[2] == "PASS")
    for num, slug, status, dt, n, _ in results:
        print(f"ch{num:02d} {slug:<28} {status}  {dt:6.1f}s  {n} blocks")
    print(f"\nTOTAL: {npass}/{len(results)} 章通过")
    sys.exit(0 if npass == len(results) else 1)


if __name__ == "__main__":
    main()
