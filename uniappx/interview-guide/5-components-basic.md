# 面试考点对照：5-components-basic

- 课程页面：../5-components-basic.html
- 主要目标：掌握 view、text、image、button、input 等基础组件

### view 和 Web 的 div 有什么不同？

- view 是 flex 容器，默认不是块级流式布局
- 没有语义化标签，结构靠嵌套和 class 表达
- 点击事件用 @click，不是原生 DOM 事件模型
- 层级越少，渲染成本越低

### text 组件有什么使用限制？

- 文本必须放在 text 里，直接写裸文本在部分平台不保证渲染
- text 可以嵌套 text，用于局部样式
- 长文本要注意换行和省略策略
- 不要把 text 当容器去包 view

### image 的 mode 怎么选？

- aspectFit：完整显示，可能留白，适合商品图、封面
- aspectFill：填满容器，可能裁剪，适合头像、背景
- scaleToFill：拉伸变形，一般不用
- 固定宽高能减少布局抖动

### button 和 view 做按钮有什么区别？

- button 有原生样式、点击态和无障碍语义
- 开放能力（如客服、分享、隐私授权）依赖 button 的 open-type
- 纯展示型按钮可以用 view，但要注意点击反馈和可访问性
- 禁用态要同时处理样式和点击逻辑

### input 常见问题有哪些？

- 受控写法用 :value 加 @input，不要直接改 value
- 键盘类型、最大长度、聚焦状态要显式配置
- 输入法组合输入时不要频繁触发请求
- 表单校验放在提交前和失焦时，不要每次按键都弹错
