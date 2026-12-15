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
