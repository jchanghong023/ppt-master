# 模板架构：Brand / Style / Layout / Deck 四分类

[English](../templates-architecture.md) | [中文](./templates-architecture.md)

---

> 本文是**架构对齐文档**，定义“模板”在数据模型层面的四种身份、各自的 `design_spec.md` 字段集、以及多路径安装与片段所有权规则。面向贡献者与 AI 工作流，回答“一个模板目录里应该写什么、不写什么；多个模板同时给时怎么协同”。
>
> 用户视角的用法（怎么选、怎么提供精确路径）见 [`templates-guide.md`](./templates-guide.md)；本文不重复。

---

## 一、四分类

| 分类 | 内置工作区根目录 | 提供什么 | 不提供什么 |
|---|---|---|---|
| **Brand** | `templates/brands/<id>/` | 身份：色彩、字体、标志、语调、图标风格 | 画布、页面结构或 SVG 原型 |
| **Style** | `templates/styles/<id>/` | 沟通方法、页面角色词汇、证据与数据表达、视觉默认值、图片与图标方向、审阅关注点 | 身份真值、应用契约、画布、页面结构或 SVG 原型 |
| **Layout** | `templates/layouts/<id>/` | 品牌中立结构：画布、页面结构、语义文字角色、页面类型、SVG 原型 | 品牌身份或可重复沟通场景 |
| **Deck** | `templates/decks/<id>/` | 可重复演示类型：描述性应用语境、一体化身份与结构 | — |

Layout/Deck 的每张 SVG 都是完整页面原型，根节点声明 Master/Layout 键与选择器名称。固定 Master/Layout 视觉是直接原子元素，语义槽位是顶层组。普通槽位必须有正数设计区域边界和恰好一个兼容载体；复合 `object` 区域走显式代理绑定，Layout 也可以没有槽位。专用标记具有最高优先级；`data-pptx-role` 仅补充它们无法表达的页面框架行为。Strategist 根据已有原型与当前内容推导 strict/adaptive 导出行为。Generate 只接受兼容的嵌套工作区；旧平铺或带旧结构语义的包不会原地升级。

四者是**四种并列的可复用规则包**，不是 PowerPoint 包对象类型。在全局库范围内，物理目录与前置元数据中的 `kind` 字段双向对齐：

每份已装 spec 各自保留自己的 `kind` 与 id；不存在合并后的项目 spec，也没有组合出来的能力标签。路由结果在读取时推导：结构优先来自 Layout，没有 Layout 时才来自 Deck；身份来自 Brand 或 Deck，方向来自 Style。项目内临时组合的 Brand + Layout 因此只是“两种能力都已安装”，不会被自动提升为可注册的 Deck，也不会凭空生成应用语境；当前项目的 Stage 1 沟通契约负责提供场景。Strategist 在内部生成模板应用计划；确认页显示可编辑的自然语言方案，不显示内部复用／遵循模式控件。

```yaml
# templates/brands/anthropic/templates/design_spec.md
---
kind: brand
...
---

# templates/styles/consulting-decision/templates/design_spec.md
---
kind: style
...
---

# templates/layouts/presentation_core/templates/design_spec.md
---
kind: layout
native_structure_mode: structured
...
---

# templates/decks/中国电信/templates/design_spec.md
---
kind: deck
native_structure_mode: structured
...
---
```

### PowerPoint 原生对象是编译目标

项目模板 kind 与 PresentationML 对象不是一一对应关系：

| 项目合同 | 原生投影 |
|---|---|
| **Brand** | Theme 的颜色、字体与效果，以及 Logo 等固定身份资产规则 |
| **Style** | 不提供可复用包结构；已确认的方法和视觉默认值指导 flat Slide-local 创作 |
| **Layout** | Master/Layout/Placeholder 拓扑、可复用几何、语义文字角色与槽位空间行为 |
| **Deck** | Brand 与 Layout 的投影，再加描述性重复应用语境和真实原型 |

