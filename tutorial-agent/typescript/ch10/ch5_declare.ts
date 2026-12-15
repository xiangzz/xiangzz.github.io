/** 第一步：把工具交给模型，观察它的『点单』 · 运行：npx tsx ch5_declare.ts */
import { client, MODEL } from "./llm";

// ① 真正干活的后厨：一个普通函数（演示用假数据）
export function getWeather(city: string, unit: string = "celsius") {
  const fakeDb: Record<string, [string, number]> = {
    北京: ["晴", 28], 上海: ["多云", 33], 广州: ["雷阵雨", 31],
  };
  let [weather, temp] = fakeDb[city] ?? ["未知", 25];
  if (unit === "fahrenheit") temp = Math.round((temp * 9) / 5 + 32);
  return { city, weather, temp, unit };
}

// ② 菜单：用 JSON Schema 描述这个函数
export const tools = [
  {
    type: "function",
    function: {
      name: "get_weather",
      description: "查询指定城市当前的天气状况和气温",
      parameters: {
        type: "object",
        properties: {
          city: { type: "string", description: "城市名，例如：北京" },
          unit: {
            type: "string",
            enum: ["celsius", "fahrenheit"],
            description: "温度单位，默认 celsius",
          },
        },
        required: ["city"],
      },
    },
  },
];

// ③ 把菜单递给模型
const messages = [{ role: "user", content: "北京今天天气怎么样？适合穿什么？" }];
const resp = await client.chat.completions.create({ model: MODEL, messages: messages as any, tools: tools as any });
const msg = resp.choices[0].message;

console.log("模型想说的话：", msg.content); // 大概率是 null：它没聊天，它在点菜！
console.log("模型想调用的工具：");
for (const call of (msg.tool_calls ?? []) as any[]) {
  console.log("  工具名：", call.function.name);
  console.log("  参数：", call.function.arguments); // 注意：这是 JSON 字符串
}
