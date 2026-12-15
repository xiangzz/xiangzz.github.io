"""摘要记忆：旧对话压缩成一段摘要，常驻 system"""
from llm import chat

SUMMARY_PROMPT = (
    "请把以下对话压缩成一段不超过 100 字的摘要，"
    "必须保留：用户的身份信息、明确表达的偏好、做过的决定。直接输出摘要。"
)


class SummaryChatSession:
    def __init__(self, system: str, max_history: int = 8):
        self.base_system = system
        self.summary: str | None = None    # 旧对话的精华
        self.history = []
        self.max_history = max_history

    def _maybe_compress(self):
        if len(self.history) < self.max_history:
            return
        old, self.history = self.history, self.history[:2]   # 留最近 2 条
        text = "\n".join(f'{m["role"]}: {m["content"]}' for m in old)
        prompt = [{"role": "user", "content": f"{SUMMARY_PROMPT}\n\n对话：\n{text}"}]
        if self.summary:                                   # 旧摘要也要融入新摘要
            prompt[0]["content"] += f"\n\n之前的摘要：\n{self.summary}"
        self.summary = chat(prompt, temperature=0)
        print(f"  [压缩] {len(old)} 条旧消息 → 摘要：{self.summary}")

    def send(self, text: str) -> str:
        self._maybe_compress()
        self.history.append({"role": "user", "content": text})

        system = self.base_system
        if self.summary:                                   # 摘要以"背景知识"身份常驻
            system += f"\n\n# 早期对话摘要\n{self.summary}"
        messages = [{"role": "system", "content": system}] + self.history

        reply = chat(messages)
        self.history.append({"role": "assistant", "content": reply})
        return reply


session = SummaryChatSession(system="你是贴心的生活助手。", max_history=6)
print(session.send("我叫小明，是名后端程序员，最近在学做饭，无辣不欢。"))
for i in range(2, 8):
    print(session.send(f"随便聊点什么，这是第 {i} 轮。"))
print(session.send("你还记得我是做什么工作的吗？我吃饭口味怎么样？"))
