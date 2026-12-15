/** 亲眼看看模型的『无能时刻』 · 运行：npx tsx ch5_motivation.ts */
import { chat } from "./llm";

console.log("== 问一个需要实时数据的问题 ==");
console.log(await chat([{ role: "user", content: "北京现在多少度？穿什么合适？" }]));

console.log("\n== 问一个需要精确计算的问题 ==");
console.log(await chat([{ role: "user", content: "请精确计算 183472 乘以 928451 等于多少，只给结果。" }]));
