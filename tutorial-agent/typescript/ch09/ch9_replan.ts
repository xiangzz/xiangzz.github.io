/** 重规划：步骤失败时，让规划器改写剩余计划 · 运行：npx tsx ch9_replan.ts */
import { chat } from "./llm";
import { agentLoopTrace } from "./ch7_trace";
import { makePlan, stripJsonFences, SYNTHESIZER_PROMPT } from "./ch9_plan_execute";

const REPLAN_PROMPT = `你是任务规划器。原计划的部分步骤失败了。
请根据：原计划、已完成步骤的结果、失败步骤的原因，重新规划【剩余】步骤。
只输出 json：{"steps": [{"id": 1, "goal": "..."}]}，id 从 1 重新编号，
已完成且不受影响的步骤不要重复安排。`;

export async function planAndExecuteWithReplan(task: string): Promise<string> {
  let steps = await makePlan(task);
  const doneResults: string[] = [];

  while (steps.length > 0) {
    const step = steps[0];
    steps = steps.slice(1);
    console.log(`\n▶ 执行：${step.goal}`);
    const outcome = await agentLoopTrace(step.goal, { maxRounds: 5, verbose: false });

    const failed = outcome.includes("无法") || outcome.includes("已达最大轮数");
    if (!failed) {
      doneResults.push(`步骤（${step.goal}）结果：${outcome}`);
      continue;
    }

    // —— 失败：交回规划器改写剩余计划 ——
    console.log("❌ 步骤失败，触发重规划……");
    const replanInput = (
      `原任务：${task}\n` +
      `原剩余计划：${JSON.stringify(steps)}\n` +
      `已完成：${JSON.stringify(doneResults)}\n` +
      `失败步骤：${step.goal}\n失败详情：${outcome}`
    );
    const replan = JSON.parse(stripJsonFences(await chat([
      { role: "system", content: REPLAN_PROMPT },
      { role: "user", content: replanInput },
    ], { temperature: 0 })));
    steps = replan.steps;
    console.log(`📋 新的剩余计划（${steps.length} 步）：`);
    for (const s of steps) console.log(`   ${s.id}. ${s.goal}`);
  }

  return await chat([
    { role: "system", content: SYNTHESIZER_PROMPT },
    { role: "user", content: `原始任务：${task}\n\n${doneResults.join("\n\n")}` },
  ], { temperature: 0 });
}

console.log(await planAndExecuteWithReplan(
  "查一下广州和深圳现在的天气并给出温差。" +
  "注意：如果你所在的气象数据源不支持某个城市，就只报告查到的城市并说明原因。",
));
