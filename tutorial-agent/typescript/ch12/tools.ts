/** tools.ts —— 一号机的百宝箱：注册表 + 五个内置工具 */
import { readFileSync, writeFileSync, existsSync, appendFileSync } from "node:fs";

export class ToolRegistry {
  private tools: Record<string, {
    func: (args: any) => any; description: string; parameters: any;
  }> = {};

  register(name: string, func: (args: any) => any, description: string, parameters: any) {
    this.tools[name] = { func, description, parameters };
  }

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

// ---------- 内置工具 ----------
export function getWeather(city: string) {
  const fakeDb: Record<string, [string, number]> = {
    北京: ["晴", 28], 上海: ["多云", 33], 广州: ["雷阵雨", 31],
  };
  const [weather, temp] = fakeDb[city] ?? ["未知", 25];
  return { city, weather, temp };
}

export function calculator(expression: string) {
  if (!/^[0-9+\-*/(). ]+$/.test(expression)) {
    throw new Error("只支持加减乘除和括号");
  }
  return { result: eval(expression) }; // 教学演示；生产请用安全表达式库
}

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

const NOTE_FILE = "xiaozhi_notes.txt";

export function writeNote(content: string) {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  const stamp = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}`;
  appendFileSync(NOTE_FILE, `[${stamp}] ${content}\n`, "utf-8");
  return { ok: true, saved: content };
}

export function listNotes() {
  if (!existsSync(NOTE_FILE)) return { notes: "（还没有任何笔记）" };
  return { notes: readFileSync(NOTE_FILE, "utf-8").slice(-1000) };
}

export function buildDefaultRegistry(): ToolRegistry {
  const r = new ToolRegistry();
  r.register("get_weather", (a) => getWeather(a.city), "查询指定城市当前的天气和气温",
    { type: "object",
      properties: { city: { type: "string", description: "城市名" } },
      required: ["city"] });
  r.register("calculator", (a) => calculator(a.expression), "精确计算四则运算表达式",
    { type: "object",
      properties: { expression: { type: "string", description: "算式" } },
      required: ["expression"] });
  r.register("get_now", () => getNow(), "获取今天的日期、星期和当前时间",
    { type: "object", properties: {} });
  r.register("write_note", (a) => writeNote(a.content), "把一段内容追加保存到用户的记事本",
    { type: "object",
      properties: { content: { type: "string", description: "要记的内容" } },
      required: ["content"] });
  r.register("list_notes", () => listNotes(), "列出记事本里已有的笔记",
    { type: "object", properties: {} });
  return r;
}
