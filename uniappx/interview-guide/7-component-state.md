# 面试考点对照：7-component-state

- 课程页面：../7-component-state.html
- 主要目标：掌握组件边界、props、emit、slot 与状态管理

### 什么时候应该拆组件？

- 一段 UI 在多个页面复用
- 一个页面内部职责明显可分
- 状态和交互可以独立描述
- 不要按行数拆，按职责拆

### props 在 UTS 里怎么写？

- 用类型声明：defineProps<{ title : string }>()
- 需要默认值时用 withDefaults
- 对象和数组要定义明确的 type，不要用 Object 或 any
- 子组件不要直接修改 props

### emit 怎么写才安全？

- 用类型签名声明事件名和参数：defineEmits<{ (e : 'select', id : string) : void }>()
- 事件名用动词或“名词 + 动作”
- 父组件监听时参数类型要一致
- 不要用事件传递巨大对象，传 id 让父组件取数据

### v-model 的原理是什么？

- 展开为 :modelValue 和 @update:modelValue
- 子组件收到值后通过事件回传新值
- 表单类组件统一遵循这个约定
- 多个 v-model 可以用具名参数

### 跨页面共享状态怎么做？

- 简单场景用 Pinia，按业务域拆 store
- 只读派生数据用 getter / computed
- 需要持久化的字段单独写入本地缓存
- 不要把所有状态塞进一个全局对象
