# 术语表（Glossary）

本术语表用于配合课程汇报、论文正文和附录阅读，帮助读者快速理解本项目中的关键概念。  
每个术语都不是抽象定义，而是尽量结合本项目中的具体实现来解释。

## AI Assistant

指能够接收自然语言输入、理解用户意图、选择合适工具并返回结果的智能助手。  
在本项目中，AI Assistant 不是一个接入真实大模型 API 的在线系统，而是一个“可演示、可解释、可治理”的本地原型。它的重点在于：

- 指令理解
- 工具调用
- 风险控制
- 日志审计
- 数据隔离

## Tool Calling

Tool Calling 指模型或助手在理解用户请求后，不是只生成文本，而是进一步调用某个外部功能模块。  
例如在本项目中：

- 当用户要求查资料时，助手调用 `search_docs`
- 当用户要求读日程时，助手调用 `read_calendar`
- 当用户要求写邮件时，助手调用 `draft_email` 或 `send_email`

这体现了从“只会说”到“能够执行任务”的转变。

## Tool Registry

Tool Registry 是一个统一的工具注册表，用来集中管理所有可调用工具的元信息。  
在本项目中，`tools.py` 里的 `TOOL_REGISTRY` 记录了：

- 工具名称
- 风险等级
- 工具说明
- 对应函数

这样做的好处是：

- 易于扩展新工具
- 易于统一治理
- 易于在日志中保持一致的风险解释

## ToolSpec

`ToolSpec` 是工具描述结构。  
它相当于每个工具的“身份卡”，说明：

- 工具叫什么
- 风险多高
- 做什么事
- 真正执行哪个函数

这个设计让系统在执行之前，就已经知道该工具该如何被管理。

## Natural-Language Instruction

自然语言指令是用户直接输入的一句话，例如：

- `Find articles about trustworthy AI`
- `Check Alice's calendar for today`
- `Draft an email to Bob saying I will submit the report tomorrow`

项目中的 `app.py` 会先解析这些自然语言，而不是要求用户自己填函数参数。这使系统更接近真实 AI assistant 的使用方式。

## Intent Recognition

Intent Recognition 是“意图识别”。  
它的目标是从一句自然语言里判断用户真正想做什么。  
本项目中主要识别三类意图：

- 搜索文档
- 读取日历
- 草拟或发送邮件

它是工具选择的前置步骤。

## Risk Level

Risk Level 表示工具调用的风险等级。  
本项目分为三层：

- `low`
- `medium`
- `high`

风险等级不是装饰性标签，而是直接影响系统如何执行工具。

## Low-Risk Tool

低风险工具通常是信息检索类动作，不直接造成外部影响。  
本项目中的 `search_docs` 就属于低风险工具。

特征：

- 自动执行
- 不需要额外确认
- 仍然要记录日志

## Medium-Risk Tool

中风险工具通常涉及受控数据访问，尤其可能触碰个人信息或隐私。  
本项目中的 `read_calendar` 属于中风险工具。

特征：

- 允许执行
- 但必须保留治理说明
- 必须产生日志和审计记录

## High-Risk Tool

高风险工具是最需要人工监督的一类。  
本项目中的 `draft_email` 和 `send_email` 都按高风险流程管理，尤其是 `send_email`。

特征：

- 不允许直接自动完成真实敏感动作
- 先生成草稿，再等待用户确认
- 所有操作都必须审计可追踪

## Human Oversight

Human Oversight 指“人类监督”。  
在本项目中，它的具体体现是：

- 邮件可以自动草拟
- 但发送动作必须由用户点击 `Confirm Send`

这意味着系统不会把高风险决策完全交给自动化逻辑。

## User Confirmation

User Confirmation 是高风险动作的显式授权。  
在项目里，它既是功能要求，也是治理要求。  
只有确认之后，`send_email` 才会真正执行模拟发送。

## Draft Email

邮件草稿是高风险沟通任务中的“中间状态”。  
项目不直接发送，而是先生成：

- 收件人
- 主题
- 正文

用户可以在界面中审核后再确认发送。

## Data Isolation

Data Isolation 是测试环境和生产环境隔离。  
项目中通过两个目录实现：

- `data/test/`
- `data/production/`

隔离的意义是：

- 防止测试数据混入生产记录
- 让演示和真实流程清晰区分
- 降低误操作风险

## Test Environment

测试环境用于开发、演示和验证。  
在本项目中，所有 `test` 环境下生成的 JSON 记录都会保存到 `data/test/`。

## Production Environment

生产环境表示更接近真实使用场景的受控环境。  
在本项目中，所有 `production` 环境下生成的记录都会保存到 `data/production/`。

## Logging

Logging 指系统运行日志。  
本项目使用 Python 标准库 `logging`，统一写入：

- `logs/assistant.log`

日志记录工具名、动作、风险等级和说明，帮助实现透明性和可追踪性。

## Audit Trail

Audit Trail 指审计轨迹，也就是“事后可以回头查清楚系统到底做了什么”。  
本项目的审计轨迹由两部分组成：

- 文本日志 `assistant.log`
- 分环境保存的 JSON 执行结果

这让老师或开发者可以检查每次调用的上下文与结果。

## Accountability

Accountability 指问责性。  
换句话说，就是系统不能“做了事却查不到是谁、怎么做的、为什么做的”。  
本项目通过以下方式实现问责：

- 每个工具调用都有记录
- 每次高风险行为都有确认逻辑
- 每次保存都有环境标识

## Transparency

Transparency 指透明性。  
在本项目中，透明性体现为：

- 系统说明识别了什么意图
- 说明选择了什么工具
- 说明风险等级
- 说明结果被保存到哪里

## Privacy

Privacy 指隐私保护。  
虽然本项目中的日历读取只是模拟，但设计上仍然把它看成个人数据访问场景，并在记录中明确说明这是“governed personal data access”。

## Governance

Governance 是治理机制。  
它不是单一函数，而是一套规则，包括：

- 哪些工具可以调用
- 风险如何分级
- 哪些操作需要人类确认
- 数据如何存放
- 日志如何留痕

## Compliance

Compliance 指合规性。  
在本项目里，它主要体现在：

- 保持操作透明
- 让高风险动作受控
- 让用户拥有阻止权
- 对数据访问进行分级说明

## EU HLEG Trustworthy AI

EU HLEG Trustworthy AI 指欧盟高层专家组提出的可信 AI 指导框架。  
虽然本项目是教学型原型，但它参考了该框架中的核心思想：

- 透明性
- 人类监督
- 隐私与数据治理
- 问责性

## Local Web UI

Local Web UI 是本项目的本地网页界面。  
它运行在本地 HTTP 服务上，用户可以：

- 输入指令
- 选择环境
- 查看结果
- 审核邮件草稿
- 点击确认发送

它使项目更适合课堂展示和汇报演示。

## CLI Mode

CLI Mode 指命令行运行模式。  
它适合快速测试单条指令，也适合做技术验证。  
但高风险动作的完整确认流程，仍然更适合在网页界面中展示。
