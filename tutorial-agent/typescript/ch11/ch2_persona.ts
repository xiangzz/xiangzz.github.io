/** 有 system 与没有 system 的对照实验 · 运行：npx tsx ch2_persona.ts */
import { chat, type Msg } from "./llm";

const question: Msg[] = [{ role: "user", content: "我怎么才能学好英语？" }];

console.log("== A：裸模型，通才回答 ==");
console.log(await chat(question));

console.log("\n== B：设定为毒舌教练 ==");
console.log(await chat([
  { role: "system", content: "你是一位毒舌但真心的英语私教，说话直接、爱用反问，每次不超过三句话。" },
  ...question,
]));

console.log("\n== C：设定为小学生家教 ==");
console.log(await chat([
  { role: "system", content: "你教的是8岁小学生，只用小学词汇解释，多用比喻，语气温柔鼓励。" },
  ...question,
]));
