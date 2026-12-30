# 多智能体架构 · Swarm 多智能体集群原理图解指南

手机上连点两次保存，为什么多出一笔订单？跟小林走完调研、修复、补测和界面验收，看看四种蜂群怎样交接、分工和处理等待。

版本　源码快照 6af0b4ca · c66d0951 / Kimi K2.5

适合想从单人助手走向多人协作的工程师和带队人。先读图与小林的例子，再用行号和短词核对实现。

本地静态核对 openai/swarm（openai-swarm）@ 6af0b4caf37dca4526dfd98e9fbd8ce36e7eeb22、deepseek-ai/deepseek-harness @ c66d0951286d8351e85186dc50d660ae2703ba4c。前作对照 dsh-superagent-prototype @ 8c32a9dc5d72c033816c6a8110b37f40cf94fba4。Antigravity 依据内置规范，Kimi K2.5 依据公开资料。未运行上游测试，未测真实并发费用。

本页可以直接阅读。离线阅读请用浏览器打开同目录的 `index.html`。拿到 `guide.zip` 时先解压。源码和外部资料链接需要联网。

<a id="book-contents"></a>

## 阅读目录

1. [一分钟看懂：单人单线、多窗口和 Swarm 蜂群到底差在哪？](#swarm-overview)
2. [OpenAI Swarm 用一百多行代码怎么实现“换人接话”？](#openai-swarm)
3. [DeepSeek Harness 怎么用“共享任务板 + 并发上限”管住一群子代理？](#dsh-agent-team)
4. [Antigravity /swarm 的公告板、频道与“防止全员睡着”怎么运作？](#antigravity-swarm)
5. [Kimi Agent Swarm 凭什么敢同时放出一百多个子代理？](#kimi-parl)
6. [多 Agent 一并行，最容易撞上哪五个坑？各家怎么解？](#concurrency-pitfalls)
7. [什么时候用单 Agent，什么时候上 Swarm？最小可复刻蓝图](#choose-swarm)
8. [来源快照、验证层级与排障速查](#evidence-boundaries)

<a id="swarm-overview"></a>

## 1. 一分钟看懂：单人单线、多窗口和 Swarm 蜂群到底差在哪？

小林遇到一个烦人的问题，手机上连点两次保存，订单就多了一份。他得调研原因、修 Bug、写测试、验界面，像一个人要端出一桌菜。多开四个窗口就像多摆四个灶，谁切菜、谁掌勺、谁等谁，仍得说清楚。

### 四份产出，哪些能同时开始？

Agent（智能体）能按目标选工具、看结果、再决定下一步。这里把多个角色按规则交接或协作统称为 Swarm（蜂群）。它们可以轮流说话，也可以同时工作。

| 组织方式 | 小林怎么做 | 出错时找谁 |
| --- | --- | --- |
| 单人单线 | 查完记录再改按钮，补测试，最后看手机 | 一个人保存所有线索 |
| 四个窗口 | 各问一遍，小林手工转贴结果 | 小林自己检查版本和遗漏 |
| 明确分工的蜂群 | 调研交复现记录，修复交补丁，测试交用例，验收交截图 | 约定负责人和回报对象，统一核对版本 |

假设已经能稳定复现，调研员可排查服务端是否也会重复下单，修复员改按钮，测试员另写双击用例。验收员可以先截旧版画面，但要等补丁和用例汇合后再验新版。如果连触发动作都不清楚，就先一起确认复现步骤。

### 四种做法各传什么？

接力跑传的是接话权，共享白板厨房记的是菜归谁做，微信群的值班组长盯的是谁漏看了消息。经过特训的蜂群还会自己判断该派几个人。图中的 Lead 就是带队人。

![从左到右分别为单线换人、共享认领、分频道点名和主控动态分派。](images/2cfa6daf5bdd6e32710d.png)

**图 1**　从各列底部的问题往上找答案。前两列可查源码，后两列分别来自规范和公开资料。

1. [换人接话](#openai-swarm)　沿一段历史继续
2. [分卡开工](#dsh-agent-team)　查归属和空位
3. [叫醒同伴](#antigravity-swarm)　用帖子找断点
4. [学会拆分](#kimi-parl)　缩短最慢分支

四个入口可分别阅读。小林的验收标准始终一样，双击只发一次请求，失败后可以重试，手机上能看见按钮恢复。仅有一张灰色按钮截图还不够。

> **提示**　30 秒自检卡 · 分别说出四份产出、唯一能写按钮的人、最终收件人。说不清的那一项先补到任务说明里。

[回到目录](#book-contents)

<a id="openai-swarm"></a>

## 2. OpenAI Swarm 用一百多行代码怎么实现“换人接话”？

小林把复现步骤告诉前台，前台把通话转给修复员。像接力跑一样，记录跟着接力棒走，下一棒接到后才开口。

### 下一轮为什么能记住小林说过什么？

这里看 `Swarm.run` 的非流式路径，也就是等整条回复到齐再处理。标题说的百余行指几段主要逻辑，`run` 本身是第 231–292 行。流式参数为真时会先转去 `run_and_stream`。

源码定位　`openai-swarm/swarm/core.py#L231–252` · `return self.run_and_stream(`

`active_agent` 指当前接话人。`context_variables` 是给工具和指令使用的现场记录，例如订单编号和复现次数。入口对它和消息做深拷贝，连嵌套记录也复制一份。Handoff（交接）只换下一次请求的角色。

![run 复制输入，按当前角色请求模型，顺序执行工具，合并结果后循环或返回。](images/efff532904fb697e9396.png)

**图 2**　沿虚线看第二轮。修复员接着读同一段历史，系统指令和可用工具随角色改变。

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| run | get\_chat\_completion | 循环开始，带上当前角色、消息和记录。 | `openai-swarm/swarm/core.py#L252–267` · `agent=active_agent` |
| get\_chat\_completion | 模型请求 | 用当前角色的指令拼接历史，把函数转成工具定义并隐藏现场参数后发出请求。 | `openai-swarm/swarm/core.py#L41–69` · `self.client.chat.completions.create` |
| run | handle\_tool\_calls | 消息先入历史。没有工具调用或禁用执行就停，否则交出本批调用。 | `openai-swarm/swarm/core.py#L268–282` · `if not message.tool_calls or not execute_tools` |
| handle\_tool\_calls | handle\_function\_result | 按名称取函数，需要现场参数时由本地填入，再把函数返回值交给转换函数。 | `openai-swarm/swarm/core.py#L114–124` · `self.handle_function_result(raw_result, debug` |

`Agent` 配置名字、模型、指令和函数。`function_to_json` 从函数签名提取参数与必填项。隐藏的是工具参数表中的现场字段，指令函数主动写入提示的内容仍能被模型看到。

源码定位　`openai-swarm/swarm/types.py#L14–20` · `parallel_tool_calls: bool = True`

源码定位　`openai-swarm/swarm/util.py#L54–85` · `signature = inspect.signature(func)`

### 工具返回一个人，为什么不等于返回他的名字？

假设调研员的转接函数返回修复员这个 `Agent` 实例。`Result` 是一次工具执行的结果包，可以同时带回文字、下一位角色和现场增量。下面保留原缩进，可逐行对照。

**Python 原文 · swarm/core.py L76–80 · handle\_function\_result 分支**

```
            case Agent() as agent:
                return Result(
                    value=json.dumps({"assistant": agent.name}),
                    agent=agent,
                )
```

| 源码行 | 这一行在做什么 |
| --- | --- |
| 76 | 匹配真实的 `Agent` 对象，局部名字叫 `agent`。 |
| 77 | 开始构造统一的 `Result` 结果包。 |
| 78 | 把名字编码成一段 JSON 文本，作为工具消息内容。 |
| 79 | 另外保留对象本身，下一轮需要它的指令和工具。 |
| 80 | 结束构造并返回，当前角色此时还没有切换。 |

源码定位　`openai-swarm/swarm/core.py#L71–83` · `case Agent() as agent:`

源码定位　`openai-swarm/swarm/types.py#L29–41` · `agent: Optional[Agent] = None`

直接交回 `Result` 会原样通过。若只返回字符串“修复员”或一个普通字典，就走字符串转换，没有接话对象。即使允许模型一次提出多个调用，本地仍按列表顺序执行，同一批中最后一个非空交接生效。

源码定位　`openai-swarm/swarm/core.py#L96–113` · `for tool_call in tool_calls:`

源码定位　`openai-swarm/swarm/core.py#L124–137` · `partial_response.agent = result.agent`

### 同一批工具能看到彼此的更新吗？

工具直接修改注入的字典，后续工具可能立刻读到。若只通过 `Result.context_variables` 返回增量，先在本批暂存，同名键后值覆盖前值。整批处理完，外层才合并增量并执行 `active_agent = partial_response.agent`。第 283 行补入工具消息，第 284 行更新记录，第 285 行检查是否有人接棒，第 286 行才真正换人。

源码定位　`openai-swarm/swarm/core.py#L280–292` · `active_agent = partial_response.agent`

退出时 `Response`（整次运行的回执）携带新增消息、末位角色与最新记录。下次调用要把旧历史接上新增消息，再传回角色和记录。`max_turns` 在循环入口比较新增历史条数，工具消息也算，一批处理完可能越过阈值。

源码定位　`openai-swarm/swarm/types.py#L23–26` · `class Response`

源码定位　`openai-swarm/README.md#L139–139` · `updated state`

### 这个例子今天适合怎么用？

上游把 Swarm 定位为教学实验，后续演进到 OpenAI Agents SDK（智能体开发工具包），生产用途建议迁移。仓库里的模拟测试期望转接后返回第二位角色，这里仅阅读了断言。

源码定位　`openai-swarm/README.md#L3–8` · `production-ready evolution of Swarm`

源码定位　`openai-swarm/tests/test_core.py#L138–145` · `assert response.agent == agent2`

> **提示**　30 秒自检卡 · 先确认工具有执行，再看返回的是对象还是名字，最后检查本批是否还有一次交接。换人后没开口，再查消息上限。

[回到目录](#book-contents)

<a id="dsh-agent-team"></a>

## 3. DeepSeek Harness 怎么用“共享任务板 + 并发上限”管住一群子代理？

小林把四道菜写上厨房白板，抢到菜名的人负责交菜。白板再大，炉灶也只有几个，领了卡还得看有没有空位。两位厨师共用一把刀时，还要单独说好谁先用。

### 一棵树、一本账、几张卡？

子代理就是带队人派去做一件事的助手。所有成员沿创建关系归到同一个根会话 Lead，借同一棵树找人，每人有自己的会话标识。Team 给这棵树加一块持久化任务板，记录能随会话保存。默认共用一个工作目录。

源码定位　`deepseek-harness/packages/team/agent-team/README.md#L12–12` · `Members share one checkout.`

源码定位　`deepseek-harness/packages/team/agent-team/README.md#L34–38` · `automatically release task owners`

CAS（比较再写）是一种乐观锁，保存时才核对你读过的版本。图中两个成员都看过第 7 版，一人成功写成第 8 版后，另一人手里的第 7 版就失效了。

![左侧成员树共享八个名额，右侧同卡并发更新只能让版本匹配者继续。](images/85874957c072527afb48.png)

**图 3**　左右两条路径相互独立。派人失败查左边，认领失败查右边。

| 默认项 | 约束范围 | 容易误判的地方 |
| --- | --- | --- |
| `defaultEnabled = false` | 新根会话创建时检查，已有选择优先 | 恢复旧会话不会补套新默认 |
| `maxTasks = 256` | 单个团队保留的未删除任务，包括已完成项 | 删除后退出活跃列表，历史仍在 |
| `maxDepth = 1` | 继承该设置的委派工具默认只到直接子级 | 工具显式深度优先，0 会禁用继承者的委派 |
| `maxActiveSubagents = 8` | 整树同时驻留和启动中的子代理，根不占位 | 八个名额与卡片总数分开计算 |

源码定位　`deepseek-harness/packages/team/agent-team/README.md#L56–57` · `Maximum non-deleted tasks`

源码定位　`deepseek-harness/packages/team/agent-team/README.md#L30–30` · `resuming a Session never applies the default`

源码定位　`deepseek-harness/packages/team/agent-team/src/task-board.ts#L57–63` · `active >= this.maxTasks`

启用 Team 需要会话持久化服务。要让模型操作任务卡，还要挂载任务工具。普通的树内发消息并不依赖这块板。

源码定位　`deepseek-harness/packages/team/agent-team/src/index.ts#L50–54` · `defaultEnabled: z.boolean().default(false)`

源码定位　`deepseek-harness/packages/team/agent-team/src/index.ts#L35–35` · `DEFAULT_MAX_TASKS = 256`

### 两人同时点认领，谁能写进日志？

以修复卡为例。`expectedRevision` 是请求记住的旧版本，`current.revision` 是轮到这笔操作时从板上读到的现版。下面是完整的版本冲突分支。

**TypeScript 原文 · task-board.ts L129–134 · 版本校验**

```
      if (current.revision !== request.expectedRevision) {
        throw new TeamError(
          `stale team task "${current.id}" revision ${request.expectedRevision}; current revision is ${current.revision}`,
          'TEAM_TASK_STALE_REVISION',
        )
      }
```

| 源码行 | 读取和失败时发生什么 |
| --- | --- |
| 129 | 严格比较两个版本号，不同就进分支。 |
| 130 | 抛出 `TeamError`，本次操作到此中止。 |
| 131 | 错误文字带卡号、请求版本和现版，可定位过期读。 |
| 132 | 稳定错误码 `TEAM_TASK_STALE_REVISION` 供调用者判断并重读。 |
| 133 | 结束错误对象的构造。 |
| 134 | 结束分支。版本相同才继续检查删除状态、权限与具体动作。 |

源码定位　`deepseek-harness/packages/team/agent-team/src/task-board.ts#L124–135` · `current.revision !== request.expectedRevision`

源码定位　`deepseek-harness/packages/team/agent-team/src/error.ts#L5–10` · `super(message, code, options)`

版本检查要和写入排在同一条队里。同一进程中，日志按 Lead 的会话标识串行执行读、查、追加，上一项失败也能继续。写入前版本加一，先追加 `team/task` 快照，再请求刷盘确认。

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| 更新请求 | journal.transact | 按根标识进入操作，重新读当前卡。 | `deepseek-harness/packages/team/agent-team/src/task-board.ts#L124–129` · `this.journal.transact(root.id` |
| transact | 排队的操作 | 接在同一根的上一次操作之后执行。 | `deepseek-harness/packages/team/agent-team/src/journal.ts#L45–54` · `prior.then(operation, operation)` |
| 通过检查 | appendAndFlush | 版本加一，验证依赖图并复查调用者，再写快照。 | `deepseek-harness/packages/team/agent-team/src/task-board.ts#L222–231` · `await this.journal.appendAndFlush(root, task)` |
| Lead 会话 | 持久化服务 | 先追加再请求确认，失败时报告持久化未确认。 | `deepseek-harness/packages/team/agent-team/src/journal.ts#L63–74` · `TEAM_TASK_PERSISTENCE_UNCONFIRMED` |

若收到 `TEAM_TASK_PERSISTENCE_UNCONFIRMED`，新版本可能已经可见。先重读卡片，核对版本、负责人和状态，再决定要不要重试。盲目重放可能把一次成功误当成失败。

### 验界面为什么领不到？

DAG（有向无环图）把先后关系画成不能绕回来的箭头。小林让验收卡依赖修复和测试，`blockedBy` 里的每张卡都要完成。建图时拒绝自依赖、重复前置、缺失或已删除的前置，再沿依赖找环。

源码定位　`deepseek-harness/packages/team/agent-team/src/task-graph.ts#L36–50` · `repeats blocker`

源码定位　`deepseek-harness/packages/team/agent-team/src/task-graph.ts#L54–65` · `task dependency cycle`

源码定位　`deepseek-harness/packages/team/agent-team/src/task-view.ts#L22–24` · `task.blockedBy.every`

认领时先查是否已有其他人占有，再查是否处于 `pending`（待领）且依赖就绪。后两项失败给 `TEAM_TASK_BLOCKED`。通过才把卡改成 `in_progress`（进行中）并记负责人。

源码定位　`deepseek-harness/packages/team/agent-team/src/task-board.ts#L143–156` · `TEAM_TASK_BLOCKED`

假设测试员也声明要改保存按钮。待领或进行中的任务与另一张进行中卡写入范围相交，只会显示警告。工具、格式化程序仍能改同一文件，必须让一人写按钮，另一人只写测试。

源码定位　`deepseek-harness/packages/team/agent-team/src/task-view.ts#L36–45` · `warnings.add`

源码定位　`deepseek-harness/packages/team/agent-team/README.md#L77–77` · `Warnings never block operations`

### 名额满了为什么不能排队？

工具默认深度为一层。若允许多层委派，设想最后一席被父代理占着，它想再派孩子并等孩子交卷。若孩子排队等父代理退出，双方都无法前进。运行时让新建或冷唤醒立即失败，调用者能改为自己做、复用在线成员或等别人释放名额。

源码定位　`deepseek-harness/packages/subagent/subagent/src/index.ts#L172–175` · `default(8)`

源码定位　`deepseek-harness/packages/subagent/subagent/README.md#L49–49` · `permits direct children only`

创建与执行性恢复都先预留根池名额，满员抛 `ACTIVATION_LIMIT_REACHED`。清理完才归还名额。降低上限不会赶走现有成员，仅用于换模型的维护性恢复不占位。

源码定位　`deepseek-harness/packages/subagent/subagent/src/manager.ts#L924–933` · `this.rootPool(inputs.root).reserve`

源码定位　`deepseek-harness/packages/subagent/subagent/src/activation.ts#L28–39` · `ACTIVATION_LIMIT_REACHED`

源码定位　`deepseek-harness/packages/subagent/subagent/README.md#L53–59` · `Admission does not queue`

`sendMessage` 按会话标识在同树联系其他可继续执行的成员，保留实际发件人。在线目标沿用名额。冷唤醒（cold resume）指从持久记录只恢复离线目标，不唤醒中间祖先。它要求持久化和会话查询，外部一次性执行不能这样续聊。

源码定位　`deepseek-harness/packages/subagent/subagent/src/manager.ts#L621–630` · `this.deliverToMember(root, targetId`

源码定位　`deepseek-harness/packages/subagent/subagent/src/manager.ts#L1073–1080` · `resumeSessionId: childId`

源码定位　`deepseek-harness/packages/subagent/subagent/README.md#L91–91` · `Only the cold target resumes`

如果外部成员已经结束，把任务交回根会话重新安排。

源码定位　`deepseek-harness/packages/subagent/subagent/README.md#L63–63` · `Cold resume requires persistence`

### 什么时候沿用前作的工单方式？

| 判断点 | dsh-agent-team | 前作 dsh-superagent 原型 |
| --- | --- | --- |
| 生命周期 | 同树内一次协作，可保存卡片 | 面向一个外部 GitHub 仓库，持续接收工单和后续消息 |
| 目录 | 同一份代码，共享改动 | 每工单独立会话与目录，典型配置用 Git worktree（独立检出工作树） |
| 交付 | Lead 检查最终文件差异，手工协调归属 | 工单跟踪准备、执行与回报，合并前仍需审查 |
| 小林的选择 | 本次修复与测试能明确分文件 | 多天、多单并行且需要分别保留现场 |

前作按工单生成目录名。是否真的建立 worktree 取决于准备命令，未配置时可以只是空目录。该原型的自述也限定了研究用途。

源码定位　`dsh-superagent-prototype/README.md#L3–7` · `its own agent session and directory`

源码定位　`dsh-superagent-prototype/src/executor/dsh.ts#L96–110` · `directory: join(executionRoot`

源码定位　`dsh-superagent-prototype/docs/003-execution.md#L51–53` · `Without a prepare command`

> **提示**　30 秒自检卡 · 版本过期就重读，认领受阻就查所有者和前置卡，满员就查驻留与清理。即使三项都通过，仍要检查谁会改同一文件。

[回到目录](#book-contents)

<a id="antigravity-swarm"></a>

## 4. Antigravity /swarm 的公告板、频道与“防止全员睡着”怎么运作？

小林在微信群等验收，测试员却把结果发在小群里，双方都以为轮到对方了。值班组长定时看看谁还在干活，确认全组都停了才点名叫人。

> **注意**　基于本环境内置 `swarm_pane` 与 `swarm_monitor` 规范说明，未读取宿主内部源码。工具动作按公开语义描述，示例帖子与界面流程均为推演。

### 计划、名册和实况分别放在哪？

Coordinator（协调者）维护 board（共享公告板）和 roster（成员名册）。成员加入后写 `plan.json`，总览 Overview 把计划和实况放在一起。只有加人、调换工作或改变目标才改计划，进度、阻塞和求助都发帖。

| 计划字段 | 小林填写的内容 | 约束 |
| --- | --- | --- |
| `goal` | 让手机双击只提交一次 | 标题 4–8 个词，说明最多 12 个词 |
| `tasks` | 每位成员对应短任务，如验证失败重试 | 按成员名说明负责的部分 |
| `threads` | 按产出分成复现证据、修复补丁、验收记录 | 共 1–6 条工作线，每人归入一条，修复和补测可在同一条 |

可见界面改动才需要截图时间线。协调者提前说明要求，截图者把图片放在自己会话的指定目录，帖子独占一行写 `Screenshot: <绝对路径> | <变化说明>`，说明最多 10 个词。保持同页、同尺寸、同主题，截完整窗口，不裁剪、不贴差异图。纯后端或文档任务跳过。

![协调者写计划，主频道与子频道产生帖子，巡检员按序号和状态判断四类停滞。](images/afd91e45196ab1bf52bc.png)

**图 4**　跟着第 41 帖走。进度已出现在子频道，却仍可能漏掉应当做决定的人。

### 怎么证明全员真的卡住了？

每帖有 `#seq`（递增序号）。未标频道时归 `main`，成员只看主频道及自己加入的频道，巡检员可见全部。界面组把结果发在私有工作频道却没点名 `@coordinator`，协调者可能压根没有收到。整个频道内互等时，也要报告频道、成员和最后序号。

stall（全员停滞）的门槛是任务未完，除巡检员外所有存活成员，包括协调者，都在 `waiting`（等消息）或 `stopped`（已停）。只要还有一人 `working`（执行中），就继续观察，长构建也一样。已被终止的人不计入。

| 停滞类型 | 拿什么判定 | 这一轮只提醒谁 |
| --- | --- | --- |
| 结果发给空气 | 协调者读到 #40，#41 发了结果却没点名协调者 | 找协调者，列漏掉的序号和等待起点 |
| 协调者带未读帖结束回合 | 回合已停，`read` 游标仍落后于新帖 | 请协调者补读具体帖子 |
| 点名无人回应 | 等待者被点名的帖子比其最后发帖新，此后未发言，或从未发言 | 先直接再点本人，已催过则请协调者检查额度或换模型 |
| 循环互等链 | 验收等修复，修复等验收确认，按原帖向前追 | 告诉协调者谁等谁、源头序号和起始时间 |

判断 `@mention`（点名）要看 `last post`（最后发帖），不能拿 `parked on`（从哪条开始等）当回执。成员可能已经读过却没答。四类都对不上时，向协调者列出等待者和各自最后序号。

### 定时巡检怎么避免刷屏？

巡检员先从零分页读到最新，记下最高已读号 `LAST`。每个 tick（定时触发一次）先增量读到末尾，再读成员状态。最多发一条短帖，只点一人，附序号和起始时间。它不接手修复、不群发、不跟帖争论。

| 时点 | 动作 | 容易遗漏的条件 |
| --- | --- | --- |
| 每 3 分钟 | `*/3 * * * *`，`IsDaemon: true` 让后台定时器不妨碍会话显示空闲 | 漏掉的多轮合为一轮，平时仅等点名 |
| 隔 3 tick | 同一状态不连催，无变化时再过三轮才复提醒 | 出现新帖或成员状态变化可提前重判 |
| 同一停滞满 3 次 | 三次提醒都没回应就停止催这件事 | 统计同一问题，不是全队共用三次 |
| 连续 5 tick 静默 | 无人工作、板头和状态都没变、也不在提醒中，约 15 分钟后关定时器 | 协调者宣告 `[done]` 或只剩巡检员与旁白时也可休眠 |
| 重新有消息 | 休眠改为等任意新帖，醒来查定时器，缺了才重建 | 重启会丢定时器，协调者可发 `@monitor resume`，避免双开 |

例如 10:00 首次提醒，现场始终没有变化，最早 10:09 再提醒，10:18 第三次后停止。休眠另查静默条件，不能从首次提醒直接倒数 15 分钟。

### 要隔离文件、保留历史，还是结束成员？

| 公开工具语义 | 小林如何使用 |
| --- | --- |
| `workspace:"share"` / `workspace:"branch"` | 前者共用工作区，后者用独立分支工作区隔离写入，最终仍需合并验证 |
| `fork` | 继承已有对话历史，交给新成员，文件隔离另选 |
| `waiting` | 休眠等待期间不消耗模型推理额度，唤醒后的处理另计 |
| `model` | 原位换模型并保留对话，可用于成员额度不足 |
| `kill` | 永久终止并删除对应临时工作区，先取回补丁和截图 |

> **提示**　30 秒自检卡 · 查完工标记，再查有没有人还在工作。若全停，拿协调者已读号、目标最后发帖号和频道成员表对照，只叫能推进下一步的人。

[回到目录](#book-contents)

<a id="kimi-parl"></a>

## 5. Kimi Agent Swarm 凭什么敢同时放出一百多个子代理？

小林找人查几十款手机的双击表现，像让同学分头去不同柜台问价。最快交卷的人并不决定几点能回家，最后一份必需的结果才算数。人多了，每个人交上来的笔记也要花时间读。

> **注意**　基于公开技术说明与报道概括，无本地源码核实。标题中的“一百多个”需要校正，Kimi K2.5 官方说法是最多 100 个子代理。这是规模上限，按需派遣，不能据此推断所有任务都同时用满。

[K2.5 官方技术博客](https://www.kimi.com/blog/kimi-k2-5.html) · [技术报告 第 3 节 · PARL 与关键步数](https://arxiv.org/abs/2602.02276)

### 主控学什么，为什么把助手冻住？

PARL（Parallel-Agent Reinforcement Learning，并行智能体强化学习）让模型通过任务反馈学习分工。Orchestrator（可训练主控）自己决定何时直接调工具，何时拆出几份工作、派几个助手。角色按任务动态产生，实际执行仍需要系统支持。

Frozen Sub-agents（冻结子代理）照常做事，训练时固定其参数，只更新主控。这样一次失败更容易判断是分派不当还是助手能力有限，减少双方同时变化带来的训练不稳。

另一个风险叫串行坍缩，主控发现独做也能偶尔得分，渐渐不派人。论文用分阶段奖励应对，早期鼓励分派和子任务完成，后期更看最终结果。冻结助手有助于稳定训练，单靠冻结无法保证主控学会并行。

### 多派两个人，为什么反而多等一步？

Critical Steps（关键路径步数）按阶段计数。每阶段先算主控自己的动作，再加这一批最慢子代理的步数，最后把各阶段相加。它是训练与评估中的资源约束。空拆任务没缩短最长分支，仍要付分派开销，因而很难获益。

![示意串行用 14 步，假并行用 15 步，三项独立工作并行后关键路径为 8 步。](images/a7bea473d84ef53ac0f5.png)

**图 5**　对齐起点，先看最右边结束的色条，再把所有色条相加。两种读法分别回答要等多久和总共做了多少事。

| 同一份工作 | 关键步数算式 | 判断 |
| --- | --- | --- |
| 串行 | 4 调研 + 5 修复 + 3 补测 + 2 验收 = 14 | 基线 |
| 假并行 | 1 分派 + max(12, 2) + 2 = 15 | 帮手重复查两步，主线原封未动 |
| 有效并行 | 1 + max(4, 5, 3) + 2 = 8 | 已知复现条件，各自能开工，最终一起验收 |
| 若修复必须等调研 | 1 + max(4 + 5, 3) + 2 = 12 | 按调研与修复在同一分支、无需额外派单估算 |

据 DataCamp 公开报道，部分适合并行的任务约有 3×–4.5× 加速。K2.5 技术报告在广泛检索场景给出最高 4.5×，即同等比较下耗时可到约 1/4.5。一次工具调用有快有慢，步数不会等比例换成秒数。小林的订单修复没有实测这一倍数。

[DataCamp · 并行耗时报道](https://www.datacamp.com/tutorial/kimi-k2-agent-swarm-guide) · [论文正文 · 关键步数与检索实验](https://arxiv.org/html/2602.02276v1)

### Swarm 税怎么算，缓存又能省什么？

Token 是模型读写文本时计量的小片段。这里把重复输入、分支输出和主控汇总的额外消耗叫 Swarm 税。假设单人写 900 个 Token，四人各写 600，主控再写 300，输出就是 2700 个，达到三倍。即使提前交卷，也可能花得更多。

估算费用时，把未命中缓存的输入、命中缓存的输入、所有输出分别乘以对应单价，再加工具费。Prompt Caching（提示缓存）在服务支持且命中时复用相同前缀，可少算部分重复输入成本。已经生成的四份输出照样计量。

工程建议是把共用说明放前面，让小模型做固定格式提取，大模型裁决冲突。先按设备去重，再限定每人只回机型、版本、请求次数和证据链接。这些是预算策略，未核实 Kimi 内部如何选模型或计费。

> **提示**　30 秒自检卡 · 给每份工作写下依赖与步数。增加一个助手后，若最长链不变，先别派。再算全员输入、输出和汇总预算。

[回到目录](#book-contents)

<a id="concurrency-pitfalls"></a>

## 6. 多 Agent 一并行，最容易撞上哪五个坑？各家怎么解？

小林请了四个人搬家，两个人往同一个箱子里塞东西，另两个人都等别人拿钥匙。换到代码上，也会出现四个窗口都亮着，订单依旧重复的情况。

### 先按症状找第一条证据

死锁是大家互等，谁也无法继续。活锁是大家不断退让、重试或互相催促，工作却没有推进。判断进展要看新产物和状态变化。

![五行分别对照覆写、互等、假并行、转述失真、超支，四列对应四套机制。](images/5fd46252bab19bbfff7c.png)

**图 6**　绿色有直接机制，灰色只能间接缓解，橙色需另设规则或缺乏依据。格子里的动作比颜色更重要。

| 症状 | 小林先查什么 | 可以采取的动作 |
| --- | --- | --- |
| 相互覆写 | 修复刚通过，格式化又改回旧文件 | Team 告警后分文件，分支方案指定唯一合并者，合并后重测 |
| 都等对方，或只重复催促 | 最后一次产出与最后一条消息是否同一时间 | 任务板剔除前置环，公告板按序号找漏读。重复失败改由负责人裁决 |
| 假并行越开越慢 | 最长一条工作线有没有变短 | 按 PARL 的计算方式重画依赖。强依赖流程用接力 |
| 上下文膨胀、转述失真 | 有人把“只发一次请求”转述成“按钮变灰” | 接力时保留原始要求，卡片或帖子附版本、请求记录和截图编号 |
| 预算失控 | 等候人数下降，累计输出却仍上涨 | 分别限制活跃数、单人输出和全组费用，记录重试及汇总消耗 |

### 换一组写入条件，怎么安排人？

下面是静态选型示意，选人数和时长只会切换预写建议。人数分档是案例假设。若修复员与测试员都要改按钮，先选“是”，再看跨天以后谁负责合并。

| 是否需要写同一份代码 | 人数 / 时长 | 观察项 | 结果 | 说明 |
| --- | --- | --- | --- | --- |
| 否，各写各的或只读 | 2 人 · 当天 | 隔离 | 共享目录，分文件 | 一人只改按钮，一人只写测试。 |
| 否，各写各的或只读 | 2 人 · 当天 | 协调 | 双人直接交接 | 用同一复现步骤，补丁就绪后通知对方。 |
| 否，各写各的或只读 | 2 人 · 当天 | 护栏 | 核对文件差异 | 禁止顺手全库格式化，合并后跑双击用例。 |
| 否，各写各的或只读 | 3–5 人 · 跨天 | 隔离 | 按交付物分目录 | 生成文件也分开存放。 |
| 否，各写各的或只读 | 3–5 人 · 跨天 | 协调 | 任务板跨天接续 | 记负责人、版本和前置卡，换班先重读。 |
| 否，各写各的或只读 | 3–5 人 · 跨天 | 护栏 | 过夜检查点 | 保留复现输入，限制每天调用量，宕机后重读现场。 |
| 否，各写各的或只读 | 更多人 · 多工单 | 隔离 | 按工单独立工作树 | 将依赖和构建输出一并隔离。 |
| 否，各写各的或只读 | 更多人 · 多工单 | 协调 | 每单一位验收人 | 公告板按频道分派，汇总点名主控。 |
| 否，各写各的或只读 | 更多人 · 多工单 | 护栏 | 限并发及总预算 | 定时查滞留任务，集成时重跑跨单用例。 |
| 是，改同一处 | 2 人 · 当天 | 隔离 | 共享目录，单人写入 | 另一人只读，回传复现和建议。 |
| 是，改同一处 | 2 人 · 当天 | 协调 | 先交补丁再复核 | 明确哪一条回执才允许交换写权。 |
| 是，改同一处 | 2 人 · 当天 | 护栏 | 锁定写入者 | 同一时刻只给一人写权，交接前核对文件版本。 |
| 是，改同一处 | 3–5 人 · 跨天 | 隔离 | 独立分支，串行集成 | 每人基于同一已知版本，仅提交自己的差异。 |
| 是，改同一处 | 3–5 人 · 跨天 | 协调 | 卡片带版本交接 | 指定一人合并，旧版请求退回重读。 |
| 是，改同一处 | 3–5 人 · 跨天 | 护栏 | 合并前重验 | 按次序更新基线，每并一份都跑回归和界面检查。 |
| 是，改同一处 | 更多人 · 多工单 | 隔离 | 每单独立工作树，热点文件单写 | 同一函数只交给一位维护者，其他人提建议。 |
| 是，改同一处 | 更多人 · 多工单 | 协调 | 按依赖分批集成 | 每批由指定负责人收件，监工处理无人回应。 |
| 是，改同一处 | 更多人 · 多工单 | 护栏 | 预算与停止条件 | 限制并发、重试、时长和总费用，连续冲突暂停派单。 |

小林把写测试限定在独立测试文件，另一人只动按钮，就能从同文件单写切到分文件并行。若两人都会更新同一份生成文件，仍按写同一处处理。

### 怎样避免回报在转述中变味？

统一短回执可以写成“构建 B17，390 像素，连续双击，记录 R9 只有一个请求，截图 S2 显示恢复，失败重试未验”。这是格式示意。收到回执后，小林会继续追问失败重试，避免把局部成功写成全通过。

> **提示**　30 秒自检卡 · 检查最后一个文件变更、最后一条有效回执、最慢分支、原始凭据和剩余额度。没有新证据的重试先暂停。

[回到目录](#book-contents)

<a id="choose-swarm"></a>

## 7. 什么时候用单 Agent，什么时候上 Swarm？最小可复刻蓝图

小林只想换一个按钮文案，自己动手就能收工。要同时查十款手机、改代码、验重试，才像办一场宴席，得有人排菜、收盘和催单。

### 哪种约束最先卡住你？

| 任务特征 | 优先选择 | 启用前先确认 |
| --- | --- | --- |
| 单处改动，一次能验完 | 单 Agent | 能说清输入和预期结果 |
| 顺序固定，需不同角色接话 | 角色交接 | 保存现场和历史，设置轮次上限 |
| 能分文件，短期共同交付 | 共享任务板 | 版本校验、依赖检查和写入负责人齐全 |
| 多频道、跨回合等消息 | 公告板加巡检员 | 有序号、已读位置、点名和停止条件 |
| 多工单、写入重叠 | 工作树隔离加串行合并 | 谁更新基线，谁在合并后验收 |
| 大量独立检索，拆分方式常变 | 先测小规模并行，再评估训练型主控 | 有单人基线、质量评分和费用上限 |

对小林这一次，我会先用一名负责人加两名助手。负责人改按钮再验界面，两名助手分别交调研记录和测试文件。只在需要跨回合等待时加监工，若补测也要改按钮，就收回按钮写权。

### 用一份状态和一串消息搭起来

下面是可复制的设计示意，综合了版本校验、可追溯的公告板和停滞巡检。`atomic` 表示一组操作要么一起保存，要么都不落地。示例把写入冲突设为硬拒绝，这比 Team 的警告更严格。

**示意伪代码 · 公告板 + CAS 任务板 + 监工 · 非上游实现**

```
# 示意伪代码，需要事务存储和独立定时器
install(tasks):
    require unique_ids(tasks) and valid_DAG(tasks)
    atomic(team):
        save(tasks, initial_state="pending", revision=1)
        for t in tasks: board.append(next_seq(), "@coordinator", t.id, "pending", None)

change(id, expectedRevision, action, member, proof=None):
    atomic(team):                     # 同一队的读、查、写不可拆开
        t = read(id)
        if t.revision != expectedRevision: return STALE
        if action == "claim":
            if t.state != "pending" or not all_done(t.deps): return BLOCKED
            if busy(t.write_paths) or not reserve_budget(t): return DEFER
            t.owner, t.state = member, "running"
        elif action == "finish":
            if t.state != "running" or t.owner != member: return DENIED
            if not verify(proof, t.criteria): return NEED_EVIDENCE
            t.state, t.proof = "done", proof
            settle_budget(t)
        else: return INVALID
        t.revision += 1
        save(t)
        board.append(next_seq(), "@coordinator", id, t.state, proof)
        return t.revision

dispatch(t, member):
    if not try_slot(): return AT_CAPACITY
    try:
        v = change(t.id, t.revision, "claim", member)
        if is_error(v): return v
        proof = run_with_limits(t, member)
        return change(t.id, v, "finish", member, proof)
    finally: release_slot_after_cleanup()

every_3_minutes():
    posts, states = catch_up_and_read_status()
    if all_done(tasks): return stop_timer()
    if anyone_working(states): return
    issue = find_unread_or_wait_chain(posts, states) or oldest_open_task()
    if alert_due(issue, gap=3, limit=3):
        board.ping_one(responsible(issue), issue.seq)
    elif quiet_ticks() >= 5 and not alerting(): sleep_until_post()
```

`busy` 查询进行中的重叠写范围，`reserve_budget` 在事务内预留预算。`try_slot` 只尝试一次。领取成功后执行耗时任务，不占数据库事务。工作超时或验收失败时保留现场，负责人先核对实际副作用，再按最新版本释放或重派，不能直接重复下单。

若消息板与数据库分开，在同一事务记待发事件，提交后按任务号和版本去重投递。巡检要持久记录上次已读号、等待关系、上次催促轮次和次数。初始建卡也生成事件，让从未派出的任务有序号可追。

### 拿四张卡做一次纸面验收

| 输入动作 | 预期信号 | 下一步 |
| --- | --- | --- |
| 建 A 调研、B 修复、C 补测，D 验收依赖 A/B/C | 先领 D 得 `BLOCKED` | 三份产物齐后再领 D |
| 两人都拿 B 的版本 1 认领 | 成功者拿版本 2，另一人得 `STALE` | 重读，不自动抢占 |
| 人为占满名额 | `AT_CAPACITY`，未修改任务归属 | 复用成员或稍后重新调度 |
| 模拟漏读完成帖，所有人休眠 | 监工一次只点名一人 | 确认回应后停止催促 |
| D 只交截图，缺请求记录 | `NEED_EVIDENCE`，不能完成 | 补上请求次数、失败恢复和同版截图 |

> **提示**　30 秒自检卡 · 先用两人争一张卡，再故意漏读一帖。只有一方领到、另一方能恢复，监工能叫醒正确的人，就可以继续验证额度和超时。

[回到目录](#book-contents)

<a id="evidence-boundaries"></a>

## 8. 来源快照、验证层级与排障速查

小林验收时把材料分成三摞，像修车时分开放零件图、操作手册和厂商成绩单。它们各能回答一种问题，真正修好这台车还得看自己的试车记录。

### 哪条结论能查到实现？

| 来源快照 | 证据层级 | 可以核对的范围 |
| --- | --- | --- |
| `openai/swarm@6af0b4ca` | 本地源码与自述 | 非流式交接、结果包、历史回传与官方定位 |
| `deepseek-harness@c66d0951` | 本地源码与包文档 | Lead 日志、任务依赖、树内投递与名额 |
| `dsh-superagent-prototype@8c32a9dc` | 本地原型与部署说明 | 前作对照，独立工单目录及准备命令 |
| Antigravity · `swarm_pane` / `swarm_monitor` | 本环境内置规范 | 总览、频道、巡检和休眠，未读内部实现 |
| Kimi K2.5 · PARL | 官方技术博客、论文与报道 | 训练思路、关键步数和公开对比，无本地源码 |

完整提交见前言。源码定位从共同父目录起算，行号含首尾，短词可在对应范围内检索。下列链接供联网复核 Kimi 的公开口径。

[K2.5 官方技术博客](https://www.kimi.com/blog/kimi-k2-5.html) · [技术报告 第 3 节 · PARL 与关键步数](https://arxiv.org/abs/2602.02276) · [DataCamp · 并行耗时报道](https://www.datacamp.com/tutorial/kimi-k2-agent-swarm-guide)

### 哪一步最值得自己复验？

本次核对了两段源码原文与定位，阅读了上游测试预期。下方分别是接力后应返回第二个角色，以及用旧版本完成任务应遭拒的断言。未运行上游 pytest 或 Vitest，也未接入模型服务或实测真实并发 Swarm 的成本、延迟和收益。

源码定位　`openai-swarm/tests/test_core.py#L141–145` · `response.agent == agent2`

源码定位　`deepseek-harness/packages/team/agent-team/tests/team.spec.ts#L583–587` · `TEAM_TASK_STALE_REVISION`

八章里的订单、时间、帖子、任务版本、步数算例、选型面板与蓝图均为教学示意。要测实际收益，固定同一个补丁基线、验收脚本和模型配置，分别记录单人及多人完成时间、失败重试、总输入输出和通过情况。

### 拿到报错后先翻哪一页？

| 可见信号 | 先找的记录 | 恢复动作 |
| --- | --- | --- |
| 换人后仍按旧规则答 | 本批最后一个 `Result.agent` | 核实返回值，再传回末位角色 |
| `TEAM_TASK_STALE_REVISION` | 请求与现版号 | 重读后重新判断动作 |
| `TEAM_TASK_BLOCKED` | 卡片状态及所有前置 | 先完成阻塞项 |
| `TEAM_TASK_PERSISTENCE_UNCONFIRMED` | 追加后的实际卡片 | 确认是否已生效，避免盲重试 |
| `ACTIVATION_LIMIT_REACHED` | 根池使用数与尚在清理的成员 | 等待释放或联系常驻成员 |
| 公告板静默 | 频道、已读号、最后发言和定时器 | 排除长构建后再点名 |
| 速度提高但账单上涨 | 分支输出总量和缓存命中 | 压缩回执，调低并发，重算净收益 |

[查接力](#openai-swarm) · [查任务板](#dsh-agent-team) · [查巡检](#antigravity-swarm) · [算关键路径](#kimi-parl) · [切换隔离方案](#concurrency-pitfalls) · [复刻蓝图](#choose-swarm)

> **提示**　30 秒自检卡 · 先标记这条结论出自代码、规范、公开实验还是推演。小林只有在同一版本上拿到请求记录、回归结果和界面证据，才把订单问题关单。

[回到目录](#book-contents)

<!-- generated by repo-guide -->
