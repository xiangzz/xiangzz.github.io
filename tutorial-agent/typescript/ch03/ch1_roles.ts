/** 体验三种角色的作用 · 运行：npx tsx ch1_roles.ts */
import { chat, type Msg } from "./llm";

// 场景 A：只有 user，模型自由发挥
const messagesA: Msg[] = [{ role: "user", content: "今天天气怎么样？" }];
console.log("A（无角色设定）:", await chat(messagesA));

// 场景 B：用 system 给模型一个身份
const messagesB: Msg[] = [
  { role: "system", content: "你是一位说话简短粗犷的海盗船长。" },
  { role: "user", content: "今天天气怎么样？" },
];
console.log("B（system 设定为海盗）:", await chat(messagesB));

// 场景 C：塞入一条 assistant 消息，让模型"顺着"自己说过的话说
const messagesC: Msg[] = [
  { role: "user", content: "我们来玩成语接龙，我先说：一马当先。" },
  { role: "assistant", content: "先发制人。" }, // 假装模型已经接了"先"字
  { role: "user", content: "该你了。" },
];
console.log("C（接龙被操纵）:", await chat(messagesC));
