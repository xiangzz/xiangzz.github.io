/** agent.ts —— 一号机的大脑：ReAct 循环 + 记忆沉淀 + 防护栏（第 7-10 章合体） */
import { client, MODEL } from "./llm";
import { withRetry, Guardrails, BudgetExceeded } from "./robust";
import { Conversation, LongTermMemory, extractFactsFrom } from "./memory";
import { buildDefaultRegistry } from "./tools";

export class Agent {
  registry = buildDefaultRegistry();
  memory: LongTermMemory;
  guard = new Guardrails();
  conversation: Conversation;

  constructor(public name: string = "一号机") {
    this.memory = new LongTermMemory();
    this.conversation = new Conversation(this.systemPrompt());
  }

  // ---------- 人格：来自第 2 章 ----------
  private systemPrompt(): string {
    return (
      `你是${this.name}，一个可靠、简洁、贴心的个人助手。\n` +
      "# 规则\n" +
      "1. 涉及实时数据、时间、计算时，使用工具获取，绝不编造数据。\n" +
      "2. 工具报错时换方法重试；确实做不到就如实告知用户。\n" +
      "3. 回答简洁友好，不啰嗦。\n" +
      "# 关于用户的长期记忆（可在对话中自然使用）\n" +
      this.memory.recall()
    );
  }

  // ---------- 对外主入口 ----------
  async chat(userText: string): Promise<string> {
    try {
      const text = this.guard.checkInput(userText);
      const answer = await this.react(text);
      await this.remember(text, answer);
      return answer;
    } catch (e) {
      if (e instanceof BudgetExceeded) return `⏸ ${e.message}，请新开一个会话。`;
      if (e instanceof Error && e.message === "输入为空") return "输入好像有问题：输入为空";
      return "服务开小差了，请稍后再试。（详情已记录）";
    }
  }

  // ---------- ReAct 循环：来自第 7 章 ----------
  private async react(userText: string, maxRounds = 8): Promise<string> {
    this.conversation.addUser(userText);
    for (let i = 0; i < maxRounds; i++) {
      this.guard.spend();
      const resp = await withRetry(() => client.chat.completions.create({
        model: MODEL,
        messages: this.conversation.messages,
        tools: this.registry.schemas(),
      } as any));
      const msg = resp.choices[0].message;

      if (!msg.tool_calls?.length) {
        // 出口一：想到答案了
        this.conversation.addAssistantText(msg.content ?? "");
        return msg.content ?? "";
      }

      this.conversation.addAssistantMsg(msg); // 记录点菜单
      for (const call of msg.tool_calls as any[]) {    // Act & Observe
        const result = this.registry.execute(
          call.function.name, JSON.parse(call.function.arguments));
        const flag = result && result.error ? "❌" : "🔧";
        console.log(`   ${flag} ${call.function.name}(${call.function.arguments})`);
        this.conversation.addTool(call.id, JSON.stringify(result));
      }
    }
    return "（这个任务比较复杂，达到了单次轮数上限）以上是目前的进展。";
  }

  // ---------- 记忆沉淀：来自第 8 章 ----------
  private async remember(userText: string, answer: string) {
    try {
      this.guard.spend(); // 提取也计入预算
      const facts = await extractFactsFrom(`user: ${userText}\nassistant: ${answer}`);
      for (const fact of facts) {
        this.memory.add(fact);
        console.log(`   💡 记住：${fact}`);
      }
      if (facts.length > 0) this.memory.save();
    } catch {
      // 记忆失败不影响主服务
    }
  }

  // ---------- 会话管理 ----------
  reset() {
    this.conversation = new Conversation(this.systemPrompt());
    this.guard = new Guardrails();
  }
}
