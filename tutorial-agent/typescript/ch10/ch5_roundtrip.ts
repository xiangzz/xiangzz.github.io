/** 完整回合：点菜 → 执行 → 回传 → 人话回答 · 运行：npx tsx ch5_roundtrip.ts */
import { client, MODEL, type Msg } from "./llm";
import { getWeather, tools } from "./ch5_declare";

const messages: any[] = [{ role: "user", content: "北京今天天气怎么样？适合穿什么？" }];

// ② 模型点菜
const resp = await client.chat.completions.create({ model: MODEL, messages: messages as any, tools: tools as any });
const msg = resp.choices[0].message;
messages.push(msg as any); // ★ 点菜单也要记进对话历史

// ③ 程序执行（后厨开火）
const call = (msg.tool_calls as any[])[0];
const args = JSON.parse(call.function.arguments);
const result = getWeather(args.city);
console.log("函数执行结果：", result);

// ④ 回传结果
messages.push({
  role: "tool",
  tool_call_id: call.id,
  content: JSON.stringify(result),
});

// ⑤ 模型看结果说人话
const final = await client.chat.completions.create({ model: MODEL, messages: messages as any, tools: tools as any });
console.log("最终回答：", final.choices[0].message.content);
