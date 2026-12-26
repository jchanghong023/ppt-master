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

### 三条命令安装到 OMP

先装好 Git、OMP 和带 pip 的 [Python 3.10–3.14](https://www.python.org/downloads/)。在任意可写目录打开终端，依次执行下面三条命令：**克隆本仓库 → 安装清单中的全部 Python 依赖 → 复制技能到 OMP 全局目录**。三条命令都在同一目录执行，不用 `cd`。如果系统使用 `python3`，把后两条命令开头的 `python` 换成 `python3`。

```sh
git clone https://github.com/jchanghong023/ppt-master.git
python -m pip install -r ppt-master/requirements.txt
python -c "from pathlib import Path; from shutil import copytree; copytree('ppt-master/skills/ppt-master', Path.home() / '.omp/agent/skills/ppt-master')"
```

重启 OMP，在输入框中输入 `/skill:ppt-master` 即可调用。第三条命令会自动创建缺少的目录，复制的是独立副本，不是链接。如果目标目录已存在，命令会停止，不会覆盖旧版。

如果 macOS 或 Linux 提示 `externally-managed-environment`，先运行 `python3 -m venv .venv` 和 `. .venv/bin/activate`，再执行后两条命令，并从这个终端启动 OMP。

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

**OCR 模式**即使在有视觉能力的模型上也强制使用 `jchocr`。纯文字不需要它；有图片时，先用 `jchocr --help` 确认可用。工具缺失或识别失败就报错，不换引擎。图片只用于提取内容，不复刻外观。程序提供封面、要点、关键数字、趋势图和对比表五种版式，内容放不下就拆页，不缩字号，也不逐页截图审查。

## 来源与许可

原项目由 [何雨果（Hugo He）](https://www.hehugo.com/) 创建。上游代码和署名按 [MIT 许可证](LICENSE) 保留。本仓库是独立派生版本，不是上游官方发布。上游的赞助信息见[赞助名单](skills/ppt-master/SPONSORS_CN.md)。
