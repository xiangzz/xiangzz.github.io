/** RAG 初探：先检索知识库，再回答（关键词重合度版） · 运行：npx tsx ch12_rag.ts */
import { chat } from "./llm";

const KNOWLEDGE_BASE = [
  "示例公司的年假制度：入职满一年有 5 天年假，满三年 10 天，满五年 15 天。",
  "报销制度：差旅费需在返程后 7 个工作日内提交，单笔超过 2000 元需主管联签。",
  "WiFi：办公区网络为 Office-5G，密码每季度在内部公告更新。",
  "打印：3 楼打印机支持双面打印，卡纸时联系 IT 值班分机 8080。",
];

/** 关键词重合度检索：问题与文档的公共字符越多越相关（教学版） */
export function retrieve(question: string, docs: string[], k = 2): string[] {
  const score = (doc: string) => {
    let s = 0;
    for (const ch of new Set(question)) if (doc.includes(ch)) s += 1;
    return s;
  };
  return [...docs].sort((a, b) => score(b) - score(a)).slice(0, k);
}

export async function ragAnswer(question: string): Promise<string> {
  const hits = retrieve(question, KNOWLEDGE_BASE);
  const context = hits.map((h, i) => `[${i + 1}] ${h}`).join("\n");
  const prompt = (
    "请只根据下面的资料回答问题；" +
    "资料里没有的信息就明确说「资料中未提及」。\n\n" +
    `资料：\n${context}\n\n问题：${question}`
  );
  return await chat([{ role: "user", content: prompt }], { temperature: 0 });
}

for (const q of ["我刚入职一年，有几天年假？", "打印机卡纸找谁？", "公司生日福利是什么？"]) {
  console.log(`问：${q}`);
  console.log(`答：${await ragAnswer(q)}\n`);
}
