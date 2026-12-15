"""memory.py —— 一号机的记忆：短期会话（窗口）+ 长期事实（磁盘）（源自第 4、8 章）"""
import datetime
import json
import os

from llm import chat

FACTS_FILE = "xiaozhi_memory.json"

EXTRACT_PROMPT = """从对话中提取值得长期记住的用户事实（身份/偏好/决定/习惯）。
忽略寒暄与过程性内容。只输出 json 数组：[{{"fact": "一句话"}}]，没有则输出 []。
（注意：{{ }} 是给 .format() 用的转义花括号）

对话：
{dialog}"""


def message_to_dict(msg) -> dict:
    """把 SDK 返回的 assistant 消息转成纯净 dict（含点菜单 tool_calls）"""
    d = {"role": msg.role, "content": msg.content}
    if msg.tool_calls:
        d["tool_calls"] = [
            {"id": c.id, "type": "function",
             "function": {"name": c.function.name, "arguments": c.function.arguments}}
            for c in msg.tool_calls
        ]
    return d


class Conversation:
    """短期记忆：滑动窗口。只在 user 消息前裁剪，保证 tool 配对完整。"""

    def __init__(self, system: str, max_history: int = 16):
        self.system = {"role": "system", "content": system}
        self.history = []
        self.max_history = max_history

    @property
    def messages(self) -> list:
        return [self.system] + self.history

    def add_user(self, text: str):
        self._trim()
        self.history.append({"role": "user", "content": text})

    def add_assistant_text(self, text: str):
        self.history.append({"role": "assistant", "content": text})

    def add_assistant_msg(self, msg):
        self.history.append(message_to_dict(msg))

    def add_tool(self, call_id: str, content: str):
        self.history.append({"role": "tool", "tool_call_id": call_id, "content": content})

    def _trim(self):
        while len(self.history) >= self.max_history:
            # 从下标 1 起找第二条 user 消息，把它之前的整段裁掉（保证 tool 配对完整，
            # 且每轮至少裁掉 1 条，不会死循环）
            for i in range(1, len(self.history)):
                if self.history[i]["role"] == "user":
                    self.history = self.history[i:]
                    break
            else:
                return


class LongTermMemory:
    """长期记忆：事实卡片，存 JSON 文件"""

    def __init__(self, path: str = FACTS_FILE):
        self.path = path
        self.facts = []
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.facts = json.load(f)

    def add(self, fact: str):
        if fact and fact not in {f["fact"] for f in self.facts}:   # 简单去重
            self.facts.append({
                "time": datetime.datetime.now().isoformat(timespec="seconds"),
                "fact": fact,
            })

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.facts, f, ensure_ascii=False, indent=2)

    def recall(self, limit: int = 10) -> str:
        recent = self.facts[-limit:]
        return "\n".join(f"- {f['fact']}" for f in recent) or "（暂无记忆）"


def extract_facts_from(dialog: str) -> list:
    """让模型提炼事实；失败不致命，宁可少记不可存脏数据"""
    raw = chat([{"role": "user",
                 "content": EXTRACT_PROMPT.format(dialog=dialog)}], temperature=0)
    try:
        return [x["fact"] for x in json.loads(raw)
                if isinstance(x, dict) and x.get("fact")]
    except json.JSONDecodeError:
        return []
