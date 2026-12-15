/** 长期记忆：事实卡片 + 自动提取（模块版） */
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { chat } from "./llm";

export const MEMORY_FILE = "memory.json";

const EXTRACT_PROMPT = (dialog: string) => `请从下面的对话中提取值得长期记住的"用户事实"。
只提取：身份信息、个人偏好、重要决定、明显习惯。
不要提取：寒暄、一次性的临时话题、模型自己说的话。
只输出 json 数组，每个元素形如 {"fact": "一句话事实"}；没有值得记的就输出 []。

对话：
${dialog}`;

export interface Fact { time: string; fact: string; }

export class LongTermMemory {
  facts: Fact[] = [];

  constructor(public path: string = MEMORY_FILE) {
    if (existsSync(path)) {
      this.facts = JSON.parse(readFileSync(path, "utf-8"));
    }
  }

  add(fact: string) {
    if (fact && !this.facts.some((f) => f.fact === fact)) { // 简单去重
      this.facts.push({ time: new Date().toISOString().slice(0, 19), fact });
    }
  }

  save() {
    writeFileSync(this.path, JSON.stringify(this.facts, null, 2), "utf-8");
  }

  /** 把最近的事实拼成一段可注入 system 的文字 */
  recall(limit = 10): string {
    const recent = this.facts.slice(-limit);
    if (recent.length === 0) return "（暂无历史记忆）";
    return recent.map((f) => `- ${f.fact}`).join("\n");
  }
}

/** 让模型从一段对话里提炼事实；失败不致命，宁可少记不可存脏数据 */
export async function extractFactsFrom(dialogText: string): Promise<string[]> {
  const raw = await chat(
    [{ role: "user", content: EXTRACT_PROMPT(dialogText) }],
    { temperature: 0 },
  );
  try {
    const data = JSON.parse(raw);
    return data.filter((x: any) => x && typeof x.fact === "string").map((x: any) => x.fact);
  } catch {
    return []; // 提取失败不致命
  }
}
