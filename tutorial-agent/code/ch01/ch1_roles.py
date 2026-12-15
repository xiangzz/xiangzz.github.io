"""体验三种角色的作用"""
from llm import chat

# 场景 A：只有 user，模型自由发挥
messages_a = [
    {"role": "user", "content": "今天天气怎么样？"},
]
print("A（无角色设定）:", chat(messages_a))

# 场景 B：用 system 给模型一个身份
messages_b = [
    {"role": "system", "content": "你是一位说话简短粗犷的海盗船长。"},
    {"role": "user", "content": "今天天气怎么样？"},
]
print("B（system 设定为海盗）:", chat(messages_b))

# 场景 C：塞入一条 assistant 消息，让模型"顺着"自己说过的话说
messages_c = [
    {"role": "user", "content": "我们来玩成语接龙，我先说：一马当先。"},
    {"role": "assistant", "content": "先发制人。"},   # 假装模型已经接了"先"字
    {"role": "user", "content": "该你了。"},
]
print("C（接龙被操纵）:", chat(messages_c))
