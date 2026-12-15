"""校验 + 修复循环：不合格就打回重写"""
import json

from llm import chat

SCHEMA_HINT = (
    '输出一个 json 对象：{"name": 字符串, "city": 字符串, "days": 整数}。'
    "name 是出差人，city 是出差城市，days 是出差天数（根据「下周X」推算成数字）。"
)


def validate(data: dict) -> list:
    """返回错误清单；空列表 = 合格。这就是我们的『验收员』。"""
    errors = []
    if "name" not in data or not isinstance(data["name"], str):
        errors.append("缺少字符串字段 name")
    if "city" not in data or not isinstance(data["city"], str):
        errors.append("缺少字符串字段 city")
    if "days" not in data or not isinstance(data["days"], int):
        errors.append("缺少整数字段 days")
    return errors


def extract(sentence: str, max_retries: int = 2) -> dict:
    messages = [
        {"role": "system", "content": f"你是信息抽取器，只输出 json。{SCHEMA_HINT}"},
        {"role": "user", "content": sentence},
    ]
    for attempt in range(max_retries + 1):
        raw = chat(messages, temperature=0)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            errors = [f"不是合法 JSON：{e}"]
            data = None
        else:
            errors = validate(data)

        if not errors:                       # 合格，交付
            return data

        # 不合格：把错误贴在对话里，打回重写
        print(f"  [第{attempt + 1}次尝试不合格] {errors}")
        messages.append({"role": "assistant", "content": raw})
        messages.append({"role": "user", "content": (
            f"你的输出有问题：{'；'.join(errors)}。"
            f"请修正后重新输出，仍然只输出 json，不要任何解释。要求：{SCHEMA_HINT}"
        )})

    raise ValueError(f"修复 {max_retries} 次后仍不合格")


print(extract("小王下周要去上海出差五天，顺便看望老同学小李。"))
