"""robust.py —— 一号机的免疫系统：重试、防护栏、预算（源自第 10 章）"""
import random
import time

import openai

TRANSIENT_ERRORS = (
    openai.APITimeoutError, openai.APIConnectionError,
    openai.RateLimitError, openai.InternalServerError,
)


def with_retry(fn, max_tries: int = 3, base_delay: float = 0.8, max_delay: float = 6.0):
    """瞬时故障指数退避重试；最终失败如实抛出"""
    for attempt in range(1, max_tries + 1):
        try:
            return fn()
        except TRANSIENT_ERRORS:
            if attempt == max_tries:
                raise
            delay = min(base_delay * 2 ** (attempt - 1), max_delay)
            time.sleep(delay * random.uniform(0.5, 1.5))


class BudgetExceeded(Exception):
    """会话预算耗尽"""


class Guardrails:
    """输入防护栏 + 调用预算"""

    def __init__(self, max_input_chars: int = 2000, max_llm_calls: int = 40):
        self.max_input_chars = max_input_chars
        self.max_llm_calls = max_llm_calls
        self.llm_calls = 0

    def check_input(self, text: str) -> str:
        text = (text or "").strip()
        if not text:
            raise ValueError("输入为空")
        return text[: self.max_input_chars]        # 超长静默截断

    def spend(self):
        self.llm_calls += 1
        if self.llm_calls > self.max_llm_calls:
            raise BudgetExceeded(f"本次会话调用已达上限（{self.max_llm_calls}）")
