# 面试考点对照：6-components-advanced

- 课程页面：../6-components-advanced.html
- 主要目标：掌握长列表、滚动容器和高级容器组件

### list-view 和 scroll-view 有什么区别？

- list-view 面向长列表，内部按需渲染，性能更好
- scroll-view 适合内容不多的滚动区域
- list-view 的直接子节点必须是 list-item
- 长列表优先 list-view，不要用 v-for 堆几屏 view

### list-view 使用时的硬性要求有哪些？

- 必须给明确高度，否则无法计算可视区域
- 只支持纵向滚动，横向滚动用 scroll-view
- 下拉刷新要配合 refresher-enabled 和 refresher-triggered
- 触底加载用 scrolltolower，注意节流和 hasMore 判断

### waterflow 适合什么场景？

- 瀑布流、卡片高度不一致的列表
- 子节点使用 waterflow-item
- 需要提前知道或估算列宽
- 数据量大时同样要分页，不要一次灌入

### swiper 使用时要注意什么？

- 轮播项数量少时不要开自动播放，避免干扰阅读
- 图片要固定高度，防止布局跳动
- 指示点、循环、间隔要按场景配置
- 大量图片要注意内存和加载时机

### 滚动容器里嵌套滚动会有什么问题？

- 内外层滚动方向冲突时，手势会被一方吃掉
- 尽量只保留一层滚动
- 必须嵌套时，用 scroll-y / scroll-x 明确方向，并测试真机手势
- 吸顶、悬浮按钮不要放在会滚动的容器里
