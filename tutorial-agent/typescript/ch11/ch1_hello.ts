/** 你的第一个大模型程序 · 运行：npx tsx ch1_hello.ts */
import { chat, type Msg } from "./llm";

const messages: Msg[] = [
  { role: "user", content: "你好！请用一句话介绍你自己。" },
];

const reply = await chat(messages);
console.log(reply);
