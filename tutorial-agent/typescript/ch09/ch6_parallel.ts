/** 并行工具调用：一次响应里的多个 tool_calls · 运行：npx tsx ch6_parallel.ts */
import { client, MODEL } from "./llm";
import { registry } from "./ch6_agent";

async function chatParallel(userText: string): Promise<string | null> {
  const messages: any[] = [{ role: "user", content: userText }];
  const resp = await client.chat.completions.create({
    model: MODEL, messages, tools: registry.schemas(),
  } as any);
  const msg = resp.choices[0].message;
  if (!msg.tool_calls?.length) return msg.content;

  console.log(`模型一次点了 ${msg.tool_calls.length} 道菜：`);
  messages.push(msg);
  for (const call of msg.tool_calls as any[]) { // 逐个执行；这里也可换成 Promise.all 并行
    const result = registry.execute(call.function.name, JSON.parse(call.function.arguments));
    console.log(`  [执行] ${call.function.name}(${call.function.arguments}) -> ${JSON.stringify(result)}`);
    messages.push({ role: "tool", tool_call_id: call.id, content: JSON.stringify(result) });
  }

  const followup = await client.chat.completions.create({
    model: MODEL, messages, tools: registry.schemas(),
  } as any);
  return followup.choices[0].message.content;
}

console.log(await chatParallel("北京和上海今天哪个更热？温差是多少？"));
