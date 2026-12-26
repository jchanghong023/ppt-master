# PPT Master 精简版

这是 [Hugo He 的 PPT Master](https://github.com/hugohe3/ppt-master) 的派生版本。它只有一个技能：`ppt-master`。把 Markdown、Word、PDF、Excel、已有 PPTX 或图片交给能读写文件、执行命令的 AI 工具，生成一份**新的、可编辑的 PowerPoint**。它不是独立应用，只有聊天功能的网页不能直接导出文件。

本版基于上游 v8.2.0。直接要求生成 PPT 时，默认使用快速模式；需要先审阅提纲、指定设计约束或确认模板时，请用引导模式。两种模式都会先生成草稿，通过检查后再发布。安装了 LibreOffice 时还会渲染预览；未安装则跳过这项检查。

## 旧版实测：5 页可编辑 PPT，8.3 秒 vs 57.0 秒

在基于 v7.3.0 的精简版中，同一份 5 页月报，OCR 模式比快速模式少用 48.7 秒，耗时降低 85.5%。OCR 模式下，模型只整理标题、要点和数据，排版由程序完成。新版快速模式已重写，以下数据不代表新版速度。

| 模式 | 从启动到保存 `.pptx`（含模型时间） |
| --- | ---: |
| OCR 模式 | **8.3 秒** |
| 快速模式 | 57.0 秒 |

在同一台 Windows 电脑上，用 OMP 指定 `jch/free`，两次实际使用的后端都是 `opencode-go/beam-contributor`。输入是同一份纯文字材料，不含图片识别时间。两份成品均为 5 页，已核对折线图和表格的数据一致，并且都保留原生编辑能力。

这是各跑一次的结果。快速模式在本次运行中有 SVG 校验和导出返工，也未完整读取全部执行参考；**6.9:1 是这次的耗时比，不是固定加速倍数。**

## 相比上游，精简了什么

| 改动 | 现在怎么用 |
| --- | --- |
| **只手动调用技能** | 在 Claude Code 和 Codex 中关闭自动调用，技能指令不会默认载入模型上下文。需要时由你明确调用。 |
| **移除制作模板** | 不再生成可复用的模板工作区。快速和引导模式仍能使用已有的兼容模板，也可以参考现有 PPT 的版式。 |
| **移除原样编辑已有 PPTX** | 仍可读取旧 PPTX，按内容生成新文件；也可保留原文、页数、页序重新美化，但不会修改原文件或保留原页的对象结构。 |
| **移除音效、旁白和视频交付** | 动画和转场只保留视觉效果，不再附带音效。保留文字讲稿（PowerPoint 演讲者备注）和自动放映，不生成语音旁白、字幕或 MP4。 |
| **新增手动 OCR 模式** | 为慢模型和纯文本模型提供固定排版。图片一律交给本机 `jchocr`；模型只整理内容，程序生成可编辑的文字、图表和表格。 |

## 快速开始

### Windows 一键安装或更新到 OMP

只需预装 [Git](https://git-scm.com/download/win) 和 [OMP](https://omp.sh/)。打开 Windows PowerShell 5 或 PowerShell 7，在任意目录运行下面这一行。**更新会直接覆盖全局同名技能，包括目录内的本地修改。**

```powershell
iex (irm -UseBasicParsing https://raw.githubusercontent.com/jchanghong023/ppt-master/005750fa7b7a94dabdfc3a8f51bbbd82e1ccc633/install.ps1).TrimStart([char]0xFEFF)
```

这条命令使用固定版本的[安装脚本](https://github.com/jchanghong023/ppt-master/blob/005750fa7b7a94dabdfc3a8f51bbbd82e1ccc633/install.ps1)，每次都从 `main` 获取最新版技能。脚本先检查 Git 和 OMP，缺少时提示安装并停止。检查通过后自动安装独立的 Python 和依赖清单中的全部包，不修改系统 Python 或 PATH。默认安装到 `~/.omp/agent/skills/ppt-master/`。新版通过检查后才替换旧版。

安装完成后，在存放资料的目录重新启动 OMP，输入：

```text
/skill:ppt-master 把 report.pdf 做成一份可编辑的 PPT。
```

### 使用其他 AI 工具

如果只想下载源码，可以打开[本仓库](https://github.com/jchanghong023/ppt-master)，点 **Code → Download ZIP**。解压后在能看到 `requirements.txt` 的目录中运行 `python -m pip install -r requirements.txt`。

用 Claude Code、Codex 等能读写工作目录、执行命令的 AI 工具打开**源码根目录**。把 `report.pdf` 放进该目录（或换成你的资料路径），在对话里输入：

```text
请读取 skills/ppt-master/SKILL.md 并按它执行：用快速模式把 report.pdf 做成一份可编辑的 PPT。
```

从源码目录使用不需要再安装插件。生成完成后，AI 会告诉你 `.pptx` 的保存位置。

如果想在其他目录直接调用，把整个 `skills/ppt-master/` 复制到对应位置，确保 `SKILL.md` 直接位于复制后的目录里，然后新开会话：

| AI 工具 | 技能目录 | 手动调用 |
| --- | --- | --- |
| Codex | `~/.agents/skills/ppt-master/` | `$ppt-master` |
| Claude Code | `~/.claude/skills/ppt-master/` | `/ppt-master` |

Windows 中的 `~` 是你的用户主目录（`%USERPROFILE%`）。

## 选哪个模式

| 你的需求 | 告诉 AI |
| --- | --- |
| 正式汇报，要先确认设计或选用已有模板 | 「用引导模式生成，先确认设计和模板」 |
| 跳过设计确认，但仍要逐页设计 | 「生成 PPT」或「用快速模式生成」 |
| 模型慢或不能看图，想尽快做出内部汇报 | 「用 OCR 模式生成」 |
| 把幻灯片截图按原布局还原成可编辑 PPT | 「把图片还原成 PPT」；需要能看图的模型，与 OCR 模式不同 |

**OCR 模式**提供 20 种页面类型，在一次内容规划中自动选择版式和整套配色。默认红白，技术架构分享可用蓝白，代码和问题复盘可用灰白。支持可编辑的流程图、层次架构、时间轴、指标对比、问题分析，以及 Tcl、Verilog、Shell 代码高亮和命令参数讲解。长表格自动分页并重复表头。无需逐页确认或截图审查。

有图片时，即使模型能看图，也统一使用本机 `jchocr`；工具缺失或识别失败就报错，不换引擎。纯文字不需要它。可把指定的电路图、波形图、工具截图按原比例放在左侧或上方，旁边配可编辑说明。原图仍是图片，不复刻整张幻灯片。

例如：「用 OCR 模式做一次 DFT 技术分享，保留波形原图，用流程图说明 Scan 插入步骤，用表格列出各 IP 覆盖率，保留原始小数位。」

## 来源与许可

原项目由 [何雨果（Hugo He）](https://www.hehugo.com/) 创建。上游代码和署名按 [MIT 许可证](LICENSE) 保留。本仓库是独立派生版本，不是上游官方发布。上游的赞助信息见[赞助名单](skills/ppt-master/SPONSORS_CN.md)。
