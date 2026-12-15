"""多智能体入门：写手和评审协作打磨一段文案"""
from llm import chat


def run(agent_system: str, user_text: str) -> str:
    return chat([{"role": "system", "content": agent_system},
                 {"role": "user", "content": user_text}], temperature=0.7)


WRITER = "你是产品文案写手，只输出文案本身，简洁有力，不超过 50 字。"
CRITIC = ("你是毒舌评审。对收到的文案按 吸引力/清晰度/准确度 打分（满分10），"
          "并给出最多两条修改意见。如果总分不低于 8 分，只回复「通过」。")


def writer_critic(task: str, max_rounds: int = 3) -> str:
    draft = run(WRITER, task)
    print(f"📝 初稿：{draft}")

    for round_i in range(1, max_rounds + 1):
        review = run(CRITIC, draft)
        if "通过" in review:
            print(f"✅ 第 {round_i} 轮评审通过")
            return draft
        print(f"🔍 第 {round_i} 轮意见：{review}")
        draft = run(WRITER, f"原任务：{task}\n你的旧稿：{draft}\n评审意见：{review}\n请修改。")

    return draft                         # 轮数上限：团队也不能无限内卷


if __name__ == "__main__":
    print("\n最终文案：", writer_critic("为一款 AI 学习 App 写一句广告语"))
