/** 思维树入门：生成多个计划，打分择优 · 运行：npx tsx ch9_tot.ts */
import { chat } from "./llm";
import { agentLoopTrace } from "./ch7_trace";
import { stripJsonFences, SYNTHESIZER_PROMPT } from "./ch9_plan_execute";

const GEN_PLANS_PROMPT = `你是任务规划专家。对同一任务给出 3 个差异明显的执行方案：
一个稳健保守、一个高效精简、一个创意备选。
只输出 json 数组：
[{"name": "方案A-稳健", "idea": "思路一句话", "steps": [{"id": 1, "goal": "..."}]}]`;

const JUDGE_PROMPT = `你是方案评审。对下列多个方案评分，标准：
1. 步骤是否能覆盖任务的全部要求（40 分）
2. 依赖顺序是否正确、步骤是否可执行（40 分）
3. 是否精简、没有多余步骤（20 分）
只输出 json：{"best": "方案名字", "scores": [{"name": "...", "score": 数字, "reason": "一句话"}]}`;

export async function planWithTot(task: string, k = 3): Promise<string> {
  // 生成方案要发散：温度调高！评审要稳：温度归零
  const plans = JSON.parse(stripJsonFences(await chat([
    { role: "system", content: GEN_PLANS_PROMPT },
    { role: "user", content: task },
  ], { temperature: 0.7 })));

  const verdict = JSON.parse(stripJsonFences(await chat([
    { role: "system", content: JUDGE_PROMPT },
    { role: "user", content: `任务：${task}\n\n候选方案：\n${JSON.stringify(plans, null, 2)}` },
  ], { temperature: 0 })));

  console.log("评审结果：");
  for (const s of verdict.scores) {
    console.log(`   ${s.name}：${s.score} 分（${s.reason}）`);
  }
  const best = plans.find((p: any) => p.name === verdict.best);
  console.log(`🏆 胜出：${best.name}（${best.idea}）`);

  const results: string[] = [];
  for (const s of best.steps) {
    const outcome = await agentLoopTrace(s.goal, { maxRounds: 5, verbose: false });
    results.push(`步骤（${s.goal}）结果：${outcome}`);
  }
  return await chat([
    { role: "system", content: SYNTHESIZER_PROMPT },
    { role: "user", content: `原始任务：${task}\n\n${results.join("\n\n")}` },
  ], { temperature: 0 });
}

console.log(await planWithTot(
  "为 10 人技术团队组织一次周五下午的团队活动，" +
  "要求：查一下北京现在的天气，据此选择室内或室外方案，并给出人均 80 元内的预算表。",
));
