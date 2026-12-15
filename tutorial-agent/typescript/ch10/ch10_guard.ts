/** 防护栏：输入检查 + 调用预算 + 用户安全出口 · 运行：npx tsx ch10_guard.ts */
import { robustChat } from "./ch10_classify";

const MAX_INPUT_CHARS = 2000;
const MAX_LLM_CALLS = 20;

export class BudgetExceeded extends Error {}

export class Guardrails {
  llmCalls = 0;

  checkInput(text: string | null | undefined): string {
    const t = (text ?? "").trim();
    if (!t) throw new Error("输入为空");
    if (t.length > MAX_INPUT_CHARS) {
      // 策略一：直接拒绝；这里选择截断并告知
      console.log(`  [防护栏] 输入超长，已截断到 ${MAX_INPUT_CHARS} 字符`);
    }
    return t.slice(0, MAX_INPUT_CHARS);
  }

  spend() {
    this.llmCalls += 1;
    if (this.llmCalls > MAX_LLM_CALLS) {
      throw new BudgetExceeded(`本次会话 LLM 调用已达上限 ${MAX_LLM_CALLS}，熔断`);
    }
  }

  /** 最终对用户暴露的出口：任何异常都翻译成人话 */
  async safeReply(userText: string): Promise<string> {
    try {
      const text = this.checkInput(userText);
      this.spend();
      return await robustChat([{ role: "user", content: text }]);
    } catch (e) {
      if (e instanceof BudgetExceeded) return `⏸ ${e.message} 如需继续请新开会话。`;
      if (e instanceof Error && e.message === "输入为空") return "输入好像有问题：输入为空";
      return "服务开小差了，请稍后再试。（详情已记录日志）";
    }
  }
}

const guard = new Guardrails();
console.log(await guard.safeReply("你好，介绍一下你自己"));
console.log(await guard.safeReply("   "));                 // 空输入
console.log(await guard.safeReply("很长的文本".repeat(1000))); // 超长输入
for (let i = 0; i < 25; i++) await guard.safeReply("1+1=?"); // 撬开预算闸门
console.log(await guard.safeReply("还能继续聊吗？"));        // 预算熔断
