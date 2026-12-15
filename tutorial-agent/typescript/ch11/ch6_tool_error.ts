/** 错误处理演示：模型点了不存在的菜 / 参数越界 · 运行：npx tsx ch6_tool_error.ts */
import { client, MODEL } from "./llm";
import { registry } from "./ch6_agent";

async function chatAndShow(userText: string) {
  const messages: any[] = [{ role: "user", content: userText }];
  const resp = await client.chat.completions.create({
    model: MODEL, messages, tools: registry.schemas(),
  } as any);
  const msg = resp.choices[0].message;
  if (!msg.tool_calls?.length) {
    console.log("答：", msg.content);
    return;
  }

  messages.push(msg);
  for (const call of msg.tool_calls as any[]) {
    const result = registry.execute(call.function.name, JSON.parse(call.function.arguments));
    console.log(`  [点菜] ${call.function.name}(${call.function.arguments})`);
    console.log(`  [观察] ${JSON.stringify(result)}`);
    messages.push({ role: "tool", tool_call_id: call.id, content: JSON.stringify(result) });
  }

  const followup = await client.chat.completions.create({
    model: MODEL, messages, tools: registry.schemas(),
  } as any);
  console.log("答：", followup.choices[0].message.content);
}

console.log("== 场景 1：问一个注册表里没有的能力 ==");
await chatAndShow("帮我查一下北京明天的限行尾号");

console.log("\n== 场景 2：让计算器算一个不合法的表达式 ==");
await chatAndShow("用计算器算一下 99999999999999999999999999999999999999999999999999 的 0.5 次方");
