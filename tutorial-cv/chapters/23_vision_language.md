# 第 23 章 视觉-语言：从 CLIP 到多模态大模型

> **第四阶段 · 计算机视觉进阶** ｜ 对应路线图：23. 视觉-语言 ｜ 预计 5 小时 ｜ 本章代码：`code/ch23_vision_language.py` ｜ 依赖：`torch`、`numpy`、`matplotlib`、`pillow`

## 本章目标

- 理解**视觉-语言任务谱系**：图文检索、图像描述、视觉问答、指代定位。
- 理解**对比学习**：如何把图片和文字压进同一个向量空间。
- 亲手实现一个 **mini-CLIP**，完成零样本分类与图文检索。
- 理解从 CLIP 到 **BLIP-2 / LLaVA** 的多模态大模型路线。

第 21 章结尾，我们第一次见到 CLIP：它把"图"和"文"放进同一个空间，于是"猫"这个单词和猫的照片可以比距离。这一章把那句话变成可运行的代码——**不训练大模型，只训练一个玩具版，把机制看清楚**。

语言是免费的监督信号：互联网上每一张带说明文字的图片，都是一对天然的"图文训练样本"。视觉-语言模型要学的，就是这种**跨模态对齐**。

---

## 23.1 视觉-语言到底有哪些任务

> 🎨 **配图 23-1《图文任务的五张面孔》** → 保存为 `figures/ch23_vl_tasks.png`（16:9）  建议后期加标注
>
> **画面**：中心一张"图片+文字"的双向箭头图标，向外辐射五个任务小场景：①两张图与一句话之间用虚线连成检索关系；②一张猫图下面自动生成一行说明文字；③一张图配一个问号气泡；④一句话指向图中某个物体的方框；⑤一排文字标签落在检测框上。五个场景用同一种蓝色线框，橙色只强调中心的双向箭头。
> **Prompt**：`中心一张图片和文字之间的双向箭头图标，向外辐射五个小场景：两张图与一句话用虚线连接、一张猫图下面生成说明文字、一张图配问号气泡、一句话指向图中物体的方框、一排文字标签落在检测框上` +【统一风格】  建议后期加标注（检索 / 描述 / 问答 / 定位 / 开放词表检测）

视觉-语言不是单一任务，而是一族任务，按"输入→输出"可以排成一张谱系表：

| 任务 | 输入 → 输出 | 一句话解释 | 代表模型 |
|------|------------|-----------|---------|
| 图文检索 | 图 ↔ 文 | 用图搜文、用文搜图 | CLIP |
| 图像描述 | 图 → 文 | 给图片写一句话 | BLIP-2 |
| 视觉问答 | 图 + 问 → 答 | 看着图回答问题 | LLaVA |
| 指代定位 | 文 → 框 / 掩码 | "左边那只猫"在哪里 | Grounding DINO、SAM |
| 开放词表检测 | 文本类别 → 框 | 不预设类别也能检测 | GLIP、YOLO-World |

它们看似五花八门，底层却共享同一个入口：**先把图像和文本映射到同一个语义空间**。有了"对齐"，检索就是算余弦相似度，零样本分类就是拿文字当分类器，检测和分割则是在对齐的基础上再加一个定位头。

## 23.2 手写 mini-CLIP：让图和文说同一种语言

> 🎨 **配图 23-2《两座塔，一个空间》** → 保存为 `figures/ch23_clip_towers.png`（16:9）  建议后期加标注
>
> **画面**：左右两座并排的塔：左塔顶部输入一张红色圆形图片，塔身由几层卷积方块组成；右塔顶部输入文字卡片"a red circle"，塔身由几层小方块组成。两座塔底部各输出一个发光的小球（向量），两个小球落在同一个圆形坐标系里并且靠得很近；旁边另有一个蓝色圆形图片和"a blue square"文字卡片，它们的小球在坐标系另一侧也靠得很近，两组之间用橙色虚线隔开。
> **Prompt**：`左右两座并排的塔，左塔输入一张红色圆形图片塔身是卷积方块，右塔输入文字卡片塔身是小方块，两塔底部各输出一个发光小球落在同一个圆形坐标系里且靠得很近，旁边另一组蓝色圆形图片和蓝色方块文字的小球在坐标系另一侧也靠得很近，两组之间用橙色虚线隔开` +【统一风格】  建议后期加标注（图像编码器 / 文本编码器 / 共同嵌入空间）

CLIP 的结构极简：**两个编码器 + 一个对比损失**。

1. **图像编码器**把图片压成一个向量（这里用一个小 CNN）。
2. **文本编码器**把句子压成同样维度的向量（这里用词袋 + MLP）。
3. 两个向量都做 L2 归一化，点积即余弦相似度。
4. 一个 batch 里，第 $i$ 张图应该和第 $i$ 条文本最相似——**其余 $B-1$ 条文本都是负样本**。

