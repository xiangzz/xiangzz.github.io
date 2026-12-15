"""ToolRegistry：登记一次，菜单自动生成，执行统一入口"""


class ToolRegistry:
    def __init__(self):
        self._tools = {}  # name -> {"func": 函数, "description": 描述, "parameters": 参数schema}

    def register(self, name: str, func, description: str, parameters: dict):
        self._tools[name] = {
            "func": func,
            "description": description,
            "parameters": parameters,
        }

    def schemas(self) -> list:
        """自动生成 API 的 tools 参数——函数与菜单再也不会两处维护"""
        return [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": t["description"],
                    "parameters": t["parameters"],
                },
            }
            for name, t in self._tools.items()
        ]

    def execute(self, name: str, args: dict) -> dict:
        """统一执行入口：查无此工具 / 参数不匹配 / 内部报错，一律转成 error 结果"""
        if name not in self._tools:
            return {"error": f"未知工具：{name}"}
        try:
            return self._tools[name]["func"](**args)
        except TypeError as e:
            return {"error": f"参数不匹配：{e}"}
        except Exception as e:
            return {"error": f"{type(e).__name__}: {e}"}


# ---- 登记两个工具试试 ----
import datetime
import json
import re


def get_weather(city: str) -> dict:
    fake_db = {"北京": ("晴", 28), "上海": ("多云", 33)}
    weather, temp = fake_db.get(city, ("未知", 25))
    return {"city": city, "weather": weather, "temp": temp}


def calculator(expression: str) -> dict:
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
        raise ValueError("只支持加减乘除和括号")
    return {"result": eval(expression)}   # 教学演示；生产代码请用 ast 白名单方案


registry = ToolRegistry()
registry.register(
    "get_weather", get_weather,
    "查询指定城市当前的天气状况和气温",
    {"type": "object",
     "properties": {"city": {"type": "string", "description": "城市名"}},
     "required": ["city"]},
)
registry.register(
    "calculator", calculator,
    "精确计算四则运算表达式",
    {"type": "object",
     "properties": {"expression": {"type": "string", "description": "算式，如 (12+8)*3"}},
     "required": ["expression"]},
)

if __name__ == "__main__":
    print(json.dumps(registry.schemas(), ensure_ascii=False, indent=2)[:200], "...")
    print(registry.execute("calculator", {"expression": "(12+8)*3"}))
    print(registry.execute("get_weather", {"city": "北京"}))
    print(registry.execute("hack_the_planet", {}))   # 未知工具 → error 结果，不崩溃
