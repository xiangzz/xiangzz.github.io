# 第 8 章 · 长期记忆：跨会话不遗忘

> **本章目标**：第 4 章的记忆活在一块内存里，程序一退就蒸发。本章给智能体装上**长期记忆**：把对话和事实**持久化到磁盘**、用模型**自动提炼值得记住的事实**、新会话开场时**带着记忆醒来**。
>
> 前置：已完成[第 4 章](04-conversation-memory.md)和[第 3 章](03-structured-output.md)（记忆提取要用 JSON 技巧）。

**本章关卡**：

1. [8.1 会话结束即失忆](#关卡-81-会话结束即失忆)
2. [8.2 落盘：对话持久化](#关卡-82-落盘对话持久化)
3. [8.3 记忆提取器](#关卡-83-记忆提取器)
4. [8.4 带着记忆醒来](#关卡-84-带着记忆醒来)

---

## 8.0 短期记忆 vs 长期记忆

第 4 章我们建立的 `messages` 记忆，准确说是**短期记忆**：它有两个致命限制——

1. **活不过一次进程**：Python 程序退出，列表没了；
2. **活不过上下文窗口**：对话太长，滑动窗口/摘要总会丢细节。

人类也是双系统：工作记忆（正在聊的）+ 长期记忆（沉淀在脑子里的事实）。智能体同理：

> **长期记忆 = 存在磁盘上的、按条管理的"关于用户的事实"**，在新会话开始时挑选 relevant 的部分注入上下文。

![配图 8-1：短期与长期记忆](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch08-01-two-memories.png/webp)

🖼️ **配图 8-1 · 双记忆系统**（建议保存为 `images/ch08-01-two-memories.png`）

这张图要表达：短期记忆是一块易失的白板，长期记忆是一排档案柜，两者协同。

```prompt
# img: images/ch08-01-two-memories.png | 配图 8-1 短期记忆与长期记忆
画面左侧一个藏青色大脑图标，旁边立着一块橙色白板，白板上写着两行对话气泡图案，白板下方画一个电源插头被拔掉的图标，小字"短期记忆·断电即失"。画面右侧一个青绿色三抽屉档案柜，柜身上每一格插着一张事实卡片，卡片上有小对勾，小字"长期记忆·存盘不忘"。一条双向虚线箭头连接白板与档案柜，箭头上标"提炼 / 回忆"。
```

---

## 关卡 8.1 · 会话结束即失忆

### 动手：亲眼看着记忆蒸发

<!-- file: ch8_amnesia.py -->
```python
"""短期记忆的死穴：进程退出即清零"""
from ch4_chat_session import ChatSession

session = ChatSession(system="你是简洁的助手。")
print(session.send("我叫小明，我最喜欢的编程语言是 Python。"))
print(session.send("我叫什么？"))          # 同一进程内：记得
```

第一次运行：

```text
你好小明！Python 是很棒的选择！
你叫小明呀。
```

**原样再运行第二次**（进程已经重启，内存清零）：

```text
你好小明！Python 是很棒的选择！
抱歉，你还没告诉我你叫什么。
```

### 刚刚发生了什么

两次运行之间，没有任何东西被保存。`ChatSession.messages` 是易失的内存数据——就像白板，下班保洁擦掉。要让智能体"认得老朋友"，就必须把记忆**写到磁盘**上。下一关动手。

---

## 关卡 8.2 · 落盘：对话持久化

### 概念：JSON 文件就是最朴素的数据库

记忆的载体不需要花哨：一个 JSON 文件足够撑起教学和中小型应用。核心动作只有两个：**退出前 dump，启动时 load**。

![配图 8-2：对话写入磁盘](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch08-02-persist.png/webp)

🖼️ **配图 8-2 · 落盘**（建议保存为 `images/ch08-02-persist.png`）

这张图要表达：messages 列表被序列化写进硬盘文件，下次启动再读回来。

```prompt
# img: images/ch08-02-persist.png | 配图 8-2 对话落盘持久化
画面左侧一条竖直的 messages 消息列表卡片（四条彩色消息条）。列表下方一个橙色向下箭头，指向一块圆角硬盘图标，硬盘上方悬浮一个小文件卡片，标"chat_history.json"，文件里画着几行小字示意 JSON。画面右侧一条绿色向上箭头从硬盘指回一个新程序窗口图标，标注"下次启动 load 回来"。整体表达"dump / load"双向循环。
```

### 动手：给 ChatSession 加上 dump / load

<!-- file: ch8_persist.py -->
```python
"""对话持久化：退出前保存，启动时恢复"""
import json
import os

from llm import chat

HISTORY_FILE = "chat_history.json"


class PersistentChatSession:
    def __init__(self, system: str | None = None, path: str = HISTORY_FILE):
        self.system = [{"role": "system", "content": system}] if system else []
        self.history = []
        self.path = path
        self._load()                      # 启动即恢复

    def _load(self):
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.history = json.load(f)
            print(f"  [恢复] 从 {self.path} 读回 {len(self.history)} 条历史消息")

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)
        print(f"  [保存] {len(self.history)} 条历史已写入 {self.path}")

    def send(self, text: str) -> str:
        self.history.append({"role": "user", "content": text})
        reply = chat(self.system + self.history)
        self.history.append({"role": "assistant", "content": reply})
        self.save()                       # 每轮都存，崩溃也不丢太多
        return reply


if __name__ == "__main__":
    session = PersistentChatSession(system="你是一个简洁的助手。")
    while True:
        text = input("\n你 > ").strip()
        if text.lower() in ("q", "quit"):
            break
        if text:
            print("AI > ", session.send(text))
```

**验收方法**（这关的爽点在"跨运行"）：

```text
$ python ch8_persist.py          # 第一次运行
你 > 我叫小明，最喜欢 Python。
AI >  记住了，小明！
你 > q

$ python ch8_persist.py          # 第二次运行：全新的进程
  [恢复] 从 chat_history.json 读回 2 条历史消息
你 > 我叫什么？
AI >  你叫小明呀。
```

### 刚刚发生了什么

`json.dump / json.load` 完成了列表与文件之间的往返。**注意两个工程细节**：`ensure_ascii=False` 保住中文可读性；每轮都 save，而不是退出时才存——进程崩溃、用户强关都不会丢整场对话。

但把**整段对话**原样存下来只解决了"续聊"。真正像"老朋友"的行为是：你三个月后回来，它记得你的偏好，而不是记得你第 37 句说过什么。所以下一关：**从对话中提炼事实**。

---

## 关卡 8.3 · 记忆提取器

### 概念：哪些话值得记一辈子？

对话里 90% 是寒暄和过程，值得长期保存的是**事实**：身份（"我是后端程序员"）、偏好（"不吃香菜"）、决定（"项目改到周四"）。提取这个动作本身交给模型做最合适——**用第 3 章的结构化输出，让模型输出"事实列表"**：

![配图 8-3：记忆提取](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch08-03-extract.png/webp)

🖼️ **配图 8-3 · 从对话提炼事实**（建议保存为 `images/ch08-03-extract.png`）

这张图要表达：一大段对话流经"提取漏斗"，滴出一张张事实卡片进入档案柜。

```prompt
# img: images/ch08-03-extract.png | 配图 8-3 记忆提取器
画面顶部一条宽宽的橙色对话流卡片，里面密密麻麻画着多行对话气泡（小字省略）。对话流下方接一个青绿色漏斗，漏斗身标"事实提取"。漏斗下方滴出三张白色小卡片，每张卡片上各有一行文字："用户叫小明""不吃香菜""项目周四评审"。三张卡片顺着箭头滑进右下角的青绿色档案柜抽屉。漏斗旁有一张被虚线圆圈出的对话气泡（寒暄内容），画着灰色垃圾桶图标，标"丢弃"。
```

### 动手：LongTermMemory + 事实提取

<!-- file: ch8_fact_extractor.py -->
```python
"""长期记忆：事实卡片 + 自动提取"""
import json
import os
import datetime

from llm import chat

MEMORY_FILE = "memory.json"

EXTRACT_PROMPT = """请从下面的对话中提取值得长期记住的"用户事实"。
只提取：身份信息、个人偏好、重要决定、明显习惯。
不要提取：寒暄、一次性的临时话题、模型自己说的话。
只输出 json 数组，每个元素形如 {{"fact": "一句话事实"}}；没有值得记的就输出 []。
（注意：{{ }} 是给 .format() 用的转义花括号）

对话：
{dialog}"""


class LongTermMemory:
    """事实卡片集：存 JSON 文件，按时间倒序回忆"""

    def __init__(self, path: str = MEMORY_FILE):
        self.path = path
        self.facts = []                   # 每项：{"time": iso字符串, "fact": 事实}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.facts = json.load(f)

    def add(self, fact: str):
        self.facts.append({
            "time": datetime.datetime.now().isoformat(timespec="seconds"),
            "fact": fact,
        })

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.facts, f, ensure_ascii=False, indent=2)

    def recall(self, limit: int = 10) -> str:
        """把最近的事实拼成一段可注入 system 的文字"""
        recent = self.facts[-limit:]
        if not recent:
            return "（暂无历史记忆）"
        return "\n".join(f"- {f['fact']}" for f in recent)


def extract_facts_from(dialog_text: str) -> list:
    """让模型从一段对话里提炼事实（复用第 3 章的结构化输出技巧）"""
    prompt = EXTRACT_PROMPT.format(dialog=dialog_text)
    raw = chat([{"role": "user", "content": prompt}], temperature=0)
    try:
        data = json.loads(raw)
        return [item["fact"] for item in data if isinstance(item, dict) and "fact" in item]
    except json.JSONDecodeError:
        return []                          # 提取失败不致命：宁可少记，不可存脏数据


if __name__ == "__main__":
    dialog = """user: 我叫小明，是个后端程序员。
assistant: 你好小明！
user: 我对香菜过敏，点餐千万别给我放。
assistant: 记下了。
user: 今天天气真不错啊。
assistant: 是呀，适合出门走走。"""

    memory = LongTermMemory()
    for fact in extract_facts_from(dialog):
        memory.add(fact)
        print("  + 记住：", fact)
    memory.save()
    print("\n当前长期记忆内容：")
    print(memory.recall())
```

预期输出：

```text
  + 记住： 用户叫小明，是后端程序员
  + 记住： 用户对香菜过敏，点餐不能放香菜

当前长期记忆内容：
- 用户叫小明，是后端程序员
- 用户对香菜过敏，点餐不能放香菜
```

### 刚刚发生了什么

注意提取模型的**克制**："今天天气真不错"被正确丢弃了。`EXTRACT_PROMPT` 里的"只提取什么、不要提取什么"就是第 2 章学的规则写法；`只输出 json 数组`是第 3 章的口头约定（生产上记得加 3.3 的校验修复循环）。**记忆系统 = 模型（判断值得记什么）+ 普通代码（存储与检索）**——各干各的擅长事。

---

## 关卡 8.4 · 带着记忆醒来

### 概念：回忆 = 开场时把事实注入 system

长期记忆的价值在**下一场对话开始的那一秒**兑现：把档案柜里的相关事实拼进系统提示词，模型开口就是"老朋友"的语气。

![配图 8-4：带着记忆醒来](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch08-04-wake.png/webp)

🖼️ **配图 8-4 · 新会话注入记忆**（建议保存为 `images/ch08-04-wake.png`）

这张图要表达：新会话启动时，档案柜的卡片飞进 system 提示词卡片。

```prompt
# img: images/ch08-04-wake.png | 配图 8-4 新会话带着记忆醒来
画面左侧一台电脑窗口图标，窗口上标"新会话"，窗口里有一张深蓝色大卡片标"system 提示词"。三张白色事实卡片从右侧的青绿色档案柜中飞出（卡片带运动弧线和虚线轨迹），依次贴到 system 卡片的下半部分。电脑窗口上方一个小对话气泡写着"欢迎回来，小明！"。档案柜抽屉呈拉开状态。
```

### 动手：完整闭环——记起老朋友

<!-- file: ch8_remember.py -->
```python
"""闭环演示：老用户回来时，智能体带着记忆开场"""
import json

from llm import chat
from ch8_fact_extractor import LongTermMemory, extract_facts_from

BASE_SYSTEM = "你是一个贴心的长期助手。下面是关于用户的长期记忆，可在回复中自然使用。"


def build_system(memory: LongTermMemory) -> str:
    return f"{BASE_SYSTEM}\n\n# 关于用户的记忆\n{memory.recall()}"


def one_session(user_inputs: list):
    memory = LongTermMemory()
    system = build_system(memory)

    greeting = chat([
        {"role": "system", "content": system},
        {"role": "user", "content": "（用一句话和我打个招呼）"},
    ])
    print(f"  [开场白] {greeting}")

    dialog = ""
    for text in user_inputs:
        reply = chat([{"role": "system", "content": system},
                      {"role": "user", "content": text}])
        print(f"  你 > {text}")
        print(f"  AI > {reply}")
        dialog += f"user: {text}\nassistant: {reply}\n"

    new_facts = extract_facts_from(dialog)      # 会话结束前提炼新事实
    for fact in new_facts:
        memory.add(fact)
        print("  + 新记忆：", fact)
    memory.save()


if __name__ == "__main__":
    import os
    first_visit = not os.path.exists("memory.json")

    if first_visit:
        print("== 第一次见面 ==")
        one_session([
            "你好，我叫小美，我是个素食主义者，最近在准备马拉松。",
        ])
    else:
        print("== 回访（第三次运行试试）==")
        one_session([
            "还记得我是谁吗？晚饭有什么适合我的推荐？",
        ])
```

**验收**：连续运行三次脚本。

- 第 1 次：陌生开场，记录小美的信息；
- 第 2 次（存在 memory.json）："欢迎回来！"能说出她的饮食限制——**哪怕进程早已重启**；
- 第 3 次起：继续累积，记忆越来越丰满。

### 刚刚发生了什么

至此智能体的记忆闭环集齐了：

```text
对话 → 提炼事实 → 存盘 → 新会话注入 → 影响回复 → （新的对话继续提炼……）
```

`recall()` 目前是"全部塞进去 + 取最近 N 条"的朴素版。事实多了以后要**按相关性检索**（只注入和当前话题相关的记忆）——那就是 RAG 的领域，第 12 章初探。另外提醒一句：记忆里存的是用户隐私，**落盘文件要像密码一样对待**（第 10 章防护栏会谈边界）。

---

## 本章小结

| 学会了 | 关键点 |
|---|---|
| 双记忆系统 | messages=短期（易失），磁盘事实=长期 |
| 持久化 | json dump/load，每轮保存防崩溃丢档 |
| 事实提取 | 模型判断值得记什么，代码负责存取 |
| 记忆注入 | 新会话开场把事实拼进 system |
| 提醒 | 记忆文件含隐私，注意权限与合规 |

**Agent 进化状态**：🧠🎭📐💾🧰🔄🐘 大脑 + 人格 + 格式 + 短期记忆 + 工具箱 + 循环 + **长期记忆**——重启之后，它还认得你。

---

## ✅ 打卡：更新你的 Roadmap

回 [README](../README.md#️-学习路线图) 勾选：

- [x] 8.1 会话结束即失忆
- [x] 8.2 落盘：对话持久化
- [x] 8.3 记忆提取器
- [x] 8.4 带着记忆醒来

---

## 📝 练习题

> 📚 每道题都有参考答案与思路，见[附录 A · 参考答案](appendix-answers.md)。做完再看，别偷看。

1. 给 `LongTermMemory.add()` 加去重逻辑：新事实与已有事实高度相似时（提示：问模型"这两条是否同一件事"，或简单做字符串包含判断）则跳过。
2. 给事实卡片加 `"topic"` 字段（让提取模型顺带分类：饮食/工作/健康…），并实现 `recall(topic=...)` 按主题过滤。
3. 【思考】`chat_history.json` 越滚越大之后会发生什么？结合第 4 章的窗口/摘要策略，设计一个"历史文件也能瘦身"的方案。
4. 【挑战】把提取时机从"会话结束"改为"每轮之后"（每轮都问一次"有没有值得记的？"）。对比两种方案的延迟成本和记忆完整度。

下一章：[第 9 章 · 谋定而后动：规划](09-planning.md) →
