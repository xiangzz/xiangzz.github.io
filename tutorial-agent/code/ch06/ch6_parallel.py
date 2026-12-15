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
