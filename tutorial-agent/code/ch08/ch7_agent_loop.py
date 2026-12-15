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
