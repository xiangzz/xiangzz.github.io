"""对比不同温度下的输出"""
from llm import chat

question = [{"role": "user", "content": "给一款咖啡店的新品起一个有创意的名字。"}]

print("== 温度 0：两次几乎一样 ==")
print(chat(question, temperature=0))
print(chat(question, temperature=0))

print("\n== 温度 1.5：两次天差地别 ==")
print(chat(question, temperature=1.5))
print(chat(question, temperature=1.5))
