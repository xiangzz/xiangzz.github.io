/** 翻译助手 v1：系统提示词 + 输出约束 + 流式输出 + 多轮对话 · 运行：npx tsx ch2_translator.ts */
import * as readline from "node:readline/promises";
import { stdin as input, stdout as output } from "node:process";
import { client, MODEL } from "./llm";
import { buildTranslatorSystem } from "./ch2_template";

const SYSTEM = buildTranslatorSystem("日常生活");

console.log("🌐 中英互译助手（输入 q 退出）");
const history: any[] = [{ role: "system", content: SYSTEM }];
const rl = readline.createInterface({ input, output });

while (true) {
  let text: string;
  try {
    text = (await rl.question("\n你 > ")).trim();
  } catch {
    break; // 输入流结束（如管道输入用完），视同退出
  }
  if (["q", "quit", "exit"].includes(text.toLowerCase())) {
    console.log("再见！");
    break;
  }
  if (!text) continue;

  history.push({ role: "user", content: text });

  process.stdout.write("译 > ");
  const stream = await client.chat.completions.create({
    model: MODEL,
    messages: history,
    temperature: 0, // 翻译求准，温度归零
    stream: true,
  });
  let reply = "";
  for await (const chunk of stream) {
    const piece = chunk.choices[0]?.delta?.content;
    if (piece) {
      reply += piece;
      process.stdout.write(piece);
    }
  }
  console.log();

  history.push({ role: "assistant", content: reply });
}
rl.close();
