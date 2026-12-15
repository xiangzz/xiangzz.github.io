/** 闭环演示：老用户回来时，智能体带着记忆开场 · 运行：npx tsx ch8_remember.ts */
import { existsSync } from "node:fs";
import { chat } from "./llm";
import { LongTermMemory, extractFactsFrom } from "./ch8_fact_extractor";

const BASE_SYSTEM = "你是一个贴心的长期助手。下面是关于用户的长期记忆，可在回复中自然使用。";

function buildSystem(memory: LongTermMemory): string {
  return `${BASE_SYSTEM}\n\n# 关于用户的记忆\n${memory.recall()}`;
}

async function oneSession(userInputs: string[]) {
  const memory = new LongTermMemory();
  const system = buildSystem(memory);

  const greeting = await chat([
    { role: "system", content: system },
    { role: "user", content: "（用一句话和我打个招呼）" },
  ]);
  console.log(`  [开场白] ${greeting}`);

  let dialog = "";
  for (const text of userInputs) {
    const reply = await chat([
      { role: "system", content: system },
      { role: "user", content: text },
    ]);
    console.log(`  你 > ${text}`);
    console.log(`  AI > ${reply}`);
    dialog += `user: ${text}\nassistant: ${reply}\n`;
  }

  const newFacts = await extractFactsFrom(dialog); // 会话结束前提炼新事实
  for (const fact of newFacts) {
    memory.add(fact);
    console.log("  + 新记忆：", fact);
  }
  memory.save();
}

const firstVisit = !existsSync("memory.json");

if (firstVisit) {
  console.log("== 第一次见面 ==");
  await oneSession(["你好，我叫小美，我是个素食主义者，最近在准备马拉松。"]);
} else {
  console.log("== 回访（再运行一次试试）==");
  await oneSession(["还记得我是谁吗？晚饭有什么适合我的推荐？"]);
}
