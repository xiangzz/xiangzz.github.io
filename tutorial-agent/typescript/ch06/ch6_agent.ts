/** 多工具智能体：注册表 + 对话循环（模块版，无演示代码） */
import { client, MODEL, type Msg } from "./llm";
import { registry } from "./ch6_registry";

// 供后续章节 from-import（等价于 Python 的 from ch6_agent import registry）
export { registry };

const SYSTEM = "你是一个乐于助人的助手，需要事实信息时使用工具。";

/** 第 5 章 run_tool_round 的注册表版 */
export async function chatWithTools(userText: string, messages: Msg[] | null = null): Promise<string> {
  const msgs: any[] = messages ?? [{ role: "system", content: SYSTEM }];
  msgs.push({ role: "user", content: userText });

  const resp = await client.chat.completions.create({
    model: MODEL, messages: msgs, tools: registry.schemas(),
  } as any);
  const msg = resp.choices[0].message;
  if (!msg.tool_calls?.length) return msg.content ?? "";

  msgs.push(msg);
  for (const call of msg.tool_calls as any[]) {
    console.log(`  [调用工具] ${call.function.name}(${call.function.arguments})`);
    const result = registry.execute(call.function.name, JSON.parse(call.function.arguments));
    msgs.push({ role: "tool", tool_call_id: call.id, content: JSON.stringify(result) });
  }

  const followup = await client.chat.completions.create({
    model: MODEL, messages: msgs, tools: registry.schemas(),
  } as any);
  return followup.choices[0].message.content ?? "";
}