一个 Slide Master 可以同时包含结构几何和品牌视觉。来源规则仍分开归属：Layout 决定拓扑、位置、语义文字角色与空间行为，Brand 决定身份值与资产。下游选择 `layout` 时，导出结合已确认的阅读模式和字号体系解析最终 placeholder 格式；选择 `mirror` 时则保留来源的字面格式与文字拓扑。最后再把适用规则编译进同一套 Master/Layout 图谱。因此 Theme 是已解析身份的实现投影——身份可以来自 Brand、Deck 或当前项目——而不是另一种模板 kind；Style 的色彩/字体 fallback 也不是 Theme 身份真值。

### 工作区位置与内容

| 来源 | 工作区根目录 | Design Spec |
|---|---|---|
| 内置库 | `skills/ppt-master/templates/<kind>/<id>/` | `templates/design_spec.md` |
| 个人库 | `skills/ppt-master/templates/local/<kind>/<id>/` | `templates/design_spec.md` |
| 项目或其他兼容工作区 | 例如 `projects/<name>/` | 每项使用 `templates/design_spec.<kind>.<id>.md` |

```text
<template_workspace>/
├── templates/
│   ├── design_spec.md           # 库工作区；项目使用 design_spec.<kind>.<id>.md
│   └── *.svg                   # 仅 Layout/Deck；有效页面原型清单
├── images/                     # 可选；SVG 引用 ../images/<name>
└── icons/
    └── imported/               # 可选；工作区使用的矢量素材
```

导入矢量统一使用 `data-icon="imported/<name>"`，解析到工作区根目录下的 `icons/imported/<name>.svg`，而非 `templates/icons/`。已有 Layout/Deck 工作区可含 `source_themes.json` 与 `native_payloads.json.gz`，供工具恢复受支持的原生结构；这两个文件不是页面原型。以 JSON 为权威的原生图表或表格仍以内联语义 JSON 为准。导出只编译已声明的结构，不推断归属。

可以用[模板工具](../../skills/ppt-master/scripts/docs/template-tools.md)为已有兼容工作区登记索引或单独导出预览。`exports/` 下的审阅 PPTX 不是输入；Generate 只使用 `templates/` 和工作区自有素材，忽略 `exports/`。

### 四段的字段切分

为了让多路径所有权干净解析，所有字段按段归属，**片段整段应用是默认粒度**：

| 段 | 包含的章节 | 归属（覆盖优先级）|
|---|---|---|
| **身份段** | Color Scheme / Typography / Logo / Voice & Tone / Icon Style | brand 覆盖 |
| **方向/方法段** | Communication Method / Page Role Vocabulary / Evidence & Data Expression / Visual System Defaults / Image & Icon Direction / Review Focus | style；默认值低于用户确认及身份/结构所有者 |
| **结构段** | 可移植 canvas/page-type 元数据、结构归属的 Signature 规则、SVG Page Roster，以及 SVG Master/Layout/slot 合同 | layout 覆盖 |
| **应用段** | Template Overview：重复场景、受众与结果、交付假设及代表性叙事/页面角色 | deck 独有；brand / layout 不写 |

### 为什么需要 Deck 这一类

Deck 编码的是**一类可重复演示**，而不只是预先组合好的 Brand 和 Layout。它描述模板服务哪些沟通场景、支持哪些受众结果，以及常见的叙事或页面角色。身份与结构围绕这份语境形成一个整体；具体选哪些原型、如何处理内容，由当前 Strategist 决定。

已有工作区中的 `replication_mode` 记录来源。`mirror` 工作区可以保留字面示例内容与受支持的原生结构。生成时根据原型和当前内容选择字面或结构复用；明确要求仅复用视觉时，新文稿保持扁平结构。

---

## 二、各分类的 `design_spec.md` 结构定义

约束优先模板原则：每种类型只规定**最小必需核心** + **可选锁定章节**——该模板不打算锁定的维度直接省略，留给下游生成保持 `unrestricted`（不设限）。

### Brand 结构定义

**前置元数据**

```yaml
---
brand_id: <slug>
kind: brand
summary: <一句话描述用途>
primary_color: "<HEX>"   # 仅包含 II. Color Scheme 时必填
---
```

**正文章节**（`I. Brand Overview` + `II`–`VI` 中至少 1 个锁定章节；未限制章节省略）