这就是 InfoNCE 损失：把"配对"当正类，做 $B$ 路分类。

> 📐 **数学视角**：设图像向量 $u_i$、文本向量 $v_j$ 都已归一化，温度系数 $\tau$：
> $$\mathcal{L}_{i}=-\log\frac{\exp(u_i^\top v_i/\tau)}{\sum_{j=1}^{B}\exp(u_i^\top v_j/\tau)}$$
> 双向各算一次再平均，就是对称 InfoNCE。$\tau$ 越小，模型越"较真"——只认最相似的负样本；$\tau$ 越大，注意力被摊平。

我们造一个**彩色形状数据集**：每张图是 1 或 2 个红/绿/蓝/黄的正方形、圆形或三角形，配一句 "a red circle" 或 "two blue squares"。4 种颜色 × 3 种形状 = 12 种组合，**故意留 3 种组合完全不参与训练**，用来考零样本：

```python
"""ch23_vision_language.py —— 小视学会看图说话"""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image, ImageDraw
import matplotlib.pyplot as plt
from pathlib import Path

device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")
torch.manual_seed(0)

COLORS = {"red": (220, 50, 50), "green": (50, 180, 90),
          "blue": (60, 100, 220), "yellow": (230, 200, 50)}
SHAPES = ["circle", "square", "triangle"]
PLURAL = {"circle": "circles", "square": "squares", "triangle": "triangles"}


def draw_image(color, shape, count, rng, size=32):
    im = Image.new("RGB", (size, size), (0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(count):
        r = int(rng.integers(5, 8))
        cx = int(rng.integers(r, size - r))
        cy = int(rng.integers(r, size - r))
        box = [cx - r, cy - r, cx + r, cy + r]
        if shape == "circle":
            d.ellipse(box, fill=COLORS[color])
        elif shape == "square":
            d.rectangle(box, fill=COLORS[color])
        else:
            d.polygon([(cx, cy - r), (cx - r, cy + r), (cx + r, cy + r)],
                      fill=COLORS[color])
    return np.asarray(im, dtype=np.float32) / 255.0


def caption(color, shape, count):
    return (f"a {color} {shape}" if count == 1
            else f"two {color} {PLURAL[shape]}")


WORDS = ["<pad>", "a", "two"] + list(COLORS) + SHAPES + [PLURAL[s] for s in SHAPES]
WORD2ID = {w: i for i, w in enumerate(WORDS)}


def encode_text(text, max_len=4):
    ids = [WORD2ID[w] for w in text.split()]
    return ids + [0] * (max_len - len(ids))


ALL_COMBOS = [(c, s) for c in COLORS for s in SHAPES]
HELD_OUT = {("green", "circle"), ("blue", "square"), ("yellow", "triangle")}
TRAIN_COMBOS = [cs for cs in ALL_COMBOS if cs not in HELD_OUT]


def make_split(combos, per_combo, seed, count=None):
    rng = np.random.default_rng(seed)
    imgs, texts, raws = [], [], []
    for color, shape in combos:
        for _ in range(per_combo):
            c = count if count is not None else int(rng.integers(1, 3))
            imgs.append(draw_image(color, shape, c, rng))
            texts.append(encode_text(caption(color, shape, c)))
            raws.append(caption(color, shape, c))
    return (torch.tensor(np.stack(imgs)).permute(0, 3, 1, 2).to(device),
            torch.tensor(texts).to(device), raws)


X_tr, T_tr, _ = make_split(TRAIN_COMBOS, 120, seed=0)      # 9 种组合，1080 对
X_te, T_te, C_te = make_split(TRAIN_COMBOS, 20, seed=1)    # 见过的组合
X_zs, T_zs, _ = make_split(sorted(HELD_OUT), 25, seed=2, count=1)  # 没见过的组合


class ImageEncoder(nn.Module):
    def __init__(self, dim=64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(3, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(),
            nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Linear(64, dim))

    def forward(self, x):
        return F.normalize(self.net(x), dim=-1)


class TextEncoder(nn.Module):
    def __init__(self, dim=64):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(len(WORDS), 64), nn.ReLU(),
                                 nn.Linear(64, dim))

    def forward(self, tokens):
        bow = F.one_hot(tokens, len(WORDS)).float().sum(1)   # 词袋：哪些词出现过
        return F.normalize(self.net(bow), dim=-1)


img_enc, txt_enc = ImageEncoder().to(device), TextEncoder().to(device)
opt = torch.optim.Adam(list(img_enc.parameters()) + list(txt_enc.parameters()), lr=2e-3)
tau = 0.07

for step in range(1500):
    idx = torch.randint(0, len(X_tr), (128,)).to(device)
    z_img, z_txt = img_enc(X_tr[idx]), txt_enc(T_tr[idx])
    logits = z_img @ z_txt.T / tau                # batch 内两两相似度
    labels = torch.arange(len(idx), device=device)  # 对角线才是正样本
    loss = (F.cross_entropy(logits, labels) + F.cross_entropy(logits.T, labels)) / 2
    opt.zero_grad(); loss.backward(); opt.step()
    if step % 300 == 0:
        print(f"step {step:4d}  InfoNCE {loss.item():.3f}")
```

