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
