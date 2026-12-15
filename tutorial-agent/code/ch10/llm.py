"""llm.py —— 全书共用的「模型连接器」"""
import os

from openai import OpenAI


def _build_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")  # 不设置则使用 OpenAI 官方地址
    if not api_key:
        raise RuntimeError(
            "没有找到 OPENAI_API_KEY，请先在终端执行：\n"
            '  export OPENAI_API_KEY="你的Key"\n'
            "（本地 Ollama 用户：设置 OPENAI_BASE_URL=http://localhost:11434/v1）"
        )
    return OpenAI(api_key=api_key, base_url=base_url)


client = _build_client()
MODEL = os.getenv("MODEL_NAME", "gpt-4o-mini")


def chat(messages: list, **kwargs) -> str:
    """发送一轮对话，直接返回助手的回复文本。

    messages 的格式形如：
        [{"role": "user", "content": "你好"}]
    """
    resp = client.chat.completions.create(model=MODEL, messages=messages, **kwargs)
    return resp.choices[0].message.content
