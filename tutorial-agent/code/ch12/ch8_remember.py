"""闭环演示：老用户回来时，智能体带着记忆开场"""
import json

from llm import chat
from ch8_fact_extractor import LongTermMemory, extract_facts_from

BASE_SYSTEM = "你是一个贴心的长期助手。下面是关于用户的长期记忆，可在回复中自然使用。"


def build_system(memory: LongTermMemory) -> str:
    return f"{BASE_SYSTEM}\n\n# 关于用户的记忆\n{memory.recall()}"


def one_session(user_inputs: list):
    memory = LongTermMemory()
    system = build_system(memory)

    greeting = chat([
        {"role": "system", "content": system},
        {"role": "user", "content": "（用一句话和我打个招呼）"},
    ])
    print(f"  [开场白] {greeting}")

    dialog = ""
    for text in user_inputs:
        reply = chat([{"role": "system", "content": system},
                      {"role": "user", "content": text}])
        print(f"  你 > {text}")
        print(f"  AI > {reply}")
        dialog += f"user: {text}\nassistant: {reply}\n"

    new_facts = extract_facts_from(dialog)      # 会话结束前提炼新事实
    for fact in new_facts:
        memory.add(fact)
        print("  + 新记忆：", fact)
    memory.save()


if __name__ == "__main__":
    import os
    first_visit = not os.path.exists("memory.json")

    if first_visit:
        print("== 第一次见面 ==")
        one_session([
            "你好，我叫小美，我是个素食主义者，最近在准备马拉松。",
        ])
    else:
        print("== 回访（第三次运行试试）==")
        one_session([
            "还记得我是谁吗？晚饭有什么适合我的推荐？",
        ])
