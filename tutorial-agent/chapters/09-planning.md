# 第 9 章 · 谋定而后动：规划

> **本章目标**：ReAct 循环是"走一步看一步"，遇到大任务容易迷路。本章引入**规划（Planning）**：先把任务拆解成步骤清单（Plan），再逐步执行（Execute），失败就重规划（Re-plan），最后介绍多方案择优的**思维树**入门。
>
> 前置：已完成[第 7 章](07-react-loop.md)。

**本章关卡**：

1. [9.1 ReAct 的迷失时刻](#关卡-91-react-的迷失时刻)
2. [9.2 先计划后执行](#关卡-92-先计划后执行)
3. [9.3 计划失败就重新规划](#关卡-93-计划失败就重新规划)
4. [9.4 进阶：多方案择优（思维树入门）](#关卡-94-进阶多方案择优思维树入门)

---

## 9.0 从"走一步看一步"到"先看地图"

ReAct 循环很强，但它的策略是**贪心**的：每一步只选当下看起来最优的动作。任务一大（"帮我调研三个城市、对比成本、出一份出行方案"），贪心策略的毛病就暴露了：**绕远路、重复劳动、做着做着忘了总目标**。

解法和人类一样：**先列 todo 清单，再逐项打勾**。

```text
Plan-and-Execute 模式：
① 规划器（模型）：把任务拆解成有限的、有序的步骤
② 执行器（模型+工具）：逐步执行每一步
③ 重规划器：某步失败时，修改剩余计划
```

> 实战经验：很多模型（GLM、DeepSeek 等）会把 JSON 包进 \`\`\`json 围栏里输出，所以第 9 章起所有 `json.loads` 前都先剥围栏——第 3 章说过，永远不要信任模型的原始输出。

![配图 9-1：先看地图再上路](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch09-01-map.png/webp)

🖼️ **配图 9-1 · 规划是先看地图**（建议保存为 `images/ch09-01-map.png`）

这张图要表达：ReAct 是在迷宫里摸索，Plan-and-Execute 是先看全图再走。

```prompt
# img: images/ch09-01-map.png | 配图 9-1 从摸索到看地图
左右对比。左侧：一个小的橙色圆点角色在灰色迷宫里探索，身后留下蜿蜒曲折的虚线脚印，多处碰壁画着小叉，头顶问号气泡，标"ReAct：走一步看一步"。右侧：同一角色站在一张立起的地图卡片前，地图上从起点到终点有一条清晰的橙色粗路线，路线上有三个圆点停靠站分别标"1""2""3"，角色头上是灯泡气泡，标"Plan-and-Execute：先看全图"。中间一条大箭头从左指向右。
```

---

## 关卡 9.1 · ReAct 的迷失时刻

### 动手：喂给它一个"大"任务

<!-- file: ch9_lost.py -->
```python
"""观察纯 ReAct 处理大任务时的混乱（配合 7.3 的轨迹打印观看）"""
from ch7_trace import agent_loop_trace

agent_loop_trace(
    "帮我筹备周五的团建：查一下上海当天的天气决定室内还是室外，"
    "按 12 个人、人均预算 100 元算总预算，最后给我一份带时间安排的方案。"
    "注意：如果下雨就改成室内剧本杀，预算要重新按人均 150 算。"
)
```

观察轨迹你会发现典型的"迷失"症状（因模型而异）：

- **顺序错乱**：先算了预算，之后才发现要按下雨与否换人均标准，返工重算；
- **目标漂移**：聊着聊着忘了"周五""12 个人"这些前置条件；
- **多余的徘徊**：调了一堆不需要的工具，轨迹越滚越长。

### 刚刚发生了什么

不是模型笨，是**策略错了**。这类任务有明确的依赖结构（天气 → 场地 → 人均标准 → 预算 → 方案），适合**先拆解成 DAG 再执行**。下一关动手实现。

---

## 关卡 9.2 · 先计划后执行

### 概念：规划器、执行器、合成器

Plan-and-Execute 用三次角色分工完成任务，注意**它们其实都是同一个模型**，只是提示词不同：

![配图 9-2：Plan-and-Execute 流程](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch09-02-plan-execute.png/webp)

```text
① 规划器 Planner：  任务 → JSON 步骤清单（第 3 章技术）
② 执行器 Executor： 每个步骤 → 用 agent_loop 带工具执行
③ 合成器 Synthesizer：各步结果 → 最终答复
```

**规划的输出必须是结构化的**（步骤编号、内容、依赖），这样程序才能逐步调度——第 3 章的功夫第三次兑现。

🖼️ **配图 9-2 · 规划-执行-合成**（建议保存为 `images/ch09-02-plan-execute.png`）

这张图要表达：一个任务被拆成清单，清单逐项执行，最后合成结果。

```prompt
# img: images/ch09-02-plan-execute.png | 配图 9-2 Plan-and-Execute 流程
三个纵向阶段。顶部：橙色大脑图标标"规划器"，下方输出一张白色清单卡片，四个条目各带方形勾选框，编号 1-4。中部：青绿色齿轮图标标"执行器"，清单 1、2 两项的勾选框已画勾，旁边各连出一个小工具图标（温度计、计算器）。底部：深蓝色大脑图标标"合成器"，接收从两个已完成条目汇下的绿色箭头，输出一个完整文档卡片标"最终方案"。三个阶段之间用向下箭头串联。
```

### 动手：实现 Plan-and-Execute

<!-- file: ch9_plan_execute.py -->
```python
"""Plan-and-Execute：规划 → 逐步执行 → 合成"""
import json

from llm import chat, client, MODEL
from ch7_trace import agent_loop_trace

PLANNER_PROMPT = """你是任务规划器。把用户的任务拆解成不超过 5 个步骤。
只输出 json 对象，格式：
{"steps": [{"id": 1, "goal": "这一步要达成什么（一句话）"}]}
要求：
1. 步骤之间体现正确的依赖顺序；
2. 每一步要具体到"可以直接交给一个助手去办"；
3. 不要把任务笼统地只拆成 1 步。"""

SYNTHESIZER_PROMPT = """你是报告撰写人。下面是每个步骤的执行结果，
请综合它们回答用户的原始任务，直接输出最终答复。"""


FENCE = chr(96) * 3  # 三个反引号：Markdown 代码围栏的标记


def strip_json_fences(text: str) -> str:
    """剥掉模型可能自作主张加上的 Markdown 代码围栏（第 3 章的教训）"""
    text = text.strip()
    if text.startswith(FENCE):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        end = text.rfind(FENCE)
        if end != -1:
            text = text[:end]
    return text.strip()


def make_plan(task: str) -> list:
    raw = chat([
        {"role": "system", "content": PLANNER_PROMPT},
        {"role": "user", "content": task},
    ], temperature=0)
    plan = json.loads(strip_json_fences(raw))
    assert plan.get("steps"), "规划失败：没有步骤"
    return plan["steps"]


def plan_and_execute(task: str, max_rounds_per_step: int = 5) -> str:
    steps = make_plan(task)
    print(f"📋 计划共 {len(steps)} 步：")
    for s in steps:
        print(f"   {s['id']}. {s['goal']}")

    results = []
    for s in steps:
        print(f"\n▶ 执行第 {s['id']} 步：{s['goal']}")
        outcome = agent_loop_trace(s["goal"], max_rounds=max_rounds_per_step,
                                   verbose=False)
        results.append(f"步骤{s['id']}（{s['goal']}）的结果：{outcome}")
        print(f"✅ 第 {s['id']} 步完成")

    synthesis = chat([
        {"role": "system", "content": SYNTHESIZER_PROMPT},
        {"role": "user", "content": f"原始任务：{task}\n\n" + "\n\n".join(results)},
    ], temperature=0)
    return synthesis


if __name__ == "__main__":
    answer = plan_and_execute(
        "帮我筹备周五的团建：查上海现在的天气决定室内还是室外，"
        "按 12 个人算总预算（室外人均 100 元，室内人均 150 元），"
        "最后给一份带时间安排的方案。"
    )
    print("\n========== 最终方案 ==========")
    print(answer)
```

### 刚刚发生了什么

对比 9.1 的轨迹：现在**顺序由清单保证**，执行器每一步只专心一件小事，上下文里没有整个大任务的噪音——**步子小，所以不容易错**。这就是 Plan-and-Execute 的两个红利：顺序正确 + 步骤专注。

> `agent_loop_trace(verbose=False)` 里我们已经把 7.3 的轨迹做成了参数——可观测性设计在第 9 章立刻还了债。

---

## 关卡 9.3 · 计划失败就重新规划

### 概念：计划赶不上变化，就改计划

真实世界里步骤会失败：工具查不到、前提变了。两条应对路线：

- **步内自愈**（第 7 章已实现）：小失败执行器自己重试；
- **重规划**（本关）：步骤**结构性失败**时，把"原计划 + 已完成的结果 + 失败原因"交回规划器，生成剩余的新计划。

![配图 9-3：重规划](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch09-03-replan.png/webp)

🖼️ **配图 9-3 · 重规划闭环**（建议保存为 `images/ch09-03-replan.png`）

这张图要表达：执行失败的信息回流到规划器，剩余计划被改写。

```prompt
# img: images/ch09-03-replan.png | 配图 9-3 失败触发重规划
环形流程图。顶部橙色大脑图标标"规划器"，输出一张四条目清单卡片向右流到青绿色齿轮"执行器"。执行器下方有一个红色叉号节点标"第3步失败"，一条红色粗箭头从叉号绕外侧回流到规划器，箭身上挂着一张"失败原因"便签卡片。规划器旁画一张新的清单卡片，第 3 条目被虚线框圈出并标注"已改写"，一条绿色小箭头指回执行器继续。中央标小字"计划是活的"。
```

### 动手：给执行循环加上"改计划"逃生门

<!-- file: ch9_replan.py -->
```python
"""重规划：步骤失败时，让规划器改写剩余计划"""
import json

from llm import chat
from ch7_trace import agent_loop_trace
from ch9_plan_execute import make_plan, strip_json_fences, SYNTHESIZER_PROMPT

REPLAN_PROMPT = """你是任务规划器。原计划的部分步骤失败了。
请根据：原计划、已完成步骤的结果、失败步骤的原因，重新规划【剩余】步骤。
只输出 json：{"steps": [{"id": 1, "goal": "..."}]}，id 从 1 重新编号，
已完成且不受影响的步骤不要重复安排。"""


def plan_and_execute_with_replan(task: str) -> str:
    steps = make_plan(task)
    done_results = []

    while steps:
        step, steps = steps[0], steps[1:]
        print(f"\n▶ 执行：{step['goal']}")
        outcome = agent_loop_trace(step["goal"], max_rounds=5, verbose=False)

        failed = ("无法" in outcome) or ("已达最大轮数" in outcome)
        if not failed:
            done_results.append(f"步骤（{step['goal']}）结果：{outcome}")
            continue

        # —— 失败：交回规划器改写剩余计划 ——
        print(f"❌ 步骤失败，触发重规划……")
        replan_input = (
            f"原任务：{task}\n"
            f"原剩余计划：{json.dumps(steps, ensure_ascii=False)}\n"
            f"已完成：{json.dumps(done_results, ensure_ascii=False)}\n"
            f"失败步骤：{step['goal']}\n失败详情：{outcome}"
        )
        new_steps = json.loads(strip_json_fences(chat([
            {"role": "system", "content": REPLAN_PROMPT},
            {"role": "user", "content": replan_input},
        ], temperature=0)))["steps"]
        print(f"📋 新的剩余计划（{len(new_steps)} 步）：")
        for s in new_steps:
            print(f"   {s['id']}. {s['goal']}")
        steps = new_steps

    return chat([
        {"role": "system", "content": SYNTHESIZER_PROMPT},
        {"role": "user", "content": f"原始任务：{task}\n\n" + "\n\n".join(done_results)},
    ], temperature=0)


if __name__ == "__main__":
    print(plan_and_execute_with_replan(
        "查一下广州和深圳现在的天气并给出温差。"
        "注意：如果你所在的气象数据源不支持某个城市，就只报告查到的城市并说明原因。"
    ))
```

### 刚刚发生了什么

判断"失败"这里用了朴素的关键词（`无法`/`已达最大轮数`）。真实系统里应该让 `agent_loop` 返回结构化的 `(status, outcome)`——你可以现在就去改成返回 `(ok: bool, text)`，这是很好的重构练习。

**重规划的本质**：规划不是一次性的静态产物，而是**随执行反馈不断修订的动态文档**。和第 3 章的"校验修复循环"、第 7 章的"自我纠错"合起来看——**整个智能体就是一堆大小不一的反馈循环嵌套而成**。

---

## 关卡 9.4 · 进阶：多方案择优（思维树入门）

### 概念：一个计划不好，就生成好几个

前两关永远只生成**一条**计划。但规划质量波动很大。**思维树（Tree of Thought, ToT）**的思路：让模型生成多个候选方案，**用明确的标准给每个方案打分，选最优执行**；执行中途还能剪掉劣质分支。

![配图 9-4：思维树](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch09-04-tot.png/webp)

🖼️ **配图 9-4 · 思维树：分叉与择优**（建议保存为 `images/ch09-04-tot.png`）

这张图要表达：一个问题分出三个候选方案分支，其中两条被剪掉，最优一条通向结果。

```prompt
# img: images/ch09-04-tot.png | 配图 9-4 思维树择优
画面左侧一个深蓝色问题节点，向右分叉出三条橙色树枝，各自连到一张方案卡片，卡片分别标"方案 A""方案 B""方案 C"，每张卡片下方有三颗星形评分图标（A 三颗全亮，B 两颗，C 一颗）。方案 B 和方案 C 的树枝末端画着剪刀图标和灰色虚线，表示被剪枝。方案 A 的树枝以绿色实线延伸到右侧一个绿色对勾节点，标"执行最优分支"。整体是清晰的树状分叉布局。
```

### 动手：三选一再执行

<!-- file: ch9_tot.py -->
```python
"""思维树入门：生成多个计划，打分择优"""
import json

from llm import chat
from ch7_trace import agent_loop_trace
from ch9_plan_execute import strip_json_fences, SYNTHESIZER_PROMPT

GEN_PLANS_PROMPT = """你是任务规划专家。对同一任务给出 3 个差异明显的执行方案：
一个稳健保守、一个高效精简、一个创意备选。
只输出 json 数组：
[{"name": "方案A-稳健", "idea": "思路一句话", "steps": [{"id": 1, "goal": "..."}]}]"""

JUDGE_PROMPT = """你是方案评审。对下列多个方案评分，标准：
1. 步骤是否能覆盖任务的全部要求（40 分）
2. 依赖顺序是否正确、步骤是否可执行（40 分）
3. 是否精简、没有多余步骤（20 分）
只输出 json：{"best": "方案名字", "scores": [{"name": "...", "score": 数字, "reason": "一句话"}]}"""


def plan_with_tot(task: str, k: int = 3) -> str:
    plans = json.loads(strip_json_fences(chat([
        {"role": "system", "content": GEN_PLANS_PROMPT},
        {"role": "user", "content": task},
    ], temperature=0.7)))                    # 生成方案要发散：温度调高！

    verdict = json.loads(strip_json_fences(chat([
        {"role": "system", "content": JUDGE_PROMPT},
        {"role": "user", "content": f"任务：{task}\n\n候选方案：\n"
         + json.dumps(plans, ensure_ascii=False, indent=2)},
    ], temperature=0)))                      # 评审要稳：温度归零

    print("评审结果：")
    for s in verdict["scores"]:
        print(f"   {s['name']}：{s['score']} 分（{s['reason']}）")
    best = next(p for p in plans if p["name"] == verdict["best"])
    print(f"🏆 胜出：{best['name']}（{best['idea']}）")

    results = []
    for s in best["steps"]:
        outcome = agent_loop_trace(s["goal"], max_rounds=5, verbose=False)
        results.append(f"步骤（{s['goal']}）结果：{outcome}")
    return chat([
        {"role": "system", "content": SYNTHESIZER_PROMPT},
        {"role": "user", "content": f"原始任务：{task}\n\n" + "\n\n".join(results)},
    ], temperature=0)


if __name__ == "__main__":
    print(plan_with_tot(
        "为 10 人技术团队组织一次周五下午的团队活动，"
        "要求：查一下北京现在的天气，据此选择室内或室外方案，并给出人均 80 元内的预算表。"
    ))
```

### 刚刚发生了什么

三个值得咀嚼的点：

1. **温度的战术运用**：生成方案用高温度求发散（1.2 节的旋钮这里派上大用场），评审用低温度求稳定；
2. **评审标准显式化**：把"什么是好计划"写成可打分的细则，而不是靠模型拍脑袋——打分也可以用纯代码算（如步骤数、是否覆盖关键词），更稳定；
3. **这就是 ToT 的骨架**：生成多分支 → 评估 → 剪枝 → 深入最优分支。完整的 ToT 还支持"中途回溯换分支"，原理相同，篇幅所限留给练习。

---

## 本章小结

| 学会了 | 关键点 |
|---|---|
| ReAct 的局限 | 贪心走步，大任务绕路、漂移、返工 |
| Plan-and-Execute | 规划器（JSON 清单）→ 执行器（逐项 agent_loop）→ 合成器 |
| 重规划 | 失败信息回流规划器，剩余计划动态改写 |
| 思维树入门 | 多方案 + 显式评分 + 择优执行 |
| 温度战术 | 发散用高温，评审用低温 |

**Agent 进化状态**：🧠🎭📐💾🧰🔄🐘🗺️ 大脑 + 人格 + 格式 + 记忆 + 工具箱 + 循环 + 长期记忆 + **规划**——它现在会自己画地图了。

---

## ✅ 打卡：更新你的 Roadmap

回 [README](../README.md#️-学习路线图) 勾选：

- [x] 9.1 ReAct 的迷失时刻
- [x] 9.2 先计划后执行
- [x] 9.3 计划失败就重新规划
- [x] 9.4 进阶：多方案择优（思维树入门）

---

## 📝 练习题

> 📚 每道题都有参考答案与思路，见[附录 A · 参考答案](appendix-answers.md)。做完再看，别偷看。

1. 给 `make_plan()` 补上第 3 章的"校验 + 修复循环"（步骤必须有 `id` 和 `goal`、id 必须递增），让规划更抗压。
2. 在 `plan_and_execute_with_replan` 里限制"最多重规划 2 次"，超出就带病收尾并如实告知。防止重规划死循环。
3. 【思考】什么样的任务适合纯 ReAct、什么样的适合 Plan-and-Execute？写两条判断标准，并各举一个例子。
4. 【挑战】给 ToT 加"中途剪枝"：执行到第 2 步时让评审模型检查中间结果，若判劣则切换到次优方案继续。

下一章：[第 10 章 · 免疫系统：错误处理与健壮性](10-robustness.md) →
