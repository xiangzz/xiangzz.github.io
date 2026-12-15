# 面试考点对照：0-preliminary

- 课程页面：../0-preliminary.html
- 主要目标：把“uni-app x 是什么、怎么跑起来、适合做什么”说清楚

### uni-app x 和 uni-app 的核心区别是什么？

- uni-app 的逻辑层是 JavaScript，App 端通过 JSCore 运行，视图层是 WebView 或原生渲染
- uni-app x 的逻辑层是 UTS，App 端直接编译成 Kotlin / Swift / ArkTS，不再经过 JS 引擎
- uvue 页面在 App 端编译为原生视图，没有 WebView 这层开销
- 因此 uni-app x 的性能上限更高，但生态和兼容性需要按平台逐项确认

### Vapor 模式和 VDOM 模式怎么选？

- Vapor 是 uni-app x 面向 App 端的新渲染模式，编译为原生视图，性能和内存更好
- VDOM 模式沿用虚拟 DOM，主要覆盖 Web 和小程序
- 新建 App 项目优先 Vapor；需要兼容 Web / 小程序时，先查目标平台的兼容性表
- 不是所有组件和 API 在两种模式下行为都一致，跨端项目要逐项验证

### UTS 是什么？为什么不继续用 JavaScript？

- UTS 是面向多端的强类型语言，语法接近 TypeScript
- 编译到 Android 是 Kotlin，iOS 是 Swift，鸿蒙是 ArkTS，Web 是 JavaScript
- 强类型让编译期就能发现类型错误，也方便直接调用原生 API
- 代价是不能直接复用大量 JS 库，需要按 UTS 的类型规则改写

### uni-app x 适合哪些项目？

- 适合：性能敏感、需要调用原生能力、以 App 为主、团队能接受新生态
- 谨慎：强依赖大量 npm 包、必须一次覆盖所有小程序、历史 uni-app 项目平滑迁移
- 判断标准不是“能不能做”，而是“目标平台的兼容性表是否覆盖你的功能”
- 教学项目可以大胆用；商业项目要先做技术验证

### 学习 uni-app x 的合理顺序是什么？

- 先跑通一个页面，理解 uvue、UTS、pages.json 三者的关系
- 再学布局、组件、路由和生命周期，这些决定页面能不能写对
- 然后补数据层、存储、调试和性能，决定项目能不能用
- 最后做完整项目并打包上架，过程中查兼容性表和更新日志
