"""输出约束的效果对比"""
from llm import chat

text = "这家店的老板人超好，昨天我手机落那儿了，他还在原地等我半小时。"

print("== A：只说『翻译成英文』 ==")
print(chat([
    {"role": "system", "content": "你是一个翻译器。"},
    {"role": "user", "content": text},
]))

print("\n== B：加上明确的输出约束 ==")
print(chat([
    {"role": "system", "content": (
        "你是一个中译英翻译器。规则：\n"
        "1. 只输出译文，不要任何解释、前言或后记。\n"
        "2. 保留口语语气，语气词要翻译出味道。\n"
        "3. 如果输入不是中文，原样输出并加前缀 [非中文输入]。"
    )},
    {"role": "user", "content": text},
]))
