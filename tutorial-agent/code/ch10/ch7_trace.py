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
