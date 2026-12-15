/** response_format：从机制上保证合法 JSON · 运行：npx tsx ch3_json_mode.ts */
import { chat, type Msg } from "./llm";

const messages: Msg[] = [
  // 注意：多数服务商要求提示词里必须出现 "json" 这个词，否则报错
  { role: "system", content: (
    "你是信息抽取器，只输出 json 对象。" +
    '从句子里抽取人名和城市，格式：{"name": "", "city": ""}。'
  )},
  { role: "user", content: "小王下周要去上海出差，顺便看望老同学小李。" },
];

const raw = await chat(messages, {
  temperature: 0,
  response_format: { type: "json_object" },
});
console.log("原始输出：", raw);

const data = JSON.parse(raw); // 现在这一行几乎永远不会炸
console.log("解析成功：", data);
