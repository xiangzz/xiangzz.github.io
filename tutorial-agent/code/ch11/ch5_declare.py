"""第一步：把工具交给模型，观察它的『点单』"""
import json

from llm import client, MODEL

# ① 真正干活的后厨：一个普通 Python 函数（演示用假数据）
def get_weather(city: str, unit: str = "celsius") -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33), "广州": ("雷阵雨", 31)}
    weather, temp = fake_db.get(city, ("未知", 25))
    if unit == "fahrenheit":
        temp = round(temp * 9 / 5 + 32)
    return {"city": city, "weather": weather, "temp": temp, "unit": unit}


# ② 菜单：用 JSON Schema 描述这个函数
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市当前的天气状况和气温",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名，例如：北京"},
                    "unit": {
                        "type": "string",
                        "enum": ["celsius", "fahrenheit"],
                        "description": "温度单位，默认 celsius",
                    },
                },
                "required": ["city"],
            },
        },
    }
]

# ③ 把菜单递给模型
messages = [{"role": "user", "content": "北京今天天气怎么样？适合穿什么？"}]
resp = client.chat.completions.create(model=MODEL, messages=messages, tools=tools)
msg = resp.choices[0].message

print("模型想说的话：", msg.content)            # 大概率是 None：它没聊天，它在点菜！
print("模型想调用的工具：")
for call in msg.tool_calls:
    print("  工具名：", call.function.name)
    print("  参数：", call.function.arguments)   # 注意：这是 JSON 字符串