**运行后你会看到**：InfoNCE 从约 5 一路降到 2.1 左右。模型没有见过任何"绿色圆形"的图文对，但它见过绿色、也见过圆形——能不能把两个词"拼"起来，就是下一节要考的。

## 23.3 零样本分类与图文检索

> 🎨 **配图 23-3《用文字当分类器》** → 保存为 `figures/ch23_vl_zeroshot.png`（16:9）  建议后期加标注
>
> **画面**：左边一张从没出现过的"绿色圆形"图片，右边并排三张文字卡片"a green circle""a blue square""a yellow triangle"。图片和每张卡片之间各有一条虚线连到一个小天平/打分表，其中"a green circle"卡片被橙色高亮，天平指针偏向它。背景有一个小小的"？"气泡表示"这张图的类别没见过"。
> **Prompt**：`左边一张绿色圆形图片，右边并排三张文字卡片 a green circle、a blue square、a yellow triangle，图片和每张卡片之间各有一条虚线连到一个小打分表，第一张卡片用橙色高亮且打分表指针偏向它，背景有一个问号气泡` +【统一风格】  建议后期加标注（未见过的图片 / 文字类别 / 相似度打分）

传统分类器只能输出训练时见过的类别。CLIP 式模型的玩法完全不同：**把类别名写成句子，编码成文本向量，谁和图最像就选谁**。新类别不用重新训练，改一句 prompt 就行。

```python
# 零样本分类：12 个候选句子（含 3 个没见过的组合）
cand = torch.tensor([encode_text(caption(c, s, 1)) for c, s in ALL_COMBOS]).to(device)
zs_labels = torch.tensor([ALL_COMBOS.index(cs) for cs in sorted(HELD_OUT)
                          for _ in range(25)], device=device)
with torch.no_grad():
    pred = (img_enc(X_zs) @ txt_enc(cand).T).argmax(1)
print(f"零样本 12 路准确率 {100*(pred == zs_labels).float().mean():.1f}%")
pc = [ALL_COMBOS[i] for i in pred.tolist()]
tc = [ALL_COMBOS[i] for i in zs_labels.tolist()]
print(f"  其中颜色准确率 {100*np.mean([a[0]==b[0] for a,b in zip(pc,tc)]):.1f}%"
      f"，形状准确率 {100*np.mean([a[1]==b[1] for a,b in zip(pc,tc)]):.1f}%")

# 图文检索：给每张测试图，在 18 条见过的句子里找最像的一条
cand_caps = sorted(set(C_te))
cand_tok = torch.tensor([encode_text(t) for t in cand_caps]).to(device)
with torch.no_grad():
    sim = img_enc(X_te) @ txt_enc(cand_tok).T
labels = torch.tensor([cand_caps.index(t) for t in C_te], device=device)
r1 = (sim.argmax(1) == labels).float().mean()
r5 = (sim.topk(5, dim=1).indices == labels.unsqueeze(1)).any(1).float().mean()
print(f"图文检索 Recall@1 {100*r1:.1f}%  Recall@5 {100*r5:.1f}%")

# 画一张"图 × 文"相似度矩阵：对角线越亮，对齐越好
Path("runs").mkdir(exist_ok=True)
picked = [C_te.index(t) for t in cand_caps]
with torch.no_grad():
    sim_demo = img_enc(X_te[picked]) @ txt_enc(cand_tok).T
plt.figure(figsize=(5.5, 5))
plt.imshow(sim_demo.cpu().numpy(), cmap="viridis")
plt.colorbar(label="cosine similarity")
plt.xlabel("text prompts (sorted)")
plt.ylabel("images (sorted)")
plt.title("image-text similarity matrix")
plt.tight_layout()
plt.savefig("runs/ch23_clip_sim.png", dpi=120)
plt.show()
```

**运行后你会看到**：

- 零样本 12 路准确率约 **66.7%**（随机猜只有 8.3%）；其中颜色准确率 100%，形状准确率约 67%——**组合泛化并不完美**，模型有时会把三角形认成圆形。
- 图文检索 **Recall@1 约 95.6%、Recall@5 100%**。
- 相似度矩阵的对角线明显更亮：同一条 caption 的图和文被拉到了一起。

> 📐 **数学视角**：Recall@K = 检索结果前 K 名里出现正确答案的比例。零样本分类则是把"类别名"当作文本查询，取 $\arg\max_j \cos(u, v_j)$——**分类器不再是权重矩阵，而是一组句子**。

