"""with_retry：给任何可能瞬时失败的函数穿上防弹衣"""
import random
import time

import openai

# 真实世界的瞬时故障：等等说不定就好了
TRANSIENT_ERRORS = (
    openai.APITimeoutError,
    openai.APIConnectionError,
    openai.RateLimitError,
    openai.InternalServerError,
)


class SimulatedRateLimit(Exception):
    """模拟限流异常（真实的 RateLimitError 构造需要 HTTP 响应对象，演示从简）"""


def with_retry(fn, max_tries: int = 3, base_delay: float = 1.0, max_delay: float = 8.0,
               retry_on: tuple = TRANSIENT_ERRORS):
    """执行 fn()；遇到 retry_on 里的异常按指数退避重试，其余照常抛出"""
    for attempt in range(1, max_tries + 1):
        try:
            return fn()
        except retry_on as e:
            if attempt == max_tries:
                raise                                    # 最后一次也失败：如实上报
            delay = min(base_delay * 2 ** (attempt - 1), max_delay)
            delay *= random.uniform(0.5, 1.5)            # jitter：加随机抖动
            print(f"  [重试] 第 {attempt} 次失败（{type(e).__name__}），"
                  f"等待 {delay:.1f}s 后重试")
            time.sleep(delay)


# 演示：一个前两次都"抽风"的函数
_call_count = 0

def flaky_call() -> str:
    global _call_count
    _call_count += 1
    if _call_count <= 2:
        raise SimulatedRateLimit("模拟限流")
    return "成功！"


if __name__ == "__main__":
    print(with_retry(flaky_call, retry_on=(SimulatedRateLimit,)))
