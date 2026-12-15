/** 校验 + 修复循环：不合格就打回重写 · 运行：npx tsx ch3_json_repair.ts */
import { chat, type Msg } from "./llm";

const SCHEMA_HINT = '输出一个 json 对象：{"name": 字符串, "city": 字符串, "days": 整数}。' +
  "name 是出差人，city 是出差城市，days 是出差天数（根据「下周X」推算成数字）。";

/** 返回错误清单；空数组 = 合格。这就是我们的『验收员』。 */
function validate(data: any): string[] {
  const errors: string[] = [];
  if (typeof data?.name !== "string") errors.push("缺少字符串字段 name");
  if (typeof data?.city !== "string") errors.push("缺少字符串字段 city");
  if (!Number.isInteger(data?.days)) errors.push("缺少整数字段 days");
  return errors;
}

async function extract(sentence: string, maxRetries = 2): Promise<any> {
  const messages: Msg[] = [
    { role: "system", content: `你是信息抽取器，只输出 json。${SCHEMA_HINT}` },
    { role: "user", content: sentence },
  ];
  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    const raw = await chat(messages, { temperature: 0 });
    let data: any = null;
    let errors: string[];
    try {
      data = JSON.parse(raw);
      errors = validate(data);
    } catch {
      errors = ["不是合法 JSON"];
    }

    if (errors.length === 0) return data; // 合格，交付

    // 不合格：把错误贴在对话里，打回重写
    console.log(`  [第${attempt + 1}次尝试不合格] ${errors.join("；")}`);
    messages.push({ role: "assistant", content: raw });
    messages.push({ role: "user", content: (
      `你的输出有问题：${errors.join("；")}。` +
      "请修正后重新输出，仍然只输出 json，不要任何解释。要求：" + SCHEMA_HINT
    )});
  }
  throw new Error(`修复 ${maxRetries} 次后仍不合格`);
}

console.log(await extract("小王下周要去上海出差五天，顺便看望老同学小李。"));
