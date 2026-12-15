/** Plan-and-Execute：规划 → 逐步执行 → 合成 · 运行：npx tsx ch9_plan_execute.ts */
import { chat, isMain } from "./llm";
import { agentLoopTrace } from "./ch7_trace";

export const PLANNER_PROMPT = `你是任务规划器。把用户的任务拆解成不超过 5 个步骤。
只输出 json 对象，格式：
{"steps": [{"id": 1, "goal": "这一步要达成什么（一句话）"}]}
要求：
1. 步骤之间体现正确的依赖顺序；
2. 每一步要具体到"可以直接交给一个助手去办"；
3. 不要把任务笼统地只拆成 1 步。`;

export const SYNTHESIZER_PROMPT = `你是报告撰写人。下面是每个步骤的执行结果，
请综合它们回答用户的原始任务，直接输出最终答复。`;

/** 剥掉模型可能自作主张加上的 ```json 围栏（第 3 章的教训） */
export function stripJsonFences(text: string): string {
  let t = text.trim();
  if (t.startsWith("```")) {
    t = t.includes("\n") ? t.slice(t.indexOf("\n") + 1) : "";
    const end = t.lastIndexOf("```");
    if (end !== -1) t = t.slice(0, end);
  }
  return t.trim();
}

export async function makePlan(task: string): Promise<any[]> {
  const raw = await chat([
    { role: "system", content: PLANNER_PROMPT },
    { role: "user", content: task },
  ], { temperature: 0 });
  const plan = JSON.parse(stripJsonFences(raw));
  if (!plan.steps?.length) throw new Error("规划失败：没有步骤");
  return plan.steps;
}

export async function planAndExecute(task: string, maxRoundsPerStep = 5): Promise<string> {
  const steps = await makePlan(task);
  console.log(`📋 计划共 ${steps.length} 步：`);
  for (const s of steps) console.log(`   ${s.id}. ${s.goal}`);

  const results: string[] = [];
  for (const s of steps) {
    console.log(`\n▶ 执行第 ${s.id} 步：${s.goal}`);
    const outcome = await agentLoopTrace(s.goal, { maxRounds: maxRoundsPerStep, verbose: false });
    results.push(`步骤${s.id}（${s.goal}）的结果：${outcome}`);
    console.log(`✅ 第 ${s.id} 步完成`);
  }

  return await chat([
    { role: "system", content: SYNTHESIZER_PROMPT },
    { role: "user", content: `原始任务：${task}\n\n${results.join("\n\n")}` },
  ], { temperature: 0 });
}

if (isMain(import.meta.url)) {
  const answer = await planAndExecute(
    "帮我筹备周五的团建：查上海现在的天气决定室内还是室外，" +
    "按 12 个人算总预算（室外人均 100 元，室内人均 150 元），" +
    "最后给一份带时间安排的方案。",
  );
  console.log("\n========== 最终方案 ==========");
  console.log(answer);
}
