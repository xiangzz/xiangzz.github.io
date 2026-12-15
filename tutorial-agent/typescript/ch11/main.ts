/** main.ts —— 一号机运行入口：npx tsx main.ts */
import * as readline from "node:readline/promises";
import { stdin as input, stdout as output } from "node:process";
import { Agent } from "./agent";

const BANNER = `
────────────────────────────────────
  🤖 一号机 · 你的个人智能体（TypeScript 版）
  命令：/tools 看工具  /memory 看记忆
        /reset 重置会话  /quit 退出
────────────────────────────────────`;

async function main() {
  const agent = new Agent();
  console.log(BANNER);
  const rl = readline.createInterface({ input, output });

  while (true) {
    let text: string;
    try {
      text = (await rl.question("\n你 > ")).trim();
    } catch {
      break; // 输入流结束（如管道输入用完），视同退出
    }
    if (!text) continue;
    if (text === "/quit") {
      console.log("一号机：下次见！");
      break;
    } else if (text === "/tools") {
      console.log("我的工具：", agent.registry.names().join(", "));
    } else if (text === "/memory") {
      console.log("我的长期记忆：\n" + agent.memory.recall());
    } else if (text === "/reset") {
      agent.reset();
      console.log("（会话已重置，长期记忆保留）");
    } else {
      console.log("一号机 > ");
      console.log(await agent.chat(text));
    }
  }
  rl.close();
}

main();
