/**
 * llm.ts —— 全书共用的「模型连接器」（TypeScript 版）
 * 运行环境：Node 18+；依赖安装：npm install openai；直接运行示例：npx tsx 文件名.ts
 */
import OpenAI from "openai";
import { pathToFileURL } from "node:url";

if (!process.env.OPENAI_API_KEY && !process.env.OPENAI_BASE_URL) {
  console.error(
    "没有找到 OPENAI_API_KEY，请先在终端执行：\n" +
      '  export OPENAI_API_KEY="你的Key"\n' +
      "（本地 Ollama 用户：设置 OPENAI_BASE_URL=http://localhost:11434/v1）",
  );
  process.exit(1);
}

export const client = new OpenAI({
  apiKey: process.env.OPENAI_API_KEY ?? "EMPTY",
  baseURL: process.env.OPENAI_BASE_URL || undefined, // 不设置则使用 OpenAI 官方地址
});

export const MODEL = process.env.MODEL_NAME ?? "gpt-4o-mini";

/** 对话消息。和 Python 版一样，这个列表会贯穿全书，从一句话长成完整的对话历史 */
export interface Msg {
  role: "system" | "user" | "assistant" | "tool";
  content: string | null;
  tool_calls?: any[];
  tool_call_id?: string;
}

/** 发送一轮对话，直接返回助手的回复文本 */
export async function chat(
  messages: Msg[],
  extra: Record<string, any> = {},
): Promise<string> {
  const resp = await client.chat.completions.create({
    model: MODEL,
    messages: messages as any,
    ...extra,
  });
  return resp.choices[0].message?.content ?? "";
}

/** 仅当直接运行「调用方文件」时为 true（等价于 Python 的 __name__ == "__main__"）。
 *  用法：if (isMain(import.meta.url)) { ... } */
export function isMain(moduleUrl: string): boolean {
  const entry = process.argv[1] ? pathToFileURL(process.argv[1]).href : "";
  return entry !== "" && moduleUrl === entry;
}
