"""亲眼看看模型的『无能时刻』"""
from llm import chat

print("== 问一个需要实时数据的问题 ==")
print(chat([{"role": "user", "content": "北京现在多少度？穿什么合适？"}]))

print("\n== 问一个需要精确计算的问题 ==")
print(chat([{"role": "user", "content": "请精确计算 183472 乘以 928451 等于多少，只给结果。"}]))
