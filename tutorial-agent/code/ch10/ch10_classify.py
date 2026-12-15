"""错误分类：先分诊，再处置"""
import openai

from llm import chat
from ch10_retry import with_retry

FATAL_ERRORS = (
    openai.AuthenticationError,   # Key 错了
    openai.PermissionDeniedError, # 没权限
    openai.NotFoundError,         # 模型名不存在
    openai.BadRequestError,       # 参数不合法
)


def classify(e: Exception) -> str:
    if isinstance(e, openai.RateLimitError):
        return "rate_limited"                # 特殊的瞬时故障：限流要等更久
    if isinstance(e, TRANSIENT_ERRORS):
        return "transient"
    if isinstance(e, FATAL_ERRORS):
        return "fatal"
    return "unknown"


def robust_chat(messages, **kwargs):
    """带分类的重试：瞬时重试（限流加倍等待），致命直接抛"""
    try:
        return with_retry(lambda: chat(messages, **kwargs))
    except Exception as e:
        kind = classify(e)
        if kind == "fatal":
            raise RuntimeError(f"配置类错误，请检查 Key/模型名/参数：{e}") from e
        if kind == "rate_limited":
            raise RuntimeError("触发限流，请降低请求频率或购买更高配额") from e
        raise                                # 其余原样抛给上层
