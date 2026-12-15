# 面试考点对照：10-uts-advanced

- 课程页面：../10-uts-advanced.html
- 主要目标：掌握条件编译、原生调用与异步处理

### 平台条件编译怎么写？

- 用 // #ifdef APP-ANDROID 这样的注释包裹代码
- 支持 APP-ANDROID、APP-IOS、APP-HARMONY、WEB、MP-WEIXIN 等条件
- 条件编译在编译期生效，不满足的代码不会进入产物
- 不要把核心业务逻辑散落在大量条件分支里

### UTS 怎么调用原生能力？

- 优先使用 uni-app x 已封装的 API
- 没有现成 API 时，通过 UTS 插件或原生 SDK 桥接
- Android 侧最终是 Kotlin，iOS 侧是 Swift
- 原生对象要注意生命周期和释放

### 不同平台的 API 差异怎么处理？

- 先查兼容性表，确认 API 在目标平台是否存在
- 用条件编译隔离平台实现，对外暴露统一接口
- 无法支持的功能要有降级方案
- 每个平台都要真机验证

### 异步代码怎么写更稳？

- 统一用 async/await，并配 try/catch
- 注意 uni.request 在 App 端返回的是任务对象，不是 Promise
- 并发请求用 Promise.all，但要处理部分失败
- 组件销毁后要忽略迟到的回调

### 什么时候该写原生插件？

- 官方 API 和插件市场都满足不了
- 需要接入特定厂商 SDK
- 性能瓶颈必须下沉到原生
- 先评估维护成本和多端一致性
