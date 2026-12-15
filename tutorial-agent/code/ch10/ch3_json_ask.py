"""最朴素的做法：在提示词里求模型输出 JSON"""
import json

from llm import chat

messages = [
    {"role": "system", "content": (
        "你是信息抽取器。从用户给的句子里抽取人名和城市，"
        "严格按此 JSON 格式输出：{\"name\": \"人名\", \"city\": \"城市名\"}。"
        "只输出 JSON，不要任何其他文字。"
    )},
    {"role": "user", "content": "小王下周要去上海出差，顺便看望老同学小李。"},
]

raw = chat(messages, temperature=0)
print("模型原始输出：")
print(raw)
print()

# 尝试解析
try:
    data = json.loads(raw)
    print("解析成功：name =", data["name"], "| city =", data["city"])
except json.JSONDecodeError as e:
    print("解析失败！", e)
