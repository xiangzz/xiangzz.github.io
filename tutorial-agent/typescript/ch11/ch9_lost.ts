/** 观察纯 ReAct 处理大任务时的混乱（配合 ch7_trace 的轨迹打印观看） · 运行：npx tsx ch9_lost.ts */
import { agentLoopTrace } from "./ch7_trace";

await agentLoopTrace(
  "帮我筹备周五的团建：查一下上海当天的天气决定室内还是室外，" +
  "按 12 个人、人均预算 100 元算总预算，最后给我一份带时间安排的方案。" +
  "注意：如果下雨就改成室内剧本杀，预算要重新按人均 150 算。",
);
