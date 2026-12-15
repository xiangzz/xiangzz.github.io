/** 给 agent_loop 加上执行轨迹 · 运行：npx tsx ch7_trace.ts */
import { client, MODEL, isMain } from "./llm";
import { registry } from "./ch6_agent";

const SYSTEM = (
  "你是一个严谨的助手。需要事实、数据或计算时，使用工具逐步获取，" +
  "拿到所有需要的信息后再回答用户。不要编造数据。"
);

export async function agentLoopTrace(
  userText: string,
  { maxRounds = 8, verbose = true }: { maxRounds?: number; verbose?: boolean } = {},
): Promise<string> {
  const messages: any[] = [
    { role: "system", content: SYSTEM },
    { role: "user", content: userText },
  ];
  const trace: any[] = []; // 轨迹：也可以存文件/上报，这里是打印

  for (let round = 1; round <= maxRounds; round++) {
    const resp = await client.chat.completions.create({
      model: MODEL, messages, tools: registry.schemas(),
    } as any);
    const msg = resp.choices[0].message;

    if (!msg.tool_calls?.length) {
      if (verbose) console.log(`│  [第${round}轮] ✅ 最终答案`);
      trace.push({ round, type: "final", content: msg.content });
      return msg.content ?? "";
    }

    // Reason：模型决定点什么菜（点菜即思考的产物）
    if (verbose) {
      console.log(`┌─ [第${round}轮] 思考 → 决定调用 ${msg.tool_calls.length} 个工具`);
    }
    trace.push({ round, type: "reason", calls: (msg.tool_calls as any[]).map((c) => c.function.name) });

    messages.push(msg);
    for (const call of msg.tool_calls as any[]) {
      const result = registry.execute(call.function.name, JSON.parse(call.function.arguments));
      if (verbose) {
        console.log(`│   ├─ Act : ${call.function.name}(${call.function.arguments})`);
        console.log(`│   └─ Observe: ${JSON.stringify(result)}`);
      }
      trace.push({ round, action: call.function.name, observation: result });
      messages.push({ role: "tool", tool_call_id: call.id, content: JSON.stringify(result) });
    }
  }
  return "已达最大轮数，停止。";
}

if (isMain(import.meta.url)) {
  const answer = await agentLoopTrace(
    "先查上海天气。如果气温高于 30 度，帮我算算买 3 杯 15 元的冰饮要多少钱；" +
    "否则告诉我一句防晒提醒。",
  );
  console.log("\n最终回答：", answer);
}
