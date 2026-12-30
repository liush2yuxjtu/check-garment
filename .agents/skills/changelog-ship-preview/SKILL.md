---
name: changelog-ship-preview
description: 跨项目、顶层线程、子代理与本地未推送改动，只读预览并起草“每功能一行 + 线程直链引用 + 可逐条点选”的即将发布更新日志草稿。作为 changelog-ship 的前置预览与筛选层，沿用中文 ASD-STE100 与 UX/DX/AX 三版口径，方便人类先 cherry-pick 再由 changelog-ship 正式发布。Use whenever the user asks to preview expected or upcoming changelogs before running changelog-ship, see what all related projects/threads/subagents will ship when finished, cherry-pick features for release notes, or audit in-flight work per-feature-per-line with thread citations.
---

# 即将发布更新日志预览（Cherry-Pick Preview）

在代码合入与正式发布之前，先盘清全部相关工作单元，按“每功能一行 + 原样线程引用”给出可逐条点选的预期更新日志草稿。

## 与原版 `changelog-ship` 的关系

本技能是原版 [changelog-ship](../changelog-ship/SKILL.md) 的只读前置预览与人工筛选（cherry-pick）层。两者分工明确，互不替代：

- **`changelog-ship-preview`（本技能 · 发布前）**：跨项目、顶层线程、运行中子代理与本地未推送改动做只读盘点，输出带 `#N` 点选编号、实时状态与原样 `t3-thread://` 引用的单行功能清单。本技能绝不修改目标仓库、日志或 Git 引用。
- **[changelog-ship](../changelog-ship/SKILL.md)（原版 · 合入后）**：等人类完成点选、且对应代码真正合入目标仓库 `origin/main` 之后，依据 GitHub Activity API 与真实 `git diff` 去掉 `#N`、状态徽章与线程引用，正式发布无开发痕迹的 `CHANGELOG.md`（UX）、`CHANGELOG.DX.md`（DX）与 `CHANGELOG.AX.md`（AX）。

本技能严格沿用 [changelog-ship](../changelog-ship/SKILL.md) 的中文 ASD-STE100 短句规则、三类读者分工与“正文去开发痕迹”要求，确保用户挑中的任意行去掉编号、状态与引用后缀后即可直接进入正式发布流程。

## 1. 只读盘点全部关联工作单元

不要只看当前项目或当前线程。按以下四类工作单元做全量只读检索：

1. **项目与仓库**：调用 `t3_project_list` 列出全部关联项目，确认每一座可能受影响的仓库与本地路径。
2. **顶层线程**：对每个相关项目分别调用 `t3_thread_search` 与 `t3_thread_list`，同时覆盖活跃线程与最近已结案但尚未入日志的线程。
3. **子代理与后台任务**：检查每条活跃顶层线程的 `pendingBackgroundTasks` 与 `t3_thread_list(includeSubagents=true)`，读回每条相关子代理的标题、状态与原样 `link`。
4. **本地未推送与未提交改动**：在受影响仓库执行只读 `git status -sb` 与 `git log origin/main..HEAD --oneline`，区分「已合入待发日志」「本地未推送」「进行中」「子代理运行中」「待拍板」。

读回每条关联线程的真实消息（`t3_thread_read`）后再写入预览。绝不凭标题或猜测虚构功能。

## 2. 按「每功能一行 + 线程引用」起草预览

打开并严格沿用 [预览模板](templates/PREVIEW.template.md)。

### 为什么必须“每功能一行 + 编号 + 引用”

用户在多项目并发推进时，需要一眼扫完所有即将落地的功能，点进对应线程核实细节，再用一句简短指令完成取舍（例如“留 #1 #3 #6，跳过 #4”）。多行展开或缺少出处链接会拖慢决策，混入未合入状态则会导致误发假日志。

### 单行硬性格式

按 **目标仓库 → 三类读者版本（`用户版（UX）` / `开发者版（DX）` / `Agent 版（AX）`）** 分组。每一项功能严格独占一行：

```markdown
- **#1** · `进行中` · 你可以在图谱中查看全部 80 个新增部件的独立示例裁片。 · 来源：[Inspect bracelet recording for lite 3D checker](t3-thread://v2/<envId>/<threadId>)
```

逐段约束如下：

- **编号 `**#N**`**：全篇全局递增（`#1`、`#2`、`#3`……），不重复、不跳号，方便人类直接报号 cherry-pick。
- **实时状态 `` `状态` ``**：只允许使用以下 6 种真实状态之一：
  - `已合入待发日志`：已进入 `origin/main`，尚未写入三份正式日志。
  - `本地未推送`：已在本地分支提交，尚未推送到 `origin/main`。
  - `进行中`：顶层线程仍在执行。
  - `子代理运行中`：由子代理在后台并行推进。
  - `待拍板`：停在人工决策或选型门禁。
  - `未验证`：目标已写明但缺少实测验收证据。
- **功能描述 `<单句>`**：严格遵守 [changelog-ship](../changelog-ship/SKILL.md) 的中文 ASD-STE100 规则：
  - 每句只写一个主要意思和一个动作，以中文句号 `。` 结尾。
  - 主动语态且主语明确（用户版用“你”，开发者版用“开发者”，Agent 版用“Agent”，工具动作写实际工具名）。
  - 不用逗号、分号或“且 / 然后 / 随后”串联独立动作。
  - 句内**零开发痕迹**：不出现提交哈希、文件路径、命令行参数、内部字段名或模型代号。
- **线程引用 ` · 来源：[线程标题](t3-thread://...)`**：每行末尾必须附带至少一条原样可点击的 `t3-thread://` 线程或子代理链接（多个来源用 ` · ` 连接）。绝不使用纯标题或裸 ID。

## 3. 校验预览草稿与导出点选结果

将草稿写入临时文件后，运行校验脚本检查格式、单行结构、编号唯一性、状态词表、中文 ASD-STE100 与线程引用：

```bash
python3 <技能目录>/scripts/check_preview.py <preview.md>
```

校验脚本内置并复用了原版 [check_changelogs.py](../changelog-ship/scripts/check_changelogs.py) 的中文 ASD-STE100 与去开发痕迹规则。脚本通过后仍需人工逐句核对语义、事实与主语。

当用户回复保留的编号（例如 `#1 #3 #7`）且对应代码合入 `origin/main` 后，可用同一脚本导出已剥离 `#N`、状态与线程引用的干净条目，移交原版 [changelog-ship](../changelog-ship/SKILL.md) 按真实 `git diff` 正式核验并发布：

```bash
python3 <技能目录>/scripts/check_preview.py <preview.md> --pick 1,3,7
```

## 4. 交付与点选交接规范

1. 首段只写一句结果，只含一个动作（例如“我已起草全工作单元的即将发布日志预览。”）。可用 [check_changelogs.py](../changelog-ship/scripts/check_changelogs.py) 的 `--lead` 复核首句。
2. 先给出「关联工作单元总表」（仓库 / 工作单元类型 / 实时状态 / 原样线程链接），再给出按仓库与 UX / DX / AX 分组的「每功能一行点选清单」。
3. 明确区分「已合入待发日志」与「在途预期（未验证）」，严禁把尚未合入的功能写成已发布。
4. 在清单末尾给出简短点选指引（如：`回复「留 #1 #2 #5」或「全留」或「跳过 #4」`），并说明点选后须待对应工作合入 `origin/main`，再由 [changelog-ship](../changelog-ship/SKILL.md) 正式发布。
