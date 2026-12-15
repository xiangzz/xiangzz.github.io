"""自我纠错演示：工具接连失败，观察模型如何调整"""
import json

from llm import client, MODEL
from ch6_agent import get_weather, calculator
from ch6_registry import ToolRegistry

SUPPORTED_CITIES = {"北京", "上海", "广州"}


def brittle_weather(city: str) -> dict:
    """一个脆弱的天气工具：只支持三个城市，其他一律报错"""
    if city not in SUPPORTED_CITIES:
        raise ConnectionError(f"气象站暂不支持城市：{city}")
    return get_weather(city)


# 用脆弱版替换注册表里的天气工具
brittle_registry = ToolRegistry()
brittle_registry.register("get_weather", brittle_weather,
                          "查询指定城市当前的天气和气温",
                          {"type": "object",
                           "properties": {"city": {"type": "string", "description": "城市名"}},
                           "required": ["city"]})
brittle_registry.register("calculator", calculator,
                          "精确计算四则运算表达式",
                          {"type": "object",
                           "properties": {"expression": {"type": "string", "description": "算式"}},
                           "required": ["expression"]})

SYSTEM = ("你是一个严谨的助手，遇到工具报错时可以调整参数重试或改用其他工具；"
          "如果确实无法完成，向用户如实说明原因。")


def agent_loop(user_text: str, max_rounds: int = 8) -> str:
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": user_text}]
    for round_i in range(1, max_rounds + 1):
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=brittle_registry.schemas())
        msg = resp.choices[0].message
        if not msg.tool_calls:
            print(f"[第{round_i}轮] ✅ 最终答案")
            return msg.content or ""
        messages.append(msg)
        for call in msg.tool_calls:
            result = brittle_registry.execute(call.function.name,
                                              json.loads(call.function.arguments))
            ok = "error" not in result
            print(f"[第{round_i}轮] {'✅' if ok else '❌'} "
                  f"{call.function.name}({call.function.arguments}) -> {result}")
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result, ensure_ascii=False)})
    return "已达最大轮数，停止。"


if __name__ == "__main__":
    print(agent_loop("查一下杭州、苏州现在的气温，帮我算两地温差。"))
