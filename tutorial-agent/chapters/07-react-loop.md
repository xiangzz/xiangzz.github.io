# 第 7 章 · 学会思考：ReAct 循环 ⭐

> **本章目标**：把第 6 章的"单回合"升级为**循环**——Reason（思考）→ Act（行动）→ Observe（观察）→ 再思考，直到问题解决。这就是 ReAct 模式，LangChain、AutoGPT、你天天用的各家编码智能体，内核都是它。
>
> 前置：已完成[第 6 章](06-toolbox.md)。

**本章关卡**：

1. [7.1 单步工具的天花板](#关卡-71-单步工具的天花板)
2. [7.2 Agent Loop：思考 → 行动 → 观察](#关卡-72-agent-loop思考--行动--观察)
3. [7.3 过程可见化](#关卡-73-过程可见化)
4. [7.4 自我纠错与停止条件](#关卡-74-自我纠错与停止条件)

---

## 7.0 二十个字说完 ReAct

```text
思考 → 行动 → 观察 → 思考 → …… → 最终答案
```

模型先想"我需要什么信息"，决定调用某个工具；程序执行工具，把结果回传；模型看着结果再想"够了吗？还缺什么？"——如此循环，直到它认为可以回答用户。**"推理"和"行动"交替进行，行动的结果反过来滋养推理**——这就是 2022 年论文《ReAct: Synergizing Reasoning and Acting in Language Models》提出的模式，也是现代 Agent 框架的公共底座。

![配图 7-1：ReAct 循环](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch07-01-react-loop.png/webp)

🖼️ **配图 7-1 · ReAct 循环**（建议保存为 `images/ch07-01-react-loop.png`）

这张图要表达：思考、行动、观察三个节点构成环形，循环数轮后输出答案。**这是全书最重要的一张图。**

```prompt
# img: images/ch07-01-react-loop.png | 配图 7-1 ReAct 循环
三个圆角大节点顺时针组成环形：顶部深蓝色节点标"思考 Reason"（内画一个灯泡图标），右下橙色节点标"行动 Act"（内画扳手图标），左下青绿色节点标"观察 Observe"（内画眼睛图标）。粗箭头顺时针连接：思考到行动，标"决定调用工具"；行动到观察，标"得到工具结果"；观察回到思考，标"结合结果继续想"。环形中央一个小圆圈标着"×N"，表示循环多轮。右侧一条绿色箭头从"思考"节点射出，指向一个绿色对话气泡，标"最终答案"。
```

---

## 关卡 7.1 · 单步工具的天花板

### 动手：让第 6 章的智能体做一道"多跳"题

<!-- file: ch7_ceiling.py -->
```python
"""单回合的局限：需要接力的问题"""
from ch6_agent import chat_with_tools

# 这道题需要：查北京 → 查上海 → 比较温差，环环相扣
print(chat_with_tools(
    "我计划明天从北京去上海出差。请先告诉我北京现在的天气（决定我穿什么），"
    "再告诉我上海现在的天气（决定我到那边穿什么），最后对比两地温差给个建议。"
))
```

你会观察到两种可能结局：

- 结局 A：模型一次点两个菜（6.4 的并行），恰好答对——**但这是运气**，它赌的是"两个查询互不依赖"。如果问题是"查完北京天气，再据此推荐穿搭，再去查上海"这种真正依赖前序结果的链条，单回合必败；
- 结局 B：模型在第一轮回答里只处理了一半，剩下的部分被丢弃。

根本原因：`run_tool_round` / `chat_with_tools` 里，工具结果回传后**只再请求了一次**模型，然后强制结束。模型还没想完，戏就散了。

### 刚刚发生了什么

单回合的天花板 = **"观察"之后没有再进入下一轮"思考"**。解法朴素得惊人：把"执行工具 → 回传 → 再请求"放进 `while` 循环，直到模型不再点菜为止。下一关实现它。

---

## 关卡 7.2 · Agent Loop：思考 → 行动 → 观察

### 概念：循环 + 两个出口

```text
while True:
    回复 = 请求模型(全部消息)
    if 回复没有点菜:  出口一：这就是最终答案，return
    执行所有工具，把结果回传
    if 轮数超过上限:  出口二：防止死循环烧钱，强制叫停
```

出口二现在看是保险，7.4 会证明它救命。

### 动手：真正的 Agent Loop

<!-- file: ch7_agent_loop.py -->
```python
"""ReAct Agent Loop：循环直到模型不再点菜"""
import json

from llm import client, MODEL
from ch6_agent import registry

SYSTEM = (
    "你是一个严谨的助手。需要事实、数据或计算时，使用工具逐步获取，"
    "拿到所有需要的信息后再回答用户。不要编造数据。"
)


def agent_loop(user_text: str, max_rounds: int = 8) -> str:
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user_text},
    ]

    for round_i in range(1, max_rounds + 1):
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=registry.schemas(),
        )
        msg = resp.choices[0].message

        # 出口一：模型不点菜了 -> 它认为信息足够，这就是最终答案
        if not msg.tool_calls:
            print(f"[循环结束] 第 {round_i} 轮给出最终答案")
            return msg.content or ""

        # Act & Observe：执行所有点菜，回传观察结果
        messages.append(msg)
        for call in msg.tool_calls:
            result = registry.execute(call.function.name,
                                      json.loads(call.function.arguments))
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result, ensure_ascii=False),
            })

    # 出口二：轮数耗尽，强制叫停
    return f"（已达最大轮数 {max_rounds}，停止执行）目前了解到的情况仅供参考。"


if __name__ == "__main__":
    answer = agent_loop(
        "我下周要去上海出差三天。请告诉我上海现在的天气，"
        "再帮我算一下：如果每天餐饮预算 150 元，三天一共要准备多少餐费？"
        "最后给我一条出行建议。"
    )
    print("\n最终回答：", answer)
```

预期过程（轮数由模型自行决定）：

```text
[循环结束] 第 3 轮给出最终答案

最终回答： 上海目前多云，气温 33℃。三天餐费为 150 × 3 = 450 元。
建议：上海较热，建议携带轻薄透气衣物，注意防晒补水。
```

### 刚刚发生了什么

对比第 6 章的版本，改动其实只有三处：

1. 请求-执行-回传被包进 `for round_i in ...`；
2. 增加出口一：`not msg.tool_calls` 时返回 `msg.content`；
3. 增加出口二：`max_rounds` 上限。

**十几行的循环，就是 ReAct 的全部**。所谓框架，本质上也是这个循环加上周边工程。请合上教程，自己在白纸上默写一遍这个循环——它是全书最值得背下来的代码。

---

## 关卡 7.3 · 过程可见化

### 概念：看不见的思考等于没有思考

智能体循环一旦跑起来，最大的痛点是**黑盒**：它点了什么菜、拿到了什么结果、为什么继续循环？排查错误、评估质量、建立信任，全都需要把过程打印出来。生产系统里这叫**可观测性（observability）**，最朴素的形式就是结构化日志。

![配图 7-2：过程可见化](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch07-02-trace.png/webp)

🖼️ **配图 7-2 · 打开黑盒**（建议保存为 `images/ch07-02-trace.png`）

这张图要表达：循环的每一轮都吐出一条带编号的轨迹记录。

```prompt
# img: images/ch07-02-trace.png | 配图 7-2 智能体过程可见化
画面左侧一个半透明深蓝色圆角盒子，标签"Agent Loop"，盒内隐约可见循环箭头。盒子右侧拖出一张长长的轨迹卡片，卡片上纵向排列四条记录条，每条左侧有小圆标：橙色"第1轮"、青绿色"第2轮"、橙色"第3轮"、绿色"答案"。第一条记录里写着"思考→get_weather(上海)"样式文字，第二条写着"观察→多云 33℃"，第三条写着"思考→calculator(150*3)"，第四条是绿色对勾加"最终回答"。轨迹卡片顶部标题小字"执行轨迹 trace"。
```

### 动手：给循环加上轨迹

<!-- file: ch7_trace.py -->
```python
"""给 agent_loop 加上执行轨迹"""
import json

from llm import client, MODEL
from ch6_agent import registry

SYSTEM = (
    "你是一个严谨的助手。需要事实、数据或计算时，使用工具逐步获取，"
    "拿到所有需要的信息后再回答用户。不要编造数据。"
)


def agent_loop_trace(user_text: str, max_rounds: int = 8, verbose: bool = True) -> str:
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user_text},
    ]
    trace = []                                   # 轨迹：也可以存文件/上报，这里是打印

    for round_i in range(1, max_rounds + 1):
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=registry.schemas(),
        )
        msg = resp.choices[0].message

        if not msg.tool_calls:
            if verbose:
                print(f"│  [第{round_i}轮] ✅ 最终答案")
            trace.append({"round": round_i, "type": "final", "content": msg.content})
            return msg.content or ""

        # Reason：模型决定点什么菜（点菜即思考的产物）
        if verbose:
            print(f"┌─ [第{round_i}轮] 思考 → 决定调用 {len(msg.tool_calls)} 个工具")
        trace.append({"round": round_i, "type": "reason",
                      "calls": [c.function.name for c in msg.tool_calls]})

        messages.append(msg)
        for call in msg.tool_calls:
            result = registry.execute(call.function.name,
                                      json.loads(call.function.arguments))
            if verbose:
                print(f"│   ├─ Act : {call.function.name}({call.function.arguments})")
                print(f"│   └─ Observe: {json.dumps(result, ensure_ascii=False)}")
            trace.append({"round": round_i, "action": call.function.name,
                          "observation": result})
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result, ensure_ascii=False)})

    return "已达最大轮数，停止。"


if __name__ == "__main__":
    answer = agent_loop_trace(
        "先查上海天气。如果气温高于 30 度，帮我算算买 3 杯 15 元的冰饮要多少钱；"
        "否则告诉我一句防晒提醒。"
    )
    print("\n最终回答：", answer)
```

预期输出：

```text
┌─ [第1轮] 思考 → 决定调用 1 个工具
│   ├─ Act : get_weather({"city": "上海"})
│   └─ Observe: {"city": "上海", "weather": "多云", "temp": 33}
┌─ [第2轮] 思考 → 决定调用 1 个工具
│   ├─ Act : calculator({"expression": "15*3"})
│   └─ Observe: {"result": 45}
┌─ [第3轮] ✅ 最终答案

最终回答： 上海现在 33℃，高于 30 度，买 3 杯 15 元的冰饮共需 45 元。
```

### 刚刚发生了什么

注意第 2 轮发生了**条件分支**：模型观察到 33 > 30，于是按你的指令选择了"算冰饮钱"而不是"防晒提醒"。这个判断完全发生在模型的"思考"里——ReAct 循环给了它**边看边想、想完再动**的能力，这是任何单回合都做不到的。

---

## 关卡 7.4 · 自我纠错与停止条件

### 概念：循环的生命力在于"能从错误里爬出来"

第 6 章说过 error as observation。在循环里，它的威力翻倍：**工具报错后，下一轮思考会看到错误，主动换方法**。但硬币的另一面是：模型也可能反复失败、原地打转，所以必须配上**停止条件**（出口二）和**体面的失败话术**。

![配图 7-3：自我纠错](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch07-03-self-heal.png/webp)

🖼️ **配图 7-3 · 从错误中爬出来**（建议保存为 `images/ch07-03-self-heal.png`）

这张图要表达：第一轮行动失败（红叉），观察后换一条路重新行动（绿勾）。

```prompt
# img: images/ch07-03-self-heal.png | 配图 7-3 自我纠错
上下两段流程图。上段：橙色"行动"节点向右伸出箭头撞上一个红色叉号圆形障碍物，标"工具报错"，箭头折返为青绿色"观察"节点，观察节点向上看向旁边的大脑图标，大脑头顶气泡写着"换个方法"。下段：大脑再次发出橙色"行动"节点，这次箭头绕过障碍顺利到达绿色对勾圆形，标"成功"。两段之间有一条小箭头标"重试"。
```

### 动手：制造失败，欣赏爬坑

<!-- file: ch7_self_heal.py -->
```python
"""自我纠错演示：工具接连失败，观察模型如何调整"""
import json

from llm import client, MODEL
from ch6_agent import get_weather, calculator
from ch6_registry import ToolRegistry

SUPPORTED_CITIES = {"北京", "上海", "广州"}


def brittle_weather(city: str) -> dict:
    """一个脆弱的天气工具：只支持三个城市，其他一律报错"""
    if city not in SUPPORTED_CITIES:
        raise ConnectionError(f"气象站暂不支持城市：{city}")
    return get_weather(city)


# 用脆弱版替换注册表里的天气工具
brittle_registry = ToolRegistry()
brittle_registry.register("get_weather", brittle_weather,
                          "查询指定城市当前的天气和气温",
                          {"type": "object",
                           "properties": {"city": {"type": "string", "description": "城市名"}},
                           "required": ["city"]})
brittle_registry.register("calculator", calculator,
                          "精确计算四则运算表达式",
                          {"type": "object",
                           "properties": {"expression": {"type": "string", "description": "算式"}},
                           "required": ["expression"]})

SYSTEM = ("你是一个严谨的助手，遇到工具报错时可以调整参数重试或改用其他工具；"
          "如果确实无法完成，向用户如实说明原因。")


def agent_loop(user_text: str, max_rounds: int = 8) -> str:
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": user_text}]
    for round_i in range(1, max_rounds + 1):
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=brittle_registry.schemas())
        msg = resp.choices[0].message
        if not msg.tool_calls:
            print(f"[第{round_i}轮] ✅ 最终答案")
            return msg.content or ""
        messages.append(msg)
        for call in msg.tool_calls:
            result = brittle_registry.execute(call.function.name,
                                              json.loads(call.function.arguments))
            ok = "error" not in result
            print(f"[第{round_i}轮] {'✅' if ok else '❌'} "
                  f"{call.function.name}({call.function.arguments}) -> {result}")
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result, ensure_ascii=False)})
    return "已达最大轮数，停止。"


if __name__ == "__main__":
    print(agent_loop("查一下杭州、苏州现在的气温，帮我算两地温差。"))
```

预期过程（细节因模型而异，节奏类似）：

```text
[第1轮] ❌ get_weather({"city": "杭州"}) -> {'error': 'ConnectionError: 气象站暂不支持城市：杭州'}
[第1轮] ❌ get_weather({"city": "苏州"}) -> {'error': 'ConnectionError: 气象站暂不支持城市：苏州'}
[第2轮] ❌ get_weather({"city": "浙江省"}) -> {'error': 'ConnectionError: 气象站暂不支持城市：浙江省'}
[第3轮] ✅ 最终答案
```

最终回答大概率是坦白："这几个城市气象站都不支持，我暂时查不到可靠数据，无法给出温差，建议直接告诉我大致气温，我来帮你计算。"——**体面地失败，好过硬编一个温差**。

### 刚刚发生了什么

三个层次的自愈能力在循环里自然涌现：

1. **换参数重试**：报错信息里往往带着"错在哪"，模型读得懂；
2. **换工具/换路径**：一条路走不通就换另一条；
3. **承认失败**：所有路都不通时，如实告知——这需要你在系统提示词里**明确授权它说"我做不到"**。

`max_rounds` 是这一切的保险丝：没有它，第 1、2 层的"重试"可能变成死循环烧钱。

---

## 本章小结

| 学会了 | 关键点 |
|---|---|
| ReAct 模式 | 思考→行动→观察循环，现代 Agent 的公共底座 |
| Agent Loop | while + 两个出口（不再点菜 / 轮数上限） |
| 可观测性 | 每轮打印 Reason/Act/Observe 轨迹 |
| 自我纠错 | error as observation + 换路径 + 授权认输 |
| 停止条件 | max_rounds 保险丝，防死循环烧钱 |

**Agent 进化状态**：🧠🎭📐💾🧰🔄 大脑 + 人格 + 格式 + 记忆 + 工具箱 + **思考循环**——你已经写出了现代智能体的核心引擎。恭喜，最难的一章过去了！

---

## ✅ 打卡：更新你的 Roadmap

回 [README](../README.md#️-学习路线图) 勾选：

- [x] 7.1 单步工具的天花板
- [x] 7.2 Agent Loop：思考 → 行动 → 观察
- [x] 7.3 过程可见化
- [x] 7.4 自我纠错与停止条件

---

## 📝 练习题

> 📚 每道题都有参考答案与思路，见[附录 A · 参考答案](appendix-answers.md)。做完再看，别偷看。

1. 把 `max_rounds` 设为 2，问一个需要 4 步的复杂问题，观察出口二如何触发。然后把话术改得更有用：让它汇报"已完成的步骤 + 卡在哪"。
2. 给脆弱的天气工具加一个"备用数据源"：第一次失败后，模型若重试同一城市，返回备用数据。观察模型要重试几轮。
3. 【思考】为什么把错误信息写进 `content` 就能让模型"读懂"？如果错误信息是英文堆栈，模型的理解会差吗？动手验证。
4. 【挑战】在 7.3 的 trace 基础上，把每轮消耗的 token 数也记录下来（提示：`resp.usage`），算一算一个 5 轮任务的总开销。

下一章：[第 8 章 · 长期记忆：跨会话不遗忘](08-long-term-memory.md) →
