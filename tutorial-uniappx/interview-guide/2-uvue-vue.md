# 面试考点对照：2-uvue-vue

- 课程页面：../2-uvue-vue.html
- 主要目标：理解 uvue 单文件组件与组合式 API 的使用边界

### uvue 文件和普通 .vue 文件有什么区别？

- uvue 是 uni-app x 的页面和组件格式，模板里只能使用 uni-app x 组件
- App 端没有 div、span、img 这些 HTML 标签，要用 view、text、image
- 脚本使用 UTS，需要明确类型
- 页面级生命周期由 uni-app x 提供，不是 Web 的 DOM 生命周期

### 为什么推荐组合式 API？

- Vapor 模式只支持 script setup 的组合式写法
- 逻辑可以按功能聚合，便于抽成 composable
- 类型推导更直接，配合 UTS 能获得编译期检查
- 选项式写法在蒸汽模式下不可用，不要混用

### ref 和 reactive 怎么选？

- 基本类型、需要整体替换的对象用 ref，访问时加 .value
- 字段固定的对象可以用 reactive，但不要整体替换
- 解构 reactive 会丢失响应式，必要时用 toRefs
- 团队内统一一种风格，减少“少写 .value”的低级错误

### computed 和 watch 的职责怎么划分？

- computed 只做派生计算，不产生副作用，结果可缓存
- watch 用来做请求、写缓存、埋点等副作用
- 能在模板里直接算的，不要建额外状态
- 需要监听多个来源时用 watch 数组，避免重复请求

### 模板里最常见的坑有哪些？

- v-for 缺少稳定唯一的 key，列表复用后状态错乱
- 用 v-if 和 v-for 套在同一节点上，优先级不直观
- 在模板里写复杂表达式，难读也难调
- 直接修改 props，破坏单向数据流
