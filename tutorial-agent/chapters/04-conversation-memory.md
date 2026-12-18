# 第 4 章 · 从金鱼到大象：对话记忆

> **本章目标**：理解"模型的记忆"到底是什么（答案：.messages 列表），并亲手实现对话机器人的三种记忆策略：**全量历史 → 滑动窗口 → 摘要压缩**，让智能体聊得再久也不撑爆上下文。
>
> 前置：已完成[第 3 章](03-structured-output.md)。

**本章关卡**：

1. [4.1 证明模型没有记忆](#关卡-41-证明模型没有记忆)
2. [4.2 用列表攒出记忆](#关卡-42-用列表攒出记忆)
3. [4.3 上下文有限：滑动窗口](#关卡-43-上下文有限滑动窗口)
4. [4.4 摘要记忆](#关卡-44-摘要记忆)

---

## 4.0 关于"记忆"的最大误会

新手最常见的误会：**"ChatGPT 记得我，所以模型有记忆。"**

错。模型是纯函数：`f(messages) → 回复`。同样输入永远同样能力，它一个字都不记得。你在 ChatGPT 里感觉到的"记忆"，是产品把**历史消息重新塞回每次请求**的结果。

![配图 4-1：金鱼记忆示意图](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch04-01-goldfish.png/webp)

这个认知决定了本章的全部工程：**所谓"给智能体加记忆"，就是决定"每次请求时往 messages 里塞什么、塞多少"。**

🖼️ **配图 4-1 · 金鱼记忆的大脑**（建议保存为 `images/ch04-01-goldfish.png`）

这张图要表达：每次调用后记忆清零，模型像金鱼一样只有"这一次请求"的记忆。

```prompt
# img: images/ch04-01-goldfish.png | 配图 4-1 模型本身没有记忆
画面中央一颗藏青色卡通大脑，泡在一个圆形金色鱼缸里，鱼缸里飘着两三根水草。大脑两侧各有一个对话气泡：左边橙色气泡写着"我叫小明"，右边是问号气泡写着"我叫什么名字？"，大脑一脸茫然表情。鱼缸上方有一个虚线圆形箭头表示"每次调用从零开始"，旁边小字"每次请求都是全新的开始"。
```

---

## 关卡 4.1 · 证明模型没有记忆

### 动手：两次独立的调用

<!-- file: ch4_no_memory.py -->
```python
"""实验：两次互不相干的调用"""
from llm import chat

# 第一次调用：告诉模型一个信息
r1 = chat([{"role": "user", "content": "记住哦，我最喜欢的水果是榴莲。"}])
print("第一次回复：", r1)

# 第二次调用：什么上下文都不带，直接问
r2 = chat([{"role": "user", "content": "我最喜欢的水果是什么？"}])
print("第二次回复：", r2)
```

第二次回复大概率是"**您没有告诉过我**"之类的答案——哪怕两次调用发生在同一个程序、间隔不到一秒。

### 刚刚发生了什么

两次调用是两个**完全独立**的请求，第二次的 messages 里没有第一次的任何痕迹。模型没坏——它本来就记不住任何事。

> 反过来想：这其实是**优点**。无状态让模型服务可以无限扩容、随时迁移。状态是我们自己（客户端）的事——记住这句话，第 8 章长期记忆还会用到。

---

## 关卡 4.2 · 用列表攒出记忆

### 概念：把历史塞回去，模型就"记得"

既然 `f(messages)` 的一切取决于 messages，那把历史对话放进 messages，模型自然"知道"之前发生了什么：

```text
messages = [
    user:      "我叫小明，最喜欢榴莲。"     ← 第一轮的用户话
    assistant: "你好小明！"                ← 第一轮的模型话（也要放回去！）
    user:      "我最喜欢什么水果？"        ← 第二轮的提问
]
```

注意 **assistant 消息必须放回**：那是"模型自己说过的话"，删掉它，模型会人格分裂（它不记得自己答应过什么）。

![配图 4-2：消息列表累积成记忆](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch04-02-history.png/webp)

🖼️ **配图 4-2 · 记忆 = 越长越长的消息列表**（建议保存为 `images/ch04-02-history.png`）

这张图要表达：对话每进行一轮，列表就追加两条消息，每次请求都把整个列表发给模型。

```prompt
# img: images/ch04-02-history.png | 配图 4-2 记忆是不断追加的消息列表
画面左侧一个竖直的圆角长列表容器，标题小字"messages"，里面从上到下叠放四条消息条：橙色"user"条、青绿色"assistant"条、再一条橙色"user"条、再一条青绿色"assistant"条，列表底部有一个橙色加号图标表示继续追加。容器右侧一个藏青色大脑图标，一条粗箭头从整个列表指向大脑，箭头旁小字"每次请求都带上全部历史"。列表下缘有两个半透明虚线条占位，表示未来还会更长。
```

### 动手：写一个有记忆的对话机器人

<!-- file: ch4_chat_session.py -->
```python
"""ChatSession：把 messages 列表封装成『会话』"""
from llm import chat


class ChatSession:
    """最小可用的多轮对话器：记忆 = 一个不断追加的列表"""

    def __init__(self, system: str | None = None):
        self.messages = []
        if system:
            self.messages.append({"role": "system", "content": system})

    def send(self, text: str) -> str:
        self.messages.append({"role": "user", "content": text})
        reply = chat(self.messages)
        self.messages.append({"role": "assistant", "content": reply})
        return reply


session = ChatSession(system="你是一个话痨朋友，回复不超过两句话。")

print(session.send("我叫小明，我最喜欢的水果是榴莲。"))
print(session.send("我叫什么？我最喜欢什么水果？"))   # 同一个 session，它记得
```

预期：第二问能正确答出"小明"和"榴莲"。

### 刚刚发生了什么

`ChatSession` 只有十几行，却实现了"记忆"的全部本质：**用户说话 → 追加 user 消息 → 请求模型 → 追加 assistant 消息**。第 2 章翻译助手里手写的 `history`，到这里升级成了正式的类。这个类会长成第 11 章一号机的记忆模块。

**小实验**：在 `send()` 里打印 `len(self.messages)`，多聊几轮看它如何增长。增长会带来什么问题？下一关揭晓。

---

## 关卡 4.3 · 上下文有限：滑动窗口

### 概念：记忆是有预算的

模型一次能"看见"的文字总量叫**上下文窗口**（比如 128K tokens），它是硬上限。对话越长，messages 越大：**费用按输入 token 计费会越滚越贵，响应越来越慢，最终直接超限报错**。

所以工程上不能无限追加，最常见的策略是**滑动窗口**：永远只保留最近 N 条消息，老的自然淘汰。

![配图 4-3：滑动窗口示意图](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch04-03-sliding-window.png/webp)

🖼️ **配图 4-3 · 滑动窗口**（建议保存为 `images/ch04-03-sliding-window.png`）

这张图要表达：一个窗口框在长长的消息队列上向右滑动，左边的旧消息淡出。

```prompt
# img: images/ch04-03-sliding-window.png | 配图 4-3 滑动窗口
画面中央一条水平消息队列，由十个小圆角方块依次排开，从左到右颜色由灰色渐变到藏青色。队列中段套着一个橙色半透明圆角窗口框，正好框住最右侧四块，框顶小字"保留最近 4 条"。窗口框左侧的三块消息呈半透明虚化并各画一条小弧线向下落入一个垃圾桶图标，小字"淘汰"。队列下方一条橙色箭头向右，小字"对话继续，窗口右移"。
```

### 动手：给 ChatSession 装上窗口

<!-- file: ch4_sliding_window.py -->
```python
"""滑动窗口：只带最近 N 条消息去请求"""
from llm import chat


def rough_tokens(messages: list) -> int:
    """粗略估算消息占用的 token 数（中文约 1 字 ≈ 1 token，够教学用了）"""
    return sum(len(m["content"]) for m in messages)


class WindowChatSession:
    def __init__(self, system: str | None = None, max_history: int = 6):
        self.system = (
            [{"role": "system", "content": system}] if system else []
        )
        self.history = []          # 只存对话消息，不含 system
        self.max_history = max_history

    def _payload(self) -> list:
        """每次请求真正发出的内容：system 全程保留 + 最近 N 条历史"""
        return self.system + self.history[-self.max_history:]

    def send(self, text: str) -> str:
        self.history.append({"role": "user", "content": text})
        reply = chat(self._payload())
        self.history.append({"role": "assistant", "content": reply})
        return reply


session = WindowChatSession(system="你是简洁的助手。", max_history=4)
for i in range(1, 8):
    reply = session.send(f"这是第 {i} 轮对话，请记住这个数字。")
    print(f"[第{i}轮] 累计历史 {len(session.history)} 条，"
          f"实际发送约 {rough_tokens(session._payload())} 字符")

print("\n现在问它最早的数字：")
print(session.send("我们对话里出现过的最小数字是几？"))
```

预期：历史条数封顶在 4 条（+1 条本轮 user，瞬时 5）；最后问"最小的数字"时，模型只知道窗口内的数字，**第 1、2 轮的数字已被淘汰**。

### 刚刚发生了什么

- `system` 永远保留——岗位说明书不能忘。
- `history[-max_history:]` 就是滑动窗口的全部实现：一行切片。
- 代价：**窗口外的事实会失忆**。窗口设多大是个权衡：太小丢信息，太贵费钱慢。4.4 的摘要记忆就是来弥补这个缺陷的。

---

## 关卡 4.4 · 摘要记忆

### 概念：用压缩代替遗忘

滑动窗口是"硬丢"，更聪明的做法是：**丢掉原文之前，先让模型把旧对话压缩成一段摘要**，把摘要放进 system 里传下去——几百轮对话可以压成几句话，像大象一样什么都记得，又像金鱼一样轻。

![配图 4-4：摘要记忆示意图](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch04-04-summary.png/webp)

🖼️ **配图 4-4 · 摘要记忆**（建议保存为 `images/ch04-04-summary.png`）

这张图要表达：一摞旧对话被压进一个小的"摘要卡片"，塞回 system。

```prompt
# img: images/ch04-04-summary.png | 配图 4-4 摘要记忆压缩旧对话
画面左侧一摞五张重叠的对话消息卡片（灰蓝色，标着省略号），中间一个橙色压缩机图标，压缩机右侧吐出一张小小的青绿色圆角卡片，上面写着"摘要"二字。这条流程用箭头连到右侧一张深蓝色 system 卡片，摘要卡片正被插入 system 卡片顶部。画面底部小字"丢原文之前，先留精华"。
```

### 动手：历史一超限就"压缩打包"

<!-- file: ch4_summary_memory.py -->
```python
"""摘要记忆：旧对话压缩成一段摘要，常驻 system"""
from llm import chat

SUMMARY_PROMPT = (
    "请把以下对话压缩成一段不超过 100 字的摘要，"
    "必须保留：用户的身份信息、明确表达的偏好、做过的决定。直接输出摘要。"
)


class SummaryChatSession:
    def __init__(self, system: str, max_history: int = 8):
        self.base_system = system
        self.summary: str | None = None    # 旧对话的精华
        self.history = []
        self.max_history = max_history

    def _maybe_compress(self):
        if len(self.history) < self.max_history:
            return
        old, self.history = self.history, self.history[:2]   # 留最近 2 条
        text = "\n".join(f'{m["role"]}: {m["content"]}' for m in old)
        prompt = [{"role": "user", "content": f"{SUMMARY_PROMPT}\n\n对话：\n{text}"}]
        if self.summary:                                   # 旧摘要也要融入新摘要
            prompt[0]["content"] += f"\n\n之前的摘要：\n{self.summary}"
        self.summary = chat(prompt, temperature=0)
        print(f"  [压缩] {len(old)} 条旧消息 → 摘要：{self.summary}")

    def send(self, text: str) -> str:
        self._maybe_compress()
        self.history.append({"role": "user", "content": text})

        system = self.base_system
        if self.summary:                                   # 摘要以"背景知识"身份常驻
            system += f"\n\n# 早期对话摘要\n{self.summary}"
        messages = [{"role": "system", "content": system}] + self.history

        reply = chat(messages)
        self.history.append({"role": "assistant", "content": reply})
        return reply


session = SummaryChatSession(system="你是贴心的生活助手。", max_history=6)
print(session.send("我叫小明，是名后端程序员，最近在学做饭，无辣不欢。"))
for i in range(2, 8):
    print(session.send(f"随便聊点什么，这是第 {i} 轮。"))
print(session.send("你还记得我是做什么工作的吗？我吃饭口味怎么样？"))
```

预期最后一句能答出"后端程序员"和"无辣不欢"——即使那轮对话早已滑出窗口。

### 刚刚发生了什么

三次"压缩"要点：**压缩也用模型自己**（SUMMARY_PROMPT 也是一次普通调用）；**摘要叠加**（旧的摘要融进新摘要，避免二次失忆）；**摘要住在 system 里**（以"背景知识"的身份参与每一轮）。

至此三种策略集齐：全量（简单、贵）、窗口（便宜、丢细节）、摘要（平衡、多一次调用）。真实产品常组合使用：窗口 + 摘要。而**"哪些事实值得永远记住"这个问题**，第 8 章长期记忆会给出更彻底的答案。

---

## 本章小结

| 学会了 | 策略 | 适用 |
|---|---|---|
| 记忆的本质 | messages 列表，客户端负责 | 一切 |
| 全量历史 | `ChatSession` 追加 | 短对话 |
| 滑动窗口 | 只带最近 N 条 | 长对话、控成本 |
| 摘要记忆 | 旧对话压缩进 system | 超长对话、保关键信息 |

**Agent 进化状态**：🧠🎭📐💾 大脑 + 人格 + 读取格式 + 短期记忆——本次会话内，它是个合格的聊天对象了。

---

## ✅ 打卡：更新你的 Roadmap

回 [README](../README.md#️-学习路线图) 勾选：

- [x] 4.1 证明模型没有记忆
- [x] 4.2 用列表攒出记忆
- [x] 4.3 上下文有限：滑动窗口
- [x] 4.4 摘要记忆

---

## 📝 练习题

> 📚 每道题都有参考答案与思路，见[附录 A · 参考答案](appendix-answers.md)。做完再看，别偷看。

1. 把 `WindowChatSession` 的 `max_history` 设为 2 复现"失忆现场"，再设为 20 观察每轮发送字符数的增长。
2. 给 `SummaryChatSession` 加一个 `self.compress_count` 计数器，统计长对话总共发生了几次压缩。
3. 【思考】为什么压缩时要把"之前的摘要"也交给模型？（提示：连续压缩两次，第二次只看最近几条消息会丢什么？）
4. 【挑战】实现"窗口 + 摘要"混合策略：窗口外的旧消息压缩成摘要，窗口内的保留原文。

下一章：[第 5 章 · 装上双手：函数调用](05-function-calling.md) ⭐ →
