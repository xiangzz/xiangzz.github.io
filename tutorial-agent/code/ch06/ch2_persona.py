"""有 system 与没有 system 的对照实验"""
from llm import chat

question = [{"role": "user", "content": "我怎么才能学好英语？"}]

print("== A：裸模型，通才回答 ==")
print(chat(question))

print("\n== B：设定为毒舌教练 ==")
print(chat([
    {"role": "system", "content": "你是一位毒舌但真心的英语私教，说话直接、爱用反问，每次不超过三句话。"},
    *question,
]))

print("\n== C：设定为小学生家教 ==")
print(chat([
    {"role": "system", "content": "你教的是8岁小学生，只用小学词汇解释，多用比喻，语气温柔鼓励。"},
    *question,
]))
