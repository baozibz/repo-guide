# DeepSeek Harness Superagent · 小林留了一条评论，谁来修好空列表崩溃？

小林在第 42 号代码合并请求（PR）下点名了助手。跟着这条评论走一遍，看看谁能让它开工，测试跑得慢时谁来接话，回复发到一半断电又该怎么办。

版本　原型 · 8c32a9d

[项目源码](https://github.com/deepseek-ai/dsh-superagent-prototype)

看过代码评审里的留言就能读。只想知道进展，先看各章开头和图表。想核对判断，再顺着文件名和行号找实现。

静态核对 dsh-superagent-prototype @ 8c32a9dc5d72c033816c6a8110b37f40cf94fba4，工作树干净。以该版默认策略和示例输入推演，未运行 Vitest、DSH 或外部服务。文中行号相对原型根目录，外部源码链接需联网。

本页可以直接阅读。离线阅读请用浏览器打开同目录的 `index.html`。拿到 `guide.zip` 时先解压。源码和外部资料链接需要联网。

<a id="book-contents"></a>

## 阅读目录

1. [一分钟看懂全貌，前台为什么不能去炒菜？](#quick-start)
2. [同一条评论收了两遍，会不会开两张单？](#sources-intake)
3. [谁有权让助手开工，改了规则还算数吗？](#policy-admission)
4. [工单停在哪一步，为什么还在等我？](#core-engine)
5. [测试还在跑，谁来接小林的下一句话？](#runtime-sessions)
6. [只留一个工作位，怎么会有两个助手在忙？](#executor-background)
7. [回复发到一半断电，醒来还要再发吗？](#persistence-outbox)
8. [小林没收到回复，从哪里开始查？](#verification-limits)

<a id="quick-start"></a>

## 1. 一分钟看懂全貌，前台为什么不能去炒菜？

小林想修好一个崩溃，也希望追问时随时有人搭理。想象餐馆的前台像个分诊台，先问清谁点了什么，再把单子交给后厨的专职厨师。前台要是亲自去炒菜十分钟，下一位客人就只能干等。

![DeepSeek Superagent 前台分诊台、同步事务引擎、后厨执行器池与 DSH 宿主分层架构图](images/dd8b017c5155508488fc.png)

**图 1**　顺着编号①到⑦看：所有外部消息先变来件卡，再由同步账房落盘，最后放进持久化队列唤醒后厨。底层刻意排除了 dsh-agent-team 等会自己问人或排期的组件。

### 一句留言，先后要过哪几关？

假设助手在 GitHub 上叫 `agent`，它正在关注 PR #42 这份代码改动。讨论里还没有工单，小林在允许派活的名单上。他希望以后每次改代码都能自动检查这个老毛病，这种检查叫回归测试。

**示例输入 · PR #42 的新评论**

```
@agent 请修复列表为空时的崩溃，并补一个回归测试。
```

系统把收到的线索记成 Trigger（来件登记卡）。接单后才有 Ticket（工单），上面写着谁授权、做什么、交给谁。点下面四步可以跳到相应章节。

1. [收件](#sources-intake)　给小林的评论编号
2. [核对](#policy-admission)　他有权派这件活吗？
3. [开单](#core-engine)　写下范围，安排人手
4. [开工](#executor-background)　有空位才开始干活

### 换个人说，后厨还会收到单子吗？

| 谁说了同一句话 | 按默认设置会怎样 | 小林能查到什么 |
| --- | --- | --- |
| 白名单成员 | 算明确委托（explicit） | 主会话接受后才有工单号 |
| 未列名的人 | 忽略（ignore） | 单凭这句话不能开工 |
| 有账号但没列名的机器人 | 被挡下（not\_human） | 点名也拿不到人的权限 |
| 列名机器人 | 最多算推断（inferred） | 默认只记下建议，供事后查阅 |

源码定位　[src/policy.ts#L171–204](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L171-L204) · `machineGate`

### 工单号有了，怎么还没动静？

前台就是主会话，负责决定接不接。后厨的 Worker（执行助手）得等有空位才能开工。读下面这条调用链时，注意最后一步写的是“待启动”。连“收到”这条回信也要另行安排和发送。

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| 主会话路由 | Engine.decide | 前台同意接单，用标题写清这次具体做什么。 | [src/app/tools/main.ts#L96–100](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/tools/main.ts#L96-L100) · `explicitRouted` |
| Engine.decide | Evals.decide | 把这一笔变更放在一起处理，重新核对小林的来信。 | [src/core/engine.ts#L98–100](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/engine.ts#L98-L100) · `this.evals.decide` |
| Evals.accept | Tickets.create | 先记下决定，再用这次评估的编号生成工单。 | [src/core/evals.ts#L308–315](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/evals.ts#L308-L315) · `this.tickets.create` |
| Tickets.create | Executor.start | 记下第一次派工，订阅后续讨论，按需安排确认回信。 | [src/core/tickets.ts#L50–55](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L50-L55) · `this.options.executor.start` |
| Executor.start | launch 队列 | 把派工编号放入启动队列，等待空位。 | [src/executor/dsh.ts#L263–266](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L263-L266) · `enqueue('launch'` |

### 为什么五秒就把命令转到后台？

要跑十分钟的测试，前台等五秒就能把窗口让出来，稍后再查结果。五秒限制的是一次前台等待，测试可以继续跑。这样小林问“要不要补一份样本”时，助手还有机会及时接话。

源码定位　[docs/000-philosophy.md#L5–7](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/000-philosophy.md#L5-L7) · `human attention`

宿主 DeepSeek Harness（DSH，提供会话、工具和后台作业的程序）备好了工具箱。原型再给两个岗位各选一套工具，这些事先配好的组合叫预设。下表看每个岗位能拿什么、能等多久。

| 岗位 | 主要能做什么 | 等待时间 |
| --- | --- | --- |
| 前台 router | 分流、读文件、跑短命令、查进度 | 命令在前台最多 5 秒，查作业也最多等 5 秒 |
| 后厨 worker | 查找、改文件、跑测试、请帮手 | 同样各限 5 秒，长命令转后台 |
| 另请的子代理 | 使用通用的 standard 预设 | 补丁注释写明默认前台时限为 60 秒 |

源码定位　[cordis.patch.yml#L46–74](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/cordis.patch.yml#L46-L74) · `maxTimeoutMs: 5000`

源码定位　[cordis.patch.yml#L146–172](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/cordis.patch.yml#L146-L172) · `timeoutMs: 5000`

> **说明**　宿主 deepseek-harness（c66d095）还提供团队、子代理和进程管理等能力。两套专用预设都没装团队插件，也拿掉了计划、直接问用户、定时、目标和工作流工具。碰到要小林拍板的事，助手把问题挂在工单上，换班后还能查到。

源码定位　[cordis.patch.yml#L103–111](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/cordis.patch.yml#L103-L111) · `agentPreset: standard`

[判断谁能发起工作](#policy-admission) · [已有工单却没启动](#executor-background)

> **提示**　30 秒排障｜留言后没开工，先在 `src/sources/github.ts` 查轮询是否收到评论。已有来件就看 `policy.ts` 的 `machineGate` 把它分到哪一档。

[回到目录](#book-contents)

<a id="sources-intake"></a>

## 2. 同一条评论收了两遍，会不会开两张单？

小林只说了一次“修一下”，助手却可能从两条路收到它。就像快递员和物业各发一次取件提醒，先对单号，才能知道柜子里有几个包裹。

![GitHub 四层轮询与飞书三路消息经过重叠游标、编号去重、范围过滤和跟进分流的漏斗图](images/97a339b06c951fdfd4a3.png)

**图 2**　先读第 2 步“回拨 5 秒”和第 3 步“编号去重”：它们配合起来才敢承诺“宁可重读一次，也别漏掉迟到评论”。

### 通知和定时查看，为什么要一起用？

箭头指向同一个收件台。GitHub 会发通知，助手也会隔一阵主动去查，这叫轮询。飞书则把实时消息和事后补收的消息送到一起。

```mermaid
flowchart LR
  N0["GitHub"]
  N1["飞书"]
  N2["通知与仓库流"]
  N3["PR 检查与订阅"]
  N4["实时消息与补收"]
  N5["统一收件台"]
  N0 --> N2
  N0 --> N3
  N1 --> N4
  N2 --> N5
  N3 --> N5
  N4 --> N5
```

- [GitHub](#sources-intake) → [通知与仓库流](#sources-intake)
- [GitHub](#sources-intake) → [PR 检查与订阅](#sources-intake)
- [飞书](#sources-intake) → [实时消息与补收](#sources-intake)
- [通知与仓库流](#sources-intake) → [统一收件台](#core-engine)
- [PR 检查与订阅](#sources-intake) → [统一收件台](#core-engine)
- [实时消息与补收](#sources-intake) → [统一收件台](#core-engine)

沿表从上往下读一轮 GitHub 检查。CI（代码一改就自动跑的检查）第一次只记下现状，后来状态变了才有新消息。

| 每轮顺序 | 助手去看什么 | 少了消息先查哪里 |
| --- | --- | --- |
| 1 通知 | 回到被点名的议题或 PR 补读 | 通知对应的讨论找对了吗？ |
| 2 仓库列表 | 查看已启用的列表和主分支检查 | 上次读到哪里，列表变了吗？ |
| 3 工单关联的 PR | 跟踪仍打开且未合并的改动 | 第一次只留底，之后检查结果变过吗？ |
| 4 订阅的讨论 | 逐个更新评论 | 哪一条留下了 pollError（轮询错误）？ |

源码定位　[src/sources/github.ts#L280–285](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/github.ts#L280-L285) · `await pollNotifications`

源码定位　[src/sources/github.ts#L404–421](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/github.ts#L404-L421) · `if (previous)`

每轮记住上次查到的时间，像在书里夹张书签。为了捡到迟来的消息，下一轮从本轮开始前五秒重读。列表的起点 `since` 没变，才沿用服务器的版本标签 ETag。收到 304 就知道这一页没变。有活单的讨论一直查，没活单才看最近活动或结单是否还在 14 天内。

源码定位　[src/sources/poll.ts#L6–16](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/poll.ts#L6-L16) · `Date.parse(started) - 5000`

### 怎样认出小林编辑过的那一句？

GitHub 用评论地址、编号和更新时间或提交时间一起认件。原文再到一次会命中 `duplicate`（已经收过），改过字就可能算新版本。账号后缀 `[bot]`、账号类型和是否为助手自己也会影响身份判断。借普通个人账号运行的程序仍可能被当成人。

源码定位　[src/sources/github-trigger.ts#L43–71](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/github-trigger.ts#L43-L71) · `isHumanLogin`

飞书直接按消息编号认件，跳过助手自己的账号和应用。私聊记作直接找它，群里点名记作提及。配置过的群要选 `all` 才观察没点名的话，其他群和私聊另有开关。

源码定位　[src/sources/feishu-trigger.ts#L31–40](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/feishu-trigger.ts#L31-L40) · `feishuTriggerId(event.message_id)`

源码定位　[src/sources/feishu.ts#L55–58](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/feishu.ts#L55-L58) · `chat.listen`

收件台不让两个来源重名。配置了却没装好、手动关掉或超出监听范围，都能查到原因。第一次越界也会记下 `filtered`（已过滤），所以后来放宽范围，原编号重放仍会先遇到查重。

源码定位　[src/sources/registry.ts#L124–131](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/registry.ts#L124-L131) · `source_not_installed`

源码定位　[src/core/intake.ts#L23–30](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/intake.ts#L23-L30) · `duplicate`

### 补一句“再测空数组”，谁来接？

收件台按订阅关系把补充材料分给各张工单。两条路都通往 #42 时只交一份，直接负责的讨论优先于仅供参考的讨论。已结单要由真人在负责的讨论里唤醒，手动叫停的单子不收。下面顺着箭头看它怎么转交。

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| 订阅集合 | 工单输入 | 同一张单走几条路收到来信，都只按工单号和来件号记一份。 | [src/core/intake.ts#L42–51](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/intake.ts#L42-L51) · `this.tickets.addInput` |
| Intake | 评估队列 | 记下谁负责、谁只作参考。没人负责才排队评估，再试着唤醒有关工单。 | [src/core/intake.ts#L53–59](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/intake.ts#L53-L59) · `this.queueForEval` |
| Worker 交回 | handBack | 超出范围时，先查这张单是否收过、有没有交回过。 | [src/core/evals.ts#L183–187](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/evals.ts#L183-L187) · `this.handBack` |
| handBack | 评估队列 | 记下交回理由，最后一个负责人交回时才重新排队。 | [src/core/part.ts#L42–47](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/part.ts#L42-L47) · `!this.owners(trigger).length` |

若小林改口要“顺便做个导出”，执行助手可以说明超出范围并交回。只有最后一个实际负责人也交回，才重新排队判断。机器通知、仅供参考、已交回、已重排或正在评估的消息不会反复抢走这件事。

源码定位　[src/core/model.ts#L75–86](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/model.ts#L75-L86) · `followupOwners`

> **提示**　30 秒排障｜同一条评论没有再次出现，先在 `github.ts` 查旧记录 `previous`。已有来件却无人接手，再按来件编号查分派结果和 `evalId`。

[回到目录](#book-contents)

<a id="policy-admission"></a>

## 3. 谁有权让助手开工，改了规则还算数吗？

小林删掉了留言里的点名，助手还该动手吗？这就像在餐馆说“这道菜不错”，服务员听见了，也得分清你是在聊天还是要加菜。

![Superagent 默认准入决策矩阵表与 Mandate 开工授权书签发、重审、撤销流程图](images/677fd076554aeacca3f8.png)

**图 3**　左边决定这句话能不能进来；右边决定老工单被重新唤醒时，过去的授权书还算不算数。

### 把点名拿掉，试试三种设置

白名单里的人明确点名，前台可以直接处理。没点名时，默认只观察。哪怕判断小林想开工，也只记 `would_accept`（如果放行，我会接单）。

源码定位　[src/admission.ts#L12–13](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/admission.ts#L12-L13) · `ADMISSION_DEFAULTS`

源码定位　[src/policy.ts#L83–86](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L83-L86) · `default('observe')`

下面 24 种组合按默认规则预先算好。假设新讨论还没有订阅者，来源能看到全部消息，机器人有账号编号。先选白名单成员，再切换点名和模式，看看哪些条件改变了结果。

| 身份 | 点名 | 评估模式 | 观察项 | 结果 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 白名单成员 | @ | off 关闭 | 新线程 | 明确委托 · explicit | 人类明确点名，主会话可直接路由。 |
| 白名单成员 | @ | observe 只观察 | 新线程 | 明确委托 · explicit | 人类明确点名，主会话可直接路由。 |
| 白名单成员 | @ | auto 可自动接受 | 新线程 | 明确委托 · explicit | 人类明确点名，主会话可直接路由。 |
| 白名单成员 | 未 @ | off 关闭 | 新线程 | 不进入主动评估 | off 关闭推断，点名机器人也不例外。 |
| 白名单成员 | 未 @ | observe 只观察 | 新线程 | 推断 · 只观察 | 即使认为值得接，也只记一笔 would\_accept。 |
| 白名单成员 | 未 @ | auto 可自动接受 | 新线程 | 推断 · 可以考虑接单 | 还要满足规则、方向、意图证据等条件。 |
| 未列名的人 | @ | off 关闭 | 新线程 | 忽略 · ignore | 默认不给陌生人派活权限。可为这个来源另行设置。 |
| 未列名的人 | @ | observe 只观察 | 新线程 | 忽略 · ignore | 默认不给陌生人派活权限。可为这个来源另行设置。 |
| 未列名的人 | @ | auto 可自动接受 | 新线程 | 忽略 · ignore | 默认不给陌生人派活权限。可为这个来源另行设置。 |
| 未列名的人 | 未 @ | off 关闭 | 新线程 | 忽略 · ignore | 默认不给陌生人派活权限。可为这个来源另行设置。 |
| 未列名的人 | 未 @ | observe 只观察 | 新线程 | 忽略 · ignore | 默认不给陌生人派活权限。可为这个来源另行设置。 |
| 未列名的人 | 未 @ | auto 可自动接受 | 新线程 | 忽略 · ignore | 默认不给陌生人派活权限。可为这个来源另行设置。 |
| 列名机器人 | @ | off 关闭 | 新线程 | 不进入主动评估 | off 关闭推断，点名机器人也不例外。 |
| 列名机器人 | @ | observe 只观察 | 新线程 | 推断 · 只观察 | 即使认为值得接，也只记一笔 would\_accept。 |
| 列名机器人 | @ | auto 可自动接受 | 新线程 | 推断 · 可以考虑接单 | 还要满足规则、方向、意图证据等条件。 |
| 列名机器人 | 未 @ | off 关闭 | 新线程 | 不进入主动评估 | off 关闭推断，点名机器人也不例外。 |
| 列名机器人 | 未 @ | observe 只观察 | 新线程 | 推断 · 只观察 | 即使认为值得接，也只记一笔 would\_accept。 |
| 列名机器人 | 未 @ | auto 可自动接受 | 新线程 | 推断 · 可以考虑接单 | 还要满足规则、方向、意图证据等条件。 |
| 未列名机器人 | @ | off 关闭 | 新线程 | 拒绝 · not\_human | 有 ID 的机器人须单独列名。 |
| 未列名机器人 | @ | observe 只观察 | 新线程 | 拒绝 · not\_human | 有 ID 的机器人须单独列名。 |
| 未列名机器人 | @ | auto 可自动接受 | 新线程 | 拒绝 · not\_human | 有 ID 的机器人须单独列名。 |
| 未列名机器人 | 未 @ | off 关闭 | 新线程 | 拒绝 · not\_human | 有 ID 的机器人须单独列名。 |
| 未列名机器人 | 未 @ | observe 只观察 | 新线程 | 拒绝 · not\_human | 有 ID 的机器人须单独列名。 |
| 未列名机器人 | 未 @ | auto 可自动接受 | 新线程 | 拒绝 · not\_human | 有 ID 的机器人须单独列名。 |

每个来源可以改写另外三格。明确委托优先，忽略只关掉这一格。要是助手已实质参与讨论，有些话还能按跟进处理，陌生人私聊走不了这条路。有编号的机器人要另上名单，最多算推断。没有账号编号的 CI 要靠“未列名且未点名”这一格放行推断，关闭模式仍然挡住它。

源码定位　[src/policy.ts#L171–210](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L171-L210) · `unlistedUnaddressed`

### 小林只说“同意”，能据此改代码吗？

先读前文。如果大家已说定空列表返回空数组，同意就有了指向。如果还在争论要不要报错，助手替他选一个就越界了。主会话按提示先只读讨论，再逐条核对。

源码定位　[prompts/admission.md#L3–14](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/prompts/admission.md#L3-L14) · `unresolved alternatives`

| 依次问自己 | 没过这一关 | 过了再看 |
| --- | --- | --- |
| 每条启用的规则都恰好判断一次吗？ | 这次判断无效 | 列出命中理由 |
| 确实要实现，目标和做法都定了吗？ | 记下方向未定 | 核对规则 |
| 有规则命中，也找得到委托原话吗？ | 无命中就忽略，缺证据会报错 | 核对授权 |
| 靠推断接活，允许自动开工吗？ | 只留记录 | 还要确认命中的规则仍然启用 |

**逐行读懂 assessmentOutcome（摘自 src/policy.ts · L51–58）**

```
  if (!directionAllowed(assessment.direction)) return { kind: 'ignore', audit, reason: { code: 'directionUnsettled' } }
  if (!matches.length) return { kind: 'ignore', audit, reason: { code: 'noRuleMatched' } }
  if (!assessment.intent_evidence) throw new Error('Acceptance requires intent_evidence')
  const { title, scope, worktree_name: name } = assessment
  if (strength === 'inferred' && settings.eval.mode !== 'auto') {
    const proposal = { title, scope, worktree_name: name }
    return { kind: 'ignore', audit: { ...audit, would_accept: true, proposal }, reason: { code: 'observed', values: { text: assessment.reason } } }
  }
```

读这几行时，假设模型已经建议接单。第 51、52 行按顺序短路，方向未定就先返回，只有方向明确才检查有没有命中规则。第 53 行缺少意图证据会抛错。第 55–57 行只对 `inferred` 生效，非 `auto` 时把提案写进审计记录，外层仍返回 `ignore`。

源码定位　[src/policy.ts#L40–57](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L40-L57) · `would_accept`

源码定位　[src/core/evals.ts#L148–155](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/evals.ts#L148-L155) · `admitsInferred`

### 隔天回来，昨天的开工授权书还有效吗？

接单时会保存 Mandate（开工授权书），写明谁授权、力度多大、依据是什么、能做什么，以及当时用的规则版本。策略修订、规则、评估模式和来源设置都会影响版本。规则变化时系统会比较差异，尚在评估的一批要重看，无法沿用的直接决定会标为不可用。

源码定位　[src/core/evals.ts#L284–288](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/evals.ts#L284-L288) · `policyChanged`

旧工单醒来时还要按今天的规矩验一次。先看讨论还在不在监听范围，再看原来的依据。陌生人的明确权限降成推断，机器人被移出名单，或者推断依赖的自动模式和规则失效，都可能让旧单停下。明确跟进另有保留条件。

源码定位　[src/policy.ts#L217–238](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L217-L238) · `STRENGTH[admission]`

源码定位　[src/core/tickets.ts#L252–266](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L252-L266) · `policy.revalidate`

> **提示**　30 秒排障｜看到 `would_accept` 却没有工单，先查 `policy.ts` 的 `assessmentOutcome`，对照 `strength` 与 `eval.mode`。旧单失效再比对授权书中的 `basis.via` 和原来的 `cell`。

[回到目录](#book-contents)

<a id="core-engine"></a>

## 4. 工单停在哪一步，为什么还在等我？

测试又跑了一遍，#42 却还在等小林答复。就像去医院看叫号屏，先看现在该去哪间诊室，用不着把一天的广播从头听一遍。

![ticketStage 函数从第 1 行到第 8 行自上而下的状态投影瀑布图](images/30c9d704c66765b6f8c6.png)

**图 4**　工单表里没有写死的 state 字段。想查某张工单为什么显示“排队”或“待回答”，按图中 1→8 的顺序逐条对条件即可。

### 先查哪两张记录？

翻开工单看现状，再找最新的 Assignment（派工记录）。想追问当初为什么接单，再看 Decision（决定记录）。引擎直接更新这几份记录，变化通知只用来提醒旁人。

源码定位　[src/core/engine.ts#L20–37](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/engine.ts#L20-L37) · `synchronous`

收件、记归属、排队要么一起写成，要么一起撤回，数据库把这样的一笔操作叫事务。不同岗位能调用的接口各有限制。下面几步跨了几次调度，轮到模型慢慢思考时，数据库已经松手了。

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| Engine.receive | Intake.receive | 把收到的消息和它的去向一起记好。 | [src/core/engine.ts#L45–48](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/engine.ts#L45-L48) · `this.intake.receive` |
| 周期扫描 | Evals.start | 这段讨论有新消息，而且没人正在评估，才开始下一批。 | [src/core/engine.ts#L77–83](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/engine.ts#L77-L83) · `!thread.evaluating` |
| Evals.start | Assessor.request | 优先挑授权强的，同等强度选新消息。先记好这一批，再请前台判断。 | [src/core/evals.ts#L111–118](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/evals.ts#L111-L118) · `this.options.assessor.request` |
| MasterAssessor | assessment | 按评估编号记下一件待办，稍后才准备给前台看的材料。 | [src/app/assessment.ts#L104–104](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/assessment.ts#L104-L104) · `enqueue('assessment'` |

### 暂停十分钟，会耗尽判断时间吗？

同一个讨论一次只评估一批。系统挑授权最强的消息，同等强度就选新的。送达后重新给足默认的 120 秒，暂停十分钟就把截止时间往后推十分钟。头两次超时把消息放回队首，第三次才标成不可用，原因是超时。

源码定位　[src/core/evals.ts#L35–67](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/evals.ts#L35-L67) · `evaluation.pausedAt`

主会话也能直接处理没被这批占用的消息。它仍要核对资格，过不了就报 `notAdmissible`（不符合接单条件）。收尾只清掉对应的评估，旁边那一批可以继续。

源码定位　[src/core/evals.ts#L271–279](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/evals.ts#L271-L279) · `directEval`

### 为什么测试通过也叫不醒工单？

小林还没决定空列表该显示什么。此时自动检查照样记入来信簿，暂时不会送进助手的待办。遇到受阻或失败，队列也会移走自动消息，免得机器反复催人。派工真正启动后，积压的待办才会送过去。

源码定位　[src/core/tickets.ts#L238–244](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L238-L244) · `if (!held)`

按下表从上往下找，第一项符合就停。例如问题等人答、消息又没送到，先把消息送出去。

| 顺序 | 看到什么 | 现在该做什么 |
| --- | --- | --- |
| 1 | 工单已结束 | 到此为止（ended） |
| 2 | 有消息投递异常 | 请人修复投递（person / delivery） |
| 3 | 问题还没人答 | 请人回答（person / answer） |
| 4 | 最新报告说可以验收 | 请人验收（person / review） |
| 5 | 受阻或失败，仍在等人 | 请人排除障碍（person / blocked 或 failed） |
| 6 | 还没派人，或派工仍在排队 | 等空位（working / queued） |
| 7 | 报告写着等待，或这次指派已结束 | 暂时空闲（idle） |
| 8 | 其余情形 | 助手在工作（working） |

源码定位　[src/core/stage.ts#L8–20](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/stage.ts#L8-L20) · `ticketStage`

### 说“可以验收了”，还要等谁？

助手报 `ready`（可验收）时，没跟踪其他事项就可以完成。若挂着好几份改动，优先只看这张单自己开的 PR，没有才看全部。等要看的都关闭，取时间最晚的结果。

源码定位　[src/core/tickets.ts#L95–100](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L95-L100) · `own.length`

结单或拒绝恢复时，系统会解开原有分工。还没人管、没确认也没裁决的跟进，会回去重新评估。换掉旧问题时，尚未寄出的提问也一起撤下，已经发到群里的话就收不回来了。

源码定位　[src/core/tickets.ts#L294–307](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L294-L307) · `this.queueForEval`

源码定位　[src/core/replies.ts#L44–47](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/replies.ts#L44-L47) · `attention-reply`

[跟随回执看重发条件](#persistence-outbox)

**逐行读懂 ticketStage（摘自 src/core/stage.ts · L9–21，附中文注解）**

```
export function ticketStage(ticket: Ticket): TicketStage {
  if (ticket.ended) return { stage: 'ended' }                  // ① 已关单最优先，直接结束
  if (ticket.delivery) return { stage: 'person', action: 'delivery' } // ② 投递失败等人排查
  if (ticket.attention) return { stage: 'person', action: 'answer' }  // ③ 有问题在等你回答
  const assignment = latestAssignment(ticket)
  const report = assignment?.report?.state
  if (report === 'ready') return { stage: 'person', action: 'review' } // ④ 成果做好等你审阅
  // ⑤ 阻塞或失败后，只要人类发了新消息，waitsForPerson 就为假，工单会自动回到执行器手里
  if ((report === 'blocked' || report === 'failed') && waitsForPerson(ticket)) return { stage: 'person', action: report }
  if (!assignment || assignment.state === 'pending') return { stage: 'working', action: 'queued' } // ⑥ 等槽位
  if (report === 'waiting' || assignment.state === 'ended') return { stage: 'idle' } // ⑦ 本轮结束等触发
  return { stage: 'working' }                                  // ⑧ 其余情况都是在认真干活
}
```

> **提示**　30 秒自检｜测试通过后工单还在等人，先读 `src/core/stage.ts` 的 `ticketStage`。按顺序查待投递消息、待答问题和等待验收的报告，首个命中项决定显示状态。

[回到目录](#book-contents)

<a id="runtime-sessions"></a>

## 5. 测试还在跑，谁来接小林的下一句话？

小林追问“现在能验收吗”，后厨还在跑测试。好比餐馆留着一部订餐电话，接线员可以先听你说，厨师照样忙手上的菜。

![主会话与 Worker 的工具范围，以及 AgentDelivery 用会话缓存、历史和收件箱查重的路径](images/3cbfbca8a73ab3cdda21.png)

**图 5**　先比较两个岗位的工具，再看下半图。重启会清空内存，已落盘的消息号能从历史里找回来。

### 前台多久看一次新消息？

启动时先锁住存状态的目录，再打开数据库。锁坏了就报错中止，以免两个进程同时改账。程序把收件、判断和执行接起来，前台自己操作期间会暂时压住通知和跟进，做完再恢复，免得自己催自己。

源码定位　[src/app/runtime.ts#L90–94](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/runtime.ts#L90-L94) · `lockSync(machine.stateDir`

源码定位　[src/app/runtime.ts#L137–165](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/runtime.ts#L137-L165) · `this.quiet`

通常每两秒检查一次，新消息存好也会催一次。上一轮还在忙，十次催促合成一次追加检查，即使上一轮失败也能继续。每轮先叫醒排队的动作，再看系统是否还开着、哪些评估已经到期。

源码定位　[src/app/passes.ts#L28–68](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/passes.ts#L28-L68) · `2000`

### 前台拿得到改文件的工具吗？

`restrict`（按岗位列一张可用工具清单）让前台只能拿到部分工具。后厨多了改文件的能力，每次用工具前还要看看工单是否有效。

源码定位　[src/app/sessions.ts#L263–296](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/sessions.ts#L263-L296) · `tools.restrict`

| 角色 | 手里的工具 | 再检查什么 |
| --- | --- | --- |
| 前台 | 调用技能、读取文件和图片、跑命令、查或停作业 | 拦截匹配的休眠命令、超过 30 秒的命令请求、超过 5 秒的作业等待 |
| 后厨 | 宿主提供的读写、查找、命令、作业和子代理工具 | 工单结束就停，新任务另取授权 |

这里的 30 秒是检查请求参数的门槛。专用预设仍只让命令在前台等五秒。没用专用前台预设，既没写超时又想一直等命令或作业，检查也会拒绝。

源码定位　[src/app/sessions.ts#L77–85](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/sessions.ts#L77-L85) · `!routed()`

> **注意**　前台没有直接写入和编辑按钮，却还可以用 bash 跑命令。会话甚至设置了 `danger-full-access`（宽权限模式）。提示里写“只读”挡不住操作系统层面的写入，部署时还得限制账户、目录和凭据。

源码定位　[src/app/sessions.ts#L145–153](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/sessions.ts#L145-L153) · `danger-full-access`

### 重开窗口，会换模型或重读留言吗？

只给全新、还没选过模型的会话填初始值。前台读 `eval.model`，后厨读 `executor.model`，选择写在各自的历史里，不改 DSH 的全局默认。

源码定位　[src/app/role-models.ts#L14–20](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/role-models.ts#L14-L20) · `model/selection`

假设第一轮已经送出请求 `r42`，进程却在确认前重启。重试会用原请求号重建同一个消息号 `dsh-superagent:r42`。先看下面这行如何固定前缀。

**逐行读懂 AgentDelivery 的消息号（摘自 src/app/delivery.ts · L16–16）**

```
export const messageId = (requestId: string) => MessageId(`dsh-superagent:${requestId}`)
```

源码定位　[src/app/delivery.ts#L16–23](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/delivery.ts#L16-L23) · `dsh-superagent:${requestId}`

第 32–44 行用 `WeakMap` 按会话缓存集合，实时事件往里补 ID。重启后缓存为空，第 45–55 行先刷盘，再每批读取 512 条历史事件。恢复靠的是这些历史记录。

源码定位　[src/app/delivery.ts#L31–55](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/delivery.ts#L31-L55) · `handle.read(offset, 512)`

**逐行读懂 send 的投递条件（摘自 src/app/delivery.ts · L73–75）**

```
    const id = messageId(requestId)
    const pending = [...agent.inbox.nextTurn, ...agent.inbox.nextStep].some(message => deliveryId(message) === id)
    if (!seen.ids.has(id) && !pending) {
```

第 74 行把下一轮和下一步的待处理消息一起查。第 75 行要求已见集合和收件箱都没有这个 ID，才会执行投递分支。换了请求号，即使正文完全相同，也会当成另一条消息。

源码定位　[src/app/delivery.ts#L49–84](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/delivery.ts#L49-L84) · `agent.inbox.nextTurn`

> **提示**　30 秒排障｜重启后重复收到追问，先比两次的 `requestId` 和目标会话，再查 `delivery.ts` 的 `history` 与 `inbox`。会话已收到而评论区仍为空，就转查外发回执。

[回到目录](#book-contents)

<a id="executor-background"></a>

## 6. 只留一个工作位，怎么会有两个助手在忙？

小林补发了复现步骤，唯一的工作位却已给了 #43。就像柜台满员时还留一把椅子给回来补材料的人，老单可以临时加座，新单仍要排队。

![WorkerSlots 普通槽位与人类消息 VIP +1 槽位时间轴，以及 30 分钟后台限制和交接策略](images/eb1ecbc3772cbd10ad0a.png)

**图 6**　注意最下面那条红色泳道：即使 3 个普通槽全被 CI 任务占满，小林的追问依然能走 +1 专属槽把 #42 叫醒。

### 谁可以用这把加座？

把 `maxWorkers`（平常可同时开工的名额）设为 1。#42 空闲后，#43 开工。此刻若 #42 有真人发来的未读消息，唤醒它可以多用一个名额。正在启动和正在干活的同一张单只算一次，全场最多多出一位。普通启动抢不到位置就收到 `Later`（过会儿再试）。

源码定位　[src/executor/dsh.ts#L179–194](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L179-L194) · `by === 'person'`

动手前会重读工单和最新指派，过期就跳过，结束总会归还预留名额。短暂故障首次失败后最多再试三次，回合恢复先等 15 秒。若准备目录的命令失败，目录可能只建了一半，所以 `PrepareFailed` 要停下来检查。

源码定位　[src/executor/dsh.ts#L29–32](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L29-L32) · `TRANSIENT_TRIES = 3`

源码定位　[src/executor/dsh.ts#L270–284](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L270-L284) · `PrepareFailed`

### 前台安静了，后台的测试怎么办？

`idle` 只表示眼下这一轮不再说话。顺着图分两路读，先看是否已经交棒，再看剩下的工作要等多久。

```mermaid
flowchart LR
  N0["Worker 空闲"]
  N1["已交接"]
  N2["仍需等待"]
  N3["收集结束通知"]
  N4["静默或到限"]
  N0 --> N1
  N0 --> N2
  N1 --> N3
  N2 --> N4
```

- [Worker 空闲](#executor-background) → [已交接](#executor-background)
- [Worker 空闲](#executor-background) → [仍需等待](#executor-background)
- [已交接](#executor-background) → [收集结束通知](#runtime-sessions)
- [仍需等待](#executor-background) → [静默或到限](#executor-background)

| 遇到什么情况 | 请来的子代理 | 后台命令 |
| --- | --- | --- |
| 已经交棒 | 停止子代理 | 记住还在跑的作业，结束后悄悄送回结果 |
| 普通一轮结束 | 等子代理结束，再查一遍 | 只等还没交棒的作业 |
| 从空闲起等满 30 分钟 | 仍可继续 | 停止受时限约束的作业，留下提示，必要时报 waiting（等待） |

交棒要看先后。报可验收或等答复后没有新投递，或者工单仍在等人，才有交棒的可能。若报告后真人又开启了新一轮，就不能按旧报告收场。

源码定位　[src/executor/dsh.ts#L614–630](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L614-L630) · `handedOff(before)`

源码定位　[src/executor/dsh.ts#L634–667](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L634-L667) · `killJobs`

同一批子代理还没结束，多次检查会共用一次等待。系统也记下哪些取消是自己叫停子代理造成的，下一次空闲时就能分清原因。

源码定位　[src/executor/background.ts#L45–54](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/background.ts#L45-L54) · `joins.delete`

### 重启后，从哪一步继续？

沿下面的恢复路径看 #42。还在排队的单、已经交过稳定报告的单和干到一半的单，各有不同去处。

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| Runtime 启动 | resume | 请执行器检查还没结单的工作。 | [src/app/runtime.ts#L212–215](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/runtime.ts#L212-L215) · `this.executor.resume()` |
| resume | assignmentInterrupted | 按创建时间逐张检查。保留收件箱，停掉残留工作。排队中又没在等人的，重新排队。 | [src/executor/dsh.ts#L524–536](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L524-L536) · `keepInbox: true` |
| Assignments.interrupted | 重开或补投 | 稳定报告之后没再收到新任务，就沿用报告并补交未读消息。否则带着恢复说明重新派工。 | [src/core/assignments.ts#L83–91](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/assignments.ts#L83-L91) · `RECOVERY_NOTE` |

> **注意**　恢复的是工作记录。外部命令可能早已改过文件，重开前要核对工作目录、分支和最后一份报告。

**逐行读懂 WorkerSlots.reserve（摘自 src/executor/dsh.ts · L192–196）**

```
reserve(ticketId: string, by: 'launch' | 'wake' | 'person'): void {
  if (this.starting.has(ticketId)) return                      // 已经预留过槽位，重复调用直接放行
  // 关键设计：只有人类消息 (by === 'person') 允许上限 + 1；满员时抛 Later 让队列稍后再试，不计失败次数
  if (this.used() >= this.max() + (by === 'person' ? 1 : 0)) throw new Later('No worker slot is free')
  this.starting.set(ticketId, by)                              // 同步占位，防止并发请求抢同一个最后空位
}
```

> **提示**　30 秒排障｜满员时补充消息没有唤醒助手，先在 `src/executor/dsh.ts` 查 `by === 'person'`。若助手看似空闲却一直占位，再核对后台作业是否结束。

[回到目录](#book-contents)

<a id="persistence-outbox"></a>

## 7. 回复发到一半断电，醒来还要再发吗？

小林已经看见回复，助手却在登记“已发送”前断了电。好比挂号信送到了，邮局还没录入签收单，补寄之前得先问收件人。

![从 SAVEPOINT 事务提交、effect 版本锁、平台隐藏标记到崩溃重启后防重发的四步时序图](images/6c18531e5b208fcf14ba.png)

**图 7**　重点看第 4 步：哪怕评论已经发到 GitHub 但本地没来得及改状态，重启后靠隐藏标记也能识别“已经发过了”。

### 哪些账必须一起记？

SQLite 是保存在本机的数据库。它用 WAL（先写日志）和 `synchronous=FULL`（严格等待写盘）保存记录。看这九张表时，先分清 Effects（待办动作队列）和 Outbox（带回执的寄信箱）。前者管接下来做什么，后者管哪封信寄到了。

| 职责 | 表 | 查什么 |
| --- | --- | --- |
| 配置 | kv | 设置和游标等键值 |
| 接收 | trigger、disposition、trigger\_thread | 原始触发、去向和线程关联 |
| 决策 | thread、decision、ticket | 活跃评估、决定和工单现状 |
| 异步执行 | effect、outbox | 待执行动作及外发回执 |

源码定位　[src/app/store.ts#L60–116](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/store.ts#L60-L116) · `synchronous=FULL`

一笔操作里还能设 SAVEPOINT（数据库里的存档点）。内层失败就退回这一点，成功就把收尾工作交给外层。最外层提交后才执行这些回调，失败会另报。要挺过断电的事得写进 `effect` 表，光记在内存里会丢。

源码定位　[src/app/store.ts#L143–159](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/store.ts#L143-L159) · `ROLLBACK TO`

### 刚处理完旧消息，会把新留言一起划掉吗？

先看每种动作按什么编号排队。比如投递按工单号合并，小林连补两句话，待办内容就会更新。

| 副作用种类 | 键 | 作用 |
| --- | --- | --- |
| assessment | 评估 ID | 准备候选卡片 |
| launch | 指派 ID | 启动执行器 |
| delivery | 工单 ID | 送入积压输入 |
| relay | 请求 ID | 主动传给主会话 |
| notice | 通知名称 | 静默注入主会话 |
| reply | 消息 ID | 发往渠道 |

源码定位　[src/app/effects.ts#L11–24](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/effects.ts#L11-L24) · `EffectPayloads`

同种动作遇到相同编号，保留队号 `seq`，把版本 `generation` 加一并清掉旧错误。旧任务无论成功还是要重试，都得拿原队号和原版本来对。下面最后一行的零，正说明新留言保住了。

**示例时序 · 假设同一条 delivery**

```
开始处理   seq=8  generation=2
新输入到达 seq=8  generation=3
旧尝试完成 只删除 generation=2 的行，影响 0 行
```

源码定位　[src/app/effects.ts#L61–64](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/effects.ts#L61-L64) · `generation = generation + 1`

源码定位　[src/app/effects.ts#L133–143](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/effects.ts#L133-L143) · `generation = ?`

一般失败从等两秒开始，逐次翻倍，最多一分钟。连败三次可以亮红灯，静默处理器例外。`Later` 只延后，不算失败。主动转告和悄悄通知各排各的队，各自只看第一条，没到时间也不能插队。

源码定位　[src/app/effects.ts#L108–113](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/effects.ts#L108-L113) · `ORDER BY seq LIMIT 1`

### 第一封寄不出去，后面的都堵住吗？

寄信箱平时一次发一封，暂停就不发。回复失败从五秒起越等越久，最多五分钟。同一工单、同一会话里，前一封待发信失败不到三次，后件要等。满三次后可绕过，前件仍可再试。一直收到 `Later` 就不会累加次数。

源码定位　[src/app/store.ts#L251–261](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/store.ts#L251-L261) · `IFNULL(effect.attempts, 0)`

回到断电那一刻。本地 `pending`（待发送）可能只差一笔登记。顺着下面的路径看两种渠道，GitHub 回头查自己写的暗记，飞书把稳定编号交给平台认重。

| 起点 | 终点 | 触发条件与变化 | 定位 |
| --- | --- | --- | --- |
| Outbox.send | 持久队列 | 只有首次登记回执成功，才在同一笔操作里排入回信。 | [src/app/outbox.ts#L24–31](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/outbox.ts#L24-L31) · `store.receipts.add` |
| reply 处理器 | 渠道 | 重查待发状态、先后顺序和渠道许可。渠道永久失效就记下原因。 | [src/app/outbox.ts#L41–50](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/outbox.ts#L41-L50) · `sources.send` |
| GitHub 分支 | 查评论再发送 | 查自己发过的评论，有要求时还要核对回复对象。找到对应暗记就算发过。 | [src/sources/github-channel.ts#L34–39](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/github-channel.ts#L34-L39) · `includes(marker)` |
| 飞书分支 | 话题回复 | 回复原话题时附上固定消息号，方便飞书认出重试。 | [src/sources/feishu-channel.ts#L18–24](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/feishu-channel.ts#L18-L24) · `--idempotency-key` |

**GitHub 标记模板 · message.id 由发送端填入**

```
<!-- dsh-superagent:${message.id} -->
```

确认回信按来件编号认，提问按问题编号认，普通回复还把正文和来件或工单编号放在一起。尚未发出的可以撤销，最终回执留着防重。

源码定位　[src/app/store.ts#L284–287](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/store.ts#L284-L287) · `DELETE FROM outbox`

> **注意**　平台收信和本地记账分两次完成。暗记若读不回来，或者平台没认出重复编号，仍有重发风险。

**逐行读懂 Effects 防覆盖回写（摘自 src/app/effects.ts · L133–144）**

```
// 把“第几号 + 第几代”同时写进 WHERE，发送期间若被重排，旧任务回来绝不会误删新任务
const own = 'kind = ? AND key = ? AND seq = ? AND generation = ?'
const ownRow = [kind, row.key, row.seq, row.generation] as const
if (!failure) this.store.db.prepare(`DELETE FROM effect WHERE ${own}`).run(...ownRow) // 成功才删
else if (this.stopped) return                                  // 停机时保留现场，下次启动继续
else if (failure.error instanceof Later) {                     // 只是暂缓（如没空位），不增加失败计数！
  this.store.db.prepare(`UPDATE effect SET due = ? WHERE ${own}`).run(this.now() + handler.retry[0], ...ownRow)
} else {                                                       // 真失败：指数退避并累加 attempts
  const delay = Math.min(handler.retry[1], handler.retry[0] * 2 ** Math.min(row.attempts, 16))
  this.store.db.prepare(`UPDATE effect SET attempts = attempts + 1, error = ?, due = ? WHERE ${own}`)
    .run(String(failure.error).slice(0, 1000), this.now() + delay, ...ownRow)
}
```

> **提示**　30 秒排障｜回信迟迟不出，先查 `src/app/effects.ts` 的排队顺序与重试次数。若重试时内容变了，把同一条记录的 `seq` 和 `generation` 一起比较。

[回到目录](#book-contents)

<a id="verification-limits"></a>

## 8. 小林没收到回复，从哪里开始查？

小林等了很久，评论区还是空的。像查一件迟到的快递，先找揽收记录，再查中转和签收，就能知道该找哪一站。

![并发停单、真人额外槽位、暂停恢复及五秒超时四项测试预期，与四项原型边界对照](images/8f5af334f8a857cfd497.png)

**图 8**　左栏用来找断言，右栏用来列部署前的检查项。两栏独立阅读，本次没有运行 Vitest。

### 先确定卡在哪一站

找不到来件编号，先查监听范围。来件在却没工单，看谁有权派活。工单在却没动，核对空位和待答问题。报告已交还看不到回复，再查寄信箱。

[入口缺了一条消息](#sources-intake) · [有候选却没建单](#policy-admission) · [有票却未执行](#executor-background) · [已发送但回执仍等待](#persistence-outbox)

### 怎样用仓库里的测试核对判断？

下表列的是测试作者安排的情境和期望。模拟时钟能把半小时快进过去，模拟飞书能数一共调用几次。这里仅阅读了这些测试。

| 测试文件 | 试着改变一个条件 | 按测试应当看到什么 |
| --- | --- | --- |
| policy.spec.ts | 把陌生人的明确委托权限降一级 | 旧授权失效，列名机器人即使点名也只算推断 |
| runtime-concurrency.spec.ts | 满员时由真人追问。另一次把时钟拨快半小时 | 前一例读完积压消息，后一例停作业、留子代理并报告等待 |
| bundle-patch.spec.ts | 装好预设，检查两个岗位的工具 | 两边命令和作业都只等五秒，前台没有直接写入和编辑工具 |
| outbox.spec.ts | 暂停时排入回信，再恢复发送 | 模拟飞书从零次调用变成收到正文，回执从待发变成已发 |

源码定位　[tests/policy.spec.ts#L153–160](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/tests/policy.spec.ts#L153-L160) · `revalidate(mandate)`

源码定位　[tests/runtime-concurrency.spec.ts#L483–495](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/tests/runtime-concurrency.spec.ts#L483-L495) · `h.subagents.live(child)`

试着把“停单”和“会话准备好”的顺序交换。测试先让一次投递挂起，等人停掉另一单才解除等待，随后核对新增投递里没有已停会话。满员时则单独验证真人可以唤醒空闲助手。

源码定位　[tests/runtime-concurrency.spec.ts#L51–67](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/tests/runtime-concurrency.spec.ts#L51-L67) · `not.toContain(one.sessionId)`

源码定位　[tests/runtime-concurrency.spec.ts#L146–156](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/tests/runtime-concurrency.spec.ts#L146-L156) · `maxWorkers: 1`

暂停和停单的预期不同。准备阶段被暂停时，测试同时检查任务仍是 `pending`、启动请求仍在队列。恢复后还要看到同一单变成 `running`。

源码定位　[tests/runtime-concurrency.spec.ts#L108–126](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/tests/runtime-concurrency.spec.ts#L108-L126) · `effects.pending('launch')`

源码定位　[tests/bundle-patch.spec.ts#L33–39](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/tests/bundle-patch.spec.ts#L33-L39) · `maxWaitTimeoutMs: 5000`

若怀疑前台越权，找装配测试里被关掉的写入开关。若怀疑回信被吞，找暂停时调用次数为零、恢复后才出现正文的断言。

源码定位　[tests/bundle-patch.spec.ts#L55–67](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/tests/bundle-patch.spec.ts#L55-L67) · `write: false, edit: false`

源码定位　[tests/outbox.spec.ts#L17–27](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/tests/outbox.spec.ts#L17-L27) · `lark.mock.calls.length`

### 搬到真实环境，还要检查什么？

测试里的假收件人不能替真实平台签收。下表列出部署时值得单独核对的四件事。

| 要检查的地方 | 为什么重要 | 从哪查起 |
| --- | --- | --- |
| 运行目录 | 一个状态目录只让一个进程写 | 检查启动锁和运行状况 |
| 历史记录 | 已完成的待办会清理，历史和最终回执未见自动归档 | 统计增长，保留认重需要的回执 |
| 命令权限 | 超时和输出上限限制不了能访问哪些文件 | 核对账户、环境变量和工作目录 |
| 接入新渠道 | 某些分支仍专门处理 GitHub 和飞书 | 查字数、链接、PR 绑定、内置技能与初始化设置 |

源码定位　[src/infra/commands.ts#L68–76](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/infra/commands.ts#L68-L76) · `await exec(program, args`

源码定位　[docs/007-architecture.md#L277–286](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#L277-L286) · `Some generic modules`

> **注意**　本册核对的是指定版本的源码。没有启动宿主、调用模型、运行 Vitest、模拟数据库断电或向 GitHub 和飞书发信。

> **提示**　30 秒自检｜怀疑暂停吞掉任务，先看 `runtime-concurrency.spec.ts` 的启动队列断言。怀疑命令等得过久，再到 `bundle-patch.spec.ts` 对照两套预设的 5000 毫秒限制。

[回到目录](#book-contents)

<!-- generated by repo-guide -->
