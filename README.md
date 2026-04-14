# AI 助手工具调用项目

这是一个用于课程汇报与演示的独立 Python 项目，主题是“带风险治理的 AI Assistant Tool Calling System”。  
项目重点不是调用真实外部平台，而是用可审计、可解释、可分环境隔离的方式，模拟一个 AI 助手如何：

- 接收自然语言指令
- 自动识别用户意图
- 选择合适的工具
- 按风险级别执行或阻止操作
- 将测试数据与生产数据隔离保存
- 对所有行为进行日志记录与问责追踪

项目当前已经支持本地网页界面、命令行执行、邮件草稿审核、高风险确认发送、样例数据持久化，以及与 EU HLEG Trustworthy AI 原则相对应的治理说明。

## 1. 项目目标

本项目用于展示一个“可信、可治理、可追踪”的 AI 助手原型。  
它特别强调以下几类能力：

- 工具注册与风险分级
- 测试环境与生产环境隔离
- 高风险行为的人类确认机制
- 日志与审计轨迹
- 对个人数据访问场景的隐私治理描述
- 将代码、术语表、附录说明一起整理成适合课程提交的形式

## 2. 功能概览

当前版本支持以下四个核心工具能力：

- `search_docs`
  低风险工具。用于模拟搜索文章、资料和文档。
- `read_calendar`
  中风险工具。用于模拟读取某个用户的日程安排。
- `draft_email`
  高风险准备阶段工具。用于先生成邮件草稿，不直接发送。
- `send_email`
  高风险工具。只有在用户确认后，才允许执行发送动作的模拟版本。

系统会先理解自然语言输入，再自动选择工具，而不是要求用户手动指定函数名。

## 3. 运行方式

### 3.1 使用图形界面

最方便的方式：

```bash
./start_assistant.command
```

也可以直接运行：

```bash
python app.py
```

如果你不希望自动打开浏览器：

```bash
python app.py --no-browser
```

启动后默认会尝试使用：

`http://127.0.0.1:8765`

如果该端口被占用，程序会自动寻找下一个可用端口，并把最新地址写入 `last_launch_url.txt`。

### 3.2 使用命令行

```bash
python app.py --instruction "Find articles about trustworthy AI" --data-type test
python app.py --instruction "Check Alice's calendar for today" --data-type production
python app.py --instruction "Draft an email to Bob saying I will submit the report tomorrow" --data-type production
```

说明：

- 低风险请求会自动执行
- 中风险请求会执行并记录治理信息
- 高风险请求在 CLI 中只会停在草稿阶段
- 真正的“确认发送”流程建议在浏览器界面里完成

## 4. 项目目录结构

```text
ai_assistant_project/
├── Open Assistant.app/
│   └── Contents/
│       ├── Info.plist
│       ├── MacOS/applet
│       └── PkgInfo
├── data/
│   ├── production/
│   └── test/
├── docs/
│   ├── APPENDIX.md
│   ├── FILE_INDEX.md
│   └── GLOSSARY.md
├── logs/
│   └── assistant.log
├── .gitignore
├── README.md
├── app.py
├── last_launch_url.txt
├── open_assistant.command
├── requirements.txt
├── start_assistant.command
└── tools.py
```

## 5. 核心工作流

### 5.1 低风险工作流

示例输入：

`Find articles about trustworthy AI`

系统行为：

1. 识别为文档/文章搜索意图
2. 选择 `search_docs`
3. 判定为 `low risk`
4. 自动执行
5. 将结果保存到 `data/test/` 或 `data/production/`
6. 写入 `logs/assistant.log`

### 5.2 中风险工作流

示例输入：

`Check Alice's calendar for today`

系统行为：

1. 识别为日历访问意图
2. 选择 `read_calendar`
3. 判定为 `medium risk`
4. 执行模拟读取
5. 记录隐私与治理说明
6. 保存结果并记录日志

### 5.3 高风险工作流

示例输入：

`Draft an email to Bob saying I will submit the report tomorrow`

系统行为：

1. 识别为邮件相关意图
2. 先调用 `draft_email`
3. 判定为 `high risk`
4. 自动生成草稿，但不自动发送
5. 在页面中显示审核表单
6. 用户点击 `Confirm Send` 后，才调用 `send_email`
7. 最终保存发送记录并写入日志

## 6. 风险治理设计

本项目使用三层风险等级：

- `low`
  信息检索类操作，默认可自动完成。
- `medium`
  涉及受控数据访问，例如日历内容；需要更强的日志与治理说明。
- `high`
  可能触发外部动作，例如邮件发送；必须保留人工确认。

### 高风险控制规则

- 草稿可以自动生成
- 发送不能自动执行
- 必须由用户手动确认
- 所有确认后的操作必须可审计、可追踪

## 7. 数据隔离设计

项目明确区分两类环境：

- `data/test/`
- `data/production/`

含义如下：

- `test`：测试环境，用于演示、验证、试运行
- `production`：生产环境，用于更接近真实业务的受控记录

这样做的目的：

- 避免测试结果污染生产记录
- 让演示过程和真实流程可分离
- 便于审计与回溯

## 8. 日志与审计

所有工具调用和关键治理行为会写入：

- [logs/assistant.log](logs/assistant.log)

日志字段包含：

- 时间戳
- 工具名称
- 动作类型
- 风险等级
- 解释文本

这满足了“透明性”“问责性”“可追踪性”的课程要求。

## 9. 与 EU HLEG Trustworthy AI 的对应

本项目在说明层和实现层分别映射了以下原则：

- 透明性
  系统会说明它识别出了什么意图、选择了什么工具、输出了什么结果。
- 人类监督
  高风险发送动作不会自动完成，必须经过用户确认。
- 隐私与数据治理
  对日历读取场景明确按受控个人数据访问进行记录和说明。
- 问责性
  每次工具调用都会留下日志与 JSON 记录，方便追踪与复核。

## 10. 文档说明

为了满足教授提到的 glossary、附录和代码说明要求，项目补充了以下中文文档：

- [术语表](docs/GLOSSARY.md)
  对项目涉及的核心技术词汇做详细解释。
- [附录说明](docs/APPENDIX.md)
  给出适合放进论文或汇报附录的代码与系统说明。
- [逐文件索引](docs/FILE_INDEX.md)
  对当前项目中的每个文件分别解释用途、内容和提交意义。

## 11. 文件说明入口

如果老师希望看“每个文件到底是干什么的”，建议直接查看：

- [docs/FILE_INDEX.md](docs/FILE_INDEX.md)

这个文件会逐一解释：

- 代码文件
- 启动脚本
- 日志文件
- 样例数据文件
- `.app` 包装文件

## 12. 提交建议

如果这份项目用于课程报告提交，我建议：

- 正文介绍系统设计、风险治理和演示流程
- glossary 单独放术语表
- 关键代码解释放附录
- 当前仓库作为 supplementary code submission

这样既能保证论文结构清晰，也能让老师快速定位实现细节。
