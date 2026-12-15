"""完整回合：点菜 → 执行 → 回传 → 人话回答"""
import json

from llm import client, MODEL

def get_weather(city: str, unit: str = "celsius") -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33), "广州": ("雷阵雨", 31)}
    weather, temp = fake_db.get(city, ("未知", 25))
    if unit == "fahrenheit":
        temp = round(temp * 9 / 5 + 32)
    return {"city": city, "weather": weather, "temp": temp, "unit": unit}


tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查询指定城市当前的天气状况和气温",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "城市名，例如：北京"},
            },
            "required": ["city"],
        },
    },
}]

messages = [{"role": "user", "content": "北京今天天气怎么样？适合穿什么？"}]

# ② 模型点菜
resp = client.chat.completions.create(model=MODEL, messages=messages, tools=tools)
msg = resp.choices[0].message
messages.append(msg)                      # ★ 点菜单也要记进对话历史

# ③ 程序执行（后厨开火）
call = msg.tool_calls[0]
args = json.loads(call.function.arguments)
result = get_weather(**args)
print("函数执行结果：", result)

# ④ 回传结果
messages.append({
    "role": "tool",
    "tool_call_id": call.id,
    "content": json.dumps(result, ensure_ascii=False),
})

# ⑤ 模型看结果说人话
final = client.chat.completions.create(model=MODEL, messages=messages, tools=tools)
print("最终回答：", final.choices[0].message.content)
