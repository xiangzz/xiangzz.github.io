/** ChatSession：把 messages 列表封装成『会话』 · 运行：npx tsx ch4_chat_session.ts */
import { chat, isMain, type Msg } from "./llm";

/** 最小可用的多轮对话器：记忆 = 一个不断追加的列表 */
export class ChatSession {
  messages: Msg[] = [];

  constructor(system?: string) {
    if (system) this.messages.push({ role: "system", content: system });
  }

  async send(text: string): Promise<string> {
    this.messages.push({ role: "user", content: text });
    const reply = await chat(this.messages);
    this.messages.push({ role: "assistant", content: reply });
    return reply;
  }
}

if (isMain(import.meta.url)) {
  const session = new ChatSession("你是一个话痨朋友，回复不超过两句话。");
  console.log(await session.send("我叫小明，我最喜欢的水果是榴莲。"));
  console.log(await session.send("我叫什么？我最喜欢什么水果？")); // 同一个 session，它记得
}
