# FrameCraft（帧匠）

代码驱动的短视频制作项目：用文稿、可编辑场景、中文旁白和独立音轨组织镜头，通过本地 HyperFrames 渲染，最终交付视频、文稿、字幕、标题、简介和双比例封面。

生产代码和 CLI 可直接运行；项目 skill 用于协助 agent 完成需求理解、分镜和制作。生图等能力来自使用者的 agent 环境，不随仓库提供。当前基础渲染与交付链已在 Windows 验证，其他系统尚未完成实际出片验证。

## 安装

系统需要 Git、Node.js 22+、uv、Python 3.12、FFmpeg/ffprobe。

```powershell
git clone --branch main https://github.com/yj1438/framecraft.git
cd framecraft
npm ci
uv sync --frozen
npm run setup
npm run doctor
npm test
```

setup 安装本仓库专用的 Playwright 浏览器，不要求预先创建视频。基础 HyperFrames 渲染使用锁定的 npm 包，无需初始化上游源码子模块。安装依赖与浏览器需要网络。

浏览器下载进度由锁定的 Python Playwright 输出；长时间停滞时取消并重试 `npm run setup`，不要改用 npx 安装另一版本。安装目标与排查方法见 [环境说明](docs/ENVIRONMENT.md)。

## 第一个本地示例

```powershell
npm run new -- --video demo --title "第一个视频" --no-narration
npm run render -- --video demo --offline --quality delivery
npm run preview -- --video demo --offline
```

示例从 templates/explainer 创建，使用程序配乐和本地字体，无需在线配音。它是可运行的文字解说起点，正式镜头和内容由你设计。新建工程自带 README 修改说明，默认放在本地 videos 目录，该目录不进入公开 Git 历史。

带旁白时不加 --no-narration，首次构建通过 edge-tts 联网合成；匹配的配音缓存可离线重用。改稿后失效缓存会拒绝离线出片。

完整交付前，将标题、简介和两张封面直接保存到工程 out，再执行：

```powershell
npm run package -- --video demo
```

out 只放七个文件：

```text
demo.mp4
script.txt
captions.srt
title.txt
description.txt
cover-4x3.png
cover-16x9.png
```

封面也支持实际为 JPEG/WebP 的对应扩展名，每个比例只能有一个文件。生成记录与检查证据放 qa，raw/pending 放工程 .cache，不生成 ZIP，也不另设 publishing 目录。默认标题上限20字符、简介100字符；完整约定见 [工程契约](docs/PROJECTS.md)。

## 命令与工具

new/list/doctor/build/check/render/verify/preview/package/toolkits 从根目录执行；视频相关阶段使用 --video。framecraft.json 的 default_video 默认为 null，不绑定作者的个人工程。

六个上游工具用 Git submodule 固定版本，按需要初始化所选项目，例如：

```powershell
git submodule update --init toolkits/huashu-art-motion
```

不要同时套用六套整片流程。HyperFrames npm 渲染链已验证，花叔组合有历史验证基础，另外四套尚未验证完整生产。源代码子模块的初始化、已知 LFS 问题、许可与更新方式见 [工具说明](docs/TOOLKITS.md)。

## 结构与文档

- src/framecraft：自有生产能力。
- scripts、tests：命令入口与回归、实际出片 smoke。
- templates：可复制的最小模板和许可明确的字体。
- .agents/skills：agent 制作入口，不依赖全局安装六套 skill。
- toolkits：注册表与六个上游 gitlink。
- videos：本地个人视频工程，默认不公开。
- docs：技术约定、公共需求记录与可复现验证证据。

入口：[AGENTS](AGENTS.md) · [工作流](docs/WORKFLOW.md) · [架构](docs/ARCHITECTURE.md) · [环境](docs/ENVIRONMENT.md) · [素材](docs/ASSETS.md) · [质量](docs/QUALITY.md) · [公开分支约定](docs/PUBLISHING.md)。

本项目代码与文档采用 [MIT](LICENSE)。字体和上游项目沿用各自许可，见 [第三方声明](THIRD_PARTY_NOTICES.md)。个人作品、原始对话与作者的旧生产历史不属于公开分支。
