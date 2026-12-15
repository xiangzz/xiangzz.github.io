/** 封装：runToolRound —— 可复用的工具回合执行器 · 运行：npx tsx ch5_tool_round.ts */
import { client, MODEL, type Msg } from "./llm";

export function getWeather(city: string) {
  const fakeDb: Record<string, [string, number]> = {
    北京: ["晴", 28], 上海: ["多云", 33], 广州: ["雷阵雨", 31],
  };
  const [weather, temp] = fakeDb[city] ?? ["未知", 25];
  return { city, weather, temp };
}

export function calculator(expression: string) {
  /** 只有数字和运算符才放行的简易计算器 */
  if (!/^[0-9+\-*/(). ]+$/.test(expression)) {
    return { error: "只支持加减乘除和括号" };
  }
  return { result: eval(expression) }; // 教学演示；生产代码请换成安全表达式库
}

export const TOOLS: Record<string, (args: any) => any> = {
  get_weather: (a) => getWeather(a.city),
  calculator: (a) => calculator(a.expression),
};

export const TOOL_SCHEMAS = [
  {
    type: "function",
    function: {
      name: "get_weather",
      description: "查询指定城市当前的天气状况和气温",
      parameters: {
        type: "object",
        properties: { city: { type: "string", description: "城市名" } },
        required: ["city"],
      },
    },
  },
  {
    type: "function",
    function: {
      name: "calculator",
      description: "精确计算四则运算表达式，例如 183472*928451",
      parameters: {
        type: "object",
        properties: { expression: { type: "string", description: "算式" } },
        required: ["expression"],
      },
    },
  },
];

/** 执行一轮带工具的对话，返回最终的中文回答。
 *  模型可能一次点好几道菜（多个 tool_calls），全部执行完再统一回传。 */
export async function runToolRound(messages: Msg[]): Promise<string> {
  const resp = await client.chat.completions.create({
    model: MODEL, messages: messages as any, tools: TOOL_SCHEMAS as any,
  });
  const msg = resp.choices[0].message;

  if (!msg.tool_calls?.length) return msg.content ?? ""; // 没点菜，直接说的就是答案

  messages.push(msg as any);
  for (const call of msg.tool_calls as any[]) {
    const fn = TOOLS[call.function.name];
    const args = JSON.parse(call.function.arguments);
    const result = fn(args);
    messages.push({
      role: "tool",
      tool_call_id: call.id,
      content: JSON.stringify(result),
    });
  }

  const followup = await client.chat.completions.create({
    model: MODEL, messages: messages as any, tools: TOOL_SCHEMAS as any,
  });
  return followup.choices[0].message.content ?? "";
}

// ---- 试驾 ----
for (const question of [
  "北京今天适合洗车吗？",
  "请精确计算 183472 乘以 928451",
]) {
  const messages: Msg[] = [{ role: "user", content: question }];
  console.log(`问：${question}`);
  console.log(`答：${await runToolRound(messages)}\n`);
}
