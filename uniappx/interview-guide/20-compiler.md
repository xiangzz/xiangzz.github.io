# 面试考点对照：20-compiler

- 课程页面：../20-compiler.html
- 主要目标：理解编译器各阶段、多端产物与编译期配置

### 编译器的主要阶段有哪些？

- 解析 uvue、uts、pages.json、manifest.json，建立页面与配置模型
- 转换为 Kotlin / Swift / ArkTS / JavaScript
- 根据条件编译裁剪平台不需要的代码
- 打包编译结果、static 资源与配置

### 各端编译目标是什么？

- Android 编译为 Kotlin，渲染原生视图
- iOS 编译为 Swift，渲染原生视图
- 鸿蒙编译为 ArkTS，渲染原生视图
- Web 与小程序编译为 JavaScript，走 VDOM

### static 目录和其他资源目录有什么区别？

- static 原样拷贝，不参与编译，路径直接写 /static/xxx
- 其他目录参与编译，通常需要 import 后再引用
- 静态资源路径必须能被编译期分析，不要运行时拼接
- 动态路径容易导致 404

### process.env.NODE_ENV 有什么用？

- 运行对应 development，发行对应 production
- 业务代码只读取一个配置出口，不要到处判断
- 自定义环境在 package.json 或 vue-config.js 中配置
- 它是构建开关，不是用户设置

### 什么时候必须重新构建？

- 修改 manifest、pages.json、原生插件、权限、证书后
- 升级 HBuilderX 或插件后出现异常，先清理缓存
- 热更新只替换页面与逻辑，不会应用原生配置
- 不要用清缓存掩盖真实配置错误
