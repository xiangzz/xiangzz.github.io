# 第 1 章 · 大脑初现：第一次对话

> **本章目标**：搞懂"调用大模型"到底是在调用什么，跑通你的第一个程序，并学会三个最基础的控制旋钮：**角色（role）**、**温度（temperature）**、**流式输出（streaming）**。
>
> 完成本章 4 个关卡后，你就拥有了智能体的第一个器官——**大脑**。

**本章关卡**（完成一关，就回 [README 路线图](../README.md#️-学习路线图)打一个勾）：

1. [1.1 环境就绪：发出你的第一次模型请求](#关卡-11-环境就绪发出第一次请求)
2. [1.2 角色分工：认识 system / user / assistant](#关卡-12-角色分工认识-system--user--assistant)
3. [1.3 温度旋钮：控制模型的随机性](#关卡-13-温度旋钮控制模型的随机性)
4. [1.4 流式输出：打字机效果](#关卡-14-流式输出打字机效果)

---

## 1.0 大模型到底是什么

在写代码之前，先建立一个最重要的心智模型：

**大语言模型（LLM）就是一个"文字接龙机器"**。你给它一段文字（提示词），它根据海量文本中学到的规律，预测"接下来最可能出现什么字"，一个字一个字地接下去。

![配图 1-1：大模型文字接龙示意图](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch01-01-text-completion.png/webp)

它有三个你必须知道的特点：

1. **没有状态**：每次调用都是全新的开始，它不记得你上次说过什么（第 4 章我们会解决这个）。
2. **只会输出文字**：它不能查天气、不能算精确的数学、不能操作你的电脑（第 5 章我们会给它装上"手"）。
3. **但什么都懂一点**：语言、代码、常识、推理……这就是它配当"大脑"的原因。

而所谓"调用大模型"，本质上就是**给一个 HTTP 接口发一段文字，收一段文字回来**。第 1 章的所有内容，都是在熟练掌握这一个动作。

🖼️ **配图 1-1 · 文字接龙的大脑**（建议保存为 `images/ch01-01-text-completion.png`）

这张图要表达：输入一段不完整的话，模型像接龙一样一个词一个词地补全输出。

```prompt
# img: images/ch01-01-text-completion.png | 配图 1-1 文字接龙的大脑
画面中央是一个发光的藏青色卡通大脑图标，大脑左侧有一个圆角输入框，框内文字为"今天天气真"三个中文字加一个虚线问号框；大脑右侧有一个圆角输出框，内容为"好，适合出去玩"。从输入框到大脑有三条平行的橙色粗箭头，箭头上分别悬浮着小方块（象征一个一个的词），从大脑到输出框一条青绿色粗箭头。整体表达"文字接龙"概念。
```

---

## 关卡 1.1 · 环境就绪：发出第一次模型请求

### 动手之前：准备三样东西

1. **Python 3.10+**：终端执行 `python3 --version` 确认。
2. **openai SDK**（我们只用这一个第三方库）：`pip install openai`。
3. **一个模型 API Key**：任选一家 OpenAI 兼容服务（OpenAI / DeepSeek / 通义 / 智谱 / Moonshot / 本地 Ollama 均可），然后在终端设置环境变量：

```bash
export OPENAI_API_KEY="你的Key"
export OPENAI_BASE_URL="https://api.deepseek.com/v1"   # 可选，用官方 OpenAI 可不填
export MODEL_NAME="deepseek-chat"                      # 可选，默认 gpt-4o-mini
```

> Windows 用户请用 `set` 或 `$env:` 语法，或把环境变量写进系统设置。用 Ollama 的话把 `OPENAI_BASE_URL` 设为 `http://localhost:11434/v1`，Key 随便填一个字符串。

### 建一个 `llm.py`：全书共用的"模型连接器"

从现在起，本书所有代码都放在同一个文件夹里（比如 `chapter01/`）。先创建第一个文件——它封装了"连接模型"这个动作，后面每一章都会 `import` 它：

<!-- file: llm.py -->
```python
"""llm.py —— 全书共用的「模型连接器」"""
import os

from openai import OpenAI


def _build_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")  # 不设置则使用 OpenAI 官方地址
    if not api_key:
        raise RuntimeError(
            "没有找到 OPENAI_API_KEY，请先在终端执行：\n"
            '  export OPENAI_API_KEY="你的Key"\n'
            "（本地 Ollama 用户：设置 OPENAI_BASE_URL=http://localhost:11434/v1）"
        )
    return OpenAI(api_key=api_key, base_url=base_url)


client = _build_client()
MODEL = os.getenv("MODEL_NAME", "gpt-4o-mini")


def chat(messages: list, **kwargs) -> str:
    """发送一轮对话，直接返回助手的回复文本。

    messages 的格式形如：
        [{"role": "user", "content": "你好"}]
    """
    resp = client.chat.completions.create(model=MODEL, messages=messages, **kwargs)
    return resp.choices[0].message.content
```

### 你的第一个程序

<!-- file: ch1_hello.py -->
```python
"""你的第一个大模型程序"""
from llm import chat

messages = [
    {"role": "user", "content": "你好！请用一句话介绍你自己。"},
]

reply = chat(messages)
print(reply)
```

运行：

```bash
python ch1_hello.py
```

你会看到类似这样的输出（内容因模型而异）：

```text
我是一个 AI 助手，可以回答问题、帮忙写作和翻译，也可以陪你聊天。
```

### 刚刚发生了什么

回顾一下 `chat()` 里那行核心代码，拆开看每个参数：

- `model=MODEL`：用哪个大脑。换一个字符串，就换了一个大脑。
- `messages=[...]`：你给模型的**全部输入**。注意它是**一个列表**——这个列表会贯穿全书，从一章的"一句话"长成第 11 章"完整的对话历史 + 记忆 + 计划"。
- `resp.choices[0].message.content`：模型返回的结构里套了几层（可选答案 → 第一条 → 消息 → 正文），我们取的只是正文文字。

**小实验**：把 `content` 换成 `"用文言文介绍你自己"`，再跑一次。你已经会"改需求"了——这就是提示词工程的最小形态。

---

## 关卡 1.2 · 角色分工：认识 system / user / assistant

### 概念：messages 里的三种角色

`messages` 列表里的每条消息都有一个 `role`，只有三种：

| 角色 | 谁在说话 | 作用 |
|---|---|---|
| `system` | 剧本的导演 | 给模型设定身份、规则，优先级最高 |
| `user` | 用户 | 提问、下指令 |
| `assistant` | 模型自己 | 模型说过的话（也是它"记忆"的一部分） |

![配图 1-2：三种角色示意图](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch01-02-roles.png/webp)

一个关键认知：**模型只看 messages 列表来决定说什么**。如果你在列表里塞一条 `assistant` 消息，模型就把它当成"自己已经说过的话"——这个技巧马上就能看到威力。

🖼️ **配图 1-2 · 对话的三种角色**（建议保存为 `images/ch01-02-roles.png`）

这张图要表达：messages 像一个剧本列表，三种角色各司其职，一起送进大脑。

```prompt
# img: images/ch01-02-roles.png | 配图 1-2 对话的三种角色
画面左侧竖直排列三张圆角对话气泡卡片，从上到下分别是：深蓝色卡片标有"system"，旁边小字"导演：设定规则"；橙色卡片标有"user"，小字"用户：提问"；青绿色卡片标有"assistant"，小字"模型：回答"。三张卡片用细线汇聚到右侧一个藏青色卡通大脑图标。卡片间有细虚线表示按顺序阅读。
```

### 动手：让"已经说过的话"影响模型

<!-- file: ch1_roles.py -->
```python
"""体验三种角色的作用"""
from llm import chat

# 场景 A：只有 user，模型自由发挥
messages_a = [
    {"role": "user", "content": "今天天气怎么样？"},
]
print("A（无角色设定）:", chat(messages_a))

# 场景 B：用 system 给模型一个身份
messages_b = [
    {"role": "system", "content": "你是一位说话简短粗犷的海盗船长。"},
    {"role": "user", "content": "今天天气怎么样？"},
]
print("B（system 设定为海盗）:", chat(messages_b))

# 场景 C：塞入一条 assistant 消息，让模型"顺着"自己说过的话说
messages_c = [
    {"role": "user", "content": "我们来玩成语接龙，我先说：一马当先。"},
    {"role": "assistant", "content": "先发制人。"},   # 假装模型已经接了"先"字
    {"role": "user", "content": "该你了。"},
]
print("C（接龙被操纵）:", chat(messages_c))
```

运行后观察三个回答的差异。场景 C 里，模型会接"人"字开头的成语——因为你伪造了它的"上一句话"。

### 刚刚发生了什么

- 场景 A：模型只能瞎猜你在哪，泛泛而谈。
- 场景 B：`system` 在整场对话开始前就"定型"了模型的行为，这就是**系统提示词**——第 2 章的主角。
- 场景 C：`assistant` 消息 = 模型的"既成事实"。**所谓多轮对话的记忆，本质就是把历史的 assistant 消息留在列表里**——埋个伏笔，第 4 章见。

---

## 关卡 1.3 · 温度旋钮：控制模型的随机性

### 概念：模型每一步都在"掷骰子"

前面说过，模型是按概率接龙的：接"今天天气真"之后，"好"可能是 60%，"不错"可能是 20%……**温度（temperature）**这个参数控制它多大胆：

- `temperature → 0`：永远挑概率最大的词。输出稳定、保守、可复现。
- `temperature → 1.0`：正常发挥。
- `temperature → 1.5+`：经常抽到冷门词。有创造力，也可能语无伦次。

![配图 1-3：温度旋钮示意图](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch01-03-temperature.png/webp)

什么时候用低温度？让模型**提取信息、输出 JSON、执行工具**的时候——我们要它准，不要它创造（第 3、5 章会默认调低）。什么时候用高温度？起名字、写文案、头脑风暴。

🖼️ **配图 1-3 · 温度旋钮**（建议保存为 `images/ch01-03-temperature.png`）

这张图要表达：同一个大脑配一个旋钮，左端"精确"右端"创意"。

```prompt
# img: images/ch01-03-temperature.png | 配图 1-3 温度旋钮
画面中央一个藏青色卡通大脑，头顶有一个大号橙色圆形旋钮开关，旋钮指针指向左侧刻度"0"。画面左侧三分之一区域是整齐排列的相同方块，标注小字"精确·可复现"；右侧三分之一区域是五彩斑斓、大小不一的星形和气泡，标注小字"创意·随机"。从左到右背景色由浅灰蓝渐变为暖橙色。
```

### 动手：同一问题，两种温度

<!-- file: ch1_temperature.py -->
```python
"""对比不同温度下的输出"""
from llm import chat

question = [{"role": "user", "content": "给一款咖啡店的新品起一个有创意的名字。"}]

print("== 温度 0：两次几乎一样 ==")
print(chat(question, temperature=0))
print(chat(question, temperature=0))

print("\n== 温度 1.5：两次天差地别 ==")
print(chat(question, temperature=1.5))
print(chat(question, temperature=1.5))
```

预期效果：温度 0 的两次输出**完全相同**（或高度相似）；温度 1.5 的两次给你两个画风完全不同的名字。

### 刚刚发生了什么

`chat()` 里的 `**kwargs` 把 `temperature` 原样传给了 API。记住这个经验：**我们不必记住 API 的所有参数，只把它们当作大脑上的一个个旋钮**。常用的还有 `max_tokens`（限制回复长度）——第 6 章工具调用时会用到。

**小实验**：把问题换成"1+1等于几"，用温度 1.5 跑几次。你会发现对确定性事实，高温度通常也没关系——但保险起见，"求准"的任务永远用低温度。

---

## 关卡 1.4 · 流式输出：打字机效果

### 概念：模型其实一直在"逐字"生成

模型本来就是逐词生成的，但默认 API 会**等全文写完才一次性返回**。长回答时用户会盯着空屏幕干等。打开 `stream=True`，服务器就会把每个词生成时立刻推给你——这就是 ChatGPT 界面"打字机效果"的原理。

![配图 1-4：流式输出示意图](https://s1.tuoguanyun.cn/autoupload/d75wz/tutorial-agent/ch01-04-streaming.png/webp)

🖼️ **配图 1-4 · 流式输出**（建议保存为 `images/ch01-04-streaming.png`）

这张图要表达：两种返回方式的对比——整块返回 vs 一滴滴流式返回。

```prompt
# img: images/ch01-04-streaming.png | 配图 1-4 流式输出
左右对比图。左半部分：藏青色服务器图标一次性吐出一个大圆角方块文档，下方标注"等全部完成"，一个用户图标在长时间等待，头顶有省略号气泡。右半部分：同一服务器图标连续滴出一串橙色小水滴，每滴水里有一个汉字，水滴排成流向用户图标的弧线，用户图标面带微笑，下方标注"边生成边看到"。中间一条竖直浅灰虚线分隔左右。
```

### 动手：把回复一个字一个字打印出来

这次不用 `chat()`，直接用底层的 `client`（因为 `chat()` 返回的是拼好的完整字符串）：

<!-- file: ch1_stream.py -->
```python
"""流式输出：打字机效果"""
from llm import client, MODEL

stream = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": "你是一位诗人，回答问题前先写两句相关的诗。"},
        {"role": "user", "content": "月亮为什么会发光？"},
    ],
    stream=True,   # 关键：打开流式开关
)

for chunk in stream:
    piece = chunk.choices[0].delta.content  # 每次只到一小片文字，可能为 None
    if piece:
        print(piece, end="", flush=True)    # flush=True 让字符立刻显示
print()  # 最后换行
```

运行后你能看到文字一行行"长"出来，而不是等 10 秒后整段弹出。

### 刚刚发生了什么

- `stream=True` 时，API 返回的不再是"一条完整消息"，而是**一串 chunk（小块）**，每个 chunk 里通常只有一两个词。
- `delta.content` 就是这个小块里的增量文字；开头结尾有些块没有内容（为 `None`），要跳过。
- **对体验的意义**：第 11 章的成品「一号机」会保留这个特性——智能体思考时用户能看到它在"说话"，等待焦虑大幅下降。

---

## 本章小结

你现在的智能体只有一颗裸的大脑，但已经掌握了与它对话的全部基础动作：

| 学会了 | 对应概念 | 后面哪里会用 |
|---|---|---|
| 发消息、收回复 | chat completion | 一切的一切 |
| 三种角色 | system / user / assistant | 第 2 章人格、第 4 章记忆 |
| 温度旋钮 | temperature | 第 3 章起所有"求准"场景 |
| 流式输出 | stream | 第 11 章成品体验 |

**Agent 进化状态**：🧠 大脑（裸）——会说话，但没性格、没记忆、没手脚。

---

## ✅ 打卡：更新你的 Roadmap

回到 [README 学习路线图](../README.md#️-学习路线图)，把 **1.1 ～ 1.4** 四个关卡勾选为已完成：

- [x] 1.1 环境就绪：发出你的第一次模型请求
- [x] 1.2 角色分工：认识 system / user / assistant
- [x] 1.3 温度旋钮：控制模型的随机性
- [x] 1.4 流式输出：打字机效果

（学生请自行把 `[ ]` 改成 `[x]`）

---

## 📝 练习题

> 📚 每道题都有参考答案与思路，见[附录 A · 参考答案](appendix-answers.md)。做完再看，别偷看。

1. 让模型分别以"幼儿园老师""律师""科幻小说家"三种 `system` 身份回答"什么是黑洞"，观察语气差异。
2. 修改 `ch1_temperature.py`：循环温度 `0 / 0.7 / 1.5` 各采样 3 次，肉眼评估稳定性。
3. 【思考】如果把 `assistant` 消息和 `user` 消息全部删掉、只留 `system`，模型还能"接龙"吗？动手验证你的猜想。
4. 【预习】模型说"我无法获取实时天气"——你觉得问题出在大脑，还是大脑没有的东西？

下一章：[第 2 章 · 塑造人格：系统提示词](02-system-prompt.md) →
