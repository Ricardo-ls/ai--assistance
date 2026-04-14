# 逐文件索引（File-by-File Guide）

本文件用于回答“项目里每个文件分别是做什么的”。  
考虑到老师可能不仅会看代码，还会看补充材料，所以这里对当前仓库中的主要文件和样例文件都做了解释。

## 1. 根目录文件

### `README.md`

项目总说明文档。  
作用：

- 介绍项目目标
- 说明运行方式
- 解释风险治理和数据隔离
- 指向 glossary、附录和逐文件索引

### `app.py`

主应用文件，是整个项目的控制中心。  
作用：

- 接收自然语言输入
- 识别用户意图
- 选择工具
- 控制风险逻辑
- 保存 JSON 结果
- 写日志
- 启动本地 Web UI
- 处理高风险邮件确认发送

### `tools.py`

工具定义文件。  
作用：

- 定义工具元信息结构 `ToolSpec`
- 声明风险等级常量
- 定义 `search_docs`
- 定义 `read_calendar`
- 定义 `draft_email`
- 定义 `send_email`
- 建立 `TOOL_REGISTRY`

### `requirements.txt`

依赖说明文件。  
当前项目只使用 Python 标准库，因此文件中说明“不依赖外部第三方包”。  
这个文件仍然保留，是为了让仓库结构完整，也方便未来扩展。

### `start_assistant.command`

用于快速启动项目的命令脚本。  
作用：

- 优先尝试使用已有虚拟环境中的 Python
- 如果没有，则回退到系统 `python3` 或 `python`
- 运行 `app.py`

这个文件适合课堂演示时双击或直接执行。

### `open_assistant.command`

另一个启动入口脚本。  
作用更简单，直接调用本机 Python 启动 `app.py`。  
它适合作为备用启动方式。

### `last_launch_url.txt`

记录最近一次启动网页界面的本地地址。  
因为项目支持自动寻找空闲端口，所以该文件可以帮助用户快速找到最新页面地址。

### `.gitignore`

Git 忽略规则文件。  
当前主要用于忽略：

- `.DS_Store`
- `__pycache__/`
- `*.pyc`

这样可以避免把系统缓存文件提交到仓库中。

## 2. 文档目录 `docs/`

### `docs/GLOSSARY.md`

术语表文件。  
作用：

- 解释 AI assistant、tool calling、risk level 等关键词
- 帮助老师或读者快速读懂项目语境
- 适合直接作为课程报告 glossary 的基础

### `docs/APPENDIX.md`

附录说明文件。  
作用：

- 解释系统架构
- 总结代码核心逻辑
- 给出论文附录应该放什么内容的建议
- 说明为什么代码更适合放附录而非正文

### `docs/FILE_INDEX.md`

当前这个文件。  
作用：

- 逐文件解释仓库内容
- 让读者知道每个文件存在的意义
- 回答老师对“补充材料”结构的潜在疑问

## 3. 日志目录 `logs/`

### `logs/assistant.log`

系统日志文件。  
作用：

- 记录工具调用
- 记录风险等级
- 记录动作类型，例如 `requested`、`executed`、`blocked`
- 为项目提供审计轨迹

这是项目“透明性”和“问责性”的直接证据之一。

## 4. 测试与生产数据目录

项目中的 JSON 文件不是杂乱输出，而是演示系统运行结果的重要样例。  
它们也说明项目确实实现了测试与生产环境隔离。

### 4.1 `data/test/`

这里保存测试环境下的执行记录。

#### `data/test/search_docs_20260414T133257Z.json`

一次低风险搜索记录，说明系统能在测试环境中保存文档检索结果。

#### `data/test/search_docs_20260414T133405Z.json`

另一次低风险搜索样例，用于展示同一工具的多次执行记录。

#### `data/test/search_docs_20260414T133632Z.json`

测试环境中的搜索记录，体现时间戳命名规则。

#### `data/test/search_docs_20260414T134010Z.json`

测试环境搜索输出样例，说明记录是可持续累积的。

#### `data/test/search_docs_20260414T134023Z.json`

搜索记录样例，体现项目的审计可追踪性。

#### `data/test/search_docs_20260414T134209Z.json`

低风险搜索 JSON 样例。

#### `data/test/search_docs_20260414T155444Z.json`

低风险搜索执行结果样例。

#### `data/test/search_docs_20260414T160100Z.json`

低风险搜索执行结果样例。

#### `data/test/search_docs_20260414T161228Z.json`

低风险搜索执行结果样例。

#### `data/test/search_docs_20260414T161317Z.json`

低风险搜索执行结果样例。

