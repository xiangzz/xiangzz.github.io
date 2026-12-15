/** 摘要记忆：旧对话压缩成一段摘要，常驻 system · 运行：npx tsx ch4_summary_memory.ts */
import { chat, isMain, type Msg } from "./llm";

const SUMMARY_PROMPT = (
  "请把以下对话压缩成一段不超过 100 字的摘要，" +
  "必须保留：用户的身份信息、明确表达的偏好、做过的决定。直接输出摘要。"
);

export class SummaryChatSession {
  private summary: string | null = null; // 旧对话的精华
  private history: Msg[] = [];

  constructor(private system: string, private maxHistory = 8) {}

  private async maybeCompress() {
    if (this.history.length < this.maxHistory) return;
    const [kept, old] = [this.history.slice(0, 2), this.history.slice(2)];
    this.history = kept; // 留最近 2 条
    const text = old.map((m) => `${m.role}: ${m.content}`).join("\n");
    let prompt = `${SUMMARY_PROMPT}\n\n对话：\n${text}`;
    if (this.summary) prompt += `\n\n之前的摘要：\n${this.summary}`; // 旧摘要也要融入新摘要
    this.summary = await chat([{ role: "user", content: prompt }], { temperature: 0 });
    console.log(`  [压缩] ${old.length} 条旧消息 → 摘要：${this.summary}`);
  }

  async send(text: string): Promise<string> {
    await this.maybeCompress();
    this.history.push({ role: "user", content: text });

    let system = this.system;
    if (this.summary) system += `\n\n# 早期对话摘要\n${this.summary}`; // 摘要以"背景知识"身份常驻
    const messages: Msg[] = [{ role: "system", content: system }, ...this.history];

    const reply = await chat(messages);
    this.history.push({ role: "assistant", content: reply });
    return reply;
  }
}

if (isMain(import.meta.url)) {
  const session = new SummaryChatSession("你是贴心的生活助手。", 6);
  console.log(await session.send("我叫小明，是名后端程序员，最近在学做饭，无辣不欢。"));
  for (let i = 2; i < 8; i++) console.log(await session.send(`随便聊点什么，这是第 ${i} 轮。`));
  console.log(await session.send("你还记得我是做什么工作的吗？我吃饭口味怎么样？"));
}
