# 第 6 章 · 百宝箱：多工具与工具注册表

> **本章目标**：解决第 5 章遗留的工程问题：函数和它的"菜单"写了两遍、工具一多就乱、工具出错会炸。本章造一个 **ToolRegistry（工具注册表）**，让智能体随身携带一个整洁、可扩展、出錯不崩的百宝箱。
>
> 前置：已完成[第 5 章](05-function-calling.md)。

**本章关卡**：

1. [6.1 工具注册表](#关卡-61-工具注册表)
2. [6.2 三头六臂：多工具智能体](#关卡-62-三头六臂多工具智能体)
3. [6.3 工具也会出错](#关卡-63-工具也会出错)
4. [6.4 并行工具调用](#关卡-64-并行工具调用)

---

## 6.0 回顾第 5 章的"坏味道"

`ch5_tool_round.py` 里，每个工具都要维护**两份东西**：函数本体 + schema 字典。加第三个工具就要再抄两处，漏一处就出 bug；而且 `TOOLS[call.function.name]` 一旦模型点了不存在的菜，程序直接 `KeyError` 崩溃。

工具会越来越多（真实的智能体动辄几十个），所以需要**集中管理**：登记一次，菜单自动生成；执行走统一入口，任何异常都接得住。

![配图 6-1：工具注册表](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch06-01-registry.png/webp)

🖼️ **配图 6-1 · 工具注册表**（建议保存为 `images/ch06-01-registry.png`）

这张图要表达：所有工具在一张登记表上注册，菜单和执行都从登记表出。

```prompt
# img: images/ch06-01-registry.png | 配图 6-1 工具注册表
画面中央一个立式圆角柜子，柜身标签"ToolRegistry"，柜子有四个抽屉，抽屉面板分别画着扳手、计算器、时钟、书本四个图标。柜子左侧一张大登记表卡片插在柜顶，表上有四行对应四个工具的登记条目。从柜子右侧引出两条橙色箭头：一条指向一张"菜单"卡片（自动生成），标注"schema 自动生成"；另一条指向一个"执行"齿轮按钮，标注"统一执行入口"。
```

---

## 关卡 6.1 · 工具注册表

### 动手：一个类管住所有工具

<!-- file: ch6_registry.py -->
```python
"""ToolRegistry：登记一次，菜单自动生成，执行统一入口"""


class ToolRegistry:
    def __init__(self):
        self._tools = {}  # name -> {"func": 函数, "description": 描述, "parameters": 参数schema}

    def register(self, name: str, func, description: str, parameters: dict):
        self._tools[name] = {
            "func": func,
            "description": description,
            "parameters": parameters,
        }

    def schemas(self) -> list:
        """自动生成 API 的 tools 参数——函数与菜单再也不会两处维护"""
        return [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": t["description"],
                    "parameters": t["parameters"],
                },
            }
            for name, t in self._tools.items()
        ]

    def execute(self, name: str, args: dict) -> dict:
        """统一执行入口：查无此工具 / 参数不匹配 / 内部报错，一律转成 error 结果"""
        if name not in self._tools:
            return {"error": f"未知工具：{name}"}
        try:
            return self._tools[name]["func"](**args)
        except TypeError as e:
            return {"error": f"参数不匹配：{e}"}
        except Exception as e:
            return {"error": f"{type(e).__name__}: {e}"}


# ---- 登记两个工具试试 ----
import datetime
import json
import re


def get_weather(city: str) -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33)}
    weather, temp = fake_db.get(city, ("未知", 25))
    return {"city": city, "weather": weather, "temp": temp}


def calculator(expression: str) -> dict:
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
        raise ValueError("只支持加减乘除和括号")
    return {"result": eval(expression)}   # 教学演示；生产代码请用 ast 白名单方案


registry = ToolRegistry()
registry.register(
    "get_weather", get_weather,
    "查询指定城市当前的天气状况和气温",
    {"type": "object",
     "properties": {"city": {"type": "string", "description": "城市名"}},
     "required": ["city"]},
)
registry.register(
    "calculator", calculator,
    "精确计算四则运算表达式",
    {"type": "object",
     "properties": {"expression": {"type": "string", "description": "算式，如 (12+8)*3"}},
     "required": ["expression"]},
)

if __name__ == "__main__":
    print(json.dumps(registry.schemas(), ensure_ascii=False, indent=2)[:200], "...")
    print(registry.execute("calculator", {"expression": "(12+8)*3"}))
    print(registry.execute("get_weather", {"city": "北京"}))
    print(registry.execute("hack_the_planet", {}))   # 未知工具 → error 结果，不崩溃
```

### 刚刚发生了什么

`execute()` 的设计是本章的灵魂：**任何失败都返回 `{"error": ...}` 字典，而不是抛异常**。为什么？因为调用者不是你的程序，而是模型——错误应该作为"观察结果"交回给模型，让它决定下一步（6.3 演示）。这个模式叫 **error as observation**，第 7 章的 ReAct 循环全靠它实现自我纠错。

---

## 关卡 6.2 · 三头六臂：多工具智能体

### 概念：模型自己会"路由"

把 4 个工具全部注册后，你会发现一个神奇现象：**你根本不用写任何"选择工具"的逻辑**——模型读着菜单和问题，自己决定点哪道菜。问时间它点 `get_now`，问天气它点 `get_weather`，问算术它点 `calculator`。

![配图 6-2：模型自主路由](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch06-02-routing.png/webp)

这种"按问题自动分发"的行为叫**工具路由（tool routing）**，是模型基于语义理解免费送给你的。第 12 章会讨论工具太多时（几十上百个）如何优化这个环节。

🖼️ **配图 6-2 · 模型自主路由**（建议保存为 `images/ch06-02-routing.png`）

这张图要表达：不同的问题从同一个入口进来，模型把它们分发到不同工具。

```prompt
# img: images/ch06-02-routing.png | 配图 6-2 模型自主路由
画面中央一个藏青色大脑图标，是分发枢纽。左侧三个橙色圆角问题卡片：分别画时钟图案、温度计图案、加号计算图案。从大脑向右伸出三条青绿色箭头，分别指向三个工具小方块：时钟图标方块标"get_now"、温度计图标方块标"get_weather"、计算器图标方块标"calculator"。三条箭头各自准确连接对应工具，枢纽上方有一行小字"模型自己决定"。
```

### 动手：把注册表接进对话循环

<!-- file: ch6_agent.py -->
```python
"""多工具智能体：注册表 + 对话循环"""
import json
import datetime
import re

from llm import client, MODEL
from ch6_registry import ToolRegistry


# ---------- 工具实现 ----------
def get_weather(city: str) -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33), "广州": ("雷阵雨", 31)}
    weather, temp = fake_db.get(city, ("未知", 25))
    return {"city": city, "weather": weather, "temp": temp}


def calculator(expression: str) -> dict:
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
        raise ValueError("只支持加减乘除和括号")
    return {"result": eval(expression)}


def get_now() -> dict:
    now = datetime.datetime.now()
    return {"date": now.strftime("%Y-%m-%d"), "weekday": "周" + "一二三四五六日"[now.weekday()],
            "time": now.strftime("%H:%M")}


def search_contacts(keyword: str) -> dict:
    contacts = {"小王": "13800000001", "李工": "13800000002", "Alice": "13800000003"}
    hits = {k: v for k, v in contacts.items() if keyword in k}
    return {"matches": hits or "无匹配联系人"}


# ---------- 注册 ----------
registry = ToolRegistry()
registry.register("get_weather", get_weather, "查询指定城市当前的天气和气温",
                  {"type": "object",
                   "properties": {"city": {"type": "string", "description": "城市名"}},
                   "required": ["city"]})
registry.register("calculator", calculator, "精确计算四则运算表达式",
                  {"type": "object",
                   "properties": {"expression": {"type": "string", "description": "算式"}},
                   "required": ["expression"]})
registry.register("get_now", get_now, "获取今天的日期、星期和当前时间",
                  {"type": "object", "properties": {}})
registry.register("search_contacts", search_contacts, "按姓名关键字查找通讯录电话",
                  {"type": "object",
                   "properties": {"keyword": {"type": "string", "description": "姓名或关键字"}},
                   "required": ["keyword"]})


# ---------- 对话循环（第 5 章 run_tool_round 的注册表版） ----------
def chat_with_tools(user_text: str, messages: list | None = None) -> str:
    messages = messages or [
        {"role": "system", "content": "你是一个乐于助人的助手，需要事实信息时使用工具。"}
    ]
    messages.append({"role": "user", "content": user_text})

    resp = client.chat.completions.create(
        model=MODEL, messages=messages, tools=registry.schemas(),
    )
    msg = resp.choices[0].message
    if not msg.tool_calls:
        return msg.content or ""

    messages.append(msg)
    for call in msg.tool_calls:
        print(f"  [调用工具] {call.function.name}({call.function.arguments})")
        result = registry.execute(call.function.name, json.loads(call.function.arguments))
        messages.append({"role": "tool", "tool_call_id": call.id,
                         "content": json.dumps(result, ensure_ascii=False)})

    followup = client.chat.completions.create(
        model=MODEL, messages=messages, tools=registry.schemas(),
    )
    return followup.choices[0].message.content


# ---------- 试驾：四类问题各来一发 ----------
if __name__ == "__main__":
    for q in ["现在几点了？", "上海天气怎么样？", "帮我算一下 (199+201)*36", "李工的电话是多少？"]:
        print(f"问：{q}")
        print(f"答：{chat_with_tools(q)}\n")
```

预期输出（每次 `[调用工具]` 显示模型点的菜各不相同）：

```text
问：现在几点了？
  [调用工具] get_now({})
答：现在是 15:42，周五。
问：上海天气怎么样？
  [调用工具] get_weather({"city": "上海"})
答：上海现在多云，气温 33℃。
问：帮我算一下 (199+201)*36
  [调用工具] calculator({"expression": "(199+201)*36"})
答：(199+201)*36 = 14400。
问：李工的电话是多少？
  [调用工具] search_contacts({"keyword": "李工"})
答：李工的电话是 13800000002。
```

### 刚刚发生了什么

对照第 1 章的公式：`Agent = 大脑 + … + 双手`。现在双手升级成了**一只工具箱**，而且**大脑自己就是那只挑工具的手**。注意 `get_now` 的 `parameters` 里 `properties` 为空——没有参数的工具也是合法工具。

---

## 关卡 6.3 · 工具也会出错

### 概念：三种故障，一个原则

工具有三种典型故障：

1. **模型点了不存在的菜**（名字打错、工具被下架）；
2. **参数不对**（缺参数、类型错、值越界）；
3. **工具内部异常**（数据库连不上、除零、文件不存在）。

第 6.1 的 `execute()` 已把三者统一转成 `{"error": ...}`。原则只有一条：

> **错误不是事故，是观察结果。把错误如实告诉模型，让它自己调整。**

![配图 6-3：error as observation](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch06-03-error-observation.png/webp)

🖼️ **配图 6-3 · 错误是观察结果**（建议保存为 `images/ch06-03-error-observation.png`）

这张图要表达：工具抛出的红色错误卡片被安全接住，作为一条普通消息递回给模型。

```prompt
# img: images/ch06-03-error-observation.png | 配图 6-3 错误是观察结果
画面下方一个青绿色工具齿轮方块，向上吐出一张红色圆角卡片，卡片上画着叉号图标和两行短线示意错误文字。红色卡片没有砸向地面，而是被一条橙色安全网状箭头稳稳接住，继续向上递送到顶部藏青色大脑图标面前，大脑头顶有一个思考气泡，里面画着一个修正后的新箭头指向齿轮。整体表达"错误→观察→换方法"。
```

### 动手：故意搞砸，看它怎么接

<!-- file: ch6_tool_error.py -->
```python
"""错误处理演示：模型点了不存在的菜 / 参数越界"""
import json

from llm import client, MODEL
from ch6_agent import registry   # 复用第 6.2 注册好的工具箱


def chat_and_show(user_text: str):
    messages = [{"role": "user", "content": user_text}]
    resp = client.chat.completions.create(model=MODEL, messages=messages,
                                          tools=registry.schemas())
    msg = resp.choices[0].message
    if not msg.tool_calls:
        print("答：", msg.content)
        return

    messages.append(msg)
    for call in msg.tool_calls:
        result = registry.execute(call.function.name, json.loads(call.function.arguments))
        print(f"  [点菜] {call.function.name}({call.function.arguments})")
        print(f"  [观察] {result}")
        messages.append({"role": "tool", "tool_call_id": call.id,
                         "content": json.dumps(result, ensure_ascii=False)})

    followup = client.chat.completions.create(model=MODEL, messages=messages,
                                              tools=registry.schemas())
    print("答：", followup.choices[0].message.content)


print("== 场景 1：问一个注册表里没有的能力 ==")
chat_and_show("帮我查一下北京明天的限行尾号")

print("\n== 场景 2：让计算器算一个不合法的表达式 ==")
chat_and_show("用计算器算一下 99999999999999999999999999999999999999999999999999 的 0.5 次方")
```

预期行为：

- 场景 1：模型仍会尝试点 `get_weather` 或编造工具 → 拿到 `{"error": "未知工具…"}` 或天气库里"未知" → 最终**向用户坦白做不到**，而不是程序崩溃。
- 场景 2：`eval` 抛异常 → 观察结果为错误信息 → 模型要么换一种问法重试，要么向用户解释。

### 刚刚发生了什么

注意 `execute()` 返回错误后**程序没有中断**，错误文本进入了对话流，模型把它当事实消化。这就是智能体可靠性的第一层：**局部失败不影响整体运行**。至于"错误之后如何系统地重试、降级"，第 10 章免疫系统负责；这里先保证"不崩 + 告知模型"。

**小实验**：把 `registry.execute` 换成直接 `self._tools[name]["func"](**args)`（不捕获异常）再跑场景 1，亲眼看看 `KeyError` 让整个程序猝死的样子。对比之后你就懂"error as observation"的分量了。

---

## 关卡 6.4 · 并行工具调用

### 概念：一次点好几道菜

问题"北京和上海哪个更热？"需要两个天气数据。模型可以在**一次响应里返回多个 tool_calls**（parallel tool calls），格式就是 `msg.tool_calls` 列表里有两个元素。

这解释了为什么第 5 章封装时我们要写 `for call in msg.tool_calls`——不是防御性编程，而是**模型真的会这么干**。这也带来一个重要好处：多个独立查询可以**并行执行**（用线程/异步），省一半等待时间。

![配图 6-4：并行工具调用](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch06-04-parallel.png/webp)

🖼️ **配图 6-4 · 并行点菜**（建议保存为 `images/ch06-04-parallel.png`）

这张图要表达：一张订单上同时有两个工具请求，两条通道并行执行，结果一起回传。

```prompt
# img: images/ch06-04-parallel.png | 配图 6-4 并行工具调用
画面上方藏青色大脑图标伸出一张宽大的橙色订单卡片，订单上有两行条目：分别写着"get_weather 北京"和"get_weather 上海"。两条青绿色箭头从订单分叉向下，各自指向一个齿轮工具方块，两个方块并排同时运转（齿轮上画旋转弧线表示同时进行）。两个方块下方各有一条结果卡片，汇合进一条绿色粗箭头，返回大脑。画面小字"一次点单，多菜同做"。
```

### 动手

<!-- file: ch6_parallel.py -->
```python
"""并行工具调用：一次响应里的多个 tool_calls"""
import json

from llm import client, MODEL
from ch6_registry import ToolRegistry
from ch6_agent import registry


def chat_parallel(user_text: str):
    messages = [{"role": "user", "content": user_text}]
    resp = client.chat.completions.create(model=MODEL, messages=messages,
                                          tools=registry.schemas())
    msg = resp.choices[0].message
    if not msg.tool_calls:
        return msg.content

    print(f"模型一次点了 {len(msg.tool_calls)} 道菜：")
    messages.append(msg)
    for call in msg.tool_calls:            # 逐个执行；这里也可换成线程池并行
        result = registry.execute(call.function.name, json.loads(call.function.arguments))
        print(f"  [执行] {call.function.name}({call.function.arguments}) -> {result}")
        messages.append({"role": "tool", "tool_call_id": call.id,
                         "content": json.dumps(result, ensure_ascii=False)})

    followup = client.chat.completions.create(model=MODEL, messages=messages,
                                              tools=registry.schemas())
    return followup.choices[0].message.content


print(chat_parallel("北京和上海今天哪个更热？温差是多少？"))
```

预期输出：

```text
模型一次点了 2 道菜：
  [执行] get_weather({"city": "北京"}) -> {'city': '北京', 'weather': '晴', 'temp': 28}
  [执行] get_weather({"city": "上海"}) -> {'city': '上海', 'weather': '多云', 'temp': 33}
答：上海更热。北京 28℃，上海 33℃，两地温差 5℃。
```

### 刚刚发生了什么

要点两个：

1. **订单结构天然支持多菜**：`tool_calls` 是列表，每张订单有自己的 `id`，回传时一一对应即可。
2. **何时并行**：只有**互不依赖**的调用才能并行（查北京不依赖上海的结果）。如果第二步需要第一步的结果呢？——那就是"多回合接力"，单回合封装就此到头。**是时候把回合升级成真正的循环了。第 7 章见。**

---

## 本章小结

| 学会了 | 关键点 |
|---|---|
| ToolRegistry | 登记一次，schema 自动生成，消灭两处维护 |
| 统一执行入口 | 一切异常 → `{"error": ...}`，永不崩溃 |
| 工具路由 | 模型读菜单自主选工具，无需 if-else |
| error as observation | 错误交给模型消化，它自己调整 |
| 并行工具调用 | 一次响应多个 tool_calls，独立任务可并行 |

**Agent 进化状态**：🧠🎭📐💾🧰 大脑 + 人格 + 格式 + 记忆 + **工具箱**——能干的事一下多了四倍，但还只会"一问一答单回合"。

---

## ✅ 打卡：更新你的 Roadmap

回 [README](../README.md#️-学习路线图) 勾选：

- [x] 6.1 工具注册表
- [x] 6.2 三头六臂：多工具智能体
- [x] 6.3 工具也会出错
- [x] 6.4 并行工具调用

---

## 📝 练习题

> 📚 每道题都有参考答案与思路，见[附录 A · 参考答案](appendix-answers.md)。做完再看，别偷看。

1. 给注册表新增一个 `write_note(filename, content)` 工具（真的写文件），注意 description 里写清楚参数含义。然后让它"把今天天气记到 note.txt"——观察它是否组合调用 `get_weather` + `write_note`。
2. 在 `execute()` 里加一行 `print` 记录每次调用的时间戳和耗时，跑一遍 6.2 的四个问题。
3. 【思考】为什么 `execute()` 里 `TypeError`（参数不匹配）要单独捕获成友好提示？直接抛给模型 `TypeError: get_weather() got an unexpected keyword argument 'citys'` 不也一样吗？（提示：哪种表达方式模型更容易读懂并修正？）
4. 【挑战】用 `concurrent.futures.ThreadPoolExecutor` 把 6.4 的 for 循环改成真并行，打印总耗时对比。

下一章：[第 7 章 · 学会思考：ReAct 循环](07-react-loop.md) ⭐ →