| 节 | 标题 | 必填性与字段 |
|---|---|---|
| I | Brand Overview | **必写** — Brand Name / Use Cases / Tone / Sources |
| II | Color Scheme | 可选 — role / HEX / provenance（`fact` \| `approx` \| `user`）/ notes |
| III | Typography | 可选 — role / family / weight |
| IV | Logo | 可选 — file / form / usage + clearspace 与组合规则 |
| V | Voice & Tone | 可选 — formality / person / emoji / abbreviation 策略 |
| VI | Icon Style | 可选 — preference（stroke / filled / duotone …）+ 推荐字库 |

**不允许出现**：canvas viewBox、page types、SVG roster——这些是 layout 的职责。

### Style 结构定义

**前置元数据**

```yaml
---
style_id: <slug>
kind: style
summary: <一句话描述可移植方法与视觉方向>
keywords: [tag1, tag2, tag3]
---
```

**正文章节**（`I. Style Overview` + `II`–`VI` 中至少 1 个实质方向章节；未限制章节省略）

| 节 | 标题 | 必填性与内容 |
|---|---|---|
| I | Style Overview | **必写** — 名称、宽泛适用语境、复用意图与来源；不绑定受众/结果 |
| II | Communication Method | 可选 — 可选 mode 候选、论证流、页面信息纪律与证据纪律 |
| III | Page Role Vocabulary | 可选 — 开放角色及其沟通任务、证据义务和构图倾向；不规定顺序/页数 |
| IV | Evidence & Data Expression | 可选 — 主张/证据及图表/表格/来源规则 |
| V | Visual System Defaults | 可选 — 可选 visual-style 候选、构图、密度、装饰、节奏及可选色彩/字体 fallback |
| VI | Image & Icon Direction | 可选 — 渲染、使用与处理方向；不写 inventory 或逐页映射 |
| VII | Review Focus | 可选 — 仅在用户另行开启 visual review 后追加的检查点 |

Style 不写 SVG，也不拥有 Brand 官方身份、Deck 应用契约、canvas、页数/
顺序、Master/Layout/placeholder 结构或逐页资源。其色彩与字体只是可覆盖
fallback：用户最终确认及 Brand/Deck 身份优先。Review Focus 不能启动
visual review。`kind: style` 表示可复用包类型，区别于最终 Stage 2 的
`visual_style` 选择和内部 flat 导出值 `template_reuse_scope: style`。

### Layout 结构定义

**前置元数据**

```yaml
---
layout_id: <slug>
kind: layout
category: general | scenario | government | special
native_structure_mode: structured
summary: <一句话描述用途>
keywords: [tag1, tag2, tag3]
canvas_format: <ppt169 | ppt43 | a4 | ...>
canvas_width: <像素>
canvas_height: <像素>
canvas_viewbox: "0 0 <width> <height>"
source_canvas_width: <像素>       # 已知 PPTX/SVG 来源画布时填写
source_canvas_height: <像素>
source_viewbox: "0 0 <width> <height>"
replication_mode: standard | fidelity | mirror
page_count: <N>
page_types: [<cover, toc, chapter, content, ending, ...>]
---
```

**正文章节**（该包特有的结构段）

| 节 | 标题 | 必写字段 |
|---|---|---|
| IV | Signature Design Elements | 该 Layout 特有的网格、区域、图片行为、密度节奏、中性框架、语义文字角色、对齐/换行/容量行为和 slot 约定 |
| V | Page Roster | 每个 SVG 文件、Layout key、picker name、适用内容与 slot 行为 |

只有 Layout 改写规范占位词汇时才增加 `Placeholder Overrides`。前置元数据
`summary` 承担简短的选型语境；Layout 不写 deck 独有的 Template Overview。

`category: scenario` 只表示发现时的适配标签。Layout 可以针对某种内容形态或交付环境优化几何，但不能规定沟通目的、受众结果、必需叙事顺序、固定措辞或示例内容。这些规则属于 Deck 的应用语境。

**不允许出现**：Color Scheme、品牌字体家族/字重身份、最终字号体系、品牌 logo、品牌 voice & tone、Icon Style 或官方真值色（`provenance: fact`）。Layout 可以保留语义文字角色、对齐、换行与容量规则，因为它们属于结构；SVG 中性 paint、字体和字号只用于审阅。最终色彩与字体由 Strategist 确认阶段或其他模板 kind 解析。

### Deck 结构定义

**前置元数据**

