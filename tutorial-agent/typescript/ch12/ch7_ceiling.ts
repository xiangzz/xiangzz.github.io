/** 单回合的局限：需要接力的问题 · 运行：npx tsx ch7_ceiling.ts */
import { chatWithTools } from "./ch6_agent";

// 这道题需要：查北京 → 查上海 → 比较温差，环环相扣
console.log(await chatWithTools(
  "我计划明天从北京去上海出差。请先告诉我北京现在的天气（决定我穿什么），" +
  "再告诉我上海现在的天气（决定我到那边穿什么），最后对比两地温差给个建议。",
));
