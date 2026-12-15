# 面试考点对照：9-uts-basic

- 课程页面：../9-uts-basic.html
- 主要目标：掌握 UTS 的类型系统与和 TypeScript 的差异

### UTS 和 TypeScript 最大的差异是什么？

- UTS 是编译型强类型语言，最终编译到 Kotlin、Swift、ArkTS、JS
- 类型必须明确，不能依赖运行时推断兜底
- 没有 undefined，空值统一用 null 表达
- 标准库和内置对象与浏览器环境不同

### type 和 interface 怎么选？

- 数据结构用 type，组合、联合、字面量类型更方便
- 需要被类实现或声明合并时用 interface
- 跨文件复用时注意导入方式和编译目标
- 不要用 any 逃避类型检查

### 为什么 UTS 里没有 undefined？

- UTS 的空值模型统一为 null
- 可选属性、可选参数用 ? 或 | null 表达
- 访问可能为空的字段前要判空
- 不要把 JS 里“未定义”的习惯带过来

### 对象字面量有什么限制？

- 必须有明确的类型上下文
- 字段名和类型要与目标类型一致
- 不能随意增删字段
- 复杂 JSON 用 UTSJSONObject 或定义类型后解析

### UTSJSONObject 适合什么场景？

- 结构不固定的 JSON 数据
- 快速读取第三方接口字段
- 需要动态遍历键值
- 业务代码仍建议转成明确的类型
