"""main.py —— 一号机运行入口：python main.py"""
from agent import Agent

BANNER = """
────────────────────────────────────
  🤖 一号机 · 你的个人智能体（毕业版）
  命令：/tools 看工具  /memory 看记忆
        /reset 重置会话  /quit 退出
────────────────────────────────────"""


def main():
    agent = Agent()
    print(BANNER)
    while True:
        text = input("\n你 > ").strip()
        if not text:
            continue
        if text == "/quit":
            print("一号机：下次见！")
            break
        elif text == "/tools":
            print("我的工具：", ", ".join(agent.registry.names()))
        elif text == "/memory":
            print("我的长期记忆：\n" + agent.memory.recall())
        elif text == "/reset":
            agent.reset()
            print("（会话已重置，长期记忆保留）")
        else:
            print("一号机 > ")
            print(agent.chat(text))


if __name__ == "__main__":
    main()
