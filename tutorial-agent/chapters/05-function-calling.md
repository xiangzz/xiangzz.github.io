# 第 5 章 · 装上双手：函数调用 ⭐

> **本章目标**：完成全书最重要的一次进化——**函数调用（Function Calling）**。从本章起，模型不再只是"生成文字"，而是能**点菜式地请求调用你写的真实 Python 函数**。文字生成由此变成行动能力，"聊天机器人"从此变成"智能体"。
>
> 前置：已完成[第 4 章](04-conversation-memory.md)。

**本章关卡**：

1. [5.1 动机的诞生：模型自己做不到的事](#关卡-51-动机的诞生模型自己做不到的事)
2. [5.2 第一个工具声明](#关卡-52-第一个工具声明)
3. [5.3 完整回合：调用 → 执行 → 回传](#关卡-53-完整回合调用--执行--回传)
4. [5.4 封装工具回合](#关卡-54-封装工具回合)

---

## 5.0 前四章的铺垫，在这一刻合拢

回忆一下模型天生的两条枷锁（第 1 章）：**它只会接龙**，**它没有状态**。所以：

- 它答不了"北京现在多少度"——训练数据里没有今天的天气；
- 它算不准 `183472 × 928451`——接龙生成的数字只是"看起来像"，不保证对；
- 它改不了你的代码、发不了邮件、查不了数据库——它连你的电脑都摸不到。

而第 3 章我们练的"结构化输出"正好是钥匙：只要模型能稳定输出**机器可读**的请求，我们就可以让这个请求指向**一个真实的函数**，由程序代为执行，再把结果喂回去。

> **函数调用的本质：模型不执行任何东西。它只是"点菜"，后厨是你的代码。**

🖼️ **配图 5-0 · 从大脑到双手**（建议保存为 `images/ch05-00-hands.png`）

这张图要表达：大脑只能"说"，装上机械手之后才能"做"。

```prompt
# img: images/ch05-00-hands.png | 配图 5-0 装上双手
左右对比构图。左侧：一颗藏青色卡通大脑悬浮在半空，两侧只有细小的对话气泡，气泡里是波浪线文字，大脑表情无奈，下方标注"只会说"。右侧：同一颗大脑被安装在一台圆角机器人身体上，身体两侧伸出两条橙色机械手臂，一只手握着扳手，另一只手托着数据卡片，表情自信，下方标注"既能说也能做"。中间一条橙色大箭头从左指向右，箭头上写着"函数调用"。
```

---

## 关卡 5.1 · 动机的诞生：模型自己做不到的事

### 动手：先看看它是怎么失败的

<!-- file: ch5_motivation.py -->
```python
"""亲眼看看模型的『无能时刻』"""
from llm import chat

print("== 问一个需要实时数据的问题 ==")
print(chat([{"role": "user", "content": "北京现在多少度？穿什么合适？"}]))

print("\n== 问一个需要精确计算的问题 ==")
print(chat([{"role": "user", "content": "请精确计算 183472 乘以 928451 等于多少，只给结果。"}]))
```

天气问题：模型要么道歉说无法获取实时信息，要么**一本正经地编一个温度**（幻觉）——后者更危险。

数学问题：拿结果去和计算器对照一下，大概率是错的。模型是拿"数字的样子"在接龙，不是在计算。

### 刚刚发生了什么

结论很清晰：**凡是需要"新知识、精确计算、真实世界动作"的事，都必须交给模型外面的代码去做**。我们要做的，是给模型一个"申请出动外部代码"的通道——函数调用。

---

## 关卡 5.2 · 第一个工具声明

### 概念：用 JSON Schema 写一张"菜单"

调用 API 时多传一个 `tools` 参数，里面列出每个工具的**说明书**：叫什么名字、干什么用、需要什么参数。这份说明书写成 JSON Schema 格式——注意它和第 3 章的 schema 思想一脉相承。

![配图 5-1：工具声明像一张菜单](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch05-01-menu.png/webp)

**`description` 字段极其重要**：模型就是靠读它来决定"什么时候用这个工具、怎么填参数"。写菜单给谁看？给一个看不见你的代码、只读得到文字的大脑看。

🖼️ **配图 5-1 · 工具即菜单**（建议保存为 `images/ch05-01-menu.png`）

这张图要表达：tools 声明像一份菜单，模型读菜单点菜，后厨是你的函数。

```prompt
# img: images/ch05-01-menu.png | 配图 5-1 工具即菜单
画面左侧一张竖直的圆角菜单卡片，顶部标题"工具菜单"，列出两行菜名：橙色图标加"get_weather"、青绿色图标加"calculator"，每个菜名下有两行小字模拟描述文本（用短线段示意）。菜单右侧一个藏青色大脑图标正用一根手指点在"get_weather"上，大脑头顶有一个点菜气泡。画面右侧是后厨区域：一台青绿色小机器里有一个 Python 函数图标（写有"def get_weather"字样），戴着厨师帽。大脑到后厨一条虚线箭头，标注"点单"；后厨到大脑一条实线箭头，托着一盘成品，标注"出菜"。
```

### 动手：声明工具，看模型怎么"点菜"

<!-- file: ch5_declare.py -->
```python
"""第一步：把工具交给模型，观察它的『点单』"""
import json

from llm import client, MODEL

# ① 真正干活的后厨：一个普通 Python 函数（演示用假数据）
def get_weather(city: str, unit: str = "celsius") -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33), "广州": ("雷阵雨", 31)}
    weather, temp = fake_db.get(city, ("未知", 25))
    if unit == "fahrenheit":
        temp = round(temp * 9 / 5 + 32)
    return {"city": city, "weather": weather, "temp": temp, "unit": unit}


# ② 菜单：用 JSON Schema 描述这个函数
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市当前的天气状况和气温",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名，例如：北京"},
                    "unit": {
                        "type": "string",
                        "enum": ["celsius", "fahrenheit"],
                        "description": "温度单位，默认 celsius",
                    },
                },
                "required": ["city"],
            },
        },
    }
]

# ③ 把菜单递给模型
messages = [{"role": "user", "content": "北京今天天气怎么样？适合穿什么？"}]
resp = client.chat.completions.create(model=MODEL, messages=messages, tools=tools)
msg = resp.choices[0].message

print("模型想说的话：", msg.content)            # 大概率是 None：它没聊天，它在点菜！
print("模型想调用的工具：")
for call in msg.tool_calls:
    print("  工具名：", call.function.name)
    print("  参数：", call.function.arguments)   # 注意：这是 JSON 字符串
```

运行预期输出类似：

```text
模型想说的话： None
模型想调用的工具：
  工具名： get_weather
  参数： {"city": "北京"}
```

### 刚刚发生了什么

划重点，这是全书最关键的一次"哦！"：

1. 模型**没有回答问题**，而是返回了一个结构化请求："请帮我执行 `get_weather`，参数是 `{"city": "北京"}`"。
2. `arguments` 是个 **JSON 字符串**，要 `json.loads` 之后才能用——第 3 章练的功夫在这里兑现。
3. 参数填得对不对、单位要不要传，全看模型对菜单（schema + description）的理解。
4. 到此刻为止，**什么都没有真正发生**——函数还没被执行。点菜 ≠ 吃到菜。

---

## 关卡 5.3 · 完整回合：调用 → 执行 → 回传

### 概念：一次工具调用的完整往返

![配图 5-2：工具调用完整回合](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch05-02-roundtrip.png/webp)

完整回合共五步：

```text
① 用户提问
② 模型点菜：返回 tool_calls
③ 程序执行函数，拿到结果
④ 程序把结果以 role="tool" 消息追加进对话，再次请求模型
⑤ 模型看着工具结果，说人话回答用户
```

第 ④ 步的 `role: "tool"` 消息是新增的角色：它代表"工具的观察结果"，必须带上 `tool_call_id` 说明它回应的是哪一张订单。

🖼️ **配图 5-2 · 完整回合时序**（建议保存为 `images/ch05-02-roundtrip.png`）

这张图要表达：用户、模型、函数三者之间一个完整回合的消息往返时序。

```prompt
# img: images/ch05-02-roundtrip.png | 配图 5-2 工具调用完整回合
三个角色纵向排列的时序图：顶部橙色小人图标标"用户"，中间藏青色大脑图标标"模型"，底部青绿色齿轮方块标"函数"。从上到下的横向箭头依次为：用户到模型，标"①提问"；模型到用户方向的短虚线回折，标"②tool_calls 点单"，画一个返回箭头从模型折回自己再指向下方；模型到函数，标"③程序执行函数"，一个程序图标在模型旁代为执行；函数到模型一条粗橙色箭头，标"④结果 role=tool"；模型到用户一条绿色箭头，标"⑤自然语言回答"。每条箭头起点有空心圆点，终点有实心箭头，符合时序图惯例。
```

### 动手：把五步连起来

<!-- file: ch5_roundtrip.py -->
```python
"""完整回合：点菜 → 执行 → 回传 → 人话回答"""
import json

from llm import client, MODEL

def get_weather(city: str, unit: str = "celsius") -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33), "广州": ("雷阵雨", 31)}
    weather, temp = fake_db.get(city, ("未知", 25))
    if unit == "fahrenheit":
        temp = round(temp * 9 / 5 + 32)
    return {"city": city, "weather": weather, "temp": temp, "unit": unit}


tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查询指定城市当前的天气状况和气温",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "城市名，例如：北京"},
            },
            "required": ["city"],
        },
    },
}]

messages = [{"role": "user", "content": "北京今天天气怎么样？适合穿什么？"}]

# ② 模型点菜
resp = client.chat.completions.create(model=MODEL, messages=messages, tools=tools)
msg = resp.choices[0].message
messages.append(msg)                      # ★ 点菜单也要记进对话历史

# ③ 程序执行（后厨开火）
call = msg.tool_calls[0]
args = json.loads(call.function.arguments)
result = get_weather(**args)
print("函数执行结果：", result)

# ④ 回传结果
messages.append({
    "role": "tool",
    "tool_call_id": call.id,
    "content": json.dumps(result, ensure_ascii=False),
})

# ⑤ 模型看结果说人话
final = client.chat.completions.create(model=MODEL, messages=messages, tools=tools)
print("最终回答：", final.choices[0].message.content)
```

预期最终回答类似：

```text
最终回答： 北京今天是晴天，气温 28℃。天气不错，适合穿轻便的衬衫或T恤出门。
```

### 刚刚发生了什么

两个最容易踩的坑：

1. **`messages.append(msg)` 不能省**：必须把模型的"点菜单"记录在案，随后 `role: "tool"` 的回传才有 `tool_call_id` 可以对应，否则 API 直接报 400。
2. **工具结果要序列化成字符串**：`role: "tool"` 消息的 `content` 是文本，所以用 `json.dumps(..., ensure_ascii=False)` 把字典转回文字。

**小实验**：把回传的 `content` 改成假数据 `{"city": "北京", "temp": -10}`，看模型怎么一本正经地基于错误数据回答——这既是乐趣，也是警示：**模型不会质疑工具，工具的可靠性由你的代码负责**（第 6.3、10 章处理）。

---

## 关卡 5.4 · 封装工具回合

### 概念：把五步打包成一个可复用的函数

每写一个智能体就复制一遍五步太蠢了。封装一个 `run_tool_round()`，把"点菜—执行—回传—回答"藏进去。**这个函数就是未来 ReAct 循环的胚胎**。

![配图 5-3：从回合到循环](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch05-03-to-loop.png/webp)

🖼️ **配图 5-3 · 回合的封装**（建议保存为 `images/ch05-03-to-loop.png`）

这张图要表达：五步流程被装进一个黑盒函数，对外只暴露"提问进、回答出"。

```prompt
# img: images/ch05-03-to-loop.png | 配图 5-3 封装工具回合
画面中央一个大的圆角深蓝色盒子，标签"run_tool_round()"，盒子内部用虚线画着首尾相连的五个小节点：提问→点单→执行→回传→回答。盒子左侧橙色用户图标伸入一条标注"问题"的箭头，盒子右侧吐出一条标注"回答"的绿色箭头。盒子下方有一行小字"下一章：把盒子变成循环"。
```

### 动手

<!-- file: ch5_tool_round.py -->
```python
"""封装：run_tool_round —— 可复用的工具回合执行器"""
import json

from llm import client, MODEL


def get_weather(city: str) -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33), "广州": ("雷阵雨", 31)}
    weather, temp = fake_db.get(city, ("未知", 25))
    return {"city": city, "weather": weather, "temp": temp}


def calculator(expression: str) -> dict:
    """只有数字和运算符才放行的简易计算器"""
    import re
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
        return {"error": "只支持加减乘除和括号"}
    return {"result": eval(expression)}   # 教学演示；生产代码请换成 ast 方案


TOOLS = {
    "get_weather": get_weather,
    "calculator": calculator,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市当前的天气状况和气温",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "城市名"}},
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "精确计算四则运算表达式，例如 183472*928451",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string", "description": "算式"}},
                "required": ["expression"],
            },
        },
    },
]


def run_tool_round(messages: list) -> str:
    """执行一轮带工具的对话，返回最终的中文回答。
    模型可能一次点好几道菜（多个 tool_calls），全部执行完再统一回传。
    """
    resp = client.chat.completions.create(
        model=MODEL, messages=messages, tools=TOOL_SCHEMAS,
    )
    msg = resp.choices[0].message

    if not msg.tool_calls:               # 没点菜，直接说的就是答案
        return msg.content or ""

    messages.append(msg)
    for call in msg.tool_calls:
        fn = TOOLS[call.function.name]
        args = json.loads(call.function.arguments)
        result = fn(**args)
        messages.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": json.dumps(result, ensure_ascii=False),
        })

    followup = client.chat.completions.create(
        model=MODEL, messages=messages, tools=TOOL_SCHEMAS,
    )
    return followup.choices[0].message.content


# ---- 试驾 ----
for question in [
    "北京今天适合洗车吗？",
    "请精确计算 183472 乘以 928451",
]:
    messages = [{"role": "user", "content": question}]
    print(f"问：{question}")
    print(f"答：{run_tool_round(messages)}\n")
```

预期输出：

```text
问：北京今天适合洗车吗？
答：北京今天晴，气温28℃，适合洗车，洗后不易落灰。

问：请精确计算 183472 乘以 928451
答：183472 × 928451 = 17,033,662,672（已用计算器精确计算）。
```

### 刚刚发生了什么

对比 5.1 的失败现场：同样两个问题，现在天气来自（假的）气象库，数学来自真计算器。**模型的短板被外包给了代码，模型负责理解与表达，代码负责准确与执行**——这就是智能体的分工哲学。

但 `run_tool_round` 有个天花板：它只跑**一个回合**。如果答案需要"先查北京、再查上海、再比较"连续好几轮工具调用呢？下一关留个悬念——不，留到第 7 章，先把工具本身管理好（第 6 章）。

---

## 本章小结

| 学会了 | 关键点 |
|---|---|
| 为什么需要函数调用 | 实时数据、精确计算、真实动作都超出接龙能力 |
| 工具声明 | JSON Schema 菜单，description 决定模型怎么用 |
| tool_calls | 模型返回"点菜单"而非答案，arguments 需 json.loads |
| 完整回合 | 点菜单记入历史 → 执行 → role=tool 回传 → 再问模型 |
| 封装 | run_tool_round：未来一切智能体循环的胚胎 |

**Agent 进化状态**：🧠🎭📐💾✋ 大脑 + 人格 + 读取格式 + 记忆 + **双手**——文字生成了行动，你已经在写智能体了！

---

## ✅ 打卡：更新你的 Roadmap

回 [README](../README.md#️-学习路线图) 勾选：

- [x] 5.1 动机的诞生：模型自己做不到的事
- [x] 5.2 第一个工具声明
- [x] 5.3 完整回合：调用 → 执行 → 回传
- [x] 5.4 封装工具回合

---

## 📝 练习题

> 📚 每道题都有参考答案与思路，见[附录 A · 参考答案](appendix-answers.md)。做完再看，别偷看。

1. 给 `get_weather` 增加你的家乡城市数据，并用" Fahrenheit 温度"对话测试模型是否会传 `unit` 参数（需要把 `unit` 加回 schema）。
2. 新增一个 `get_now()` 工具返回当前时间（`datetime.now()`），然后问"现在几点了？"——验证模型会点对菜。
3. 故意把 schema 里的 `description` 全部删掉，观察模型点菜的准确率变化，体会描述文字的价值。
4. 【思考】用户问"你好"这种不需要工具的话，模型为什么不点菜？（提示：模型是看着菜单+问题一起决策的。）

下一章：[第 6 章 · 百宝箱：多工具与工具注册表](06-toolbox.md) →
