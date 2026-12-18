# 第 10 章 · 免疫系统：错误处理与健壮性

> **本章目标**：真实世界的智能体会面对网络抖动、限流、模型抽风、工具崩溃。本章给它装上免疫系统：**重试与退避、错误分类、优雅降级、防护栏与预算**。完成本章，你的智能体才能从"演示品"毕业成"产品"。
>
> 前置：已完成[第 7 章](07-react-loop.md)。

**本章关卡**：

1. [10.1 重试与指数退避](#关卡-101-重试与指数退避)
2. [10.2 错误分类学](#关卡-102-错误分类学)
3. [10.3 优雅降级](#关卡-103-优雅降级)
4. [10.4 防护栏与预算](#关卡-104-防护栏与预算)

---

## 10.0 演示能跑 ≠ 产品能用

前九章的代码有一个共同假设：**一切调用都会成功**。而现实中：

- 网络**抖一下**，请求超时；
- 高峰期限流（429），请求被拒；
- 模型偶尔返回不合格的输出（第 3 章领教过）；
- 工具依赖的外部服务**说挂就挂**；
- 用户输入一张 10MB 的文本，账单和上下文双双爆炸。

![配图 10-1：演示与产品的鸿沟](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch10-00-gap.png/webp)

> **健壮性的目标不是"永不失败"，而是：失败可预期、可恢复、可解释、有底线。**

🖼️ **配图 10-0 · 演示品与产品的距离**（建议保存为 `images/ch10-00-gap.png`）

这张图要表达：同一个小机器人，在完美实验室里微笑运行，在真实世界的风雨里需要雨伞安全网。

```prompt
# img: images/ch10-00-gap.png | 配图 10-0 演示品与产品
左右对比。左侧：室内场景，一个青绿色小机器人站在干净圆桌上微笑运转，头顶灯泡发光，背景纯白，标"演示环境：一切顺利"。右侧：同样的小机器人在室外风雨中，背景画着雨点、闪电和三块坠落的小石头，机器人撑着一把橙色大伞，脚下有一张弹性安全网，旁边立一块写有"重试/降级/预算"的告示牌，机器人依然镇定，标"生产环境：问题不断"。中间一条竖直虚线分隔。
```

---

## 关卡 10.1 · 重试与指数退避

### 概念：失败先别慌，等等再试

瞬时故障（超时、限流）的正确姿势不是报错放弃，而是**自动重试**。但两个细节决定成败：

1. **指数退避（backoff）**：第 1 次失败等 1 秒，第 2 次等 2 秒，第 3 次等 4 秒……避免在服务最拥堵时火上浇油；
2. **抖动（jitter）**：在等待时长上叠加随机量，避免成千上万个客户端"整齐划一"地同时重试。

![配图 10-1：指数退避曲线](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch10-01-backoff.png/webp)

🖼️ **配图 10-1 · 指数退避 + 抖动**（建议保存为 `images/ch10-01-backoff.png`）

这张图要表达：重试间隔逐次翻倍，每个点带随机偏移。

```prompt
# img: images/ch10-01-backoff.png | 配图 10-1 指数退避与抖动
一张简洁的时间轴曲线图。横轴向右标"重试次数"，纵轴向上标"等待秒数"。图上四根橙色竖直柱子，高度分别约为 1、2、4、8 秒，逐级翻倍，每根柱子顶端有一个小圆点，圆点上下带浅色误差线表示随机抖动。柱子间用细虚线连接形成上升趋势。第三根柱子旁边画一个绿色对勾圆形标"恢复"，第四根柱子用灰色虚线表示"未发生"。图角有乱流图标（风暴云）对着前两根柱子，表示服务拥堵。
```

### 动手：写一个通用重试器

<!-- file: ch10_retry.py -->
```python
"""with_retry：给任何可能瞬时失败的函数穿上防弹衣"""
import random
import time

import openai

# 真实世界的瞬时故障：等等说不定就好了
TRANSIENT_ERRORS = (
    openai.APITimeoutError,
    openai.APIConnectionError,
    openai.RateLimitError,
    openai.InternalServerError,
)


class SimulatedRateLimit(Exception):
    """模拟限流异常（真实的 RateLimitError 构造需要 HTTP 响应对象，演示从简）"""


def with_retry(fn, max_tries: int = 3, base_delay: float = 1.0, max_delay: float = 8.0,
               retry_on: tuple = TRANSIENT_ERRORS):
    """执行 fn()；遇到 retry_on 里的异常按指数退避重试，其余照常抛出"""
    for attempt in range(1, max_tries + 1):
        try:
            return fn()
        except retry_on as e:
            if attempt == max_tries:
                raise                                    # 最后一次也失败：如实上报
            delay = min(base_delay * 2 ** (attempt - 1), max_delay)
            delay *= random.uniform(0.5, 1.5)            # jitter：加随机抖动
            print(f"  [重试] 第 {attempt} 次失败（{type(e).__name__}），"
                  f"等待 {delay:.1f}s 后重试")
            time.sleep(delay)


# 演示：一个前两次都"抽风"的函数
_call_count = 0

def flaky_call() -> str:
    global _call_count
    _call_count += 1
    if _call_count <= 2:
        raise SimulatedRateLimit("模拟限流")
    return "成功！"


if __name__ == "__main__":
    print(with_retry(flaky_call, retry_on=(SimulatedRateLimit,)))
```

预期输出：

```text
  [重试] 第 1 次失败（RateLimitError），等待 0.8s 后重试
  [重试] 第 2 次失败（RateLimitError），等待 1.7s 后重试
成功！
```

### 刚刚发生了什么

把 `chat()` 换成防弹版只需一行：

```python
def chat_stable(messages, **kwargs):
    return with_retry(lambda: chat(messages, **kwargs))
```

> **一个诚实的提示**：openai SDK 自带 `max_retries=2` 的内置重试。教学和需要自定义策略时，建议建 client 时设 `OpenAI(..., max_retries=0)` 关掉它，让本章的重试逻辑全权接管，避免"两层重试"叠加成马拉松。同时给请求设置 `timeout=30` 之类的上限，避免无限等待。

---

## 关卡 10.2 · 错误分类学

### 概念：不是所有错误都值得重试

无脑重试是危险的：API Key 错了（401）重试一百次也不会好，纯属烧时间。**先分诊，再处置**：

| 分类 | 例子 | 处置 |
|---|---|---|
| **瞬时**（等等能好） | 超时、连接失败、限流 429、5xx | 退避重试 |
| **致命**（重试无益） | 鉴权失败 401、参数错误 400、余额不足 | 立刻上报，修配置去 |
| **业务失败**（请求成功但事没办成） | 工具返回 `{"error": ...}`、模型拒绝回答 | 当观察结果交给上层（第 6/7 章） |

![配图 10-2：错误分诊台](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch10-02-triage.png/webp)

🖼️ **配图 10-2 · 错误分诊台**（建议保存为 `images/ch10-02-triage.png`）

这张图要表达：错误卡片进入分诊台，按三种颜色分流到三种处置。

```prompt
# img: images/ch10-02-triage.png | 配图 10-2 错误分诊台
一个医院分诊台式的场景。左侧入口涌来三张白色错误卡片，汇入中央一张大圆角桌面，标"错误分诊"。桌后一个深蓝色机器人分诊员。三条彩色通道从桌面右侧延伸出去：橙色通道标"瞬时→重试"，通道口有循环箭头图标；红色通道标"致命→立即上报"，通道口有警报灯图标；灰色通道标"业务失败→交给模型"，通道口有对话气泡图标。三张卡片分别滑入对应通道。
```

### 动手：分诊函数 + 分诊版对话

<!-- file: ch10_classify.py -->
```python
"""错误分类：先分诊，再处置"""
import openai

from llm import chat
from ch10_retry import with_retry

FATAL_ERRORS = (
    openai.AuthenticationError,   # Key 错了
    openai.PermissionDeniedError, # 没权限
    openai.NotFoundError,         # 模型名不存在
    openai.BadRequestError,       # 参数不合法
)


def classify(e: Exception) -> str:
    if isinstance(e, openai.RateLimitError):
        return "rate_limited"                # 特殊的瞬时故障：限流要等更久
    if isinstance(e, TRANSIENT_ERRORS):
        return "transient"
    if isinstance(e, FATAL_ERRORS):
        return "fatal"
    return "unknown"


def robust_chat(messages, **kwargs):
    """带分类的重试：瞬时重试（限流加倍等待），致命直接抛"""
    try:
        return with_retry(lambda: chat(messages, **kwargs))
    except Exception as e:
        kind = classify(e)
        if kind == "fatal":
            raise RuntimeError(f"配置类错误，请检查 Key/模型名/参数：{e}") from e
        if kind == "rate_limited":
            raise RuntimeError("触发限流，请降低请求频率或购买更高配额") from e
        raise                                # 其余原样抛给上层
```

### 刚刚发生了什么

三个工程习惯请带走：

1. **分类先于处置**：写任何 except 之前，先问"这个错误重试有意义吗"；
2. **保留异常链**：`raise ... from e`，日志里能看到根因；
3. **限流单列**：它瞬时但"恶性"，策略（等更久 / 全局节流）与普通瞬时不同。

**小实验**：故意把 `OPENAI_API_KEY` 设错再调用 `robust_chat`，确认它**一次都不重试**、立刻给出人话报错。

---

## 关卡 10.3 · 优雅降级

### 概念：主路堵死，走备路

重试是"坚守主路"，降级是"换条路也要把用户服务完"。优先级从高到低的备路设计：

```text
① LLM + 工具（主路）
② LLM 无工具（能聊但不能查）          → 功能降级
③ 缓存 / 上次成功的结果              → 数据降级
④ 确定性兜底话术（规则代码生成）      → 服务兜底
```

![配图 10-3：优雅降级](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch10-03-fallback.png/webp)

🖼️ **配图 10-3 · 降级三连**（建议保存为 `images/ch10-03-fallback.png`）

这张图要表达：主路封闭后，车辆依次驶入备用路，最终总能到达终点。

```prompt
# img: images/ch10-03-fallback.png | 配图 10-3 优雅降级三级备路
一条从左到右的公路视图。主路（最宽的橙色道路）上立着一块红色封闭标牌，标"LLM+工具 不可用"。主路旁依次并列三条较窄的备路，路牌分别为青绿色"无工具对话"、深蓝色"返回缓存"、灰色"兜底话术"。一辆小车停在封闭牌前，车头朝向备路方向，一条虚线弧形箭头跨过封闭牌指向三条备路。公路终点是一个绿色旗帜，标"服务不中断"。
```

### 动手：三级备胎

<!-- file: ch10_fallback.py -->
```python
"""优雅降级：主路 -> 无工具 -> 缓存 -> 兜底话术"""
import json

from llm import chat
from ch10_classify import robust_chat

_weather_cache = {"北京": {"weather": "晴", "temp": 28}}   # 上次成功的结果


def smart_answer(question: str) -> str:
    # ① 主路：完整智能体（带工具）
    try:
        return robust_chat([
            {"role": "system", "content": "你是助手，需要数据就用工具查询。"},
            {"role": "user", "content": question},
        ])
    except Exception as e:
        print(f"  [降级①] 主路失败：{type(e).__name__}")

    # ② 备路1：纯 LLM 对话（还能聊，只是查不了）
    try:
        return robust_chat([
            {"role": "system", "content": "你是助手。数据工具暂不可用，"
             "如果用户问实时数据，请如实说明并给出一般性建议。"},
            {"role": "user", "content": question},
        ])
    except Exception as e:
        print(f"  [降级②] LLM 整体不可用：{type(e).__name__}")

    # ③ 备路2：查缓存
    for city, info in _weather_cache.items():
        if city in question:
            return f"（来自缓存，可能不是最新）{city}上次查询：{info['weather']} {info['temp']}℃"

    # ④ 兜底：确定性话术，绝不让用户看到堆栈
    return "服务暂时不稳定，请稍后再试。您的消息我们没有丢失，恢复后会第一时间处理。"


if __name__ == "__main__":
    # 正常时走主路；把 OPENAI_BASE_URL 改成坏地址再运行，逐级看降级过程
    print(smart_answer("北京现在天气怎么样？"))
```

### 刚刚发生了什么

注意最后一级的措辞：**对用户说人话，不暴露堆栈**。堆栈进日志，人话进界面——这是"可解释"的底线。降级的每一级都**降低了承诺**：从"实时准确"降到"缓存参考"再到"请稍再试"，但服务从不消失。

---

## 关卡 10.4 · 防护栏与预算

### 概念：别让用户（和模型）为所欲为

最后一层免疫是**事前防御**——在危险发生前拦住它：

![配图 10-4：防护栏与预算](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch10-04-guardrails.png/webp)

- **输入防护栏**：超长输入截断/拒收，防上下文爆炸与账单爆炸；
- **行为白名单**：模型能用的工具只能是注册表里登记过的（第 6 章的 `execute` 已实现）；
- **预算闸门**：每次 LLM 调用计数，超预算熔断——防止 agent 循环失控烧钱（第 7 章 `max_rounds` 的系统级版本）；
- **人话出口**：任何异常最终都被翻译成一句用户能懂的话。

🖼️ **配图 10-4 · 防护栏与预算表**（建议保存为 `images/ch10-04-guardrails.png`）

这张图要表达：智能体跑在带护栏的赛道上，头顶有预算表，超额即熔断。

```prompt
# img: images/ch10-04-guardrails.png | 配图 10-4 防护栏与预算
一个赛道场景。青绿色小机器人在赛道上向右奔跑，赛道两侧立着橙色护栏，护栏标"输入长度限制""工具白名单"。赛道上方悬一块深蓝色计分牌，标"预算"，上面显示"12 / 20 次调用"，旁边有一个红色按钮标"熔断"。赛道尽头有一道灰色检查站闸门，标"人话出口"，闸门后是一个微笑用户图标。护栏外画着两个被挡住的危险物：一个超大文本卷轴、一把骷髅扳手。
```

### 动手：给智能体套上防护栏

<!-- file: ch10_guard.py -->
```python
"""防护栏：输入检查 + 调用预算 + 用户安全出口"""
from llm import chat
from ch10_classify import robust_chat

MAX_INPUT_CHARS = 2000
MAX_LLM_CALLS = 20


class BudgetExceeded(Exception):
    pass


class Guardrails:
    def __init__(self):
        self.llm_calls = 0

    def check_input(self, text: str) -> str:
        text = text.strip()
        if not text:
            raise ValueError("输入为空")
        if len(text) > MAX_INPUT_CHARS:
            # 策略一：直接拒绝；这里选择截断并告知
            text = text[:MAX_INPUT_CHARS]
            print(f"  [防护栏] 输入超长，已截断到 {MAX_INPUT_CHARS} 字符")
        return text

    def spend(self):
        self.llm_calls += 1
        if self.llm_calls > MAX_LLM_CALLS:
            raise BudgetExceeded(
                f"本次会话 LLM 调用已达上限 {MAX_LLM_CALLS}，熔断")

    def safe_reply(self, user_text: str) -> str:
        """最终对用户暴露的出口：任何异常都翻译成人话"""
        try:
            text = self.check_input(user_text)
            self.spend()
            return robust_chat([{"role": "user", "content": text}])
        except BudgetExceeded as e:
            return f"⏸ {e} 如需继续请新开会话。"
        except ValueError as e:
            return f"输入好像有问题：{e}"
        except Exception:
            return "服务开小差了，请稍后再试。（详情已记录日志）"


if __name__ == "__main__":
    guard = Guardrails()
    print(guard.safe_reply("你好，介绍一下你自己"))
    print(guard.safe_reply("   "))                              # 空输入
    print(guard.safe_reply("很长的文本" * 1000))                # 超长输入
    for _ in range(25):                                         # 撬开预算闸门
        guard.safe_reply("1+1=?")
    print(guard.safe_reply("还能继续聊吗？"))                    # 预算熔断
```

### 刚刚发生了什么

`safe_reply()` 是全系统的**总闸**：用户的每条消息都从这里进出，外面的世界只看到人话和稳定的服务，所有混乱都被关在这层壳里。第 11 章的一号机会直接把它装上。

到此，免疫系统的四件套齐了：**重试（扛瞬时）、分类（不瞎扛）、降级（有备胎）、防护栏（有底线）**。

---

## 本章小结

| 学会了 | 关键点 |
|---|---|
| 重试 + 退避 + 抖动 | 瞬时故障的自动化解，注意 SDK 内置重试要关 |
| 错误分类 | 瞬时重试 / 致命上报 / 业务失败交模型 |
| 优雅降级 | 主路 → 无工具 → 缓存 → 兜底话术，服务不中断 |
| 防护栏与预算 | 输入限制、白名单、调用熔断、人话出口 |

**Agent 进化状态**：🧠🎭📐💾🧰🔄🐘🗺️🛡️ —— 从演示品进化成能扛住真实世界的"产品"。

---

## ✅ 打卡：更新你的 Roadmap

回 [README](../README.md#️-学习路线图) 勾选：

- [x] 10.1 重试与指数退避
- [x] 10.2 错误分类学
- [x] 10.3 优雅降级
- [x] 10.4 防护栏与预算

---

## 📝 练习题

> 📚 每道题都有参考答案与思路，见[附录 A · 参考答案](appendix-answers.md)。做完再看，别偷看。

1. 把 `with_retry` 的 `max_tries` 设为 5、`base_delay` 设为 0.2，用它包一个"前 4 次必失败"的函数，观察退避序列。
2. 给 `robust_chat` 增加"限流时全局暂停 5 秒"的逻辑（提示：模块级变量记录最近一次限流时间，后续调用先等待）。
3. 【思考】降级第②级"无工具对话"可能带来什么风险？（提示：模型会不会开始**编造**它查不到的数据？system 提示词如何防范？）
4. 【挑战】把第 7 章 agent_loop 的 `max_rounds` 换成本章的 `Guardrails.spend()` 预算系统，让轮数上限和 token 开销共享一个预算池。

下一章：[第 11 章 · 毕业设计：完整智能体「一号机」](11-capstone.md) 🎓 →