## 23.4 从 CLIP 到多模态大模型

> 🎨 **配图 23-4《三段式：眼睛、翻译器、大脑》** → 保存为 `figures/ch23_vlm_pipeline.png`（16:9）  建议后期加标注
>
> **画面**：从左到右三段流水线：左边一只"眼睛"图标（视觉编码器）输出一排小方块（视觉 token）；中间一个"翻译器"方块把视觉 token 重新排布成与文字同宽的序列；右边一座"大脑"图标（大语言模型）接收视觉 token 和一句用户提问，输出一句回答。视觉 token 用蓝色，文字 token 用橙色，中间用虚线箭头连接。
> **Prompt**：`从左到右三段流水线：左边眼睛图标输出一排蓝色小方块，中间翻译器方块把蓝色小方块重新排布，右边大脑图标接收蓝色方块和一句用户提问并输出一句回答，文字用橙色，中间用虚线箭头连接` +【统一风格】  建议后期加标注（视觉编码器 / 投影器 / 大语言模型）

CLIP 只做"对齐"：它能判断图和文像不像，但**不会生成文字**，也不擅长数数、空间关系（"左边的猫"）和细粒度组合。多模态大模型在它之上加了两步：

| 代际 | 代表 | 关键变化 |
|------|------|---------|
| 对齐模型 | CLIP（2021） | 双塔对比学习，图与文共享嵌入空间 |
| 图文生成 | BLIP-2（2023） | 视觉编码器 + Q-Former + LLM，能描述、能问答 |
| 通用助手 | LLaVA（2023→） | 视觉 token 直接拼进 LLM 输入，指令跟随 |
| 可提示分割 | SAM（2023） | 点/框/文字提示 → 掩码，零样本分割 |
| 开放词表检测 | Grounding DINO、YOLO-World | 文本类别 → 检测框，不预设闭集 |

真实 CLIP 的体验只需要几行（需要安装 `transformers` 并联网下载权重；没装也不影响本章主线）：

```python
import importlib.util

if importlib.util.find_spec("transformers") is None:
    print("未安装 transformers，跳过真实 CLIP 体验（不影响本章主线）")
else:
    from transformers import CLIPModel, CLIPProcessor
    from PIL import Image

    model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
    proc = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    image = Image.open("data/cat.jpg") if Path("data/cat.jpg").exists() else \
            Image.new("RGB", (224, 224), (128, 128, 128))
    texts = ["a photo of a cat", "a photo of a dog", "a neural network diagram"]
    inputs = proc(text=texts, images=image, return_tensors="pt", padding=True)
    with torch.no_grad():
        probs = model(**inputs).logits_per_image.softmax(dim=1)[0]
    print({t: round(float(p), 3) for t, p in zip(texts, probs)})
```

:::tip 学到什么程度算合格
你不需要训练一个真正的 CLIP。**能说清双塔结构、InfoNCE 在做什么、零样本分类为什么成立、CLIP 为什么不会数数**，再知道 BLIP-2/LLaVA 是把视觉 token 接进 LLM，就达到了本课"理解任务与经典方案"的目标。
:::

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 视觉-语言：检索、描述、问答、指代定位、开放词表检测 |
| 经典方案 | CLIP（对比对齐）→ BLIP-2（Q-Former）→ LLaVA（视觉指令微调）；SAM / Grounding DINO |
| 关键技术 | 双塔编码、L2 归一化、对称 InfoNCE、温度系数、零样本分类、Recall@K |
| 用到的主课知识 | CNN（第 3、9 章）、度量学习（第 26 章）、Attention/Transformer（第 20、21 章） |

## Roadmap 打卡

- [ ] 23.1 理解视觉-语言任务谱系：检索 / 描述 / 问答 / 定位
- [ ] 23.2 手写图文对比学习：双塔 + InfoNCE
- [ ] 23.3 完成零样本分类与图文检索
- [ ] 23.4 理解 CLIP → BLIP-2/LLaVA 与开放词表检测

## 练习

1. 把 `HELD_OUT` 换成另外三种组合，零样本准确率会变吗？哪种组合最难？
2. 把温度 `tau` 改成 0.01 和 1.0，观察 InfoNCE 曲线、检索 Recall@1 和相似度矩阵的变化。
3. 给 caption 加上位置词（"left"/"right"），模型能学会区分左右吗？为什么比颜色更难？
4. （思考）CLIP 的文本塔只看到"词袋"，这会让它天生不擅长什么？LLaVA 用什么办法补上？

## 下章预告

图和文终于说上了同一种语言。下一章换一个方向：**给一张被模糊、被缩小、被噪声污染的照片"做修复"**——从去噪到超分，从 PSNR 到感知质量，看看像素级重建任务里的经典方案。
