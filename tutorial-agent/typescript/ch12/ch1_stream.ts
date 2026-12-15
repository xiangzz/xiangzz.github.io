/** 流式输出：打字机效果 · 运行：npx tsx ch1_stream.ts */
import { client, MODEL } from "./llm";

const stream = await client.chat.completions.create({
  model: MODEL,
  messages: [
    { role: "system", content: "你是一位诗人，回答问题前先写两句相关的诗。" },
    { role: "user", content: "月亮为什么会发光？" },
  ],
  stream: true, // 关键：打开流式开关
});

for await (const chunk of stream) {
  const piece = chunk.choices[0]?.delta?.content; // 每次只到一小片文字，可能为 undefined
  if (piece) process.stdout.write(piece);         // 立刻显示
}
console.log(); // 最后换行
