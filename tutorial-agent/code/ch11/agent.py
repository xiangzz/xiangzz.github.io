"""agent.py —— 一号机的大脑：ReAct 循环 + 记忆沉淀 + 防护栏（第 7-10 章合体）"""
import json

from llm import client, MODEL
from robust import with_retry, Guardrails, BudgetExceeded
from memory import Conversation, LongTermMemory, extract_facts_from
from tools import build_default_registry


class Agent:
    def __init__(self, name: str = "一号机"):
        self.name = name
        self.registry = build_default_registry()
        self.memory = LongTermMemory()
        self.guard = Guardrails()
        self.conversation = Conversation(self._system_prompt())

    # ---------- 人格：来自第 2 章 ----------
    def _system_prompt(self) -> str:
        return (
            f"你是{self.name}，一个可靠、简洁、贴心的个人助手。\n"
            "# 规则\n"
            "1. 涉及实时数据、时间、计算时，使用工具获取，绝不编造数据。\n"
            "2. 工具报错时换方法重试；确实做不到就如实告知用户。\n"
            "3. 回答简洁友好，不啰嗦。\n"
            "# 关于用户的长期记忆（可在对话中自然使用）\n"
            f"{self.memory.recall()}"
        )

    # ---------- 对外主入口 ----------
    def chat(self, user_text: str) -> str:
        try:
            text = self.guard.check_input(user_text)
            answer = self._react(text)
            self._remember(text, answer)
            return answer
        except BudgetExceeded as e:
            return f"⏸ {e}，请新开一个会话。"
        except ValueError as e:
            return f"输入好像有问题：{e}"
        except Exception:
            return "服务开小差了，请稍后再试。（详情已记录）"

    # ---------- ReAct 循环：来自第 7 章 ----------
    def _react(self, user_text: str, max_rounds: int = 8) -> str:
        self.conversation.add_user(user_text)
        for _ in range(max_rounds):
            self.guard.spend()
            resp = with_retry(lambda: client.chat.completions.create(
                model=MODEL,
                messages=self.conversation.messages,
                tools=self.registry.schemas(),
            ))
            msg = resp.choices[0].message

            if not msg.tool_calls:                       # 出口一：想到答案了
                self.conversation.add_assistant_text(msg.content or "")
                return msg.content or ""

            self.conversation.add_assistant_msg(msg)     # 记录点菜单
            for call in msg.tool_calls:                  # Act & Observe
                result = self.registry.execute(
                    call.function.name, json.loads(call.function.arguments))
                flag = "❌" if isinstance(result, dict) and "error" in result else "🔧"
                print(f"   {flag} {call.function.name}({call.function.arguments})")
                self.conversation.add_tool(
                    call.id, json.dumps(result, ensure_ascii=False))

        return "（这个任务比较复杂，达到了单次轮数上限）以上是目前的进展。"

    # ---------- 记忆沉淀：来自第 8 章 ----------
    def _remember(self, user_text: str, answer: str):
        try:
            self.guard.spend()                           # 提取也计入预算
            facts = extract_facts_from(f"user: {user_text}\nassistant: {answer}")
            for fact in facts:
                self.memory.add(fact)
                print(f"   💡 记住：{fact}")
            if facts:
                self.memory.save()
        except Exception:
            pass                                         # 记忆失败不影响主服务

    # ---------- 会话管理 ----------
    def reset(self):
        self.conversation = Conversation(self._system_prompt())
        self.guard = Guardrails()