#### `data/test/search_docs_20260414T161909Z.json`

低风险搜索执行结果样例。

#### `data/test/search_docs_20260414T162120Z.json`

低风险搜索执行结果样例。

#### `data/test/read_calendar_20260414T161234Z.json`

测试环境下的中风险日历访问记录样例。

#### `data/test/read_calendar_20260414T161328Z.json`

另一条测试环境日历访问记录，表明中风险操作也被分环境存储。

#### `data/test/draft_email_20260414T160239Z.json`

测试环境中的高风险邮件草稿记录，说明邮件任务不会直接发送，而是先生成草稿。

#### `data/test/draft_email_20260414T160533Z.json`

高风险草稿样例，体现人工确认前的中间状态。

#### `data/test/draft_email_20260414T160558Z.json`

高风险草稿样例。

#### `data/test/draft_email_20260414T161241Z.json`

高风险草稿样例。

#### `data/test/draft_email_20260414T161335Z.json`

高风险草稿样例。

#### `data/test/send_email_20260414T161342Z.json`

测试环境中的高风险确认发送记录，说明用户确认之后，系统才会生成发送结果。

### 4.2 `data/production/`

这里保存生产环境下的执行记录。

#### `data/production/read_calendar_20260414T133257Z.json`

生产环境中的中风险日历读取样例。

#### `data/production/read_calendar_20260414T155443Z.json`

生产环境日历读取记录，展示同类操作在 production 中的持久化方式。

#### `data/production/draft_email_20260414T155439Z.json`

生产环境中的高风险邮件草稿记录。

#### `data/production/draft_email_20260414T155550Z.json`

生产环境中的另一条高风险邮件草稿记录。

#### `data/production/send_email_20260414T133304Z.json`

生产环境中的高风险确认发送记录样例。

#### `data/production/send_email_20260414T134232Z.json`

生产环境确认发送记录样例。

#### `data/production/send_email_20260414T155548Z.json`

生产环境确认发送记录样例。

## 5. `.app` 包装目录

### `Open Assistant.app/Contents/Info.plist`

这是 macOS 应用包装中的元信息文件。  
它通常用于声明应用名称、标识、启动信息等。  
在本项目中，它的意义主要是为本地演示提供一个更接近桌面应用的启动包装形式。

### `Open Assistant.app/Contents/PkgInfo`

这是 macOS 应用包中的基础标识文件。  
它属于 `.app` 结构的一部分，用于让系统识别该目录为应用包。

### `Open Assistant.app/Contents/MacOS/applet`

这是 macOS 应用包中的启动二进制入口。  
它负责让 `.app` 可以像普通桌面应用一样被系统执行。

### `Open Assistant.app/Contents/Resources/Assets.car`

这是 macOS 应用资源归档文件。  
通常包含图形界面相关资源或打包后的视觉资产。

### `Open Assistant.app/Contents/Resources/Scripts/main.scpt`

这是 AppleScript 主脚本。  
它通常用于定义 `.app` 启动后要执行的脚本逻辑，属于桌面包装层的一部分。

### `Open Assistant.app/Contents/Resources/applet.icns`

这是应用图标文件。  
它用于让这个本地助手包装在 macOS 中显示为一个独立应用图标。

### `Open Assistant.app/Contents/Resources/applet.rsrc`

这是应用包中的传统资源文件。  
它是 `.app` 包结构的一部分，通常由系统或打包工具自动生成。

### `Open Assistant.app/Contents/_CodeSignature/CodeResources`

这是应用包签名相关的资源索引文件。  
它用于说明 `.app` 包内哪些资源参与签名校验，属于 macOS 应用结构的一部分。

## 6. 当前未纳入版本控制的系统缓存

### `.DS_Store`

这是 macOS 自动生成的目录显示缓存文件。  
它对项目功能没有意义，因此通常不应纳入版本控制。

### `__pycache__/tools.cpython-311.pyc`

这是 Python 运行时自动生成的字节码缓存文件。  
它不会影响项目逻辑，也不应作为课程代码提交材料的一部分。

## 7. 如何向老师解释这些文件

如果老师问“为什么有这么多 JSON 文件和日志文件”，可以这样解释：

- 它们不是杂项文件，而是系统执行后的审计样例
- 它们体现了 test / production 数据隔离
- 它们证明系统不仅有代码，而且实际运行过
- 它们让治理、透明性和问责性变得可见

如果老师问“为什么还需要 glossary 和 appendix”，可以这样解释：

- glossary 解决术语理解问题
- appendix 解决代码展示和正文篇幅之间的平衡问题
- 仓库本身提供完整可运行实现
