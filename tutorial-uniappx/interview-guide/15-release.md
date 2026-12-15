# 面试考点对照：15-release

- 课程页面：../15-release.html
- 主要目标：掌握 Android、iOS、鸿蒙与 Web 的发布流程

### Android 打包前必须确认什么？

- 包名唯一且不可随意更改
- 版本号和版本名规范递增
- 签名证书妥善保存
- 隐私政策、权限声明、备案信息齐全

### APK 和 AAB 怎么选？

- APK 可以直接分发和侧载
- AAB 用于 Google Play，由商店生成设备适配包
- 国内渠道通常仍要 APK
- 无论哪种，都要用正式证书签名

### 渠道包怎么做？

- 在 manifest 的 __hbuilderx.channel_list 中配置渠道
- 运行时通过 uni.getAppBaseInfo().channel 读取
- 渠道信息用于统计和差异化配置
- 每个渠道包都要验证启动和支付等关键流程

### iOS 发布需要哪些材料？

- Apple 开发者账号
- Bundle ID
- 发布证书和描述文件
- App Store 截图、隐私说明、审核信息

### 鸿蒙发布怎么做？

- 使用 DevEco Studio 打开导出的工程
- 配置签名和证书
- 在 launch.json 中配置产物目录
- 按鸿蒙应用市场的规范提交

### wgt 资源包有什么用？

- 用于更新前端资源，不重新安装 App
- 需要校验 appid、版本和编译版本
- 用 uni.installWgt 安装，按策略重启生效
- 原生代码变更不能只靠 wgt 更新

### 隐私合规必须做哪些事？

- 首次启动展示隐私政策并取得同意
- 同意前不初始化涉及隐私的 SDK
- 使用 open-type="agreePrivacyAuthorization" 的按钮完成授权
- 提供撤回同意和查看政策的入口
