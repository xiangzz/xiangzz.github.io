"""翻译助手 v1：系统提示词 + 输出约束 + 流式输出 + 多轮对话"""
from llm import client, MODEL
from ch2_template import build_translator_system

SYSTEM = build_translator_system("日常生活")

print("🌐 中英互译助手（输入 q 退出）")
history = [{"role": "system", "content": SYSTEM}]

while True:
    text = input("\n你 > ").strip()
    if text.lower() in ("q", "quit", "exit"):
        print("再见！")
        break
    if not text:
        continue

    history.append({"role": "user", "content": text})

    print("译 > ", end="", flush=True)
    stream = client.chat.completions.create(
        model=MODEL,
        messages=history,
        temperature=0,     # 翻译求准，温度归零
        stream=True,
    )
    reply = ""
    for chunk in stream:
        piece = chunk.choices[0].delta.content
        if piece:
            reply += piece
            print(piece, end="", flush=True)
    print()

    history.append({"role": "assistant", "content": reply})
