/** ToolRegistry：工具的登记处 + 执行处（模块版，无演示代码） */
import { getWeather, calculator } from "./ch5_tool_round";

/** 简易时间工具：返回今天的日期、星期与当前时间 */
export function getNow() {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  const weekdays = ["一", "二", "三", "四", "五", "六", "日"];
  return {
    date: `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`,
    weekday: "周" + weekdays[(now.getDay() + 6) % 7],
    time: `${pad(now.getHours())}:${pad(now.getMinutes())}`,
  };
}

export function searchContacts(keyword: string) {
  const contacts: Record<string, string> = {
    小王: "13800000001", 李工: "13800000002", Alice: "13800000003",
  };
  const hits = Object.fromEntries(
    Object.entries(contacts).filter(([k]) => k.includes(keyword)),
  );
  return { matches: Object.keys(hits).length ? hits : "无匹配联系人" };
}

export class ToolRegistry {
  private tools: Record<string, {
    func: (args: any) => any; description: string; parameters: any;
  }> = {};

  register(name: string, func: (args: any) => any, description: string, parameters: any) {
    this.tools[name] = { func, description, parameters };
  }

  /** 自动生成 API 的 tools 参数——函数与菜单再也不会两处维护 */
  schemas(): any[] {
    return Object.entries(this.tools).map(([name, t]) => ({
      type: "function",
      function: { name, description: t.description, parameters: t.parameters },
    }));
  }

  /** 统一执行入口：查无此工具 / 参数不匹配 / 内部报错，一律转成 error 结果 */
  execute(name: string, args: any): Record<string, any> {
    const t = this.tools[name];
    if (!t) return { error: `未知工具：${name}` };
    try {
      return t.func(args);
    } catch (e) {
      return { error: `${(e as Error).name}: ${(e as Error).message}` };
    }
  }

  names(): string[] { return Object.keys(this.tools); }
}

// ---- 登记通用工具，供后续章节复用 ----
export const registry = new ToolRegistry();
registry.register("get_weather", (a) => getWeather(a.city),
  "查询指定城市当前的天气和气温",
  { type: "object",
    properties: { city: { type: "string", description: "城市名" } },
    required: ["city"] });
registry.register("calculator", (a) => calculator(a.expression),
  "精确计算四则运算表达式",
  { type: "object",
    properties: { expression: { type: "string", description: "算式，如 (12+8)*3" } },
    required: ["expression"] });
registry.register("get_now", () => getNow(),
  "获取今天的日期、星期和当前时间",
  { type: "object", properties: {} });
registry.register("search_contacts", (a) => searchContacts(a.keyword),
  "按姓名关键字查找通讯录电话",
  { type: "object",
    properties: { keyword: { type: "string", description: "姓名或关键字" } },
    required: ["keyword"] });
