/** 用四段式模板生成系统提示词 · 运行：npx tsx ch2_template.ts */
import { chat, isMain } from "./llm";

/** 按四段式模板生成翻译器的系统提示词。domain 参数决定它 specialize 在哪个领域。 */
export function buildTranslatorSystem(domain: string): string {
  return `# 身份
你是一位资深中英互译译者，专精${domain}领域的文本。

# 规则
1. 用户输入中文就译成英文，输入英文就译成中文。
2. 只输出译文，不输出任何解释。
3. 保留原文语气：口语译口语，书面译书面。
4. 术语必须采用业内通用译法，没有把握时在译文后加 [?]。

# 示例
用户：这个 bug 太恶心了，周五前必须修完。
译文：This bug is a nightmare. It must be fixed by Friday.

用户：The quarterly revenue exceeded our expectations.
译文：本季度营收超出了我们的预期。

# 输出
只输出译文本身，不允许出现「译文：」等前缀。`;
}

if (isMain(import.meta.url)) {
  // 直接运行本文件才执行演示；被 import 时不打扰
  const system = buildTranslatorSystem("互联网技术");
  console.log("=== 生成的系统提示词 ===");
  console.log(system);

  console.log("\n=== 用它来翻译 ===");
  console.log(await chat([
    { role: "system", content: system },
    { role: "user", content: "这个功能要先灰度发布，观察两天再全量。" },
  ], { temperature: 0 }));
}
