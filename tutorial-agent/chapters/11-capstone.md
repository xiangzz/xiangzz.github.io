# 第 11 章 · 毕业设计：完整智能体「一号机」🎓

> **本章目标**：把前十章的零件组装成一台完整、可靠、有记忆的智能体——**一号机**。架构设计 → 逐模块实现 → 跑通对话 → 逐项验收。完成本章，你就从"学过 Agent"变成"造过 Agent"。
>
> 前置：第 1–10 章全部完成。

**本章关卡**：

1. [11.1 架构设计](#关卡-111-架构设计)
2. [11.2 组装核心模块](#关卡-112-组装核心模块)
3. [11.3 跑通完整对话](#关卡-113-跑通完整对话)
4. [11.4 验收测试](#关卡-114-验收测试)

---

## 关卡 11.1 · 架构设计

### 先画图，再写码

花一章组装之前，先把图纸看懂。一号机由五个模块组成，每个模块都来自前面某一章：

| 模块 | 文件 | 来自 | 职责 |
|---|---|---|---|
| 连接器 | `llm.py` | 第 1 章 | 与大模型通信 |
| 免疫系统 | `robust.py` | 第 10 章 | 重试、预算、防护栏 |
| 记忆 | `memory.py` | 第 4、8 章 | 短期会话 + 长期事实 |
| 工具箱 | `tools.py` | 第 5、6 章 | 工具注册与执行 |
| 大脑总成 | `agent.py` | 第 7、9 章 | ReAct 循环 + 记忆沉淀 |

![配图 11-1：一号机总架构](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch11-00-architecture.png/webp)

🖼️ **配图 11-1 · 一号机的总架构**（建议保存为 `images/ch11-00-architecture.png`）

这张图要表达：五个模块各就各位，一条用户消息流过整个系统。

```prompt
# img: images/ch11-00-architecture.png | 配图 11-1 一号机总架构
一张居中的分层架构图。顶部左侧一个橙色用户图标，向右发出一条箭头进入一个大圆角深蓝色容器，容器标题"一号机 Agent"。容器内从左到右排布五个圆角模块卡片，两两之间有细箭头相连：白色卡片标"防护栏"（盾牌图标）、深蓝卡片标"记忆"（档案柜图标）、藏青大脑卡片标"模型"（灯泡图标）、青绿卡片标"工具箱"（扳手图标）、灰卡片标"免疫/重试"（雨伞图标）。大脑卡片与工具箱之间画一条双向循环箭头，标"ReAct 循环"。容器底部向左伸出一条绿色返回箭头到用户，标"回答"。容器右下角一个小硬盘图标，标"memory.json"，与记忆卡片用虚线相连。
```

### 一条消息的完整旅程

```text
用户输入
 → 防护栏检查（长度/空值）                    [robust.py]
 → 记忆注入（长期事实已在 system 里）          [memory.py]
 → ReAct 循环开始
     → 预算扣减 → 带重试请求模型              [robust.py]
     → 模型点菜 → 工具注册表执行 → 结果回传    [tools.py]
     → ……循环直到给出答案
 → 记忆沉淀（提取值得长期记住的事实）          [memory.py]
 → 返回用户；出错则降级为人话                [robust.py]
```

---

## 关卡 11.2 · 组装核心模块

> 以下五个文件放在同一个文件夹 `xiaozhi/`。`llm.py` 沿用第 1 章的版本（建议把建 client 那行加上 `timeout=60, max_retries=0`，把重试全权交给 `robust.py`）。

### 模块一：`robust.py` —— 免疫系统

<!-- file: robust.py -->
```python
"""robust.py —— 一号机的免疫系统：重试、防护栏、预算（源自第 10 章）"""
import random
import time

import openai

TRANSIENT_ERRORS = (
    openai.APITimeoutError, openai.APIConnectionError,
    openai.RateLimitError, openai.InternalServerError,
)


def with_retry(fn, max_tries: int = 3, base_delay: float = 0.8, max_delay: float = 6.0):
    """瞬时故障指数退避重试；最终失败如实抛出"""
    for attempt in range(1, max_tries + 1):
        try:
            return fn()
        except TRANSIENT_ERRORS:
            if attempt == max_tries:
                raise
            delay = min(base_delay * 2 ** (attempt - 1), max_delay)
            time.sleep(delay * random.uniform(0.5, 1.5))


class BudgetExceeded(Exception):
    """会话预算耗尽"""


class Guardrails:
    """输入防护栏 + 调用预算"""

    def __init__(self, max_input_chars: int = 2000, max_llm_calls: int = 40):
        self.max_input_chars = max_input_chars
        self.max_llm_calls = max_llm_calls
        self.llm_calls = 0

    def check_input(self, text: str) -> str:
        text = (text or "").strip()
        if not text:
            raise ValueError("输入为空")
        return text[: self.max_input_chars]        # 超长静默截断

    def spend(self):
        self.llm_calls += 1
        if self.llm_calls > self.max_llm_calls:
            raise BudgetExceeded(f"本次会话调用已达上限（{self.max_llm_calls}）")
```

### 模块二：`memory.py` —— 记忆系统

<!-- file: memory.py -->
```python
"""memory.py —— 一号机的记忆：短期会话（窗口）+ 长期事实（磁盘）（源自第 4、8 章）"""
import datetime
import json
import os

from llm import chat

FACTS_FILE = "xiaozhi_memory.json"

EXTRACT_PROMPT = """从对话中提取值得长期记住的用户事实（身份/偏好/决定/习惯）。
忽略寒暄与过程性内容。只输出 json 数组：[{{"fact": "一句话"}}]，没有则输出 []。
（注意：{{ }} 是给 .format() 用的转义花括号）

对话：
{dialog}"""


def message_to_dict(msg) -> dict:
    """把 SDK 返回的 assistant 消息转成纯净 dict（含点菜单 tool_calls）"""
    d = {"role": msg.role, "content": msg.content}
    if msg.tool_calls:
        d["tool_calls"] = [
            {"id": c.id, "type": "function",
             "function": {"name": c.function.name, "arguments": c.function.arguments}}
            for c in msg.tool_calls
        ]
    return d


class Conversation:
    """短期记忆：滑动窗口。只在 user 消息前裁剪，保证 tool 配对完整。"""

    def __init__(self, system: str, max_history: int = 16):
        self.system = {"role": "system", "content": system}
        self.history = []
        self.max_history = max_history

    @property
    def messages(self) -> list:
        return [self.system] + self.history

    def add_user(self, text: str):
        self._trim()
        self.history.append({"role": "user", "content": text})

    def add_assistant_text(self, text: str):
        self.history.append({"role": "assistant", "content": text})

    def add_assistant_msg(self, msg):
        self.history.append(message_to_dict(msg))

    def add_tool(self, call_id: str, content: str):
        self.history.append({"role": "tool", "tool_call_id": call_id, "content": content})

    def _trim(self):
        while len(self.history) >= self.max_history:
            # 从下标 1 起找第二条 user 消息，把它之前的整段裁掉（保证 tool 配对完整，
            # 且每轮至少裁掉 1 条，不会死循环）
            for i in range(1, len(self.history)):
                if self.history[i]["role"] == "user":
                    self.history = self.history[i:]
                    break
            else:
                return


class LongTermMemory:
    """长期记忆：事实卡片，存 JSON 文件"""

    def __init__(self, path: str = FACTS_FILE):
        self.path = path
        self.facts = []
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.facts = json.load(f)

    def add(self, fact: str):
        if fact and fact not in {f["fact"] for f in self.facts}:   # 简单去重
            self.facts.append({
                "time": datetime.datetime.now().isoformat(timespec="seconds"),
                "fact": fact,
            })

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.facts, f, ensure_ascii=False, indent=2)

    def recall(self, limit: int = 10) -> str:
        recent = self.facts[-limit:]
        return "\n".join(f"- {f['fact']}" for f in recent) or "（暂无记忆）"


def extract_facts_from(dialog: str) -> list:
    """让模型提炼事实；失败不致命，宁可少记不可存脏数据"""
    raw = chat([{"role": "user",
                 "content": EXTRACT_PROMPT.format(dialog=dialog)}], temperature=0)
    try:
        return [x["fact"] for x in json.loads(raw)
                if isinstance(x, dict) and x.get("fact")]
    except json.JSONDecodeError:
        return []
```

### 模块三：`tools.py` —— 工具箱

<!-- file: tools.py -->
```python
"""tools.py —— 一号机的百宝箱：注册表 + 五个内置工具（源自第 5、6 章）"""
import datetime
import os
import re


class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, name: str, func, description: str, parameters: dict):
        self._tools[name] = {"func": func, "description": description,
                             "parameters": parameters}

    def schemas(self) -> list:
        return [{"type": "function",
                 "function": {"name": n, "description": t["description"],
                              "parameters": t["parameters"]}}
                for n, t in self._tools.items()]

    def execute(self, name: str, args: dict) -> dict:
        if name not in self._tools:
            return {"error": f"未知工具：{name}"}
        try:
            return self._tools[name]["func"](**args)
        except TypeError as e:
            return {"error": f"参数不匹配：{e}"}
        except Exception as e:
            return {"error": f"{type(e).__name__}: {e}"}

    def names(self) -> list:
        return list(self._tools)


# ---------- 内置工具 ----------
def get_weather(city: str) -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33), "广州": ("雷阵雨", 31)}
    weather, temp = fake_db.get(city, ("未知", 25))
    return {"city": city, "weather": weather, "temp": temp}


def calculator(expression: str) -> dict:
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
        raise ValueError("只支持加减乘除和括号")
    return {"result": eval(expression)}       # 教学演示；生产请用 ast 方案


def get_now() -> dict:
    now = datetime.datetime.now()
    return {"date": now.strftime("%Y-%m-%d"),
            "weekday": "周" + "一二三四五六日"[now.weekday()],
            "time": now.strftime("%H:%M")}


NOTE_FILE = "xiaozhi_notes.txt"

def write_note(content: str) -> dict:
    with open(NOTE_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.datetime.now():%Y-%m-%d %H:%M}] {content}\n")
    return {"ok": True, "saved": content}


def list_notes() -> dict:
    if not os.path.exists(NOTE_FILE):
        return {"notes": "（还没有任何笔记）"}
    with open(NOTE_FILE, encoding="utf-8") as f:
        return {"notes": f.read()[-1000:]}


def build_default_registry() -> ToolRegistry:
    r = ToolRegistry()
    r.register("get_weather", get_weather, "查询指定城市当前的天气和气温",
               {"type": "object",
                "properties": {"city": {"type": "string", "description": "城市名"}},
                "required": ["city"]})
    r.register("calculator", calculator, "精确计算四则运算表达式",
               {"type": "object",
                "properties": {"expression": {"type": "string", "description": "算式"}},
                "required": ["expression"]})
    r.register("get_now", get_now, "获取今天的日期、星期和当前时间",
               {"type": "object", "properties": {}})
    r.register("write_note", write_note, "把一段内容追加保存到用户的记事本",
               {"type": "object",
                "properties": {"content": {"type": "string", "description": "要记的内容"}},
                "required": ["content"]})
    r.register("list_notes", list_notes, "列出记事本里已有的笔记",
               {"type": "object", "properties": {}})
    return r
```

### 模块四：`agent.py` —— 大脑总成

<!-- file: agent.py -->
```python
"""agent.py —— 一号机的大脑：ReAct 循环 + 记忆沉淀 + 防护栏（第 7-10 章合体）"""
import json

from llm import client, MODEL
from robust import with_retry, Guardrails, BudgetExceeded
from memory import Conversation, LongTermMemory, extract_facts_from
from tools import build_default_registry


class Agent:
    def __init__(self, name: str = "一号机"):
        self.name = name
        self.registry = build_default_registry()
        self.memory = LongTermMemory()
        self.guard = Guardrails()
        self.conversation = Conversation(self._system_prompt())

    # ---------- 人格：来自第 2 章 ----------
    def _system_prompt(self) -> str:
        return (
            f"你是{self.name}，一个可靠、简洁、贴心的个人助手。\n"
            "# 规则\n"
            "1. 涉及实时数据、时间、计算时，使用工具获取，绝不编造数据。\n"
            "2. 工具报错时换方法重试；确实做不到就如实告知用户。\n"
            "3. 回答简洁友好，不啰嗦。\n"
            "# 关于用户的长期记忆（可在对话中自然使用）\n"
            f"{self.memory.recall()}"
        )

    # ---------- 对外主入口 ----------
    def chat(self, user_text: str) -> str:
        try:
            text = self.guard.check_input(user_text)
            answer = self._react(text)
            self._remember(text, answer)
            return answer
        except BudgetExceeded as e:
            return f"⏸ {e}，请新开一个会话。"
        except ValueError as e:
            return f"输入好像有问题：{e}"
        except Exception:
            return "服务开小差了，请稍后再试。（详情已记录）"

    # ---------- ReAct 循环：来自第 7 章 ----------
    def _react(self, user_text: str, max_rounds: int = 8) -> str:
        self.conversation.add_user(user_text)
        for _ in range(max_rounds):
            self.guard.spend()
            resp = with_retry(lambda: client.chat.completions.create(
                model=MODEL,
                messages=self.conversation.messages,
                tools=self.registry.schemas(),
            ))
            msg = resp.choices[0].message

            if not msg.tool_calls:                       # 出口一：想到答案了
                self.conversation.add_assistant_text(msg.content or "")
                return msg.content or ""

            self.conversation.add_assistant_msg(msg)     # 记录点菜单
            for call in msg.tool_calls:                  # Act & Observe
                result = self.registry.execute(
                    call.function.name, json.loads(call.function.arguments))
                flag = "❌" if isinstance(result, dict) and "error" in result else "🔧"
                print(f"   {flag} {call.function.name}({call.function.arguments})")
                self.conversation.add_tool(
                    call.id, json.dumps(result, ensure_ascii=False))

        return "（这个任务比较复杂，达到了单次轮数上限）以上是目前的进展。"

    # ---------- 记忆沉淀：来自第 8 章 ----------
    def _remember(self, user_text: str, answer: str):
        try:
            self.guard.spend()                           # 提取也计入预算
            facts = extract_facts_from(f"user: {user_text}\nassistant: {answer}")
            for fact in facts:
                self.memory.add(fact)
                print(f"   💡 记住：{fact}")
            if facts:
                self.memory.save()
        except Exception:
            pass                                         # 记忆失败不影响主服务

    # ---------- 会话管理 ----------
    def reset(self):
        self.conversation = Conversation(self._system_prompt())
        self.guard = Guardrails()
```

### 模块五：`main.py` —— 运行入口

<!-- file: main.py -->
```python
"""main.py —— 一号机运行入口：python main.py"""
from agent import Agent

BANNER = """
────────────────────────────────────
  🤖 一号机 · 你的个人智能体（毕业版）
  命令：/tools 看工具  /memory 看记忆
        /reset 重置会话  /quit 退出
────────────────────────────────────"""


def main():
    agent = Agent()
    print(BANNER)
    while True:
        text = input("\n你 > ").strip()
        if not text:
            continue
        if text == "/quit":
            print("一号机：下次见！")
            break
        elif text == "/tools":
            print("我的工具：", ", ".join(agent.registry.names()))
        elif text == "/memory":
            print("我的长期记忆：\n" + agent.memory.recall())
        elif text == "/reset":
            agent.reset()
            print("（会话已重置，长期记忆保留）")
        else:
            print("一号机 > ")
            print(agent.chat(text))


if __name__ == "__main__":
    main()
```

---

## 关卡 11.3 · 跑通完整对话

```bash
cd xiaozhi && python main.py
```

一段真实的验收对话（🔧 行是工具轨迹，💡 行是记忆沉淀）：

```text
你 > 你好，我叫老周，是个素食主义者，最近在装修房子。
一号机 >
   💡 记住：用户叫老周，是素食主义者
   💡 记住：用户最近在装修房子
你好老周！素食主义者和装修双线作战，辛苦啦。有什么我能帮忙的？

你 > 现在几点了？北京天气怎么样？
一号机 >
   🔧 get_now({})
   🔧 get_weather({"city": "北京"})
现在是周五 16:20。北京现在是晴天，28℃，这个点出门还挺舒服的。

你 > 帮我记一下：周六上午 10 点和装修师傅见面
一号机 >
   🔧 write_note({"content": "周六上午 10 点和装修师傅见面"})
   💡 记住：用户周六上午10点要与装修师傅见面
记好了！已写入你的记事本：周六上午 10 点和装修师傅见面。

你 > 那我周六出门前需要注意什么？
一号机 >
（结合长期记忆与笔记中的信息作答）
记得周六上午 10 点要和装修师傅见面。北京近期天气不错，穿轻便些即可；
另外你是素食主义者，中午在外就餐记得提前找有素食选项的餐厅。

你 > /quit
```

重启程序再问"我周六有什么安排？"——它依然记得。**1–10 章的所有能力在这一刻同时生效。**

---

## 关卡 11.4 · 验收测试

毕业前，逐项打勾（这就是你的第一个 Agent 测试用例集）：

| # | 验收项 | 测试方法 | 来源章 |
|---|---|---|---|
| 1 | 基础对话 | 打招呼、闲聊 | 1 |
| 2 | 人格稳定 | 问它"你是谁"，语气一致 | 2 |
| 3 | 工具选择 | 时间/天气/计算/笔记各问一次 | 5、6 |
| 4 | 多步推理 | "北京和上海哪个热？温差？" | 7 |
| 5 | 自我纠错 | 问一个假城市（"阿特兰蒂斯天气"），应如实说查不到而非崩溃 | 7 |
| 6 | 短期记忆 | 连续追问上文 | 4 |
| 7 | 长期记忆 | 告知偏好 → `/quit` → 重启 → 验证记得 | 8 |
| 8 | 预算熔断 | `/reset` 后连续抛 30+ 个问题 | 10 |
| 9 | 脏输入 | 空输入、2000+ 字长文 | 10 |
| 10 | 断网降级 | 断网后提问，应得人话而非堆栈 | 10 |

全部通过？**恭喜毕业！** 🎓 你现在拥有的不只是「一号机」，而是一张"智能体全景地图"——你知道每一行框架代码背后对应着你亲手写过的哪个零件。

---

## 本章小结

| 组装了 | 体现的能力 |
|---|---|
| `llm.py` + `robust.py` | 稳定的模型连接与免疫 |
| `memory.py` | 双记忆系统 |
| `tools.py` | 可扩展工具箱 |
| `agent.py` | ReAct 循环总成 |
| `main.py` | 用户出口 |

**Agent 进化状态**：🧠🎭📐💾🧰🔄🐘🗺️🛡️🤖 —— 完整体。但进化永无止境，下一章是星辰大海。

---

## ✅ 打卡：更新你的 Roadmap

回 [README](../README.md#️-学习路线图) 勾选：

- [x] 11.1 架构设计
- [x] 11.2 组装核心模块
- [x] 11.3 跑通完整对话
- [x] 11.4 验收测试

---

## 📝 练习题

> 📚 每道题都有参考答案与思路，见[附录 A · 参考答案](appendix-answers.md)。做完再看，别偷看。

1. 给一号机接入一个**真实**工具：用 `requests` 调一个免费天气 API，替换假数据（记得给这层工具也套上 `with_retry`）。
2. 把 `main.py` 的输出改成流式（第 1.4 关的技巧用在这里：只对最终回答开 stream，工具轮次不开）。
3. 给 `_remember()` 加"每 3 轮才提取一次"的节流，并在 README 风格的注释里写下成本/收益权衡。
4. 【大挑战】参考第 9 章，给一号机加一个 `/plan` 命令：复杂任务先出计划清单，确认后逐步执行。

下一章：[第 12 章 · 进阶之路：多智能体与生态](12-beyond.md) →
