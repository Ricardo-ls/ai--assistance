# 附录：代码与系统说明

本附录用于支持课程报告、论文附录或答辩展示。  
目标是把项目中最重要的实现逻辑，用“老师可以直接理解”的方式整理出来，而不是简单贴整份源代码。

## A. 项目定位

本项目是一个本地运行的 AI Assistant Tool Calling 原型。  
它的研究与演示重点是：

- 自然语言驱动的工具调用
- 风险分级
- 人工确认机制
- 测试/生产环境隔离
- 日志与问责

它不是一个接入真实第三方服务的生产系统，而是一个适合课堂汇报和书面作业提交的“可运行样例系统”。

## B. 系统架构说明

项目主要由两个核心代码文件组成：

- `tools.py`
- `app.py`

### B.1 `tools.py` 的职责

`tools.py` 负责定义所有“可被调用的工具”。

它包括：

1. 风险等级常量
2. `ToolSpec` 数据结构
3. 每个工具函数的模拟实现
4. `TOOL_REGISTRY` 工具注册表

其作用是让工具层保持清晰、可扩展、可治理。

### B.2 `app.py` 的职责

`app.py` 是主控制器。  
它负责：

1. 接收自然语言输入
2. 识别用户意图
3. 判断风险等级
4. 调用合适工具
5. 保存 JSON 结果
6. 写日志
7. 启动本地网页服务
8. 处理邮件确认发送流程

## C. 关键实现逻辑

### C.1 工具注册表

项目使用 `TOOL_REGISTRY` 统一管理工具。  
这意味着系统不会把工具散落在不同地方，而是集中描述：

- 名称
- 风险等级
- 描述
- 执行函数

这种设计便于：

- 新增工具
- 修改治理规则
- 在日志与文档中保持一致

### C.2 意图识别

系统先处理自然语言输入，再决定要调用哪个工具。  
例如：

- 包含 `email` 或 `邮件` 时，倾向识别为邮件意图
- 包含 `calendar`、`schedule`、`日历`、`日程` 时，识别为日历意图
- 其他情况下，默认落到搜索工具

这里虽然是规则式识别，但它完整展示了 AI assistant 的执行路径：

“先理解任务，再选择工具”。

### C.3 风险分级控制

项目中：

- `search_docs` 是低风险
- `read_calendar` 是中风险
- `draft_email` / `send_email` 是高风险

不同风险对应不同处理策略：

- 低风险：自动执行
- 中风险：执行，但强化治理记录
- 高风险：先草拟，后确认，再发送

### C.4 数据隔离

项目使用两个目录隔离不同环境的数据：

- `data/test`
- `data/production`

这样做有三个意义：

1. 避免测试结果污染生产记录
2. 便于课程演示时切换环境
3. 便于老师理解“治理不是口头说明，而是体现在存储结构上”

### C.5 日志与审计

日志写入：

- `logs/assistant.log`

每条日志都会包含：

- 时间
- 工具
- 动作
- 风险等级

除此之外，每次执行还会把结果写成 JSON 文件，用于形成审计轨迹。

### C.6 高风险确认发送

高风险邮件流程的关键不是“能发邮件”，而是“不能绕过用户”。  
流程如下：

1. 用户输入邮件请求
2. 系统自动生成草稿
3. 草稿进入待确认状态
4. 用户在网页界面审核内容
5. 用户点击 `Confirm Send`
6. 系统才调用 `send_email`

这就是本项目里最重要的人类监督机制。

## D. 适合放进论文附录的代码部分

如果你们要把代码放进论文附录，我建议不要把全部源码原样贴进去，而是选以下几个部分：

### D.1 附录中建议保留的代码片段

- `tools.py` 中的 `ToolSpec`
- `TOOL_REGISTRY`
- `app.py` 中的 `execute_tool()`
- `classify_instruction()`
- `run_assistant()`
- `confirm_email_send()`

### D.2 不建议整段贴进正文的部分

- HTML/CSS 界面模板
- 过长的辅助函数
- 所有样例 JSON 文件全文

这些更适合作为仓库补充材料，而不是论文正文主体。

## E. 建议的论文附录写法

下面这段文字可以直接改写后放进附录说明：

“The implementation is provided as supplementary Python material. The code demonstrates a governance-aware tool-calling assistant that supports intent recognition, risk-based tool selection, logging, environment-specific data isolation, and explicit human confirmation for high-risk email actions. Key implementation excerpts are included in the appendix, while the full runnable project is provided in the repository.”

如果你们想用中文版本，也可以写成：

“附录中给出了本项目的关键实现代码片段。该系统实现了自然语言指令识别、基于风险等级的工具调用、日志审计、测试与生产环境隔离，以及高风险邮件发送的人类确认机制。完整可运行项目以代码仓库形式提交，附录仅保留与设计逻辑最相关的核心代码。”

## F. 代码提交建议

针对老师要求的“code examples in Python / datafiles / glossary / appendix”，我建议最终提交结构如下：

1. 报告正文
   介绍系统目标、设计思路、风险治理和演示流程。
2. 术语表
   单独列出 glossary，帮助读者快速理解关键词。
3. 附录
   放核心代码片段和架构解释。
4. 代码仓库
   提交完整可运行项目。
5. 样例数据与日志
   提交少量具有代表性的 JSON 和日志文件作为 supporting files。

## G. 为什么代码适合放附录而不是正文

原因有三点：

1. 正文更适合解释思路，而不是铺满实现细节。
2. 代码往往比方法描述更冗长，会打断阅读节奏。
3. 附录更便于老师在需要时查看实现，但不影响正文完整性。

## H. 本项目附录重点总结

如果老师只看附录，希望他能快速看到以下几点：

- 你们不是只写了一个普通脚本，而是设计了工具调用系统
- 你们做了风险分级
- 你们做了测试/生产数据隔离
- 你们做了高风险确认机制
- 你们考虑了透明性、问责性和隐私治理

这五点就是这个项目最应该被看见的价值。
