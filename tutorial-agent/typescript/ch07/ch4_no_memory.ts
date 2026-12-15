/** 实验：两次互不相干的调用 · 运行：npx tsx ch4_no_memory.ts */
import { chat, type Msg } from "./llm";

// 第一次调用：告诉模型一个信息
const r1 = await chat([{ role: "user", content: "记住哦，我最喜欢的水果是榴莲。" }]);
console.log("第一次回复：", r1);

// 第二次调用：什么上下文都不带，直接问
const r2: Msg[] = [{ role: "user", content: "我最喜欢的水果是什么？" }];
console.log("第二次回复：", await chat(r2));
