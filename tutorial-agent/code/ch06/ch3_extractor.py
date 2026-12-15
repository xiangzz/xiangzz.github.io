"""会议纪要抽取器：从一段话里抽出结构化会议信息"""
import json

from llm import chat

SCHEMA_HINT = (
    '只输出 json 对象：{'
    '"date": 字符串(yyyy-mm-dd，无法确定用"unknown"), '
    '"attendees": 字符串数组(参会人), '
    '"action_items": 对象数组，每项{"owner": 字符串, "task": 字符串}'
    '}'
)


def validate_meeting(data: dict) -> list:
    errors = []
    if not isinstance(data.get("date"), str):
        errors.append("date 必须是字符串")
    if not isinstance(data.get("attendees"), list) or \
            not all(isinstance(x, str) for x in data.get("attendees", [])):
        errors.append("attendees 必须是字符串数组")
    items = data.get("action_items")
    if not isinstance(items, list) or not all(
        isinstance(i, dict) and isinstance(i.get("owner"), str)
        and isinstance(i.get("task"), str) for i in items or []
    ):
        errors.append("action_items 必须是 {owner, task} 对象数组")
    return errors


def extract_meeting(note: str, max_retries: int = 2) -> dict:
    system = f"你是会议纪要抽取器，只输出 json，不要解释。{SCHEMA_HINT}"
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": note},
    ]
    for _ in range(max_retries + 1):
        raw = chat(messages, temperature=0)
        try:
            data = json.loads(raw)
            errors = validate_meeting(data)
        except json.JSONDecodeError:
            errors = ["不是合法 JSON"]
            data = None
        if not errors:
            return data
        messages += [
            {"role": "assistant", "content": raw},
            {"role": "user", "content": f"仍有问题：{'；'.join(errors)}。只输出修正后的 json。"},
        ]
    raise ValueError("抽取失败")


note = (
    "周一（2026-09-07）产品评审会，参加的有老王、小张、Alice。"
    "会上定了两件事：老王本周五前出排期表；Alice 负责写竞品分析，下周一交。"
)

result = extract_meeting(note)
print(json.dumps(result, ensure_ascii=False, indent=2))
