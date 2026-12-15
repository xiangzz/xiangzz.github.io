# 面试考点对照：14-debug-performance

- 课程页面：../14-debug-performance.html
- 主要目标：掌握调试工具、性能指标和兼容性判断

### uni-app x 的 DevTools 能看什么？

- Elements：查看视图树快照
- Network：查看 uni.request、上传、下载
- Storage：查看本地存储
- 只支持标准基座或自定义基座，不支持正式发行包

### 怎么查看真正的原生视图层级？

- Android 用 Android Studio 的 Layout Inspector
- 能看到 UniView、UniTextView、UniImageView 等原生节点
- 用来定位层级过深、尺寸异常、遮挡问题
- 不是所有视图问题都能在 Web 调试里复现

### 页面卡顿通常从哪里查？

- 先看节点数量和嵌套层级
- 再看是否有大列表一次性渲染
- 检查图片尺寸和解码开销
- 检查是否有高频 setData 式的状态更新

### flatten 属性有什么作用？

- 减少不必要的视图层级
- 适合纯文本、简单行布局
- 不能滥用，有交互和复杂样式的节点要谨慎
- 改完要在真机上对比帧率和内存

### 长列表怎么优化？

- 用 list-view 和 list-item，按需渲染
- 分页加载，不要一次请求全部数据
- item 组件保持轻量，避免深层嵌套
- 图片懒加载，固定尺寸

### 动画怎么写更流畅？

- 优先用 transform 和 opacity
- 避免动画过程中触发布局计算
- 一帧的预算是 16ms 左右
- 复杂动画在低端机上单独验证
