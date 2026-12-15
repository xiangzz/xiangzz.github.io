/** 错误分类：先分诊，再处置（模块版） */
import {
  AuthenticationError, PermissionDeniedError, NotFoundError, BadRequestError, RateLimitError,
} from "openai";
import { chat, type Msg } from "./llm";
import { withRetry, TRANSIENT_ERRORS } from "./ch10_retry";

const FATAL_ERRORS = [
  AuthenticationError,  // Key 错了
  PermissionDeniedError, // 没权限
  NotFoundError,        // 模型名不存在
  BadRequestError,      // 参数不合法
];

export function classify(e: unknown): string {
  if (e instanceof RateLimitError) return "rate_limited"; // 特殊的瞬时故障：限流要等更久
  if (TRANSIENT_ERRORS.some((c) => e instanceof c)) return "transient";
  if (FATAL_ERRORS.some((c) => e instanceof c)) return "fatal";
  return "unknown";
}

/** 带分类的重试：瞬时重试，致命直接抛 */
export async function robustChat(messages: Msg[], kwargs: Record<string, any> = {}): Promise<string> {
  try {
    return await withRetry(() => chat(messages, kwargs));
  } catch (e) {
    const kind = classify(e);
    if (kind === "fatal") {
      throw new Error(`配置类错误，请检查 Key/模型名/参数：${(e as Error).message}`);
    }
    if (kind === "rate_limited") {
      throw new Error("触发限流，请降低请求频率或购买更高配额");
    }
    throw e; // 其余原样抛给上层
  }
}
