"""tools.py —— 一号机的百宝箱：注册表 + 五个内置工具（源自第 5、6 章）"""
import datetime
import os
import re


class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, name: str, func, description: str, parameters: dict):
        self._tools[name] = {"func": func, "description": description,
                             "parameters": parameters}

    def schemas(self) -> list:
        return [{"type": "function",
                 "function": {"name": n, "description": t["description"],
                              "parameters": t["parameters"]}}
                for n, t in self._tools.items()]

    def execute(self, name: str, args: dict) -> dict:
        if name not in self._tools:
            return {"error": f"未知工具：{name}"}
        try:
            return self._tools[name]["func"](**args)
        except TypeError as e:
            return {"error": f"参数不匹配：{e}"}
        except Exception as e:
            return {"error": f"{type(e).__name__}: {e}"}

    def names(self) -> list:
        return list(self._tools)


# ---------- 内置工具 ----------
def get_weather(city: str) -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33), "广州": ("雷阵雨", 31)}
    weather, temp = fake_db.get(city, ("未知", 25))
    return {"city": city, "weather": weather, "temp": temp}


def calculator(expression: str) -> dict:
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
        raise ValueError("只支持加减乘除和括号")
    return {"result": eval(expression)}       # 教学演示；生产请用 ast 方案


def get_now() -> dict:
    now = datetime.datetime.now()
    return {"date": now.strftime("%Y-%m-%d"),
            "weekday": "周" + "一二三四五六日"[now.weekday()],
            "time": now.strftime("%H:%M")}


NOTE_FILE = "xiaozhi_notes.txt"

def write_note(content: str) -> dict:
    with open(NOTE_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.datetime.now():%Y-%m-%d %H:%M}] {content}\n")
    return {"ok": True, "saved": content}


def list_notes() -> dict:
    if not os.path.exists(NOTE_FILE):
        return {"notes": "（还没有任何笔记）"}
    with open(NOTE_FILE, encoding="utf-8") as f:
        return {"notes": f.read()[-1000:]}


def build_default_registry() -> ToolRegistry:
    r = ToolRegistry()
    r.register("get_weather", get_weather, "查询指定城市当前的天气和气温",
               {"type": "object",
                "properties": {"city": {"type": "string", "description": "城市名"}},
                "required": ["city"]})
    r.register("calculator", calculator, "精确计算四则运算表达式",
               {"type": "object",
                "properties": {"expression": {"type": "string", "description": "算式"}},
                "required": ["expression"]})
    r.register("get_now", get_now, "获取今天的日期、星期和当前时间",
               {"type": "object", "properties": {}})
    r.register("write_note", write_note, "把一段内容追加保存到用户的记事本",
               {"type": "object",
                "properties": {"content": {"type": "string", "description": "要记的内容"}},
                "required": ["content"]})
    r.register("list_notes", list_notes, "列出记事本里已有的笔记",
               {"type": "object", "properties": {}})
    return r
