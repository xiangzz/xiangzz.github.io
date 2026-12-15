"""实验：两次互不相干的调用"""
from llm import chat

# 第一次调用：告诉模型一个信息
r1 = chat([{"role": "user", "content": "记住哦，我最喜欢的水果是榴莲。"}])
print("第一次回复：", r1)

# 第二次调用：什么上下文都不带，直接问
r2 = chat([{"role": "user", "content": "我最喜欢的水果是什么？"}])
print("第二次回复：", r2)
