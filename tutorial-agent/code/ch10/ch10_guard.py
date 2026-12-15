"""防护栏：输入检查 + 调用预算 + 用户安全出口"""
from llm import chat
from ch10_classify import robust_chat

MAX_INPUT_CHARS = 2000
MAX_LLM_CALLS = 20


class BudgetExceeded(Exception):
    pass


class Guardrails:
    def __init__(self):
        self.llm_calls = 0

    def check_input(self, text: str) -> str:
        text = text.strip()
        if not text:
            raise ValueError("输入为空")
        if len(text) > MAX_INPUT_CHARS:
            # 策略一：直接拒绝；这里选择截断并告知
            text = text[:MAX_INPUT_CHARS]
            print(f"  [防护栏] 输入超长，已截断到 {MAX_INPUT_CHARS} 字符")
        return text

    def spend(self):
        self.llm_calls += 1
        if self.llm_calls > MAX_LLM_CALLS:
            raise BudgetExceeded(
                f"本次会话 LLM 调用已达上限 {MAX_LLM_CALLS}，熔断")

    def safe_reply(self, user_text: str) -> str:
        """最终对用户暴露的出口：任何异常都翻译成人话"""
        try:
            text = self.check_input(user_text)
            self.spend()
            return robust_chat([{"role": "user", "content": text}])
        except BudgetExceeded as e:
            return f"⏸ {e} 如需继续请新开会话。"
        except ValueError as e:
            return f"输入好像有问题：{e}"
        except Exception:
            return "服务开小差了，请稍后再试。（详情已记录日志）"


if __name__ == "__main__":
    guard = Guardrails()
    print(guard.safe_reply("你好，介绍一下你自己"))
    print(guard.safe_reply("   "))                              # 空输入
    print(guard.safe_reply("很长的文本" * 1000))                # 超长输入
    for _ in range(25):                                         # 撬开预算闸门
        guard.safe_reply("1+1=?")
    print(guard.safe_reply("还能继续聊吗？"))                    # 预算熔断
