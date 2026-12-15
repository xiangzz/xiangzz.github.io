/** 对比不同温度下的输出 · 运行：npx tsx ch1_temperature.ts */
import { chat, type Msg } from "./llm";

const question: Msg[] = [
  { role: "user", content: "给一款咖啡店的新品起一个有创意的名字。" },
];

console.log("== 温度 0：两次几乎一样 ==");
console.log(await chat(question, { temperature: 0 }));
console.log(await chat(question, { temperature: 0 }));

console.log("\n== 温度 1.5：两次天差地别 ==");
console.log(await chat(question, { temperature: 1.5 }));
console.log(await chat(question, { temperature: 1.5 }));
