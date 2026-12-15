# 面试考点对照：8-lifecycle-api

- 课程页面：../8-lifecycle-api.html
- 主要目标：掌握页面、应用生命周期和常用 API 的调用时机

### 页面生命周期有哪些？

- onLoad：接收参数，只执行一次
- onPageShow：页面每次显示
- onReady：首次渲染完成
- onPageHide：页面隐藏
- onUnload：页面销毁，做清理

### onLoad 和 onPageShow 怎么选？

- 只需要初始化一次的数据放 onLoad
- 每次回到页面都要刷新的数据放 onPageShow
- 注意 onPageShow 可能频繁触发，要加节流或条件判断
- 不要在两个钩子里重复发同一个请求

### App.uvue 里的生命周期有什么用？

- onLaunch：应用启动，做初始化、读取登录态
- onShow / onHide：前后台切换，暂停计时器、刷新数据
- onError：捕获同步错误，上报日志
- 异步错误不会被 onError 捕获，要自己 try/catch

### 页面销毁时要做哪些清理？

- 清除定时器和延时任务
- 取消未完成的请求或忽略回调
- 移除事件监听和订阅
- 释放原生对象和大图资源

### onError 能捕获所有错误吗？

- 只能捕获同步执行的错误
- Promise 拒绝、异步回调里的异常要单独处理
- 全局兜底不能替代局部错误处理
- 上报日志时要带页面、版本、设备信息
