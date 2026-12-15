/** 会议纪要抽取器：从一段话里抽出结构化会议信息 · 运行：npx tsx ch3_extractor.ts */
import { chat, type Msg } from "./llm";

const SCHEMA_HINT = (
  '只输出 json 对象：{' +
  '"date": 字符串(yyyy-mm-dd，无法确定用"unknown"), ' +
  '"attendees": 字符串数组(参会人), ' +
  '"action_items": 对象数组，每项{"owner": 字符串, "task": 字符串}' +
  '}'
);

function validateMeeting(data: any): string[] {
  const errors: string[] = [];
  if (typeof data?.date !== "string") errors.push("date 必须是字符串");
  if (!Array.isArray(data?.attendees) || !data.attendees.every((x: any) => typeof x === "string")) {
    errors.push("attendees 必须是字符串数组");
  }
  const items = data?.action_items;
  const itemsOk = Array.isArray(items) && items.every((i: any) =>
    typeof i === "object" && i !== null && typeof i.owner === "string" && typeof i.task === "string");
  if (!itemsOk) errors.push("action_items 必须是 {owner, task} 对象数组");
  return errors;
}

async function extractMeeting(note: string, maxRetries = 2): Promise<any> {
  const system = `你是会议纪要抽取器，只输出 json，不要解释。${SCHEMA_HINT}`;
  const messages: Msg[] = [
    { role: "system", content: system },
    { role: "user", content: note },
  ];
  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    const raw = await chat(messages, { temperature: 0 });
    let data: any = null;
    let errors: string[];
    try {
      data = JSON.parse(raw);
      errors = validateMeeting(data);
    } catch {
      errors = ["不是合法 JSON"];
    }
    if (errors.length === 0) return data;
    messages.push({ role: "assistant", content: raw });
    messages.push({ role: "user", content: `仍有问题：${errors.join("；")}。只输出修正后的 json。` });
  }
  throw new Error("抽取失败");
}

const note = (
  "周一（2026-09-07）产品评审会，参加的有老王、小张、Alice。" +
  "会上定了两件事：老王本周五前出排期表；Alice 负责写竞品分析，下周一交。"
);

const result = await extractMeeting(note);
console.log(JSON.stringify(result, null, 2));