```yaml
---
deck_id: <slug>
kind: deck
category: brand | general | scenario | government | special
native_structure_mode: structured
summary: <一句话描述可重复演示类型与预期结果>
keywords: [tag1, tag2, tag3]
canvas_format: <ppt169 | ...>
canvas_width: <像素>
canvas_height: <像素>
canvas_viewbox: "0 0 <width> <height>"
source_canvas_width: <像素>       # 已知 PPTX/SVG 来源画布时填写
source_canvas_height: <像素>
source_viewbox: "0 0 <width> <height>"
replication_mode: standard | fidelity | mirror
page_count: <N>
primary_color: "<HEX>"
---
```

**正文章节**（应用契约 + 一体化身份/结构）

| 节 | 标题 | 归属段与必填性 |
|---|---|---|
| I | Template Overview | **必写** — 应用段 |
| II | Color Scheme | 可选（锁定身份配色时写入；前置元数据 `primary_color` 仍为 Deck 必填）— 身份段 |
| III | Typography | 可选 — 字体留给下游不设限时省略 |
| IV | Signature Design Elements | **必写** — 模板特有的身份图形与可复用结构语法 |
| V | Page Roster | **必写** — 结构段 |
| VI | Assets | 可选 — 身份/支撑资产；无资产时省略 |
| VII | Placeholder Overrides | 可选 — 结构词汇；无覆盖时省略 |

Template Overview 写明可重复演示类型、目标受众与结果、交付/阅读假设及代表性叙事或页面角色。Page Roster 只需如实描述每个原型的 Master/Layout/slot 合同、视觉特征、用途和容量，不得添加必需/可选/可重复或固定/可替换/仅示例政策；常规模式由 Strategist、快速模式由当前代理按实际内容推导这些决定。

可移植 canvas 字段、`page_count` 和显式 SVG roster 承载其余结构合同。通用间距、字号比例、SVG 和 placeholder 规则保持集中管理，不复制进每个 deck spec。省略条件章节只表示“留给下游不设限或没有资产”，不表示该段改由其他 kind 所有。

---

## 三、四种类型与双层索引

每种类型在 `templates/{brands,styles,layouts,decks}/` 下都有 Git 跟踪的内置索引，并可在 `templates/local/{brands,styles,layouts,decks}/` 下拥有个人索引；两层的 `*_index.json` 文件名和结构相同。每份索引对应其所在目录下的直属工作区 root。发现时按 kind 合并两层，不扫描目录；同 ID 条目保留各自 root 并显示内置/本地标签，不互相覆盖。注册时拒绝跨层 ID 冲突。

