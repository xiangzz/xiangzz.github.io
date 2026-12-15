/** ReAct Agent Loop：循环直到模型不再点菜 · 运行：npx tsx ch7_agent_loop.ts */
import { client, MODEL, isMain, type Msg } from "./llm";
import { registry } from "./ch6_agent";

const SYSTEM = (
  "你是一个严谨的助手。需要事实、数据或计算时，使用工具逐步获取，" +
  "拿到所有需要的信息后再回答用户。不要编造数据。"
);

export async function agentLoop(userText: string, maxRounds = 8): Promise<string> {
  const messages: any[] = [
    { role: "system", content: SYSTEM },
    { role: "user", content: userText },
  ];

  for (let round = 1; round <= maxRounds; round++) {
    const resp = await client.chat.completions.create({
      model: MODEL, messages, tools: registry.schemas(),
    } as any);
    const msg = resp.choices[0].message;

    // 出口一：模型不点菜了 -> 它认为信息足够，这就是最终答案
    if (!msg.tool_calls?.length) {
      console.log(`[循环结束] 第 ${round} 轮给出最终答案`);
      return msg.content ?? "";
    }

    // Act & Observe：执行所有点菜，回传观察结果
    messages.push(msg);
    for (const call of msg.tool_calls as any[]) {
      const result = registry.execute(call.function.name, JSON.parse(call.function.arguments));
      messages.push({
        role: "tool",
        tool_call_id: call.id,
        content: JSON.stringify(result),
      });
    }
  }

  // 出口二：轮数耗尽，强制叫停
  return `（已达最大轮数 ${maxRounds}，停止执行）目前了解到的情况仅供参考。`;
}

if (isMain(import.meta.url)) {
  const answer = await agentLoop(
    "我下周要去上海出差三天。请告诉我上海现在的天气，" +
    "再帮我算一下：如果每天餐饮预算 150 元，三天一共要准备多少餐费？" +
    "最后给我一条出行建议。",
  );
  console.log("\n最终回答：", answer);
}
