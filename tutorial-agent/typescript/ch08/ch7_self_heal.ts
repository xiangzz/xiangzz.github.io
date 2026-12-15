/** 自我纠错演示：工具接连失败，观察模型如何调整 · 运行：npx tsx ch7_self_heal.ts */
import { client, MODEL } from "./llm";
import { getWeather, calculator } from "./ch5_tool_round";
import { ToolRegistry } from "./ch6_registry";

const SUPPORTED_CITIES = new Set(["北京", "上海", "广州"]);

/** 一个脆弱的天气工具：只支持三个城市，其他一律报错 */
function brittleWeather(city: string) {
  if (!SUPPORTED_CITIES.has(city)) {
    throw new Error(`ConnectionError: 气象站暂不支持城市：${city}`);
  }
  return getWeather(city);
}

// 用脆弱版替换注册表里的天气工具
const brittleRegistry = new ToolRegistry();
brittleRegistry.register("get_weather", (a) => brittleWeather(a.city),
  "查询指定城市当前的天气和气温",
  { type: "object",
    properties: { city: { type: "string", description: "城市名" } },
    required: ["city"] });
brittleRegistry.register("calculator", (a) => calculator(a.expression),
  "精确计算四则运算表达式",
  { type: "object",
    properties: { expression: { type: "string", description: "算式" } },
    required: ["expression"] });

const SYSTEM = (
  "你是一个严谨的助手，遇到工具报错时可以调整参数重试或改用其他工具；" +
  "如果确实无法完成，向用户如实说明原因。"
);

async function agentLoop(userText: string, maxRounds = 8): Promise<string> {
  const messages: any[] = [
    { role: "system", content: SYSTEM },
    { role: "user", content: userText },
  ];
  for (let round = 1; round <= maxRounds; round++) {
    const resp = await client.chat.completions.create({
      model: MODEL, messages, tools: brittleRegistry.schemas(),
    } as any);
    const msg = resp.choices[0].message;
    if (!msg.tool_calls?.length) {
      console.log(`[第${round}轮] ✅ 最终答案`);
      return msg.content ?? "";
    }
    messages.push(msg);
    for (const call of msg.tool_calls as any[]) {
      const result = brittleRegistry.execute(call.function.name, JSON.parse(call.function.arguments));
      const ok = !("error" in result);
      console.log(`[第${round}轮] ${ok ? "✅" : "❌"} ${call.function.name}(${call.function.arguments}) -> ${JSON.stringify(result)}`);
      messages.push({ role: "tool", tool_call_id: call.id, content: JSON.stringify(result) });
    }
  }
  return "已达最大轮数，停止。";
}

console.log(await agentLoop("查一下杭州、苏州现在的气温，帮我算两地温差。"));
