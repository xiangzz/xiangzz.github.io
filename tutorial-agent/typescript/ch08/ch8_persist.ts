/** 对话持久化：退出前保存，启动时恢复 · 运行：npx tsx ch8_persist.ts */
import * as readline from "node:readline/promises";
import { stdin as input, stdout as output } from "node:process";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { chat, type Msg } from "./llm";

const HISTORY_FILE = "chat_history.json";

export class PersistentChatSession {
  private system: Msg[];
  history: Msg[] = [];

  constructor(system: string | null, private path: string = HISTORY_FILE) {
    this.system = system ? [{ role: "system", content: system }] : [];
    this.load(); // 启动即恢复
  }

  private load() {
    if (existsSync(this.path)) {
      this.history = JSON.parse(readFileSync(this.path, "utf-8"));
      console.log(`  [恢复] 从 ${this.path} 读回 ${this.history.length} 条历史消息`);
    }
  }

  save() {
    writeFileSync(this.path, JSON.stringify(this.history, null, 2), "utf-8");
    console.log(`  [保存] ${this.history.length} 条历史已写入 ${this.path}`);
  }

  async send(text: string): Promise<string> {
    this.history.push({ role: "user", content: text });
    const reply = await chat([...this.system, ...this.history]);
    this.history.push({ role: "assistant", content: reply });
    this.save(); // 每轮都存，崩溃也不丢太多
    return reply;
  }
}

// ---- CLI 试驾（本文件即入口）----
const session = new PersistentChatSession("你是一个简洁的助手。");
console.log("多轮对话（输入 q 退出）。运行两次以上，体验『恢复』效果：");
const rl = readline.createInterface({ input, output });
while (true) {
  let text: string;
  try {
    text = (await rl.question("\n你 > ")).trim();
  } catch {
    break; // 输入流结束（如管道输入用完），视同退出
  }
  if (text.toLowerCase() === "q") break;
  if (text) console.log("AI > ", await session.send(text));
}
rl.close();
