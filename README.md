# Repo Guide · 源码图解指南

让 Codex 从一个具体操作出发，沿调用链追到真正的执行点，再从测试、错误和状态变化反向核对。阅读版一次生成可在 GitHub 阅读的 Markdown、离线单页 HTML 和 ZIP，配套 JSON 便于另一个 Agent 按章节回查源码。

[写作与实例](references/writing.md) · [大纲、配图与交互](references/format.md) · [交付与排障](references/delivery.md)

## 先看成品

**[下载 DeepSeek Harness 沙箱指南 HTML](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/deepseek-harness-sandbox/index.html)** · **[下载完整 ZIP](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/deepseek-harness-sandbox.zip)** · [查看示例文件](examples/deepseek-harness-sandbox/)

下载后用浏览器打开 `index.html`。正文、图、代码选段、搜索与交互都可离线使用，访问上游 GitHub 链接时需要联网。

[![沙箱源码解析指南首页，含三条阅读路线](examples/deepseek-harness-sandbox/preview.png)](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/deepseek-harness-sandbox/index.html)

同一份 `report.txt`，为什么内置文件工具能写，PowerShell 却未必得到授权？这份独立分析基于 [DeepSeek Harness 固定提交 e018ed8b99](https://github.com/deepseek-ai/deepseek-harness/tree/e018ed8b99eca2bef24dcd5299146e4e9ab002c4)，包含 12 章、53 份上游文件和 124 处定位。

| 想了解的问题 | 建议从这里读 |
| --- | --- |
| 两条写入路径的授权有什么区别？ | 第 1 章切换平台、模式和目录，比较 24 种组合。网页仅演示规则。 |
| 前台命令超时后会怎样？ | 第 4 章沿作业登记、进程启动和超时分支查看源码。 |
| 路径检查通过后，旧文件一定能被覆盖吗？ | 第 7 章追到版本条件、暂存和发布。 |
| 如何复核结论或独立实现？ | 第 11、12 章查看测试边界、输入输出和验收条件。 |

### 示例资料

- [guide.json](examples/deepseek-harness-sandbox/guide.json) 是生成网页的完整输入，可参考章节结构与交互配置。
- [agent-map.json](examples/deepseek-harness-sandbox/agent-map.json) 收录章节锚点、源码引用和 11 条显式追踪关系。静态关系不能证明所有分支都在运行时执行过。
- [verify.mjs](examples/deepseek-harness-sandbox/verify.mjs) 和 [results.json](examples/deepseek-harness-sandbox/results.json) 是本例的复核脚本与 31 项函数级检查记录。部分输入与审批回调为模拟数据，未运行上游完整测试套件或真实系统级沙箱。
- [NOTICE.txt](examples/deepseek-harness-sandbox/NOTICE.txt) 是示例引用的 DeepSeek Harness 源码许可。示例为独立解读，非上游官方文档。

## 更多图解示例

### DeepSeek Harness Superagent

8 章 · 8 张高清原理图 · 9 个代码块 · 85 处源码定位

从一条 PR 评论出发，追踪助手如何检查权限、运行测试，并在中断后继续回复。基于 [`deepseek-ai/dsh-superagent-prototype@8c32a9dc`](https://github.com/deepseek-ai/dsh-superagent-prototype/tree/8c32a9dc5d72c033816c6a8110b37f40cf94fba4)。

**[HTML 下载](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/dsh-superagent-guide/index.html)** · **[ZIP 下载](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/dsh-superagent-guide.zip)** · [在线阅读 README](examples/dsh-superagent-guide/README.md) · [示例目录](examples/dsh-superagent-guide/)

[![DeepSeek Harness Superagent 指南首页：谁来修好空列表崩溃？](examples/dsh-superagent-guide/preview.png)](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/dsh-superagent-guide/index.html)

### Dot、Grok Bot 与 Claude Projects

9 章 · 8 张高清原理图 · 8 个代码块 · 92 处源码定位

一句“先查原因，等我确认再修”传给多个助手后，谁负责转达，谁有权改代码？指南对照 `dsh-dot-plugin`、`dsh-plugin-dot`、`grok-ship` 和 `rakazo` 四个开源仓库的快照。Claude Projects 为闭源产品，相关章节仅依据公开资料与社区拆解整理，无本地源码。

**[HTML 下载](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/dot-grok-bot-guide/index.html)** · **[ZIP 下载](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/dot-grok-bot-guide.zip)** · [在线阅读 README](examples/dot-grok-bot-guide/README.md) · [示例目录](examples/dot-grok-bot-guide/)

[![Dot、Grok Bot 与 Claude Projects 指南首页：为什么都在告别多窗口对话？](examples/dot-grok-bot-guide/preview.png)](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/dot-grok-bot-guide/index.html)

### Swarm 多智能体集群原理

8 章 · 6 张高清原理图 · 49 处源码引用 · 15 张表

手机上连点两次保存，为什么多出一笔订单？跟着小林排查重复下单问题，看智能体如何交接、分工和互相等待。指南通过本地源码核对 OpenAI Swarm（[`openai/swarm@6af0b4ca`](https://github.com/openai/swarm/tree/6af0b4caf37dca4526dfd98e9fbd8ce36e7eeb22)）和 DeepSeek Harness 团队蜂群（[`deepseek-harness@c66d0951`](https://github.com/deepseek-ai/deepseek-harness/tree/c66d0951286d8351e85186dc50d660ae2703ba4c)）的实现。Antigravity `/swarm` 依据内置规范说明，Kimi K2.5 PARL 依据公开资料，两者均未通过本地源码核实。

**[HTML 下载](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/swarm-architecture-guide/index.html)** · **[ZIP 下载](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/swarm-architecture-guide.zip)** · [在线阅读 README](examples/swarm-architecture-guide/README.md) · [示例目录](examples/swarm-architecture-guide/)

[![Swarm 多智能体集群原理指南首页：手机上连点两次保存，为什么多出一笔订单？](examples/swarm-architecture-guide/preview.png)](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/swarm-architecture-guide/index.html)

## 安装与使用

将本仓库克隆到 Codex 的 skills 目录。若同名目录已存在，请先核对本地修改。

```sh
git clone https://github.com/baozibz/repo-guide.git ~/.codex/skills/repo-guide
```

在 Windows PowerShell 里可使用以下命令。

```powershell
git clone https://github.com/baozibz/repo-guide.git "$HOME/.codex/skills/repo-guide"
```

重新打开 Codex 会话，在目标项目中输入下面的请求。

```text
$repo-guide 从一次真实调用出发分析当前项目。沿入口追到副作用，
再从测试和错误码倒查。区分源码推导和实际验证，
生成带可点击流程图、源码定位与复刻验收表的中文阅读版，并回读校验成品。
```

复杂项目可按[逆向流程与分工](references/investigation.md)分派调查。在不支持委派的环境中，由同一个 Agent 分轮核对。Agent 负责源码理解与撰写，Python 生成器负责定位校验与排版。

## 本地构建

在本仓库根目录运行，需 Python 3.9 或更高版本，仅使用标准库。先用[最小示例](references/example.json)检查环境。

```sh
python -B -X utf8 scripts/build.py references/example.json . out/demo --reader --check
python -B -X utf8 scripts/build.py references/example.json . out/demo --reader
python -B -X utf8 scripts/build.py references/example.json . out/demo --reader --verify
```

`--check` 只检查输入。第二条命令写出文件，最后的 `--verify` 重新渲染并比对磁盘文件和压缩包。已有项目可省略 `--reader`，继续使用原有 HTML 和 ZIP 输出。

直接阅读 `out/demo/README.md`，或用浏览器打开 `out/demo/index.html`。若要分享 Markdown，请同时保留生成的 `images/` 目录。若拿到的是 `guide.zip`，先解压，再打开其中的网页。

表格至少要有两列、非空表头和一行数据。连续 4 条及以上 `source`、6 列及以上宽表、去掉反引号后超过 280 字的段落只触发可读性提示，不阻断构建。

跨仓库对照用公共父目录作源码根，省略 `blob`，在 `scope` 中逐仓列出完整提交。闭源章节用 `warn` 说明无本地源码，仅附官方或已核实的 HTTPS 链接。详见[大纲格式](references/format.md)。

可选的 [高清中文绘图工具](references/format.md#生成高清中文原理图可选) 使用本机 Edge 或 Chrome。用 `python -B -X utf8 scripts/render_diagram.py --spec diagrams.json --check` 自检配置与浏览器。

在仓库根目录运行标准库自测，临时产物会自动清理。

```sh
python -B -X utf8 -m unittest scripts/test_build.py -v
```

### 复现沙箱指南

下例假定相邻目录 `../deepseek-harness` 是已可信检出的上述固定提交。在本仓库根目录运行以下命令。这个示例经核对后允许嵌入引用范围，其他项目请先检查许可、敏感数据和分享范围。

```sh
python -X utf8 scripts/build.py examples/deepseek-harness-sandbox/guide.json ../deepseek-harness out/sandbox --embed --notice examples/deepseek-harness-sandbox/NOTICE.txt
```

生成器输出网页、章节数据和索引。上方完整示例 ZIP 还附带单独的复核脚本与运行记录。若要重跑函数检查，请在目标源码根目录执行以下命令。示例记录的环境为 Windows、Node.js 24.22.0，仅直接加载测试涉及的 TypeScript 模块。

```sh
cd ../deepseek-harness
node ../repo-guide/examples/deepseek-harness-sandbox/verify.mjs
```

## 早期参考

以下两份 HTML 保留了早期版式，下载后可直接查看。当前输入规范见[格式说明](references/format.md)。

- [Python graphlib 源码讲解](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/graphlib.html) · 用两个前置任务解释任务调度与异常分支。
- [代码文档工具与写作方法调研](https://github.com/baozibz/repo-guide/raw/refs/heads/main/examples/research.html) · 现有 Skill、图谱工具与官方技术指南的选型参考。
