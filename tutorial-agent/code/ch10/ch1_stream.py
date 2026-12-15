"""流式输出：打字机效果"""
from llm import client, MODEL

stream = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": "你是一位诗人，回答问题前先写两句相关的诗。"},
        {"role": "user", "content": "月亮为什么会发光？"},
    ],
    stream=True,   # 关键：打开流式开关
)

for chunk in stream:
    piece = chunk.choices[0].delta.content  # 每次只到一小片文字，可能为 None
    if piece:
        print(piece, end="", flush=True)    # flush=True 让字符立刻显示
print()  # 最后换行
