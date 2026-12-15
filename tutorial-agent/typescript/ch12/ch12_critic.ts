/** 多智能体入门：写手和评审协作打磨一段文案 · 运行：npx tsx ch12_critic.ts */
import { chat } from "./llm";

const WRITER = "你是产品文案写手，只输出文案本身，简洁有力，不超过 50 字。";
const CRITIC = (
  "你是毒舌评审。对收到的文案按 吸引力/清晰度/准确度 打分（满分10），" +
  "并给出最多两条修改意见。如果总分不低于 8 分，只回复「通过」。"
);

async function run(agentSystem: string, userText: string): Promise<string> {
  return await chat([
    { role: "system", content: agentSystem },
    { role: "user", content: userText },
  ], { temperature: 0.7 });
}

export async function writerCritic(task: string, maxRounds = 3): Promise<string> {
  let draft = await run(WRITER, task);
  console.log(`📝 初稿：${draft}`);

  for (let round = 1; round <= maxRounds; round++) {
    const review = await run(CRITIC, draft);
    if (review.includes("通过")) {
      console.log(`✅ 第 ${round} 轮评审通过`);
      return draft;
    }
    console.log(`🔍 第 ${round} 轮意见：${review}`);
    draft = await run(WRITER, `原任务：${task}\n你的旧稿：${draft}\n评审意见：${review}\n请修改。`);
  }
  return draft; // 轮数上限：团队也不能无限内卷
}

console.log("\n最终文案：", await writerCritic("为一款 AI 学习 App 写一句广告语"));
