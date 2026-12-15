/** 最朴素的做法：在提示词里求模型输出 JSON · 运行：npx tsx ch3_json_ask.ts */
import { chat, type Msg } from "./llm";

const messages: Msg[] = [
  { role: "system", content: (
    "你是信息抽取器。从用户给的句子里抽取人名和城市，" +
    '严格按此 JSON 格式输出：{"name": "人名", "city": "城市名"}。' +
    "只输出 JSON，不要任何其他文字。"
  )},
  { role: "user", content: "小王下周要去上海出差，顺便看望老同学小李。" },
];

const raw = await chat(messages, { temperature: 0 });
console.log("模型原始输出：");
console.log(raw);
console.log();

try {
  const data = JSON.parse(raw);
  console.log("解析成功：name =", data.name, "| city =", data.city);
} catch (e) {
  console.log("解析失败！", (e as Error).message);
}
