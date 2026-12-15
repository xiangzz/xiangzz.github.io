"""滑动窗口：只带最近 N 条消息去请求"""
from llm import chat


def rough_tokens(messages: list) -> int:
    """粗略估算消息占用的 token 数（中文约 1 字 ≈ 1 token，够教学用了）"""
    return sum(len(m["content"]) for m in messages)


class WindowChatSession:
    def __init__(self, system: str | None = None, max_history: int = 6):
        self.system = (
            [{"role": "system", "content": system}] if system else []
        )
        self.history = []          # 只存对话消息，不含 system
        self.max_history = max_history

    def _payload(self) -> list:
        """每次请求真正发出的内容：system 全程保留 + 最近 N 条历史"""
        return self.system + self.history[-self.max_history:]

    def send(self, text: str) -> str:
        self.history.append({"role": "user", "content": text})
        reply = chat(self._payload())
        self.history.append({"role": "assistant", "content": reply})
        return reply


session = WindowChatSession(system="你是简洁的助手。", max_history=4)
for i in range(1, 8):
    reply = session.send(f"这是第 {i} 轮对话，请记住这个数字。")
    print(f"[第{i}轮] 累计历史 {len(session.history)} 条，"
          f"实际发送约 {rough_tokens(session._payload())} 字符")

print("\n现在问它最早的数字：")
print(session.send("我们对话里出现过的最小数字是几？"))
