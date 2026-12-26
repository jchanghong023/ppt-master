# 快速入门

[English](../getting-started.md) | [中文](./getting-started.md)

---

从制作第一份可编辑的 PowerPoint 文稿开始，了解如何使用模板、预览修改、添加文字版演讲者备注和设置放映。更多细节见各节的 **完整说明 →** 链接。

- [配置安装目录与工作目录](#配置安装目录与工作目录)
- [用模板](#用模板)
- [做出第一份 deck](#做出第一份-deck)
- [快速模式](#快速模式)
- [常规模式](#常规模式)
- [OCR 模式](#ocr-模式)
- [实时预览与可视化修改](#实时预览与可视化修改)
- [转场与动画](#转场与动画)
- [演讲者备注](#演讲者备注)
- [自动放映](#自动放映)
- [遇到问题怎么办](#遇到问题怎么办)

---

## 配置安装目录与工作目录

启动 Agent 前，先分清三个目录：

| 目录 | 它是什么 | 怎样产生 |
|---|---|---|
| **技能安装目录** | 包含 `SKILL.md`、`requirements.txt`、工作流与脚本的 PPT Master 包 | Git 克隆或源码 ZIP 中是 `skills/ppt-master/`；单独安装时，是复制到 AI 工具技能目录里的文件夹 |
| **工作目录** | 你在 Agent 中打开的、可持久保存且可写的目录 | 完整仓库 clone 或仓库 ZIP 通常使用仓库根目录；skill-only 安装则自行选择，不必是 skill 安装目录 |
| **活动项目** | 一次生成任务的来源、SVG、报告、备份与导出物所在目录 | Agent 会在 `<工作目录>/projects/<生成的项目名>/` 下初始化，并报告精确路径 |

Windows 用户可以[一键安装到 OMP](../../README.md#快速开始)，安装程序会自动准备 Python 和依赖。安装后即可从工作目录重启 OMP，跳到[做出第一份 deck](#做出第一份-deck)。

手动安装需要 Python 3.10–3.14，以及一个已经安装和鉴权、能够读写工作目录并执行 shell 命令的 Agent host。完整仓库 clone 或仓库 ZIP 从仓库根目录安装依赖：

```bash
python3 -m pip install -r requirements.txt
```

Skill-only 安装应先找到同时包含 skill 的 `SKILL.md` 与 `requirements.txt` 的安装或解压目录，再从该路径安装：

```bash
python3 -m pip install -r "<installed-skill-dir>/requirements.txt"
```

按[快速开始](../../README.md#快速开始)获取并安装本派生版本。安装后从**工作目录**启动 AI 工具，不要从技能缓存目录启动；需要生成时手动调用技能。运行入口是 [`SKILL.md`](../../skills/ppt-master/SKILL.md)。

### 手动单目录 Skill 安装

如果 AI 工具从本地技能目录加载技能（下文记为 `<agent-skills-dir>`），请**只**安装自包含的 `skills/ppt-master/`，不要把完整仓库克隆到 `<agent-skills-dir>/ppt-master/`：

- 仓库根目录对应完整工作区模式（包含 `AGENTS.md` / `CLAUDE.md`、`docs/`、`projects/`），顶层没有 `SKILL.md`（实际位于 `skills/ppt-master/SKILL.md`）。按 `<skill-dir>/SKILL.md` 直接扫描的加载器会漏掉它，同时 `.git/` 和非技能工作区文件也会被带入 `skills/` 目录。在 `<agent-skills-dir>/ppt-master/` 内执行 `git sparse-checkout` 同样会保留 `.git/` 且 `SKILL.md` 仍嵌套在 `skills/ppt-master/` 下。

可选以下两种干净的单目录安装方式：

1. **从本仓库的源码 ZIP 复制技能**：
   - 按[快速开始](../../README.md#快速开始)下载并解压源码 ZIP。
   - 将解压后的整个 `skills/ppt-master/` 目录复制到 `<agent-skills-dir>/ppt-master/`。
   - 安装依赖：`python3 -m pip install -r "<agent-skills-dir>/ppt-master/requirements.txt"`（Windows 下若 `python3` 不可用请改用 `python`）。
2. **可选——从仓库外 Git clone 链接子目录（保留 `update_repo.py` 一键更新）**：
   - 前提：所用宿主会跟随目录链接，且允许读取 `<agent-skills-dir>` 之外的文件。
   - 先把完整仓库克隆到 `<agent-skills-dir>` 之外的普通目录（下文记为 `<repo-root>`）。请确认父目录 `<agent-skills-dir>` 已存在且 `<agent-skills-dir>/ppt-master` **尚不存在**（若此前放过旧副本，先移走或删除；否则 `ln -s` 会把链接嵌套建在旧目录里面，PowerShell 目录联接则会直接报错）。
   - 使用绝对路径仅链接 `<repo-root>/skills/ppt-master`：

   ```bash
   # macOS / Linux
   ln -s "<repo-root>/skills/ppt-master" "<agent-skills-dir>/ppt-master"
   ```

   ```powershell
   # Windows（PowerShell — 目录联接无需管理员权限）
   New-Item -ItemType Junction -Path "<agent-skills-dir>\ppt-master" -Target "<repo-root>\skills\ppt-master"
   ```

   - 安装依赖：`python3 -m pip install -r "<agent-skills-dir>/ppt-master/requirements.txt"`（与 `<repo-root>/requirements.txt` 等价；Windows 下若 `python3` 不可用请改用 `python`）。后续仍可通过 `python3 "<repo-root>/skills/ppt-master/scripts/update_repo.py"` 正常更新。如需通过 `.env` 配置生图或搜索密钥，请放在**工作目录**或 `~/.ppt-master/.env`，不要依赖 `<repo-root>/.env`。

**目录结构快速核验**：确认 `<agent-skills-dir>/ppt-master/SKILL.md` 与 `<agent-skills-dir>/ppt-master/workflows/routing.md` 直接存在于安装目录中，且 `<agent-skills-dir>/ppt-master/` 下不含 `.git` 目录；随后在独立的**工作目录**（不要在 `<agent-skills-dir>` 内）启动 Agent。

---

## 用模板

**可选。** 默认走**自由设计**——不需要模板,可以直接跳到下一节。只有当 deck 必须复用品牌身份、沟通与设计方法、固定版式或重复使用的 Deck 应用时,才需要模板。

快速模式直接应用已有兼容 Brand、Style、Layout 或 Deck 工作区的精确根目录。若要比较或选择模板，请要求使用常规模式。两种模式都不接受裸模板名或内层 `templates/` 目录作为工作区路径。如果只想借鉴视觉、不保留模板的原生母版和版式结构，请明确要求仅复用视觉。

```
你：用 sources/report.pdf 做一份 PPT，模板用 skills/ppt-master/templates/layouts/presentation_core/
```

原始 `.pptx` 不是模板工作区。可以提供一份或多份参考 PPT 与新资料，让 Agent 借鉴风格和版式节奏，生成新文稿。参考文件与内容来源分开处理。

完整说明 → [模板指南](./templates-guide.md)

---

## 做出第一份 deck

准备好上面的环境和工作目录后，整个流程就三步：

1. **提供 Agent 可读取的资料**——PDF、DOCX、PPTX、Markdown、网址或粘贴的文字均可，不需要手工创建项目目录。要保留 PPTX 的页数、页序与逐页措辞，只重做视觉设计，请要求[美化](../../skills/ppt-master/workflows/profiles/beautify-pptx.md)。
2. **手动调用 `ppt-master`**，再告诉 Agent 要把什么做成 PPT。Agent 会在工作目录的 `projects/` 下创建项目，导入文件并报告精确路径。直接粘贴的文字保留在对话上下文中。例如：
   ```
   你：用 <报告文件路径.pdf> 做一份 PPT
   你：把这份内容做成 PPT：<粘贴你的文字>
   ```
3. **拿回可编辑的 `.pptx`**。除非显式指定其他输出路径，文件位于 `<活动项目>/exports/<项目名>_<时间戳>.pptx`。完整仓库 clone 或仓库 ZIP 通常对应 `<仓库根目录>/projects/<生成的项目名>/exports/...`；skill-only 安装则对应 `<工作目录>/projects/<生成的项目名>/exports/...`。应以 Agent 报告的活动项目精确路径为准，不要到仓库根目录查找一个没有项目上下文的 `exports/`。

AI 根据你的要求直接开始，无需先选模式。在开场写明你的需求即默认走[快速模式](#快速模式)一步直出；要求前置确认限制条件、指定参考规范文档或先审大纲，则会进入[常规模式](#常规模式)，优先满足审阅与把控需求。

---

## 快速模式

快速模式是默认流程。你可以在开场说明限制条件，其余事项由 AI 自主决定，直接生成，无需来回确认。

```
你：用 sources/report.pdf 做一份 PPT。
你：把这份报告做成 8 页左右的深色商务风 PPT。
```

**模板与参考 PPT。** 使用已有模板时，Brand、Style、Layout 和 Deck 每类最多提供一个精确工作区根目录。Layout 或 Deck 通常会保留原生母版、版式和占位符结构，除非明确要求仅复用视觉。若为一份新文稿借鉴视觉，请分别提供参考 PPTX 和新资料。参考 SVG、色值、字体和可用素材放在 `analysis/reference_decks/`，不混入 `sources/`；缩略图拼图为可选预览，需要 LibreOffice。Agent 根据新资料创作新页面。

**素材。** AI 按需转换来源、补齐事实、准备图片和图标，直接创作可编辑的形状、图表、表格和公式。缺少不可替代的文件时，AI 会请你提供。自动生图或必要切片在重试后仍失败时，AI 会改用可编辑文字、SVG 或已有素材继续生成，并在交付时说明替代情况。

**交付。** 快速模式先验证草稿再发布。扁平结构的 PowerPoint 主题从成品 SVG 自动提取，快速模式跳过单独的 `svg_final/` 预览步骤。设计决策保留在当前会话，交付前若丢失上下文，需重新开始。交付后可用 `reconstruct-spec` 将成品信息记录到 `analysis/design_spec.as-built.md`，报告无法恢复未记录的设计意图。

[快速模式工作流](../../skills/ppt-master/workflows/profiles/quick-generate.md)

---

## 常规模式

要求前置确认限制条件、指定参考规范文档，或在制作前先审阅大纲时，都会启用常规模式。你也可以直接指定常规模式。

第一阶段确认可选的 `reference_doc`（参考规范文档）、基础沟通信息、画布和模板选择。安装所选模板后，第二阶段打开一屏约束板，未指定的维度默认均为「不设限」——你只需填写硬约束（如 `custom_requirements`、页数、图片使用、交付场景或按需展开的视觉限制），并选择是否规划详细大纲，AI 不再提前推荐固定风格方案把你锁死。AI 把确认结果写入 `design_spec.md`，再据此编译 `spec_lock.md`。

说「走常规模式，但由你替我选」，AI 会代你完成两个阶段的选择，在对话中汇总结果，无需打开确认页。

[常规模式工作流](../../skills/ppt-master/workflows/generate-pptx.md)

---

## OCR 模式

手动调用 `ppt-master`，明确说：「用 OCR 模式，根据这份会议纪要和截图生成一份可编辑的 PPT。」

文字资料直接使用。所有图片都必须通过本机 `jchocr` 识别，即使模型能看图也不例外。工具缺失或识别失败就报错停止。图片只用来提取内容，不会当作整页背景，也不会复刻原排版。

模型只整理内容，程序用封面、要点、关键数字、趋势图和对比表五种固定版式排版。内容放不下就加页，不缩小字号；文字、图表和表格都可以编辑。需要自由设计时，改用默认或快速模式。

---

## 实时预览与可视化修改

要求实时预览时，常规模式会在生成过程中打开启动器报告的浏览器预览地址。它优先使用 `http://localhost:6060`，若 `6060` 已被占用则使用下一个空闲端口。

- **实时看着每页渲染**出来。
- **直接改,无需 AI** —— 选中元素后在右栏改文字、颜色、字体、字号;拖拽即可移动,或用方向键微调(`Shift` = 10px),`Ctrl+Z` 撤销。改动即时预览,点 **Apply changes** 写回 `svg_output/`。
- **或写标注交给 AI** —— 点选元素写一句要改成什么，点 **Add annotation** 暂存，再点 **Apply changes** 把标注标记写入 `svg_output/`；回到对话说“应用标注”（或 “apply my annotations”），AI 会改写那块区域并重新导出 PPTX。

PPT Master 最初是纯对话设计;可视化编辑是在很多用户提出后融入的(建立在 [@WodenJay](https://github.com/WodenJay) 的 [PR #85](https://github.com/hugohe3/ppt-master/pull/85) 之上)。

完整说明 → [实时预览阶段](../../skills/ppt-master/workflows/stages/live-preview.md)

---

## 转场与动画

快速模式和常规模式在生成普通演示文稿时默认创建 `animations.json`，也可以要求生成静态文稿。PowerPoint 使用原生 OOXML 保存页间转场和对象动画。单独调用命令行导出且没有动画配置文件时，默认使用 `fade` 转场，不启用对象动画。整份文稿可使用 `-a auto` 或 203 个 `entrance_*` / `emphasis_*` / `path_*` / `exit_*` 预设之一，29 个旧短名称继续兼容。

动画设置是严格的：未知效果或 Start 模式、非法时序值、缺失的 sidecar 目标都会直接失败，而不会悄悄变成另一种效果。在结果替换现有输出之前，PPT Master 会回读候选包，检查 timing 位置、ID、形状目标、效果、时长和 Start 模式。Microsoft PowerPoint 是动效行为的主要验证目标；其他演示软件可以打开该 PPTX，但对个别动画效果的映射可能不同。

完整说明 → [转场与动画](./animations.md)

---

## 演讲者备注

生成普通文稿时默认附带逐页文字备注，可要求写成简短要点、完整讲稿或不生成备注。备注不显示在幻灯片画面上，可在 PowerPoint 的**备注**窗格中编辑，或在**演示者视图**中查看。

---

## 自动放映

可以要求生成自动放映的 PPTX，并说明节奏，例如：“每页停留 8 秒，
在展台循环播放。”无人值守时，请选择自动触发的对象动画，而非单击触发，
并为每页动效和阅读预留足够时间。导出后，用 PowerPoint 放映 `.pptx` 检查节奏。

完整说明 → [转场与动画](./animations.md#自动放映与展台模式)

---

## 遇到问题怎么办

[常见问题(FAQ)](./faq.md) 是持续更新的排查真值——来自真实用户反馈。最常见情况的快速指引:

| 情况 | 先试这个 |
|---|---|
| AI 跑偏或漏了步骤 | 让它重新读 `skills/ppt-master/SKILL.md`、`skills/ppt-master/workflows/routing.md` 和所选生成流程的权威文档。 |
| 视觉质量不理想 | 指出具体页码，说明希望怎么改。可以附上风格参考图，需要定制配图时再开启 AI 生图。 |
| 文字溢出或元素重叠 | 重跑那一页,或用实时预览修;详见 [FAQ](./faq.md)。 |
| 没有生图 API key | Agent host 提供原生生图时直接使用,否则零配置网络图片搜索仍可用;见 [FAQ](./faq.md)。 |
| 动画或部分效果在别的软件里不对 | Microsoft PowerPoint 是动效行为的主要验证目标。Keynote / WPS / LibreOffice 可以打开 `.pptx`，但可能重新映射或省略个别效果或 Start 语义；动效关键交付应在 PowerPoint 中验证。 |
| 担心长 deck 撑爆上下文 | 开启常规模式的规范评审，或在新对话说 `继续生成 projects/<项目名>` 续跑；详见 [FAQ](./faq.md)。 |

模型选择、费用、图表可编辑性、模板选择等问题，见[常见问题](./faq.md)。
