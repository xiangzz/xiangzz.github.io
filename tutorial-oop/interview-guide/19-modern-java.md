# 面试考点对照：19-modern-java

- 课程页面：../19-modern-java.html
- 主要目标：围绕 Java 9–21 的语言演进，讲清“哪个版本引入、边界在哪、什么场景不该用”

## 语法演进（摘录）

### var 是动态类型吗？

- 不是。`var` 只是局部变量的类型推断，类型在编译期就已确定，字节码中没有 `var`
- 使用限制：
  - 只能用于局部变量，且必须有初始值
  - 不能用于字段、方法参数、返回值
  - `var x = null` 无法推断，编译报错
- Java 11 起 lambda 形参也可以写 `var`，主要用于给形参加注解
- 判断标准是可读性：省略类型后读者仍能立刻看懂，才适合用

### 文本块的缩进是怎么计算的？

- 公共缩进由**内容行和结束定界符 `"""`** 共同决定，编译器按最小缩进统一剥离
- 起始 `"""` 后必须换行；结束定界符放得越靠左，保留的缩进越多
- 行尾 `\` 可以去掉换行，`\s` 用于保留行尾空格
- 文本块不会“自动 trim 所有空格”，也不会清理行尾空白

### switch 表达式里 break 和 yield 有什么区别？

- 箭头分支 `case A -> ...` 不会穿透，不需要 `break`
- 箭头分支需要多行逻辑时用代码块，并用 `yield` 返回表达式的值
- `break` 用于传统冒号分支；`yield` 只用于 switch 表达式的代码块
- switch 表达式必须穷尽所有可能值，否则编译失败

### record 与普通类、Lombok 有什么区别？

- record 是 Java 16 的语言特性，编译器自动生成私有 final 字段、规范构造器、访问器、`equals`、`hashCode`、`toString`
- 访问器没有 get 前缀，例如 `point.x()` 而不是 `getX()`
- record 是 final 类，不能继承；不能声明额外的实例字段
- 紧凑构造器可以集中做参数校验
- Lombok 是注解处理器，生成代码但不改变类型语义；record 是编译期语言特性
- 不适合场景：需要可变状态的对象、依赖无参构造器的 JPA 实体

### sealed 的子类有什么约束？为什么能让 switch 穷尽？

- 子类型必须声明为 `final`、`sealed` 或 `non-sealed`
- 子类型必须在同一个模块（或同一个包）中；同包时可以省略 `permits`
- sealed 让编译器知道全部直接子类型，因此 switch 不需要 `default` 也能通过穷尽检查
- 典型组合：`sealed interface` + `record` 子类型 + switch 模式匹配，用来表达封闭的类型集合

### instanceof 模式匹配和 switch 模式匹配分别从哪个版本正式可用？

- `instanceof` 模式匹配：Java 16 正式（JEP 394）
- switch 模式匹配：Java 21 正式（JEP 441）；Java 17–20 是预览特性，需要 `--enable-preview`
- `case null` 需要在 switch 中显式处理，省略时传入 null 会抛 `NullPointerException`
- `when` 是守卫条件；分支顺序敏感，具体类型要写在宽泛类型前面
- record 解构模式（如 `case Point(int x, int y)`）也是 Java 21 正式特性

### List.of、Arrays.asList、Stream.toList() 有什么区别？

- `Arrays.asList`：长度固定，可以 `set`，元素可为 null；底层是数组视图
- `List.of`：完全不可变，`add/remove/set` 都会抛 `UnsupportedOperationException`，且拒绝 null
- `Stream.toList()`：Java 16 引入，返回不可变列表，但**允许 null 元素**
- `Collectors.toUnmodifiableList()`：不可变且拒绝 null，与 `Stream.toList()` 在 null 处理上不同

### 虚拟线程为什么不需要池化？什么是 pinning？

- 虚拟线程由 JVM 调度到少量载体线程（carrier thread）上，创建和切换成本远低于平台线程
- 池化的目的是复用昂贵资源；虚拟线程本身很便宜，按任务创建即可，池化反而限制调度
- 适用 IO 密集任务；CPU 密集任务仍应使用固定大小的平台线程池
- pinning：虚拟线程在阻塞时无法释放载体线程的现象。旧版本中在 `synchronized` 块里阻塞会被钉住
- JDK 24 起（JEP 491）`synchronized` 阻塞不再导致 pinning；`ReentrantLock` 一直可以避免
- 结构化并发截至 JDK 25 仍是预览特性，生产环境慎用
