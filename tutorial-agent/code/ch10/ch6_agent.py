"""多工具智能体：注册表 + 对话循环"""
import json
import datetime
import re

from llm import client, MODEL
from ch6_registry import ToolRegistry


# ---------- 工具实现 ----------
def get_weather(city: str) -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33), "广州": ("雷阵雨", 31)}
    weather, temp = fake_db.get(city, ("未知", 25))
    return {"city": city, "weather": weather, "temp": temp}


def calculator(expression: str) -> dict:
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
        raise ValueError("只支持加减乘除和括号")
    return {"result": eval(expression)}


def get_now() -> dict:
    now = datetime.datetime.now()
    return {"date": now.strftime("%Y-%m-%d"), "weekday": "周" + "一二三四五六日"[now.weekday()],
            "time": now.strftime("%H:%M")}


def search_contacts(keyword: str) -> dict:
    contacts = {"小王": "13800000001", "李工": "13800000002", "Alice": "13800000003"}
    hits = {k: v for k, v in contacts.items() if keyword in k}
    return {"matches": hits or "无匹配联系人"}


# ---------- 注册 ----------
registry = ToolRegistry()
registry.register("get_weather", get_weather, "查询指定城市当前的天气和气温",
                  {"type": "object",
                   "properties": {"city": {"type": "string", "description": "城市名"}},
                   "required": ["city"]})
registry.register("calculator", calculator, "精确计算四则运算表达式",
                  {"type": "object",
                   "properties": {"expression": {"type": "string", "description": "算式"}},
                   "required": ["expression"]})
registry.register("get_now", get_now, "获取今天的日期、星期和当前时间",
                  {"type": "object", "properties": {}})
registry.register("search_contacts", search_contacts, "按姓名关键字查找通讯录电话",
                  {"type": "object",
                   "properties": {"keyword": {"type": "string", "description": "姓名或关键字"}},
                   "required": ["keyword"]})


# ---------- 对话循环（第 5 章 run_tool_round 的注册表版） ----------
def chat_with_tools(user_text: str, messages: list | None = None) -> str:
    messages = messages or [
        {"role": "system", "content": "你是一个乐于助人的助手，需要事实信息时使用工具。"}
    ]
    messages.append({"role": "user", "content": user_text})

    resp = client.chat.completions.create(
        model=MODEL, messages=messages, tools=registry.schemas(),
    )
    msg = resp.choices[0].message
    if not msg.tool_calls:
        return msg.content or ""

    messages.append(msg)
    for call in msg.tool_calls:
        print(f"  [调用工具] {call.function.name}({call.function.arguments})")
        result = registry.execute(call.function.name, json.loads(call.function.arguments))
        messages.append({"role": "tool", "tool_call_id": call.id,
                         "content": json.dumps(result, ensure_ascii=False)})

    followup = client.chat.completions.create(
        model=MODEL, messages=messages, tools=registry.schemas(),
    )
    return followup.choices[0].message.content


# ---------- 试驾：四类问题各来一发 ----------
if __name__ == "__main__":
    for q in ["现在几点了？", "上海天气怎么样？", "帮我算一下 (199+201)*36", "李工的电话是多少？"]:
        print(f"问：{q}")
        print(f"答：{chat_with_tools(q)}\n")
