"""对话持久化：退出前保存，启动时恢复"""
import json
import os

from llm import chat

HISTORY_FILE = "chat_history.json"


class PersistentChatSession:
    def __init__(self, system: str | None = None, path: str = HISTORY_FILE):
        self.system = [{"role": "system", "content": system}] if system else []
        self.history = []
        self.path = path
        self._load()                      # 启动即恢复

    def _load(self):
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.history = json.load(f)
            print(f"  [恢复] 从 {self.path} 读回 {len(self.history)} 条历史消息")

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)
        print(f"  [保存] {len(self.history)} 条历史已写入 {self.path}")

    def send(self, text: str) -> str:
        self.history.append({"role": "user", "content": text})
        reply = chat(self.system + self.history)
        self.history.append({"role": "assistant", "content": reply})
        self.save()                       # 每轮都存，崩溃也不丢太多
        return reply


if __name__ == "__main__":
    session = PersistentChatSession(system="你是一个简洁的助手。")
    while True:
        text = input("\n你 > ").strip()
        if text.lower() in ("q", "quit"):
            break
        if text:
            print("AI > ", session.send(text))
