"""封装：run_tool_round —— 可复用的工具回合执行器"""
import json

from llm import client, MODEL


def get_weather(city: str) -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33), "广州": ("雷阵雨", 31)}
    weather, temp = fake_db.get(city, ("未知", 25))
    return {"city": city, "weather": weather, "temp": temp}


def calculator(expression: str) -> dict:
    """只有数字和运算符才放行的简易计算器"""
    import re
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
        return {"error": "只支持加减乘除和括号"}
    return {"result": eval(expression)}   # 教学演示；生产代码请换成 ast 方案


TOOLS = {
    "get_weather": get_weather,
    "calculator": calculator,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市当前的天气状况和气温",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "城市名"}},
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "精确计算四则运算表达式，例如 183472*928451",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string", "description": "算式"}},
                "required": ["expression"],
            },
        },
    },
]


def run_tool_round(messages: list) -> str:
    """执行一轮带工具的对话，返回最终的中文回答。
    模型可能一次点好几道菜（多个 tool_calls），全部执行完再统一回传。
    """
    resp = client.chat.completions.create(
        model=MODEL, messages=messages, tools=TOOL_SCHEMAS,
    )
    msg = resp.choices[0].message

    if not msg.tool_calls:               # 没点菜，直接说的就是答案
        return msg.content or ""

    messages.append(msg)
    for call in msg.tool_calls:
        fn = TOOLS[call.function.name]
        args = json.loads(call.function.arguments)
        result = fn(**args)
        messages.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": json.dumps(result, ensure_ascii=False),
        })

    followup = client.chat.completions.create(
        model=MODEL, messages=messages, tools=TOOL_SCHEMAS,
    )
    return followup.choices[0].message.content


# ---- 试驾 ----
for question in [
    "北京今天适合洗车吗？",
    "请精确计算 183472 乘以 928451",
]:
    messages = [{"role": "user", "content": question}]
    print(f"问：{question}")
    print(f"答：{run_tool_round(messages)}\n")
