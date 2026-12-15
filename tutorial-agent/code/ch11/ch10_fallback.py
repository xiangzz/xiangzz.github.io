"""优雅降级：主路 -> 无工具 -> 缓存 -> 兜底话术"""
import json

from llm import chat
from ch10_classify import robust_chat

_weather_cache = {"北京": {"weather": "晴", "temp": 28}}   # 上次成功的结果


def smart_answer(question: str) -> str:
    # ① 主路：完整智能体（带工具）
    try:
        return robust_chat([
            {"role": "system", "content": "你是助手，需要数据就用工具查询。"},
            {"role": "user", "content": question},
        ])
    except Exception as e:
        print(f"  [降级①] 主路失败：{type(e).__name__}")

    # ② 备路1：纯 LLM 对话（还能聊，只是查不了）
    try:
        return robust_chat([
            {"role": "system", "content": "你是助手。数据工具暂不可用，"
             "如果用户问实时数据，请如实说明并给出一般性建议。"},
            {"role": "user", "content": question},
        ])
    except Exception as e:
        print(f"  [降级②] LLM 整体不可用：{type(e).__name__}")

    # ③ 备路2：查缓存
    for city, info in _weather_cache.items():
        if city in question:
            return f"（来自缓存，可能不是最新）{city}上次查询：{info['weather']} {info['temp']}℃"

    # ④ 兜底：确定性话术，绝不让用户看到堆栈
    return "服务暂时不稳定，请稍后再试。您的消息我们没有丢失，恢复后会第一时间处理。"


if __name__ == "__main__":
    # 正常时走主路；把 OPENAI_BASE_URL 改成坏地址再运行，逐级看降级过程
    print(smart_answer("北京现在天气怎么样？"))
