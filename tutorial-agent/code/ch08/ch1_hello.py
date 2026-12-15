"""你的第一个大模型程序"""
from llm import chat

messages = [
    {"role": "user", "content": "你好！请用一句话介绍你自己。"},
]

reply = chat(messages)
print(reply)
