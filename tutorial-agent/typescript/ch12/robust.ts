/** robust.ts —— 一号机的免疫系统：重试、防护栏、预算（TypeScript 版） */
import OpenAI, { APIConnectionError, RateLimitError, InternalServerError } from "openai";

export const TRANSIENT_ERRORS = [
  OpenAI.APIConnectionTimeoutError, APIConnectionError, RateLimitError, InternalServerError,
];

export function withRetry(
  fn: () => any,
  { maxTries = 3, baseDelay = 0.8, maxDelay = 6.0 }:
    { maxTries?: number; baseDelay?: number; maxDelay?: number } = {},
): Promise<any> {
  /** 瞬时故障指数退避重试；最终失败如实抛出 */
  return (async () => {
    for (let attempt = 1; attempt <= maxTries; attempt++) {
      try {
        return await fn();
      } catch (e) {
        if (!TRANSIENT_ERRORS.some((c) => e instanceof c)) throw e;
        if (attempt === maxTries) throw e;
        const delay = Math.min(baseDelay * 2 ** (attempt - 1), maxDelay);
        await new Promise((r) => setTimeout(r, delay * 1000 * (0.5 + Math.random())));
      }
    }
  })();
}

/** 会话预算耗尽 */
export class BudgetExceeded extends Error {}

/** 输入防护栏 + 调用预算 */
export class Guardrails {
  llmCalls = 0;

  constructor(public maxInputChars = 2000, public maxLlmCalls = 40) {}

  checkInput(text: string | null | undefined): string {
    const t = (text ?? "").trim();
    if (!t) throw new Error("输入为空");
    return t.slice(0, this.maxInputChars); // 超长静默截断
  }

  spend() {
    this.llmCalls += 1;
    if (this.llmCalls > this.maxLlmCalls) {
      throw new BudgetExceeded(`本次会话调用已达上限（${this.maxLlmCalls}）`);
    }
  }
}
