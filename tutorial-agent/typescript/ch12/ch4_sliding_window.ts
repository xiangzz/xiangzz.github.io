/** 滑动窗口：只带最近 N 条消息去请求 · 运行：npx tsx ch4_sliding_window.ts */
import { chat, isMain, type Msg } from "./llm";

/** 粗略估算消息占用的 token 数（中文约 1 字 ≈ 1 token，够教学用了） */
export function roughTokens(messages: Msg[]): number {
  return messages.reduce((sum, m) => sum + (m.content?.length ?? 0), 0);
}

export class WindowChatSession {
  private system: Msg[];
  private history: Msg[] = [];

  constructor(system: string | null, private maxHistory = 6) {
    this.system = system ? [{ role: "system", content: system }] : [];
  }

  /** 每次请求真正发出的内容：system 全程保留 + 最近 N 条历史 */
  private payload(): Msg[] {
    return [...this.system, ...this.history.slice(-this.maxHistory)];
  }

  get historySize(): number { return this.history.length; }
  get payloadChars(): number { return roughTokens(this.payload()); }

  async send(text: string): Promise<string> {
    this.history.push({ role: "user", content: text });
    const reply = await chat(this.payload());
    this.history.push({ role: "assistant", content: reply });
    return reply;
  }
}

if (isMain(import.meta.url)) {
  const session = new WindowChatSession("你是简洁的助手。", 4);
  for (let i = 1; i <= 7; i++) {
    await session.send(`这是第 ${i} 轮对话，请记住这个数字。`);
    console.log(`[第${i}轮] 累计历史 ${session.historySize} 条，实际发送约 ${session.payloadChars} 字符`);
  }

  console.log("\n现在问它最早的数字：");
  console.log(await session.send("我们对话里出现过的最小数字是几？"));
}
