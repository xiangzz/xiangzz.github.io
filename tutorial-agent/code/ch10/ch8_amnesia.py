"""短期记忆的死穴：进程退出即清零"""
from ch4_chat_session import ChatSession

session = ChatSession(system="你是简洁的助手。")
print(session.send("我叫小明，我最喜欢的编程语言是 Python。"))
print(session.send("我叫什么？"))          # 同一进程内：记得
