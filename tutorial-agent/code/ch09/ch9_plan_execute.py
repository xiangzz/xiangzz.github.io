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
