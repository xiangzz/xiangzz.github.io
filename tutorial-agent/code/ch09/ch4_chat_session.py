"""ChatSession：把 messages 列表封装成『会话』"""
from llm import chat


class ChatSession:
    """最小可用的多轮对话器：记忆 = 一个不断追加的列表"""

    def __init__(self, system: str | None = None):
        self.messages = []
        if system:
            self.messages.append({"role": "system", "content": system})

    def send(self, text: str) -> str:
        self.messages.append({"role": "user", "content": text})
        reply = chat(self.messages)
        self.messages.append({"role": "assistant", "content": reply})
        return reply


session = ChatSession(system="你是一个话痨朋友，回复不超过两句话。")

print(session.send("我叫小明，我最喜欢的水果是榴莲。"))
print(session.send("我叫什么？我最喜欢什么水果？"))   # 同一个 session，它记得
