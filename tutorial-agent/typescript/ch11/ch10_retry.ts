/** with_retry：给任何可能瞬时失败的函数穿上防弹衣 · 运行：npx tsx ch10_retry.ts */
import OpenAI, { APIConnectionError, RateLimitError, InternalServerError } from "openai";

/** 真实世界的瞬时故障：等等说不定就好了 */
export const TRANSIENT_ERRORS = [
  OpenAI.APIConnectionTimeoutError, APIConnectionError, RateLimitError, InternalServerError,
];

/** 模拟限流异常（真实的 RateLimitError 构造需要 HTTP 响应对象，演示从简） */
export class SimulatedRateLimit extends Error {}

export function withRetry(
  fn: () => any,
  { maxTries = 3, baseDelay = 1.0, maxDelay = 8.0, retryOn = TRANSIENT_ERRORS }:
    { maxTries?: number; baseDelay?: number; maxDelay?: number; retryOn?: any[] } = {},
): Promise<any> {
  return (async () => {
    for (let attempt = 1; attempt <= maxTries; attempt++) {
      try {
        return await fn();
      } catch (e) {
        if (!retryOn.some((c) => e instanceof c)) throw e; // 不在重试名单：照常抛出
        if (attempt === maxTries) throw e;                  // 最后一次也失败：如实上报
        const delay = Math.min(baseDelay * 2 ** (attempt - 1), maxDelay) * (0.5 + Math.random());
        console.log(`  [重试] 第 ${attempt} 次失败（${(e as Error).name}），等待 ${delay.toFixed(1)}s 后重试`);
        await new Promise((r) => setTimeout(r, delay * 1000));
      }
    }
  })();
}

// 演示：一个前两次都"抽风"的函数
let callCount = 0;

function flakyCall(): string {
  callCount += 1;
  if (callCount <= 2) throw new SimulatedRateLimit("模拟限流");
  return "成功！";
}

console.log(await withRetry(() => flakyCall(), { retryOn: [SimulatedRateLimit] }));
