"""长期记忆：事实卡片 + 自动提取"""
import json
import os
import datetime

from llm import chat

MEMORY_FILE = "memory.json"

EXTRACT_PROMPT = """请从下面的对话中提取值得长期记住的"用户事实"。
只提取：身份信息、个人偏好、重要决定、明显习惯。
不要提取：寒暄、一次性的临时话题、模型自己说的话。
只输出 json 数组，每个元素形如 {{"fact": "一句话事实"}}；没有值得记的就输出 []。
（注意：{{ }} 是给 .format() 用的转义花括号）

对话：
{dialog}"""


class LongTermMemory:
    """事实卡片集：存 JSON 文件，按时间倒序回忆"""

    def __init__(self, path: str = MEMORY_FILE):
        self.path = path
        self.facts = []                   # 每项：{"time": iso字符串, "fact": 事实}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.facts = json.load(f)

    def add(self, fact: str):
        self.facts.append({
            "time": datetime.datetime.now().isoformat(timespec="seconds"),
            "fact": fact,
        })

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.facts, f, ensure_ascii=False, indent=2)

    def recall(self, limit: int = 10) -> str:
        """把最近的事实拼成一段可注入 system 的文字"""
        recent = self.facts[-limit:]
        if not recent:
            return "（暂无历史记忆）"
        return "\n".join(f"- {f['fact']}" for f in recent)


def extract_facts_from(dialog_text: str) -> list:
    """让模型从一段对话里提炼事实（复用第 3 章的结构化输出技巧）"""
    prompt = EXTRACT_PROMPT.format(dialog=dialog_text)
    raw = chat([{"role": "user", "content": prompt}], temperature=0)
    try:
        data = json.loads(raw)
        return [item["fact"] for item in data if isinstance(item, dict) and "fact" in item]
    except json.JSONDecodeError:
        return []                          # 提取失败不致命：宁可少记，不可存脏数据


if __name__ == "__main__":
    dialog = """user: 我叫小明，是个后端程序员。
assistant: 你好小明！
user: 我对香菜过敏，点餐千万别给我放。
assistant: 记下了。
user: 今天天气真不错啊。
assistant: 是呀，适合出门走走。"""

    memory = LongTermMemory()
    for fact in extract_facts_from(dialog):
        memory.add(fact)
        print("  + 记住：", fact)
    memory.save()
    print("\n当前长期记忆内容：")
    print(memory.recall())