工作区索引只保留 Strategist 选择可复用模板所需的字段。规划页内可视化时读取 [33 项图表参考](../../skills/ppt-master/templates/charts/chart-vocabulary.md)和 [6 项表格参考](../../skills/ppt-master/templates/tables/table-vocabulary.md)。机器索引 [`charts_index.json`](../../skills/ppt-master/templates/charts/charts_index.json) 和 [`tables_index.json`](../../skills/ppt-master/templates/tables/tables_index.json) 的 `meta.total` 统计规范引用。校验命令为 13 项返回静态 SVG 路径，为 26 项返回生成器信息。其中 22 种图表和 3 种表格由 [`data_visual_svg.py`](../../skills/ppt-master/scripts/docs/data-visual.md) 生成，`chart/word_cloud` 复用已有的[词云布局模块](../../skills/ppt-master/scripts/docs/diagram-fragment.md#wordcloud)。定性 Structure 没有 index，因为 Executor 会根据当前页关系现场生成。

这些索引只覆盖全局库范围。项目根工作区有意不进入任何一层索引，仍可通过显式 `projects/<name>/` 路径使用。单项在 project 与 library 之间移动时，保留结构定义与素材路由，但改变限定名/裸 spec 落点和索引注册。

### `templates/brands/brands_index.json`

```json
{
  "<brand_id>": {
    "summary": "Anthropic brand identity — AI/LLM tech talks, developer conferences",
    "primary_color": "#D97757"
  }
}
```

- 保留 `primary_color` —— Strategist 选 brand 时第一眼就要知道主色
- 去掉 keywords —— summary 自带英文等价词，AI 用自然语言匹配（沿用 charts 经验）

### `templates/styles/styles_index.json`

```json
{
  "<style_id>": {
    "summary": "Answer-first、证据驱动的决策文档默认值，不含页面原型或品牌身份",
    "keywords": ["consulting", "decision-support", "evidence"]
  }
}
```

- 保留 `keywords`：方法/方向没有结构 roster，发现主要依赖语义
- 不写 canvas、page count 或 primary color；Style 不拥有结构或身份真值

### `templates/layouts/layouts_index.json`

```json
{
  "<layout_id>": {
    "summary": "Standard academic defense layout — cover/toc/chapter/content/ending",
    "canvas_format": "ppt169",
    "page_count": 5,
    "page_types": ["cover", "toc", "chapter", "content", "ending"]
  }
}
```

- 加 `canvas_format` / `page_count` / `page_types` —— Strategist 选 layout 时要快速判断"页面骨架能不能装下我的 deck"
- 无 `primary_color` —— layout 无身份

### `templates/decks/decks_index.json`

```json
{
  "<deck_id>": {
    "summary": "中国电信政企方案说明与下一步对齐汇报",
    "canvas_format": "ppt169",
    "page_count": 5,
    "primary_color": "#XXXXXX"
  }
}
```

- 含 `primary_color`（deck 自带身份）+ 结构元数据
- `summary` 优先描述可重复演示类型与预期结果，而不只是视觉气质
- 详细应用契约留在 Template Overview；紧凑索引不重复整份契约

---

## 四、多路径安装与片段所有权

### 安装只复制，不合并

Stage 1 确认已注册和/或指定工作区根目录后，确认后的 apply 阶段会解析每个 root 的真实 `kind`，
并把每个选中的工作区安装为**各自独立**的一份项目内文件：

```
<project>/templates/design_spec.brand.mckinsey.md
<project>/templates/design_spec.style.consulting-decision.md
<project>/templates/design_spec.layout.presentation_core.md
```

正文原样复制，只在 H1 下补一行来源标注：

```markdown
> **Installed from**: `skills/ppt-master/templates/brands/mckinsey/` (library)
```

不存在合并后的项目 spec，也没有组合出来的能力标签。裸的
`<project>/templates/design_spec.md` 是较早的单类型形态：该项目本身就是一个工作区，
不会被当作已安装模板使用。项目限定名规范与裸规范不能共处一个目录；混用会被拒绝。

`library` / `explicit` 只记录发现来源，不改变所有权。

### 片段所有权在读取时解析

消费方——常规模式的第二阶段或快速模式创作前的当前代理——读取全部已装
spec；若 Layout/Deck 拥有结构，还要读取全部已安装 SVG 原型，然后在上下文中解析下列片段：

| 片段 | 起始所有者 |
|---|---|
| Identity | Brand，其次 Deck；都没有则留到最终 Stage 2；Style 只提供候选回退值 |
| 方向／方法 | Style；没有则留到最终 Stage 2；Deck 的实际原型与 Signature 事实只用于兼容性判断 |
| Structure | 有 Layout 时由 Layout 提供，否则由 Deck 提供；都没有则留到最终 Stage 2 或自由设计 |
| 可复用应用语境 | 仅 Deck 拥有；保留供最终 Stage 2 比对，绝不作为当前项目的应用契约 |

当前用户指令与最终确认覆盖任何起始所有者。Brand 身份对 Style 的色彩／字体回退值
始终具有权威性。Style 单独、或 Style 加 Brand，走扁平页面创作；Style 与 Layout
或 Deck 同装时，遵循所选结构来源。Style 自身不会升级或降级结构。

**被拥有的片段管的是视觉权重，不只是取值。** 当片段所有者声明某个值应当主导、
退居次要或保持稀有时，该指令与取值本身具有同等权威——Style 的留白或构图倾向
绝不能把 Brand 声明的主导色降格为偶然点缀。

把 Style 与 Layout／Deck 组合前，先确认其沟通方法与构图预期
能够被该可复用语境与结构兑现。不兼容时显式报告模板片段冲突，不能静默混合字段
或保留一份当前结构无法兑现的承诺。当前项目的适配只在 Stage 1 确认后的最终
Stage 2 开始。

### 段级整段应用（默认粒度）

解析出的片段**整段应用**——例如 deck + brand 时，整个 Color Scheme / Typography /
Logo / Voice / Icon Style 五段从 brand 拿，**不做字段级混搭**（即不会发生
"primary 从 brand 拿、secondary 从 deck 拿"这类隐式混合）。

字段级微调走 Strategist 确认阶段这条已有路径——用户在 chat 里说"用 anthropic brand，
但 primary 改成 #FF0000"，由 Strategist 现场调整相应字段；安装层不加字段级语法。

### 选择冲突

完整选择中每个 kind 最多一份；Layout 与 Deck 可以同时存在，结构由 Layout
优先提供。指定的多 kind root 必须原子选择，只能与 kind 不重叠的已注册 root 共存。常规模式在 Stage-1
选择器和服务端回执中拒绝冲突；快速模式要求先在对话中缩小精确 root 集合。
安装阶段不会平均同 kind spec，也不会按路径顺序替用户选择。

### 可追溯性

因为不做任何合并，已装集合本身即自描述：文件名带 kind 与 id，来源行带源 root，
其余正文保持不变。追溯哪一段来自哪里，看目录列表即可，不需要重建合并过程。

---

## 五、与 Generate PPTX Stage 1 的关系

常规模式的 [Step 3](../../skills/ppt-master/workflows/generate-pptx.md#step-3-template-candidate-preparation)
只准备候选输入。Stage 1 把沟通契约与可切换的自由设计/使用模板选择同屏呈现。
普通请求默认自由设计并收起详细控件；明确要求使用模板或提供任意精确 root 时
默认展开模板模式。只提供一个 root 时会预选，多 root 仍只作为未选候选。裸
模板/品牌名称或风格词不会解析或预选工作区。对于每个已选 root，确认后的
apply 阶段解析一份 library 裸 spec 或全部 project 限定名 spec。根目录直接包含 `<workspace>/design_spec.md` 的平铺包不是模板工作区。`native_structure_mode: template`、缺 Master 身份、原子 placeholder 等旧结构语义会被拒绝。`kind` 字段决定**如何处理已选路径**：

| 用户路径指向 | Stage-1 确认后的 apply 行为（按 kind 分支）|
|---|---|
| `kind: brand` | 安装限定名身份 spec 与 root 自有素材；除非同时选择 Layout/Deck，否则结构自由 |
| `kind: style` | 安装限定名方向/方法 spec；Style 自身不得带 roster 或素材，无 Layout/Deck 时页面保持 flat |
| `kind: layout` | 安装限定名结构 spec、SVG roster 与素材；结构优先于 Deck |
| `kind: deck` | 安装限定名应用/身份/结构 spec 与素材；仅在没有 Layout 时安装其 SVG roster |
| 多 kind root | 保留全部限定名 spec，共享素材只映射一次，并只保留有效 Layout-or-Deck roster |
| 选择冲突 | 安装前拒绝同 kind 重复 |

位图统一进入工作区 `images/`，模板 SVG 通过 `../images/` 引用。如果显式输入根目录本来就是目标项目根目录，apply 阶段原地消费：不得复制到自身，也不得再次移动素材。项目 root 可以被其他项目直接复用；把其中一项移入全局库时，spec 正文保持不变，但要从项目限定名路径放到单 kind 库工作区的裸 spec 路径，并完成注册。

### Strategist 确认阶段在不同类型下的行为

安装模板不会让沟通问题消失。Stage 1 把同一份开放式沟通契约与模板选择同时确认，但两者相互独立：沟通目标（受众、意图、结果、核心信息、交付场景与成品后续生命）只来自当前请求、源材料事实、对话约束和项目初始化状态；上下文中已有的模板事实只可影响推荐画布与页数范围，与项目初始化不同的画布是 Stage 1 中可见的决定。Stage 1 完成且所选模板安装后，最终 Stage 2 才读取该状态，并确认完整方案与制作计划。Brand 提供身份约束、结构仍然自由；Style 提供方法和视觉默认值候选并保持 flat；Layout 提供结构能力；Deck 提供描述性的可复用应用语境供对照，但不充当当前项目契约。Style-only 时 Strategist 不读取原型，固定写入 `template_reuse_scope: style` 与 flat 结构；其他情况读取全部有效原型（有 Layout 时用 Layout，否则用 Deck）和当前内容，生成页面/原型计划，并把 `mirror`、`layout` 或 `style` 记录为内部导出值。按 mirror 创建的工作区因此只提供原样复用能力，不会强制使用。

常规模式会把已安装模板锁定的维度预填进第二阶段约束板，并将模板与用户均未设限的维度保持为「不设限」——不再预读风格目录，也不再生成三套 AI 设计方向。快速模式则直接继承模板已锁定的约束，在一轮创作中自由完成其余开放维度的设计。

常规模式确认一段自然语言 `template_application`。快速模式形成同样的决策，但只冻结在当前上下文。用户明确要求优先；否则 agent 根据内容与完整 SVG roster 判断，没有更强理由时默认按参照型使用。参照型、增强型、替换型只是描述性范式，不是固定字段；任何针对单个原型的例外必须写出精确 SVG 文件名。运行时选择不改变模板结构能力：自由设计及仅 Brand/Style 的输出保持 flat；Layout/Deck 输出保留显式 Master/Layout/slot 元数据，除非用户明确要求只参考视觉并舍弃结构。Confirm UI 显示自由设计/使用模板和这段文本，但不显示内部复用/遵循字段。规划语义由 `references/strategist.md` 与 `references/strategist-template.md` 负责；常规模式的编译锁结构由 `templates/schemas/spec_lock.schema.json` 负责，快速模式则直接校验全页 SVG 结构合同。

---

## 六、库与项目的工作区形态

Design Spec 共用同一结构定义，文件名随位置而异：

| 层 | 容器 | Design Spec |
|---|---|---|
| skill 库 | `templates/<kind_dir>/<template_id>/`（内置）或 `templates/local/<kind_dir>/<template_id>/`（个人）说明 kind 和 id | `templates/design_spec.md` |
| 项目 | 一个平铺、多 kind 共用的 `templates/` | `templates/design_spec.<kind>.<id>.md` |

消歧责任归容器，容器给不了的才写进文件名。因此一个项目根同一 kind 至多一份 spec，四种 kind 可以共存，且文件名里的 kind/id 必须分别与前置元数据中的 `kind` 及对应 `<kind>_id` 一致；裸 spec 与限定名 spec 不得在同一目录混用。一个 `templates/` 只保留一份有效 SVG roster：有 Layout 时用 Layout，否则用 Deck；Deck 的其他片段不会因结构被覆盖而丢失。由于结构定义不随层面变化，项目里的 spec 进库不需要补字段、出库也不需要删字段，安装进来的与就地创作的在形态上不可区分。

选择遵循同一条原则：单位是工作区 **root**，不是 kind。一个 root 会贡献它暴露的全部 kind，所以指向一个同时装了 Brand 和 Style 的项目，两者都会生效。按 kind 浏览全局库只是找到 root 的一种方式——`library` 与 `explicit` 记录的是 root 如何被发现，而不是它拥有什么。

内置库与个人库分别在 `templates/` 和 `templates/local/` 下使用 `brands/`、`styles/`、`layouts/` 与 `decks/` 分类。跨项目复用时使用完整的兼容工作区根目录。

---

## 七、不做（与本文叙述框架配套的拒绝列表）

- **不在安装层支持字段级覆盖语法** —— 字段级微调走 Strategist 确认阶段这条已有路径
- **不接受同 kind 重复** —— 安装前先缩小 root 集合；Layout + Deck 按结构优先级解析
- **不引入双名映射表** —— 模板命名按其品牌/场景母语（中文模板用中文名，英文模板用 snake_case），不强制统一
- **不因工作区位置改变原生结构** —— Layout/Deck 在库和项目中都声明 `native_structure_mode: structured`，Brand/Style 均无 SVG 原型
- **不增加 Theme kind** —— Theme 投影 Brand、Deck 或当前项目解析后的身份；Style fallback 不是身份真值
- **不让 Style 自动触发 visual review** —— Review Focus 只补充已启用的审阅阶段
- **不把 Brand + Layout 自动提升成可注册的 Deck** —— 项目内组合可以按同时具备身份/结构能力来路由，但可复用 Deck 仍必须包含应用契约
