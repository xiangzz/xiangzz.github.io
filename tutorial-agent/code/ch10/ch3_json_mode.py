"""response_format：从机制上保证合法 JSON"""
import json

from llm import chat

messages = [
    # 注意：多数服务商要求提示词里必须出现 "json" 这个词，否则报错
    {"role": "system", "content": (
        "你是信息抽取器，只输出 json 对象。"
        "从句子里抽取人名和城市，格式：{\"name\": \"\", \"city\": \"\"}。"
    )},
    {"role": "user", "content": "小王下周要去上海出差，顺便看望老同学小李。"},
]

raw = chat(messages, temperature=0, response_format={"type": "json_object"})
print("原始输出：", raw)

data = json.loads(raw)   # 现在这一行几乎永远不会炸
print("解析成功：", data)
