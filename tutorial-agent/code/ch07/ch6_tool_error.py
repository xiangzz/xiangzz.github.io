"""错误处理演示：模型点了不存在的菜 / 参数越界"""
import json

from llm import client, MODEL
from ch6_agent import registry   # 复用第 6.2 注册好的工具箱


def chat_and_show(user_text: str):
    messages = [{"role": "user", "content": user_text}]
    resp = client.chat.completions.create(model=MODEL, messages=messages,
                                          tools=registry.schemas())
    msg = resp.choices[0].message
    if not msg.tool_calls:
        print("答：", msg.content)
        return

    messages.append(msg)
    for call in msg.tool_calls:
        result = registry.execute(call.function.name, json.loads(call.function.arguments))
        print(f"  [点菜] {call.function.name}({call.function.arguments})")
        print(f"  [观察] {result}")
        messages.append({"role": "tool", "tool_call_id": call.id,
                         "content": json.dumps(result, ensure_ascii=False)})

    followup = client.chat.completions.create(model=MODEL, messages=messages,
                                              tools=registry.schemas())
    print("答：", followup.choices[0].message.content)


print("== 场景 1：问一个注册表里没有的能力 ==")
chat_and_show("帮我查一下北京明天的限行尾号")

print("\n== 场景 2：让计算器算一个不合法的表达式 ==")
chat_and_show("用计算器算一下 99999999999999999999999999999999999999999999999999 的 0.5 次方")
