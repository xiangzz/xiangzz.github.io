/** 短期记忆的死穴：进程退出即清零 · 运行：npx tsx ch8_amnesia.ts */
import { ChatSession } from "./ch4_chat_session";

const session = new ChatSession("你是简洁的助手。");
console.log(await session.send("我叫小明，我最喜欢的编程语言是 Python。"));
console.log(await session.send("我叫什么？")); // 同一进程内：记得
// 原样再运行第二次：进程已重启、内存清零，模型就不记得了
