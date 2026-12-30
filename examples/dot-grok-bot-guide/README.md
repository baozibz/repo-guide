# 单入口多代理指南 · Dot、Grok Bot 与 Claude Projects · 为什么都在告别多窗口对话？

小林只想说一次“先查原因，等我确认再修”。用这句话试试三种分工，看看谁负责转告、谁有权动代码，以及什么时候才值得打断他。

版本　四仓源码与产品资料 · 2026-12-30

给想少盯几个窗口的人，也给准备搭一套助手的团队。先看小林遇到了什么，再沿图表找到你最关心的交接点。

四个开源仓库按 2026 年 12 月 30 日核对的干净快照讲解。路径从 repos 起算，完整提交列在末章。没有启动服务或运行仓库测试。Claude Projects、Dots、Grok Bot 与 Codex 体验另据公开资料和社区观察说明。

本页可以直接阅读。离线阅读请用浏览器打开同目录的 `index.html`。拿到 `guide.zip` 时先解压。源码和外部资料链接需要联网。

<a id="book-contents"></a>

## 阅读目录

1. [只说一遍“先查再修”，谁会记得等我点头？](#landscape)
2. [Dot 在打字，就代表它已经获准改代码了吗？](#dot-supervisor)
3. [等了十五分钟还没结果，能直接换人吗？](#dot-coordinator)
4. [“以后先给我看”该记在哪儿，和批准有何区别？](#dot-memory-safety)
5. [Grok Ship 怎样把调查交给云工厂，又不让它抢先动手？](#grok-ship)
6. [rakazo 的云电脑关了，明早谁还记得跑测试？](#rakazo-runtime)
7. [Claude Projects 怎样用一个对话框管好十个窗口？](#claude-projects)
8. [全景横评，哪种助手能在该停的时候等你？](#rakazo-approvals-compare)
9. [没等到结果，先查记录还是先问助手？](#evidence-boundaries)

<a id="landscape"></a>

## 1. 只说一遍“先查再修”，谁会记得等我点头？

小林开着十个窗口，最怕漏传一句“等等，先别改”。这就像装修时既要盯水电又要盯木工，有个总管接住要求，他只需在关键处拍板。

![DSH 插件层、grok-ship 角色脚本分发层、rakazo 全栈运行时与闭源托管产品四列对照图](images/b8c9af7e36db14ce94ee.png)

**图 1**　先看第 3、4 行“代码在哪跑”和“关机停不停”，一下就能分清四类产品为什么不是同一个物种。

### 把同一件事分别交给它们

小林在第 42 号代码合并请求（PR #42）下写了 `@agent 修一下空列表崩溃`，又补充“先查原因，等我确认再修”。下文把完整要求交给不同助手，假设它们都收到了两句话。各产品的入口不同，未必都在监听 GitHub 评论。

这里的代理（Agent）就是能用工具办事的助手。所谓单入口多代理，是你找一个人说话，背后可以有好几个助手分工。沿图选一条路，看看你得先准备什么。

```mermaid
flowchart LR
  N0["先查再修"]
  N1["接入 DSH"]
  N2["分发工作约定"]
  N3["运营整套服务"]
  N4["用托管项目"]
  N5["主管和桌宠"]
  N6["分支与复核"]
  N7["租约与审批"]
  N8["分工与提醒"]
  N0 --> N1
  N0 --> N2
  N0 --> N3
  N1 --> N5
  N2 --> N6
  N3 --> N7
  N0 --> N4
  N4 --> N8
```

- [先查再修](#landscape) → [接入 DSH](#dot-supervisor)
- [先查再修](#landscape) → [分发工作约定](#grok-ship)
- [先查再修](#landscape) → [运营整套服务](#rakazo-runtime)
- [接入 DSH](#dot-supervisor) → [主管和桌宠](#dot-memory-safety)
- [分发工作约定](#grok-ship) → [分支与复核](#grok-ship)
- [运营整套服务](#rakazo-runtime) → [租约与审批](#rakazo-approvals-compare)
- [先查再修](#landscape) → [用托管项目](#claude-projects)
- [用托管项目](#claude-projects) → [分工与提醒](#claude-projects)

### 四个开源仓库，下载后各能拿到什么？

DSH 是 DeepSeek Harness，负责让助手运行的宿主程序。两个名字只差词序的 Dot 都要装在它上面。一个像项目经理，一个像桌面记事员。

源码定位　`dsh-dot-plugin/dsh.plugin.json#L7–9` · `./lib/index.js`

源码定位　`dsh-plugin-dot/cordis.patch.yml#L12–17` · `id: preset-dot`

| 拿到什么 | 谁替小林办事 | 还要准备 |
| --- | --- | --- |
| DSH 插件 | dsh-dot-plugin 派活，dsh-plugin-dot 带桌宠和指令 | 本机宿主、模型和权限 |
| grok-ship 协作手册和脚本 | 大副分工，水手跟进，云端助手做项目 | Grok Bot、项目访问权和云端助手 |
| rakazo 整套服务 | 自己管账号、助手、消息、电脑和日程 | 数据库、模型、算力、存储和运维 |

源码定位　`grok-ship/README.md#L27–35` · `agent distro for Grok Bot`

源码定位　`rakazo/docs/architecture.md#L85–94` · `pi-agent-core`

### 同名的托管产品也这样做吗？

公开资料里，OpenAI Dots 的每个 dot 有自己的云电脑和浏览器，可以再派助手，管理员能管应用和审批。xAI Grok Bot 允许多个助手共用持久云电脑，按时间或事件办事，高风险动作可能请你确认。

[OpenAI · Dots 系统卡](https://deploymentsafety.openai.com/expanding-dots-to-chatgpt-plus/introduction) · [OpenAI · 企业权限与审核](https://openai.com/business/dots/) · [Grok 帮助 · What is Grok Bot?](https://grok.com/help/products-and-models/what-is-grok-bot)

> **说明**　这两款产品和 Claude Projects 都是闭源产品。用起来相似，无法证明后台共用某套代码。后文会把本地代码、手册约定、官方产品说明和社区推测分开写。

[去看 Claude Projects 的单入口](#claude-projects) · [核对四个仓库的完整版本](#evidence-boundaries)

> **提示**　30 秒选型｜先问关机后谁接着跑。看 `dsh.plugin.json` 和 `cordis.patch.yml` 能找出本机插件，云端交付再查 `GROK_SHIP.md` 里哪台机器保留任务记录。

[回到目录](#book-contents)

<a id="dot-supervisor"></a>

## 2. Dot 在打字，就代表它已经获准改代码了吗？

小林看见聊天框里跳出“正在输入”，担心代码已经被改了。想象一位自己不动手的项目经理，回你一句“我去问问”，跟签字让师傅开工是两回事。

![dsh-dot-plugin 主管零工具隔离、Worker 与独立提案执行器分工，以及微信级气泡已读状态机图](images/e9ae84371fa562c6fbd9.png)

**图 2**　上半部分看“谁有动手权限”，下半部分看“为什么主管已经开始干活，聊天气泡却还没显示已读”。

### 为什么主管连文件都要托人看？

先认准 `dsh-dot-plugin`。DSH 启动它时，按清单分别加载程序、补丁和界面。补丁启用通用工具预设，却把低风险提案的自动批准开关关掉。默认由主管分工，启动时给它接上状态记录和风险复核，再开放界面与命令入口。

源码定位　`dsh-dot-plugin/cordis.patch.yml#L5–10` · `autoApproveLowRisk: false`

源码定位　`dsh-dot-plugin/src/host/index.ts#L107–116` · `new DotRuntime`

主管另开一段以 `session-dot-` 起头的会话。`restrict`（收窄能用的工具）先清空通用工具许可。还有一道独立检查，只放过名字以 `dot_` 开头的工具。就算第一步报错，第二步还在。想查 #42 的文件，主管得派执行助手去读。

源码定位　`dsh-dot-plugin/src/host/runtime.ts#L450–462` · `restrict({ allow: [] })`

源码定位　`dsh-dot-plugin/src/host/runtime.ts#L362–382` · `name.startsWith('dot_')`

### 小林看到的气泡，到底走到了哪一步？

收件箱先认领消息。等这段会话开始生成答复，才显示已读和正在输入。第一条回复落下，输入提示就熄灭。先看气泡怎么变，再沿下方事件找到它为什么变。

1. [sent](#dot-supervisor)　刚发出
2. [working](#dot-supervisor)　收件箱认领
3. [read + replying](#dot-supervisor)　第一帧开始
4. [read](#dot-supervisor)　首条回复提交

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| agent/inbox/claimed | 活动消息 | 确认是这个助手和这条通知后，记下聊天编号。丢弃的通知只清掉关联，仍显示已发送。 | `dsh-dot-plugin/src/host/runtime.ts#L403–420` · `agent/inbox/claimed` |
| assistant-stream | 已读和输入气泡 | 只看这段会话开始输出的信号。尚未认领或已经回答过的消息跳过。 | `dsh-dot-plugin/src/host/runtime.ts#L426–437` · `this.markChatRead` |
| 聊天提交 | 关闭输入提示 | 记下这条消息已经答过，后面内部继续生成内容时不再亮起气泡。 | `dsh-dot-plugin/src/host/runtime.ts#L1435–1436` · `this.chatReplying = false` |

主管的工作说明指定 `dot_say`（正式发话的工具），一次能发一到四条短消息。实现还留了后路，如果这一轮没正式回复却留下了文字，程序会捞出最后一段补回聊天框。因此，看到文字也不能断定它调过这个工具。

源码定位　`dsh-dot-plugin/src/host/orchestrator/supervisor.ts#L12–16` · `only user-facing channel`

源码定位　`dsh-dot-plugin/src/host/runtime.ts#L1559–1565` · `latestAssistantText`

### 小林点头后，工具交到谁手里？

提案队列只挑已经批准的那一项。默认另开执行会话，已有执行器或执行编号就先等。若关闭主管分工，程序会走旧的执行路径。这和下一章同时派出几位助手的流程分开。

源码定位　`dsh-dot-plugin/src/host/runtime.ts#L710–721` · `executeProposalInWorker`

提案改成“执行中”时会移出 `pendingAuto`（等候自动处理的提案清单）。新助手优先在关联任务的目录里工作，只能用基础辅助工具和本次批准的工具。每次调用都要再对一遍名单。

源码定位　`dsh-dot-plugin/src/host/runtime.ts#L723–741` · `proposal.status = 'executing'`

源码定位　`dsh-dot-plugin/src/host/runtime.ts#L814–827` · `...proposal.executionTools`

[排查并行任务为何没有启动](#dot-coordinator) · [复核模型不可用会怎样](#dot-memory-safety)

**逐行读懂主管工具锁（摘自 dsh-dot-plugin/src/host/runtime.ts · L377–382）**

```
agentCtx.tools.guard((exec: any) => {
  const name = String(exec.name ?? '')
  if (name.startsWith('dot_')) return undefined                 // 只放行 dot_* 指挥与汇报工具
  if (this.config.orchestrator) {
    // 即使上层 restrict 意外跳过，这道守卫也会把所有读写/命令工具挡在主管门外
    return `DSH Dot supervisor delegates work to workers. Tool "${name}" is not available in the supervisor.`
  }
})
```

> **提示**　30 秒排障｜主管不能直接改文件，先查 `dsh-dot-plugin/src/host/runtime.ts` 的 `restrict` 和工具守卫，再确认任务有没有交给 Worker。

[回到目录](#book-contents)

<a id="dot-coordinator"></a>

## 3. 等了十五分钟还没结果，能直接换人吗？

小林催着修 #42，可负责复现的助手已经一刻钟没回话。就像叫来第二位维修师傅之前，得先看看第一位是不是还在拆机器，两个人一起拧同一颗螺丝反而麻烦。

![Coordinator DAG 依赖排槽顺序与 worker\_stalled 软超时后 probeWorker 三分支探活决策图](images/46b09523876ff3560da8.png)

**图 3**　右边最值得抄作业：超时不等于死亡，只要探活不是 stopped，就宁可停下来问人，也不许双 Worker 互撞。

### 小林选中“修复”，它就会排第一吗？

让 A 复现崩溃，等 A 完成且小林同意，再让 B 修复。C 写周报，可以独立做。图里只画任务之间的先后，获得批准和排到空位还要另外看。

```mermaid
flowchart LR
  N0["A 复现"]
  N1["C 周报"]
  N2["B 等 A 完成"]
  N3["C 可独立进行"]
  N4["就绪候选集"]
  N0 --> N2
  N1 --> N3
  N2 --> N4
  N3 --> N4
```

- [A 复现](#dot-coordinator) → [B 等 A 完成](#dot-coordinator)
- [C 周报](#dot-coordinator) → [C 可独立进行](#dot-coordinator)
- [B 等 A 完成](#dot-coordinator) → [就绪候选集](#dot-coordinator)
- [C 可独立进行](#dot-coordinator) → [就绪候选集](#dot-coordinator)

主管把申请都交到同一个协调器。下面是它派活的顺序，真正新建 Worker（接手任务的执行助手）前还会再查一次能否换人。

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| DotRuntime | Coordinator.request | 把任务和说明交给协调者，所有人从这里领名额。 | `dsh-dot-plugin/src/host/runtime.ts#L1115–1115` · `this.coordinator.request` |
| Coordinator | guardAssignment | 先检查旧助手，再保存请求、安排下一位。 | `dsh-dot-plugin/src/host/orchestrator/coordinator.ts#L96–108` · `await this.workers.guardAssignment?.(taskId)` |
| 调度循环 | workers.spawn | 先排除还在等别人的任务，有空位才选人开工。 | `dsh-dot-plugin/src/host/orchestrator/coordinator.ts#L237–255` · `await this.workers.spawn` |
| WorkerManager | prepareTakeover | 新建会话前再确认旧助手已停，必要时带上交接说明。 | `dsh-dot-plugin/src/host/orchestrator/worker-manager.ts#L128–132` · `this.prepareTakeover(task0)` |

前置任务失败或取消，会留下卡住的理由，恢复后再清掉。已经开工、仍在等别人的都不参选。剩下的先看你选中了谁，再比优先级，最后让早来的先做。切到 B 也不会赶走正在写周报的 C。

源码定位　`dsh-dot-plugin/src/host/orchestrator/task-service.ts#L374–390` · `dependencyBlockedReason(view)`

源码定位　`dsh-dot-plugin/src/host/orchestrator/coordinator.ts#L277–303` · `rightFocus - leftFocus`

**逐行读懂 Coordinator.selectNext（摘自 dsh-dot-plugin/src/host/orchestrator/coordinator.ts · L281–287）**

```
      if (!this.dependenciesReady(task)) continue
      candidates.push({ task, brief })
    }
    candidates.sort((left, right) => {
      const leftFocus = left.task.id === this.store.state.focusedTaskId ? 1 : 0
      const rightFocus = right.task.id === this.store.state.focusedTaskId ? 1 : 0
      if (leftFocus !== rightFocus) return rightFocus - leftFocus
```

第 281 行发现依赖未就绪就跳到下一条申请，B 连第 282 行的候选名单都进不了。第 284 行才开始排序，Focus 只在这份名单里生效。等 A 完成，B 再次参选时才有机会排到 C 前面。

默认有四个名额，可以设为二到八个。只有排着队、前置已完成、和所有在跑的任务都不同题、还有扩容余地时，才会建议加人。B 要等 A 出结果，多放一把椅子也没用。

源码定位　`dsh-dot-plugin/src/host/orchestrator/coordinator.ts#L205–226` · `suggestScaleUp: queued`

源码定位　`dsh-dot-plugin/src/host/index.ts#L67–71` · `default(900_000)`

### 十五分钟是提醒，还是停工令？

默认一轮十五分钟没结束，只触发软超时（先标记可能卡住，再确认还活不活）。系统记下 `stalled` 和最近探查结果，旧会话活着时默认再等两分钟复查。名额只数启动中和运行中的助手，名额空了也得按下表判断。

源码定位　`dsh-dot-plugin/src/host/orchestrator/worker-manager.ts#L533–554` · `worker_stalled:`

| 旧助手的情况 | 接管判断 | 接着怎么办 |
| --- | --- | --- |
| 对象还在跑，或会话显示运行中 | 仍在工作 | 等它结束，避免两人一起写 |
| 看不到可靠状态 | 情况不明 | 先恢复查询能力 |
| 对象空闲，或会话空闲、缺失 | 按已停处理 | 核对残留改动再接手 |

源码定位　`dsh-dot-plugin/src/host/orchestrator/worker-manager.ts#L876–931` · `await this.probeWorker(worker)`

接手说明要求先只读查看状态、差异和修改时间，再找备份、临时结果和任务记录。助手仍有读写、联网检索、报告和暂存工具。文件工具会查根目录，这里的 bash 命令却直接放行，开场只读还得靠执行者遵守。

源码定位　`dsh-dot-plugin/src/host/orchestrator/worker-manager.ts#L1083–1088` · `Inspect read-only first`

源码定位　`dsh-dot-plugin/src/host/orchestrator/worker-manager.ts#L754–768` · `if (name === 'bash')`

### 重开窗口还能接上吗？

程序把 `state.json` 的每次快照排好队，先写临时文件，写完再一次性替换旧文件。若重启后少了刚才的变化，先查 `state write failed`。待处理和执行中的提案优先保留，仍有数量上限。聊天留最近 200 条，审批留 100 条，裁剪任务时保留焦点并清理失去目标的依赖。

源码定位　`dsh-dot-plugin/src/host/state.ts#L105–153` · `await fs.rename(temp, this.file)`

> **提示**　30 秒排障｜选中任务仍不启动，先查 `coordinator.ts` 的 `dependenciesReady`。若旧助手超时，去 `worker-manager.ts` 看 `probeWorker` 是否返回 `stopped`，接手时先只读检查现场。

[回到目录](#book-contents)

<a id="dot-memory-safety"></a>

## 4. “以后先给我看”该记在哪儿，和批准有何区别？

小林说“以后先给我看改动”，又说“周五提醒我验收”。这像餐馆记住你少放辣，另在日历上订个桌，两条记录都不能替你签账单。

![主管插件的事实追加、画像重建、日记过滤流程及两个 Dot 插件的职责对比](images/eb96a8925093e344d577.png)

**图 4**　偏好丢了就沿左栏查事实记录。只需要本地提醒时，看右下角的斜杠指令，并留意仓库名的词序。

### 长期偏好为什么改完又消失了？

主管插件把事实逐条添进 `facts.jsonl`，再据此生成 `profile.md`（用户画像）。只改画像，下一次重画就可能丢。日记按本地日期分文件，用指定的键或内容摘要认出写过的条目。

源码定位　`dsh-dot-plugin/src/host/memory/store.ts#L11–13` · `facts.jsonl`

源码定位　`dsh-dot-plugin/src/host/memory/store.ts#L317–337` · `current.includes(marker)`

顺着这三步看“先给我看改动”怎样写入。先过滤疑似秘密，同一事实只记一次，新事实才会刷新画像。

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| 记忆工具 | appendFact | 把条目的名字和内容放在一起检查，疑似密码或密钥就拒绝写入。 | `dsh-dot-plugin/src/host/memory/tools.ts#L105–110` · `secret_blocked` |
| appendFact | 事实文件 | 按种类、适用范围、名称和内容认出旧记录。只有新内容才追加并刷新画像。 | `dsh-dot-plugin/src/host/memory/store.ts#L230–252` · `await fs.appendFile(this.factsFile` |
| renderProfile | 画像视图 | 重读事实并生成整份画像，写完再一次性替换旧文件。 | `dsh-dot-plugin/src/host/memory/store.ts#L298–303` · `await this.writeAtomic(this.profileFile` |

> **注意**　入口只用几种文字模式筛查，别把密码交给它记。记录超过 400 字节会尝试缩短内容再编码，写前没再数一遍字节，仍可能超过这个数。

源码定位　`dsh-dot-plugin/src/host/memory/store.ts#L85–99` · `SECRET_PATTERNS`

两处命中后的行为不同。记录偏好的工具抛出 `secret_blocked`，自动日记则保留时间、任务标题和事件类型，用过滤提示替换正文。因此任务标题也别写秘密。

源码定位　`dsh-dot-plugin/src/host/memory/autolog.ts#L137–140` · `looksLikeSecret(line)`

例如本地日期是 2026 年 12 月 30 日，日记路径就是 `journal/2026/12/2026-12-30.md`。目录按年、月分层，文件名保留完整日期。

源码定位　`dsh-dot-plugin/src/host/memory/store.ts#L203–206` · `${day}.md`

源码定位　`dsh-dot-plugin/src/host/memory/store.ts#L297–303` · `renderProfileMarkdown(facts)`

### 复核助手掉线，会默认放行吗？

主管另请模型看一眼风险。它直接向模型提问，避免通过工具复核时又触发新一轮复核。没配专用模型时可以沿用当前模型。看下表要分清复核的是计划、一次动作，还是扫描结果。

源码定位　`dsh-dot-plugin/src/host/reviewer.ts#L29–38` · `this.config.reviewModel`

| 复核对象 | 判断不出来怎么办 | 小林该留意什么 |
| --- | --- | --- |
| 整份提案 | 按预设经验规则估风险 | 风险低也要看批准开关 |
| 这一次工具调用 | 请人决定（ask） | 允许只管这一次，拒绝就停 |
| 工作区扫描 | 结果缺少发现列表时返回空表 | 空表也可能是没读懂结果 |

源码定位　`dsh-dot-plugin/src/host/reviewer.ts#L53–56` · `return heuristic`

源码定位　`dsh-dot-plugin/src/host/reviewer.ts#L122–131` · `decision: 'ask'`

源码定位　`dsh-dot-plugin/src/host/reviewer.ts#L169–172` · `return []`

例如小林只让查错误，模型允许了一次查看日志，下次要推送代码仍得重新判断。

源码定位　`dsh-dot-plugin/src/host/runtime.ts#L1243–1264` · `allowed-once`

### 如果只是想每周收到提醒呢？

换到 `dsh-plugin-dot`，注意两个词换了位置。它给 DSH 加上桌面伴侣，能用文件、命令和子代理工具。按使用说明，`/task`（记事）、`/done`（划掉）、`/every`（重复提醒）和每分钟巡检优先在本地处理。

源码定位　`dsh-plugin-dot/README.md#L25–38` · `快捷指令在本地执行`

源码定位　`dsh-plugin-dot/cordis.patch.yml#L29–39` · `dsh-tool-fs`

小林可以这样安排每周复查。程序先找重复周期，再看单次时间。没写时间也能保存，只写时间却没写要干什么，会请你把标题补齐。

**桌面伴侣指令示例 · 执行后会新增本地待办**

```
/task 每周一9点 检查空列表回归测试
```

源码定位　`dsh-plugin-dot/lib/commands.js#L79–96` · `parseRepeat`

待办先写临时文件再替换。说明书把位置写作 `$DSH_HOME/dot/state.json`。这套附加权限只管 Dot 预设，宿主自己的限制仍然有效。

源码定位　`dsh-plugin-dot/lib/store.js#L204–205` · `await rename(tmp, this.file)`

源码定位　`dsh-plugin-dot/README.md#L218–228` · `不会绕过 DSH`

> **提示**　30 秒自检｜偏好消失，先在 `dsh-dot-plugin` 的 `facts.jsonl` 找原记录，再查 `store.ts` 的 `renderProfile`。提醒时间不对，则到 `dsh-plugin-dot/lib/commands.js` 查 `parseRepeat`。

[回到目录](#book-contents)

<a id="grok-ship"></a>

## 5. Grok Ship 怎样把调查交给云工厂，又不让它抢先动手？

小林想先拿一份诊断报告，再决定要不要修。把他想成船长，大副接令、水手盯进度，外包云工厂等到许可才动手加工。船长只和大副说话，也能沿着同一张单追到底。

![grok-ship 三台电脑分工、Scout 转 Ship 晋升、空白对抗审查子 Agent 闭环与 fetch.py 采集图](images/04943fd6ee27fe4b9e84.png)

**图 5**　记住两条铁律：你的本机不跑代码；Ship 分支没经过空白子 Agent 的对抗审查，不许开 PR。

> **说明**　这一章先按 grok-ship 的角色文档推演。最后的巡检筛选可以直接对照 Python 代码。角色手册写了“应该怎么做”，执行者仍可能偏离约定。

### 三台电脑，哪台记得上次做到哪里？

从上往下看，任务记录留在中间那台长期在线的电脑。最后一台按需开出来，做完就可以撤掉。

| 位置 | 运行什么 | 可交接的结果 |
| --- | --- | --- |
| 用户本机 | 用户发消息、做决定 | 角色约定不在本机运行 Bot |
| 共享 Grok Bot 云电脑 | 大副和水手、数据库、检查和复核 | 长期任务记录、报告和审查意见 |
| 临时 Cursor Cloud Agents | 按需启动的项目环境 | 调查材料或经过测试的远端分支 |

源码定位　`grok-ship/GROK_SHIP.md#L15–19` · `ephemeral cloud VMs`

大副收到 #42，给它取个短号 `t42`，按分工找熟悉这个项目的水手。消息发出去就能接下一单，水手即使没查到也得带原号回来。日常定时巡检留在聊天或定时器里，用不着每醒一次就建一张工厂单。

源码定位　`grok-ship/GROK_BOT_FIRSTMATE.md#L1–11` · `Delegate by messaging`

### 为什么 t42 显示完成，却没有新代码？

先查共享机上的 `/home/box/agent-data/grok-ship/factory.db`。这本 SQLite 小账簿有两页，`projects` 记哪个水手管哪个仓库，`tasks` 记任务种类、分支、进度、等待的关口和结果。

源码定位　`grok-ship/skills/project-management/SKILL.md#L12–45` · `/home/box/agent-data/grok-ship/factory.db`

小林最初要的是 scout（只调查），所以交出报告就完成了。他明确同意后，水手才在原单上改成 ship（动手交付）。沿表盯着同一行的结果栏，就不会把报告当成补丁。

| t42 的阶段 | 水手按约定做什么 | 回看 result |
| --- | --- | --- |
| scout | 诊断或复现，不推修复或开 PR | reports 下的调查文件路径 |
| 获准后 ship | 沿用 ID 改 kind，让云代理在分支实现、测试并推送 | 先看 branch 和 status |
| 复核通过后 | 开 PR，红灯交原云代理修，绿灯回报大副 | PR 地址。合并仍需明确指令且不能带红灯 |

源码定位　`grok-ship/GROK_BOT_CREWMATE.md#L4–17` · `same task id, kind flipped`

### 分支推上去，谁再检查一遍？

水手每轮都找一位没有上轮印象的复核助手，把仓库、代码托管命令、分支、对照版本和审查要求交齐。复核者坐在共享机旁，只看得到已经推上去的内容。假设它发现仍在读空数组第一项，可能交出这样一份记录。

源码定位　`grok-ship/skills/adversarial-review/SKILL.md#L12–16` · `The subagent starts blank`

**示例 JSON · 用假设发现演示字段，不代表实测**

```
{
  "findings": [{
    "severity": "error", "action": "auto-fix",
    "file": "list.ts", "line": 42,
    "description": "空数组仍读取首项"
  }],
  "risk_level": "high",
  "risk_rationale": "原崩溃路径仍可到达"
}
```

把上面的例子和原文放在一起看。下面竖线分隔的是允许值，实际回传每个字段只选一项。`severity` 表示单条问题的严重程度，`action` 指明下一步，`risk_level` 评估整次改动。

**逐行读懂 adversarial-review 的 JSON 契约（摘自 grok-ship/skills/adversarial-review/SKILL.md · L63–75）**

```
{
  "findings": [
    {
      "severity": "error|warning|info",
      "action": "ask-user|auto-fix|no-op",
      "file": "path",
      "line": 1,
      "description": "..."
    }
  ],
  "risk_level": "low|medium|high",
  "risk_rationale": "one sentence"
}
```

源码定位　`grok-ship/skills/adversarial-review/SKILL.md#L60–75` · `ask-user|auto-fix|no-op`

例如上面的 `error` 和 `auto-fix` 可以同时出现。前者阻止当前 PR，后者让原云助手继续修。下面三行按处理动作分流，开 PR 前还要独立检查严重程度和整体风险。

| 处理动作 | 谁接手 | 何时再看结果 |
| --- | --- | --- |
| auto-fix | 交回同一位云助手修复 | 另起一位没有上轮上下文的复核助手重审 |
| ask-user | 大副把一个待决问题交给负责人 | 得到答复前暂停提 PR，答复后复查剩余问题 |
| no-op | 只记录提示 | 没有发现、仅剩 info 或已回答的提问时，才考虑提 PR |

还有 `error` 就不能提 PR。整体风险为 `high` 时还需明确的人工批准。这里是技能文件写给复核者的操作约定。

源码定位　`grok-ship/skills/adversarial-review/SKILL.md#L49–58` · `explicit human approval`

源码定位　`grok-ship/skills/adversarial-review/SKILL.md#L78–83` · `Do not raise.`

### 巡检怎么知道上次看过 #42？

下面这种带日期的暗记像巡检员盖的章。脚本会翻正文和评论，跳过写着未来时间的章。调用链展示它怎么从 GitHub 分页取回议题和 PR，再补齐活动记录。

**时间戳格式示意 · 单独的空标记没有时间信息**

```
<!-- triage: 2026-12-20T09:00:00Z -->
```

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| main | paginate\_nodes | 一页页收集问题单和代码合并请求。 | `grok-ship/skills/triage-eligible-fetch/fetch.py#L1059–1065` · `paginate_nodes` |
| paginate\_nodes | gh\_graphql | 每翻一页都请同一个查询函数取数据。 | `grok-ship/skills/triage-eligible-fetch/fetch.py#L979–985` · `gh_graphql(` |
| gh\_graphql | GitHub CLI | 带上查询条件，调用 GitHub 命令行工具。 | `grok-ship/skills/triage-eligible-fetch/fetch.py#L525–532` · `"gh", "api", "graphql"` |
| main | classify\_item | 补齐评论、代码提交和评审等活动，再逐项判断这次该不该看。 | `grok-ship/skills/triage-eligible-fetch/fetch.py#L1077–1095` · `classify_item(` |

| 找到了什么 | 脚本怎样处理 | 为什么 |
| --- | --- | --- |
| 没有有效时间 | unstamped | 还没盖过有效的章 |
| 盖章后有实质活动 | live | 有新内容该看 |
| 没有新活动，达到期限 | stale-restamp | 默认 14 天后重新检查 |
| 都不满足 | 此分支跳过 | 避免反复翻同一页 |

源码定位　`grok-ship/skills/triage-eligible-fetch/fetch.py#L277–299` · `when > now`

源码定位　`grok-ship/skills/triage-eligible-fetch/fetch.py#L452–478` · `stale-restamp`

源码定位　`grok-ship/skills/triage-eligible-fetch/fetch.py#L1048–1055` · `default=14`

> **注意**　采集器只挑候选项。看见时间戳，不能证明脚本替你发了标记，也不能保证两个进程不会各接一次。

> **提示**　30 秒排障｜任务显示完成却找不到 PR，先查 `factory.db` 里同一任务的 `kind`。若已从 `scout` 转成 `ship`，再核对复核结果中的 `error` 和待回答的 `ask-user`。

[回到目录](#book-contents)

<a id="rakazo-runtime"></a>

## 6. rakazo 的云电脑关了，明早谁还记得跑测试？

小林让助手每天早上复查 #42，晚上又想把云电脑关掉省钱。好比酒店前台保留了叫醒登记，夜班换人、房间的灯关了，明早照样查得到该叫谁。

![rakazo 的 PostgreSQL 单底座架构、Team Computer 共享与隔离边界、凭证防钓鱼与记忆乐观锁图](images/7b191b55075f6bd42a2a.png)

**图 6**　留意绿色框左边：Team Computer 的文件夹不是安全边界；真正做隔离的是独立的 Chrome Profile、RLS 行级安全和加密快照。

### 聊天和闹钟，最后会排进同一条队吗？

这里一个 Bot 就是一位助手。Routine（定期要办的事）每天响一次，Run（这一次的执行记录）才写明今天谁来跑。图中两路都先落在数据库里，正常时马上叫人，没叫醒还有人回头巡查。最后要领到租约，也就是有期限的执行权。

```mermaid
flowchart LR
  N0["聊天 API"]
  N1["定时与维护"]
  N2["Run 记录"]
  N3["到期直接启动"]
  N4["异常后补领"]
  N5["租约认领"]
  N0 --> N2
  N1 --> N2
  N2 --> N3
  N2 --> N4
  N3 --> N5
  N4 --> N5
```

- [聊天 API](#rakazo-runtime) → [Run 记录](#rakazo-runtime)
- [定时与维护](#rakazo-runtime) → [Run 记录](#rakazo-runtime)
- [Run 记录](#rakazo-runtime) → [到期直接启动](#rakazo-runtime)
- [Run 记录](#rakazo-runtime) → [异常后补领](#rakazo-runtime)
- [到期直接启动](#rakazo-runtime) → [租约认领](#rakazo-runtime)
- [异常后补领](#rakazo-runtime) → [租约认领](#rakazo-runtime)

架构图里的 Hono 和 oRPC 接请求，Better Auth 验身份，Prisma 帮程序访问 PostgreSQL 数据库。RLS（行级安全，像只给你看自己那几行账）按工作空间过滤。Graphile Worker 管定时和维护。模型一轮轮处理任务的程序跑在服务端，云电脑只提供工具干活的地方。

源码定位　`rakazo/docs/architecture.md#L85–108` · `Better Auth`

比如小林改闹钟时又碰上今天八点。系统先用 `timerNonce`（本次响铃的识别号）找同一待办，有就合并。即使日程重现，空间和编号已有记录也会跳过。只有新的那次才排队。沿下面的调用链看，叫醒失败也留着原记录。

源码定位　`rakazo/packages/adapters/src/runs/assembly/run-routines.ts#L301–335` · `findPendingRoutineTick`

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| Routine 事务 | 保存 Run | 只有新建时才写下助手、讨论、来路和这次的响铃编号。 | `rakazo/packages/adapters/src/runs/assembly/run-routines.ts#L350–371` · `trigger: "routine"` |
| 事务提交后 | wakeRun | 保存成功才按记录编号叫醒助手。若合并了旧待办，保留原定时间。 | `rakazo/packages/adapters/src/runs/assembly/run-routines.ts#L390–390` · `await wakeRun(deps.jobs, claimed.id` |
| wakeRun | JobPublisher | 放进队列。叫醒失败就记日志，数据库里仍找得到这次任务。 | `rakazo/packages/adapters/src/runs/wakeups/wake-run.ts#L12–25` · `runContinueJob(runId)` |
| RunJobPublisher | RunStarter | 给符合条件的记录写下唤醒时间，请启动器接手。其他作业留给后台。 | `rakazo/packages/adapters/src/runs/wakeups/run-wakeup.ts#L219–244` · `this.starter.start` |
| RunStarter | begin | 已到点就直接启动，还没到点就设个闹钟。 | `rakazo/packages/adapters/src/runs/wakeups/run-wakeup.ts#L114–128` · `void this.begin` |

### 两个人同时来领活，谁能拿走？

先检查是否正要停机，再去数据库领租约。已有持有人在干活就等到期，接手时对状态和租约版本，写下新主人、代次和最初五分钟的期限。必须恰好改动一行才算领到。

源码定位　`rakazo/packages/adapters/src/runs/lifecycle/run-lifecycle.ts#L589–623` · `continueRunClaimFence`

源码定位　`rakazo/packages/adapters/src/runs/lifecycle/run-lifecycle.ts#L659–660` · `leased.count !== 1`

后台进程启动时先扫一遍，之后默认每五秒再扫。开启 `RUN_DRAIN_ENABLED`（停机前收尾）后，它会停领、续租，限时等当前步骤结束并保存进度。接口进程收到常规终止信号则立即交回队列，被打断的工具或模型调用可能再来一次。

源码定位　`rakazo/docs/run-execution.md#L20–37` · `RUN_DRAIN_ENABLED`

源码定位　`rakazo/packages/adapters/src/runs/wakeups/run-wakeup.ts#L343–345` · `intervalMs ?? 5_000`

> **说明**　另有一个五分钟。按执行文档，同一聊天正忙时，日程和其他助手的消息先排队。日程等满五分钟可以并入当前工作，其他助手仍要等自己的回合。这只管插话顺序。

源码定位　`rakazo/docs/run-execution.md#L45–55` · `five-minute recheck`

### 两个助手共用电脑，能看见对方的文件吗？

可以。工具能接本机 Docker 容器，也能接 E2B、Daytona 或 Boat。团队电脑给每个助手各自的起始目录、显示窗口、浏览器进程和用户配置。不同助手能同时做事，一个助手同时只有一位操作者。它们共用系统账号、文件和安装好的工具，别把不同窗口当保险柜。

源码定位　`rakazo/docs/computer-runtime.md#L40–59` · `Team Computer`

能打开浏览器的环境会拿最新页面再核对一次按钮。填已保存的登录资料或卡片时，专门的程序还要检查加密连接和目标页面的来源。页面跳转了，先认清正在填哪一页。

源码定位　`rakazo/infra/sandboxes/computer/page_secrets.py#L441–458` · `location.origin !== saved.origin`

小林想省算力，要分开看屏幕和整机。下表的时间各有自己的起算条件。

| 回收哪部分 | 默认等多久 | 什么可以接着用 |
| --- | --- | --- |
| Docker 团队电脑的屏幕 | 无人控制且空闲 30 分钟后关闭，容量不够会更早 | 保留浏览器的个人配置 |
| 空闲的整台电脑 | 通常 10 分钟，可用 SANDBOX\_IDLE\_MS 调整 | 工作目录能否保存取决于后端 |
| 例行任务用完的电脑 | 默认 1 分钟，与整机设置取较短的一个 | 下次可以重新唤起 |
| 等人接手的电脑 | 不按运行时间收费的机器有 30 分钟宽限 | 给人留时间完成这一页的操作 |

源码定位　`rakazo/packages/adapters/src/computers/computer-idle-policy.ts#L5–19` · `DEFAULT_SANDBOX_IDLE_MS`

源码定位　`rakazo/packages/adapters/src/computers/computer-idle.ts#L319–323` · `Math.min(routine, idle)`

### 下次换电脑，哪些东西还找得回来？

`providerRef`（上一次的电脑编号）能加快重连。能搬家的是工作目录，系统安装和可重建缓存另算。配置对象存储桶后，工作目录会在外部存一份。还有别的助手持执行或控制租约时，共享快照要等等。

源码定位　`rakazo/docs/computer-runtime.md#L127–137` · `ObjectAgentHomeStore`

普通归档按 64 KiB 一段加密，采用 AES-256-GCM，关联存储标识与版本。文档用一份归档替换旧对象来解释保存点，代码还提到分块索引和部分历史版本。想回到上周，先查实际保留了哪几版。

源码定位　`rakazo/packages/db/src/encryption/content-crypto.ts#L282–290` · `aes-256-gcm`

源码定位　`rakazo/packages/adapters/src/storage/home-object-store.ts#L78–84` · `keptHomeRevisions`

### 两位助手同时改记忆，谁的会留下？

先找对笔记本。`bot` 留给空间内的某个助手，`user` 让同一空间里的助手共享，`member` 绑到成员和私有助手。

源码定位　`rakazo/packages/memory/src/index.ts#L266–275` · `memberUserId`

两人都读到第 7 版。甲把验收日改到周五，存成第 8 版。乙带着 `expectedRevision=7`（我上次读到第 7 版）来添测试要求，看到版本不符就会被拒。乙应重读第 8 版，保留周五，再把测试要求添上去。这种提交时才对版本的办法叫乐观锁。

源码定位　`rakazo/packages/memory/src/index.ts#L99–137` · `MemoryRevisionConflictError`

普通文档还没建时按第 0 版比较，更新会加版本、留历史。成员记忆另走一条路径。两者都用可串行化事务，让并发操作像排好顺序一样生效。留意一个条件，调用者省略期望版本时，这道版本比对就跳过了。

源码定位　`rakazo/packages/memory/src/index.ts#L153–176` · `expectedRevision`

**逐行读懂记忆乐观锁（摘自 rakazo/packages/memory/src/index.ts · L107–115）**

```
if (request.expectedRevision !== undefined) {
  const live = existing?.revision ?? 0                        // 数据库里的最新版本号（未建过视为 0）
  if (live !== request.expectedRevision) {
    throw new MemoryRevisionConflictError()                   // 别人先改过！拒写，交回上层重读合并
  }
}
const doc = existing
  ? await tx.memoryDocument.update({ where: { id: existing.id }, data: { content: request.content, revision: existing.revision + 1 } })
  : await tx.memoryDocument.create({ ... })
```

> **提示**　30 秒排障｜两位助手同时更新记忆，后写的一位失败，先到 `packages/memory/src/index.ts` 查 `expectedRevision`。遇到版本冲突，读回最新内容再决定如何合并。

[回到目录](#book-contents)

<a id="claude-projects"></a>

## 7. Claude Projects 怎样用一个对话框管好十个窗口？

小林修 #42 时，最费神的是在十个窗口间找那句“先别改”。Claude Projects 像把十个小群收拢到一个总管群，大家各自干活，由总管汇报结果，真要你拍板才 @ 你。

![Claude Projects 两道防打扰通知闸门与 MEMORY.md 乐观锁并发合并示意图](images/550850440a81ddbac1c8.png)

**图 7**　本图依据 Anthropic 官方文档与 @FishWoWaterA 长文（2026-12-29）等社区拆解绘制的示意，非本地源码核实。对比可见它与 dsh-dot-plugin 和 rakazo 各自撞上了相同的工程设计。

> **注意**　证据边界｜Claude Projects 是闭源产品，本章没有本地源码可供核验。产品功能以 Anthropic 官方公告和使用文档为准。内部工具、通知时机和记忆冲突处理来自社区观察，不能当作官方保证。

本章依据 Anthropic 官方公告、Claude Code 使用文档，以及 @FishWoWaterA 于 2026 年 12 月 29 日在 X 发布的《深入理解 Claude Projects：告别多 session 对话时代》。终审已核对原文与配图。文中转述了 Ludamn、Aaddrick Williams、Akshay Chugh 和 Anuj Magazine 的社区拆解。小林的 #42 是用来讲解这些机制的例子。

[Anthropic · 9 月 17 日改版公告](https://claude.com/blog/projects-redesigned) · [Claude Code · Projects 使用说明与限制](https://code.claude.com/docs/en/claude-projects) · [@FishWoWaterA · 12 月 29 日原文](https://x.com/FishWoWaterA/status/2137872191605928103)

### 为什么多开一个窗口，就要多交一份“注意力税”？

一次 session（独立会话）能同时记住的材料有限，过去常靠分窗口装下日志、代码和评审意见。电脑切换线程能存下现场，人切回昨天的窗口，却得重新想起谁在等谁、哪条结论已经作废。小林刚找到失败日志，可能又忘了那句“等我确认”。

Personal Agent（个人助手）讲究随时从一个入口找得到，像 Dots、Grok Bot 或 Claude Duet。Coding Agent（编程助手）能把结果送去跑测试、交 PR 给人审。Projects 把两种体验合在一个具体目标上，比如“让空列表不再崩溃，同时别改坏正常列表”。

顺着这张分工图看，主对话负责接住目标。协调者把调查与测试设计分给两条工作线，最后一起带回证据。这时小林才有依据决定是否动代码。

```mermaid
flowchart LR
  N0["小林定目标"]
  N1["协调者分工"]
  N2["复现崩溃"]
  N3["设计测试"]
  N4["汇总后请示"]
  N0 --> N1
  N1 --> N2
  N1 --> N3
  N2 --> N4
  N3 --> N4
```

- [小林定目标](#claude-projects) → [协调者分工](#claude-projects)
- [协调者分工](#claude-projects) → [复现崩溃](#claude-projects)
- [协调者分工](#claude-projects) → [设计测试](#claude-projects)
- [复现崩溃](#claude-projects) → [汇总后请示](#rakazo-approvals-compare)
- [设计测试](#claude-projects) → [汇总后请示](#rakazo-approvals-compare)

### 从文件夹到对话，谁接过了传话的活？

旧版 Classic Project 像共享背景资料的文件夹。小林自己开聊天，把复现结论粘到测试窗口。2026 年 9 月 17 日公布的新版多了 Coordinator（协调者，负责拆活和收结果）和 Thread（能隔天接着做的工作线）。

按官方说明，默认每条云端工作线都是完整的 Claude Code 会话，有自己的仓库副本和分支。它能停下来等评审，过一阵再继续。两条线改到同一行，合并时仍可能冲突。开启项目记忆后，云端助手先读 `MEMORY.md` 这份目录，再按需要翻笔记。

下面按公告和社区时间线梳理。日期表示当时的发布或观察节点，账号是否可用还看套餐、组织设置和分批开放进度。

| 时间 | 小林少做了什么 | 还要留意什么 |
| --- | --- | --- |
| 9 月 17 日 | 把目标交给主对话，让协调者安排多条工作线 | 从部分 Pro、Max 用户的测试版起步 |
| 11 月 13 日 | 有主动汇报和提醒。用 /btw 另聊旁支，用 /fork 从当前工作分出新方向 | 可以分享单条工作线的只读链接 |
| 11 月 30 日 | Team 和 Enterprise 也能用新版 | 组织管理员可控制开放范围 |
| 12 月 14 日 | 把已有聊天移进项目，继续原来的工作 | 工作线仍归一个项目 |
| 12 月 22 日 | 让两个项目互发消息，少复制一遍结论 | 第一次发给对方前，要看过消息并授权 |
| 到 12 月 | 用 Remote Control（远程控制）把部分工作派回本机 | 本机要在线，并允许访问相应目录 |

比如小林人在外面，从手机让家里的 MacBook 连本地数据库、重跑只在内网出现的错误。先把电脑和目录接好，工作线就在那台电脑上用本地工具，结果仍报回主对话。电脑睡眠，任务也会暂停。

> **提示**　本机工作线启动时读项目说明，却不加载项目记忆文件。“先查，等我确认再修”若只写在云端笔记里，本机可能漏掉。把这条要求明写进项目说明和本次委托，涉及写入的操作仍要核对实际权限。

### 同样叫 thread，为什么 Codex 用起来不一样？

在这里比较的 Codex 桌面工作流里，thread 大致相当于 Claude Code 的一次 session。你可以让几个平级对话互通消息，自己选一个负责汇总。Projects 把这个岗位预先交给项目协调者。

| 小林想做什么 | Codex 平级对话 | Claude Projects |
| --- | --- | --- |
| 另找人复现 | 可用 create\_thread 开一段对话 | 向主对话描述目标，由协调者开线或复用旧线 |
| 转告“先别改” | 用 send\_message\_to\_thread 传话，或用 codex queue 把消息排进去 | 在项目里补充要求，也可进入具体工作线纠正 |
| 收齐结果 | 自己指定谁收集、按什么顺序接力 | 主对话统一跟进，少操心，分工方式也更受约束 |

> **说明**　这里按社区记录的桌面工具和命令解释术语。工具是否可用取决于客户端版本和配置，不能推定每个 Codex 会话都提供这三个入口。

[Codex 桌面端 · 社区工具使用实例](https://runchief.ai/docs/chatgpt-desktop-threads)

### 什么时候值得打断小林？先过两道关

后台可以反复收到进度，小林没必要每次都听一次。这正是 Harness（围绕模型安排工具、权限和唤醒时机的程序）要处理的难题。按 Akshay Chugh 和 Aaddrick Williams 的观察，模型直接写出的文字不会自动发给用户。要发言得用 `post_message`，没必要说话也要主动调用 `no_reply_needed`（本轮无需回复）。

下图是社区总结的主动通知规则。第一关问值不值得说，第二关才问现在说合不合适。

1. [收到变化](#claude-projects)　一条工作线传来消息
2. [判断内容](#claude-projects)　要决定、已完成、恢复失败
3. [判断时机](#claude-projects)　避开交谈，合并接连到来的消息
4. [收尾](#claude-projects)　发出、暂缓再看或安静结束

| 后台发生了什么 | 第一关怎么判 | 第二关怎么做 |
| --- | --- | --- |
| 刚打开日志，仍能继续查 | 一般进度 | 安静结束，不推送 |
| 空列表该留白还是报错？ | 需要人拍板 | 小林正在交谈时先别插话 |
| 复现和测试设计先后交齐 | 任务完成 | 把两份结论合成一条 |
| 重连和重试后仍失败 | 需要人介入 | 说清试过什么，还缺哪一步 |

按社区观察，离开超过 30 分钟时，通知会暂缓，系统稍后定时重唤协调者，回来或时机合适再合并送出。暂缓是“过会儿再判断”，和“这件事不用说”有区别。

> **说明**　这和 dsh-dot-plugin 把正式发言交给 `dot_say` 很像。区别在于本地 Dot 代码还能捞取助手文本补发。Claude 这边的工具名、三类通知和半小时阈值只代表社区观察。

[Aaddrick Williams · 协调者与线程观察](https://aaddrick.com/blog/claude-code-projects-beta-under-the-hood) · [回看 Dot 的补发分支](#dot-supervisor)

### 交接过夜，如何留住原话、进度和记忆？

第一件事是保留原话。按 Aaddrick Williams 和 Ludamn 的观察，分派时服务端复制原消息，带上作者和消息编号。新助手可以对回小林那句“等我确认再修”，少一次转述就少一次把限制漏掉的机会。

第二件事是跟住 PR。小林批准实施后，工作线提交改动，等 CI（自动检查）或 Review（人工评审）时可以休眠。检查失败或有人提意见，事件再把它叫醒。这样隔天的意见仍有人接，等待期间也不必让模型不停地问。

第三件事是防止笔记被盖掉。按 Ludamn 的拆解，写入必须带上读到的版本号。系统负责拒绝过期稿，模型负责读懂并合并。拿小林的验收笔记走一遍。

| 轮到谁 | 手里的内容 | 保存后 |
| --- | --- | --- |
| 甲和乙同时读 | v1 写着“检查空列表” | 两人都从 v1 出发 |
| 甲先提交 | 带 v1，加上“周五验收” | 通过，得到 v2 |
| 乙随后提交 | 仍带 v1，加上“也测正常列表” | 系统已是 v2，拒绝旧稿 |
| 乙重读再合并 | 带 v2，同时保留周五和两类测试 | 再次提交成功，得到 v3 |

这种写入前对版本的办法也叫乐观锁。上一章 rakazo 的 `expectedRevision` 有相似作用，但它允许调用者省略版本。两边可以对照设计思路，不能据此认定闭源服务用了相同数据库。

[看 rakazo 的版本检查](#rakazo-runtime)

### 哪些活值得请总管，哪些自己做更快？

如果小林只想确认哪行代码报错，开一条普通会话就够了。若修复横跨几个仓库，还得等明天的评审，协调者能替他记住更多交接。决定之前先看四处代价。

| 代价 | 实际体验 | 小林可以怎么做 |
| --- | --- | --- |
| 小任务的协调开销 | token 是模型处理文本的计量单位。社区两个小任务中，协调者用掉总量的 56% | 零碎工作先合并，或直接用一条会话 |
| 授权要进具体工作线 | 在主对话说“同意”，工具仍可能停着 | 从 Waiting on you 找到对应工作线，核对后确认 |
| 协调者可能像传话筒 | 社区反馈它自己不能直接读仓库、跑代码，得等执行者汇报 | 要求带回文件位置、测试输出和改动差异 |
| 团队能用，整项却不能共管 | 新版项目属于个人，单条只读链接只供查看 | 需共同维护时，把决策和验收结果留在团队仓库 |

> **注意**　56% 的分母是那两个小任务的总用量。长文另转述，内部较大任务测试的额外开销不到 10%，比较基准是直接使用普通会话。两个数字口径不同，不能相减，也不能据此估算你的账单。

> **说明**　演进判断｜模型更强后，怎么拆活、开几条线、怎样转述结果，或许都能少操心。仍要隔离并行代码、给不可逆操作明确授权、等自动检查真正跑完，也得照顾人有限的注意力。衡量总管有没有帮忙，可以看小林少搬了几次消息，又有没有错过真正需要他决定的事。

[Claude Code · Projects 使用说明与限制](https://code.claude.com/docs/en/claude-projects) · [@FishWoWaterA · 12 月 29 日原文](https://x.com/FishWoWaterA/status/2137872191605928103) · [拿 #42 做全景横评](#rakazo-approvals-compare)

> **提示**　30 秒自检｜主对话已经同意，工作线仍停着，先从 `Waiting on you` 打开对应工作线，核对它实际请求的动作和权限。

[回到目录](#book-contents)

<a id="rakazo-approvals-compare"></a>

## 8. 全景横评，哪种助手能在该停的时候等你？

小林只让查原因，搜索工具却准备把错误日志发到外面。就像让同事翻内部档案和拿着档案去街上问人，虽然都叫“查”，需要的许可并不一样。

### 先看 rakazo，保存过允许规则还会再问吗？

同一动作撞上几条规则，先看阻止，再看询问，最后才是总是允许。具体站点和命令比笼统的工具规则更有针对性，一批操作取更严的结果。组织还能关掉永久许可或免询问模式。

源码定位　`rakazo/docs/approvals.md#L9–19` · `Always allow`

源码定位　`rakazo/docs/approvals.md#L112–117` · `Allow permanent approvals`

读表时先选平常的模式，再看人不在时是否收紧。Webhook 指外部系统有消息时主动来敲门。

| 模式 | 遇到有实际后果的动作 | 还有什么限制 |
| --- | --- | --- |
| Ask（先问） | 没有适用的许可就来问 | 强制确认项每次都问 |
| Auto（自动判断） | 由模型判断是否在委托范围内 | 没配复核模型或判断出错，有后果的动作就请人决定 |
| Never ask（通常免问） | 普通询问规则不会让任务等你 | 拒绝规则、失效连接、限额和修改审批规则仍有约束 |
| When you’re away（离开时） | 自动或免问模式下，可另设日程、Webhook 和他人消息的规则 | 只能与平常一样严格或更严 |

源码定位　`rakazo/packages/core/src/runs/action-approval.ts#L799–816` · `input.mandatory`

在询问或自动判断模式下，提交付款或结账、填已存卡片、使用要求询问的登录、改审批规则，都要逐次确认。外部工具连接协议 MCP 的动态续办 `resume` 也一样。即使设成免询问，建议修改审批规则仍会请你决定。

源码定位　`rakazo/packages/adapters/src/runs/tools/run-tool-gate.ts#L298–324` · `mandatoryInAnyRun`

源码定位　`rakazo/packages/adapters/src/runs/tools/run-tool-gate.ts#L390–398` · `SUGGEST_APPROVAL_RULE`

> **注意**　启用消费限额后，所有空间和助手都共用账户上限。超额、币种不对、读不到结账总额都会先被拒绝。没有页面浏览器时只能计入钱包支付，其他渠道的花费仍要自己查。

源码定位　`rakazo/docs/approvals.md#L78–91` · `Spending limit`

源码定位　`rakazo/packages/adapters/src/runs/tools/run-tool-gate.ts#L423–437` · `pagePaymentPrecheck`

### 同一件 #42，谁接活，谁记进度，谁踩刹车？

先看第一列找候选，再沿同一行找小林能检查的东西。四个开源仓库可以逐章回查，Superagent 来自配套指南。Codex 按桌面端工作流比较，三款闭源产品只按公开能力和已注明的社区观察比较。

| 方案 | 谁在哪里做事 | 隔天靠什么接上 | 什么时候找小林 |
| --- | --- | --- | --- |
| DeepSeek Superagent | DSH 前台分流，工单助手执行 | 本地数据库记工单、待办和回执，按来件编号防重 | 凭 Mandate（开工授权书）接活，唤醒时再查 |
| dsh-dot-plugin | 本机主管派多名助手，提案单独执行 | 状态文件和事实日志，接管前先探活 | 工具受限，复核有疑问就请人决定 |
| dsh-plugin-dot | 本机桌宠和总管，可再派助手 | 本地文件替换保存，跨进程防重未核实 | 预设限制和 DSH 权限一起管 |
| grok-ship | 云机大副、水手和临时云工厂 | 任务号、报告和巡检时间戳 | 调查转实施、复核、合并各有条件 |
| rakazo | 自托管多位助手和电脑 | 数据库、工作区快照、计时编号与租约补领 | 规则、审批模式和消费限额 |
| Codex 平级 thread | 各对话自行接力，用户选汇总者 | 按对话继续，交接顺序自己安排 | 按当前工具权限确认，另约定何时汇报 |
| Claude Projects | 协调者统筹，云端独立分支或指定本机 | 云端共享项目记忆，工作线跟进 PR | 主对话汇总，具体授权进对应工作线 |
| 闭源 OpenAI Dots | 每个 dot 有云电脑，可再派助手 | 持续跟进，内部恢复协议未知 | 看应用权限和组织审核 |
| 闭源 xAI Grok Bot | 多个 Bot 共用持久云电脑 | 共享文件与登录，内部防重未知 | 风险步骤申请批准 |

> **说明**　DeepSeek Superagent 对应 deepseek-ai/dsh-superagent-prototype @ 8c32a9dc5d72c033816c6a8110b37f40cf94fba4。详见配套指南的准入与持久化章节。此处不将其计入四仓引用。

[OpenAI · Dots 系统卡](https://deploymentsafety.openai.com/expanding-dots-to-chatgpt-plus/introduction) · [OpenAI · 企业权限与审核](https://openai.com/business/dots/) · [Grok 帮助 · What is Grok Bot?](https://grok.com/help/products-and-models/what-is-grok-bot) · [Anthropic · 9 月 17 日改版公告](https://claude.com/blog/projects-redesigned) · [Claude Code · Projects 使用说明与限制](https://code.claude.com/docs/en/claude-projects) · [@FishWoWaterA · 12 月 29 日原文](https://x.com/FishWoWaterA/status/2137872191605928103)

### 选一个你最不想再操心的问题

![从 GitHub 接单、本机 DSH、云端工厂和私有化团队四个问题分流到开源项目或托管产品](images/5e44fa84f8504db0c64b.png)

**图 8**　按首要需求向下走，第一次答“是”就向右找候选。四项都跳过时，从底部的托管入口开始试。

下面是按前文整理的选型建议。以小林为例，只缺周五提醒，就选桌面提醒。若还要几个仓库配合、有人追着评审走，就试试单对话框管长期项目。切换选项只显示建议，不会启动服务。

| 最想解决的问题 | 观察项 | 结果 | 说明 |
| --- | --- | --- | --- |
| 团队仓接单 | 团队仓接单 | DeepSeek Superagent | 先核对谁能派活，谁能唤醒旧单，再检查运行账号和目录锁。 |
| 本机并行调查 | 本机并行调查 | dsh-dot-plugin | 要主管分工和超时接管，先试旧助手仍在运行时能否阻止重复写入。 |
| 桌面提醒 | 桌面提醒 | dsh-plugin-dot | 让桌宠记一条每周复查任务，确认时间和暂停设置。 |
| 云端分支交付 | 云端分支交付 | grok-ship | 已有 Grok Bot 和云代理时，先让水手只交报告，批准后再交分支。 |
| 自托管多助手 | 自托管多助手 | rakazo | 先验证工作空间隔离、电脑后端和备份，再定例行任务的审批模式。 |
| 自己搭对话流程 | 自己搭对话流程 | Codex 平级 thread | 自己安排各窗口怎么接力。先确认当前客户端能否创建对话和跨对话传话。 |
| 单对话框管长期项目 | 单对话框管长期项目 | Claude Projects | 目标跨仓库、要等几轮评审，又只想盯一个入口时优先试。先约定验收条件，检查工作线里的权限提示和用量。 |
| 托管个人助理 | 托管个人助理 | OpenAI Dots | 希望个人助理有自己的云电脑时，先核对连接的应用、费用和审批权限。 |
| 托管团队助手 | 托管团队助手 | xAI Grok Bot | 希望几位助手共用长期在线的电脑时，先查共享登录、文件和高风险操作的审批。 |

[回看两个 Dot 的差异](#dot-memory-safety) · [查看云端角色契约](#grok-ship) · [回看 Claude Projects 的分工](#claude-projects) · [查证据范围](#evidence-boundaries)

> **提示**　30 秒选型｜先用同一条 #42 试一遍“只调查，等我批准再修改”。若选 rakazo 且保存允许规则后仍被询问，到 `run-tool-gate.ts` 查 `mandatoryInAnyRun`。

[回到目录](#book-contents)

<a id="evidence-boundaries"></a>

## 9. 没等到结果，先查记录还是先问助手？

小林看见 t42 已完成，却找不到修复分支。就像拿着体检回执去找手术记录，得先看看自己当初约的是哪一项。

### 先认清交付物，再沿症状查

若 t42 写的是 scout，先找调查报告。只有获准改成 ship 后，才查推送分支、复核结果和 PR 地址。其他情况可以从下表挑最像的一行。

| 小林看见什么 | 第一步 | 接着查 |
| --- | --- | --- |
| Dot 一直显示已发出 | 收件箱认领了还是丢弃了？ | 本会话开始生成回复了吗？ |
| 主管不肯再派人 | 看最近探活结果和阻塞原因 | 旧助手是否还在跑，前置任务完成了吗？ |
| 桌宠没提醒 | 有没有读出到期时间？ | 查本地状态、暂停开关和预设 |
| 巡检没挑中 PR | 找最后一个有效时间戳 | 新活动算不算噪声，到期了吗？ |
| 云任务恢复得慢 | 查唤醒时间和租约到期时间 | 同一助手的电脑有没有被占，进程是否在退出？ |
| 审批比预期严格 | 查命令、站点和离开模式 | 再看强制确认、组织限制与限额 |
| Projects 主对话说了同意还在等 | 先看 Waiting on you | 进入相应工作线，查具体权限请求 |

[气泡事件](#dot-supervisor) · [探活与依赖](#dot-coordinator) · [待办解析](#dot-memory-safety) · [巡检脚本](#grok-ship) · [租约与电脑](#rakazo-runtime) · [审批顺序](#rakazo-approvals-compare) · [项目通知和审批](#claude-projects)

### 想核对某一行，怎样找到同一版？

本册从 `repos` 这个共同目录开始算路径。先进入文件名最前面那个仓库，执行下面两条只读命令。第一条要和表中完整提交号一致，第二条没有输出表示工作树干净。本次核对时四仓均干净。

**只读命令 · 在对应的仓库目录执行**

```
git rev-parse HEAD
git --no-optional-locks status --short
```

| 仓库与完整提交 | 本书的核查范围 |
| --- | --- |
| 1315577677/dsh-dot-plugin @ 0356b34d22743ef6e153bc93d9a2e31c22b5372a | 宿主、调度、文件状态、记忆、复核 |
| h958661134/dsh-plugin-dot @ da941241fdc76cfe7a964f2c475c6c42f7acc6ed | 预设装配、README、本地命令与写盘 |
| kunchenguid/grok-ship @ 87ef9325de1e943c98a7726fc1f6f95b608644e6 | 角色文档、两项 Skill 契约、采集脚本 |
| elie222/rakazo @ a93b5c0a42e722cccbdf79925ee2b518416d3565 | 架构文档、运行租约、电脑、记忆和审批实现 |

### 什么能从本地查，什么得联网看？

> **注意**　没有运行四仓测试、DSH、Docker、PostgreSQL、云电脑或真实模型，也没有触发付费、提交或发送操作。示例编号和 JSON 为讲解而设。角色契约不能证明代理必然遵循，静态分支不能证明生产服务可用。

Claude Projects、OpenAI Dots 和 xAI Grok Bot 的内部实现没有在本地验证。Codex 对照只说明一种工作方式。外部资料会随产品变化。离线包能看正文、图表和定位，查原文需联网，查完整源码需保留相应仓库。

[OpenAI · Dots 系统卡](https://deploymentsafety.openai.com/expanding-dots-to-chatgpt-plus/introduction) · [OpenAI · 企业权限与审核](https://openai.com/business/dots/) · [Grok 帮助 · What is Grok Bot?](https://grok.com/help/products-and-models/what-is-grok-bot) · [Anthropic · 9 月 17 日改版公告](https://claude.com/blog/projects-redesigned) · [Claude Code · Projects 使用说明与限制](https://code.claude.com/docs/en/claude-projects) · [@FishWoWaterA · 12 月 29 日原文](https://x.com/FishWoWaterA/status/2137872191605928103) · [Aaddrick Williams · 协调者与线程观察](https://aaddrick.com/blog/claude-code-projects-beta-under-the-hood)

> **提示**　30 秒自检｜引用行号和本地对不上，先比对本章列出的提交，再查工作树差异。闭源功能要用自己的账号核实，公开说明无法证明当前账号已开通。

[回到目录](#book-contents)

<!-- generated by repo-guide -->
