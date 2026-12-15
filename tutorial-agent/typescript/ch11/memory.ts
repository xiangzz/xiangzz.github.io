/** memory.ts —— 一号机的记忆：短期会话（窗口）+ 长期事实（磁盘） */
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { chat } from "./llm";

export const FACTS_FILE = "xiaozhi_memory.json";

const EXTRACT_PROMPT = (dialog: string) => `从对话中提取值得长期记住的用户事实（身份/偏好/决定/习惯）。
忽略寒暄与过程性内容。只输出 json 数组：[{"fact": "一句话"}]，没有则输出 []。

对话：
${dialog}`;

/** 把 SDK 返回的 assistant 消息转成纯净对象（含点菜单 tool_calls） */
export function messageToDict(msg: any): Record<string, any> {
  const d: Record<string, any> = { role: msg.role, content: msg.content };
  if (msg.tool_calls) {
    d.tool_calls = msg.tool_calls.map((c: any) => ({
      id: c.id, type: "function",
      function: { name: c.function.name, arguments: c.function.arguments },
    }));
  }
  return d;
}

/** 短期记忆：滑动窗口。只在 user 消息前裁剪，保证 tool 配对完整。 */
export class Conversation {
  private system: Record<string, any>;
  history: any[] = [];

  constructor(system: string, public maxHistory = 16) {
    this.system = { role: "system", content: system };
  }

  get messages(): any[] {
    return [this.system, ...this.history];
  }

  addUser(text: string) {
    this.trim();
    this.history.push({ role: "user", content: text });
  }

  addAssistantText(text: string) {
    this.history.push({ role: "assistant", content: text });
  }

  addAssistantMsg(msg: any) {
    this.history.push(messageToDict(msg));
  }

  addTool(callId: string, content: string) {
    this.history.push({ role: "tool", tool_call_id: callId, content });
  }

  private trim() {
    while (this.history.length >= this.maxHistory) {
      // 从下标 1 起找第二条 user 消息，把它之前的整段裁掉（保证 tool 配对完整，
      // 且每轮至少裁掉 1 条，不会死循环）
      let cut = false;
      for (let i = 1; i < this.history.length; i++) {
        if (this.history[i].role === "user") {
          this.history = this.history.slice(i);
          cut = true;
          break;
        }
      }
      if (!cut) return;
    }
  }
}

export interface Fact { time: string; fact: string; }

/** 长期记忆：事实卡片，存 JSON 文件 */
export class LongTermMemory {
  facts: Fact[] = [];

  constructor(public path: string = FACTS_FILE) {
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

  recall(limit = 10): string {
    const recent = this.facts.slice(-limit);
    return recent.map((f) => `- ${f.fact}`).join("\n") || "（暂无记忆）";
  }
}

/** 让模型提炼事实；失败不致命，宁可少记不可存脏数据 */
export async function extractFactsFrom(dialog: string): Promise<string[]> {
  const raw = await chat(
    [{ role: "user", content: EXTRACT_PROMPT(dialog) }],
    { temperature: 0 },
  );
  try {
    return JSON.parse(raw)
      .filter((x: any) => x && typeof x.fact === "string")
      .map((x: any) => x.fact);
  } catch {
    return [];
  }
}
