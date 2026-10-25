# 从需求到交付

所有命令从项目根目录执行，并用 `--video` 指定工程；下文的 `product-intro` 是示例id。文档分层与路径规则见 `AGENTS.md`，实际制作执行入口为 `.agents/skills/framecraft-video/SKILL.md`。

## 开始制作

同时维护公开框架与个人作品时，日常视频在codex/personal对应的工作区继续，通用代码和制作方法在main维护；先用git worktree list确认位置。共享框架保持一致，个人配置和作品分开保留。main向个人分支同步经审查的通用增量后，必须运行npm run framework:check -- --against main确认基线，具体步骤见 `docs/PUBLISHING.md`，不整体合并独立的初始化根提交。

1. 明确主题、受众、核心内容、画幅、时长、声音和发布渠道；单独做方案或局部修改时按用户范围执行。
2. 新片运行 `npm run new -- --video product-intro --title "产品介绍"`；已有视频先读该工程README，继续工作再读 `docs/requirements/todo.md`，不重新创建工程。新片brief自动保存到工程的 `docs/<创建日期>-brief.md`。
3. 按 `docs/TOOLKITS.md` 选择一个整片总控，再按需选择专项工具；`project.json` 显式记录所用工具。工程配置与目录契约见 `docs/PROJECTS.md`。
4. 分镜以观看体验组织：让作品、演示和动作占据主体，安排全景、特写、局部标注与连续转场；比较表或卡片只在需要对照时出现。默认不加项目品牌角标、常驻页眉页脚、页码或进度条，不将每句旁白排成一张同构PPT。标题在需要时进入、讲完退出；技术来源与模拟说明按实际内容呈现。

## 制作与预览

1. 在工程的文稿、场景、模板或源spec中编辑内容，制作文档放工程 `docs/`；不要只改生成的HTML、时间轴或字幕。
2. 先生成/取得旁白并测量实际时长，再排字幕、镜头和动画窗口。已有签名匹配的配音缓存可用 `--offline`；改稿后失效的句子须联网重合成，或提供匹配录音。无旁白工程通过 `narration=false` 和 `scene_duration` 显式定时。
3. `npm run check -- --video product-intro` 会先构建再执行技术检查；`npm run preview -- --video product-intro` 同样先构建、检查，再打开Studio。两者均可在缓存匹配时加 `--offline`，按预览反馈修改并复查。

原生explainer模板支持可变句数和横/竖画幅，只提供可运行的起点。正式制作仍需按主题设计画面。专项片段须明确时间原点与音轨归属，声音和许可要求见 `docs/ASSETS.md`。

## 出片、审片与交付

1. `npm run render -- --video product-intro --quality delivery` 执行构建、检查、渲染、响度处理、全片解码与抽帧，新输出通过技术验证后才替换成片。质量分层与验收依据见 `docs/QUALITY.md`。
2. 按制作skill完成标题、简介和4:3/16:9两张封面，直接保存到out中的固定文件名；生成记录放qa，文件约定见 `docs/PROJECTS.md`。
3. 检查最终MP4抽帧，完整观看与试听的结果作为数据证据分别写入工程 `qa/` 验收记录。技术通过、文件齐备和人工审核分别报告；未实际观看或试听的项目保留待确认状态。制作复盘文档可在下一次迭代时整理到工程 `docs/`，避免渲染后新增制作输入导致生产记录失配。
4. `npm run package -- --video product-intro` 检查生产记录、字幕、文案与双封面，成功后将out整理为7个文件：成片、文稿、字幕、标题、简介与两张封面。哈希记录保存在 `qa/delivery.json`；不生成ZIP。缺失或失效时先修复，再整理交付。

交付时只提供out中的7个文件并说明未完成的验收项。可编辑源码与技术证据仍保留在工程，素材历史由Git保留；独立复现需要本仓库及固定依赖。渲染raw/pending文件在工程 `.cache/render/`，不会出现在out。

## 后续修改

- 改文稿或声音：更新输入并重建，配音失效时去掉 `--offline`，再检查、渲染和打包。
- 改场景或制作链：检查受影响工程并实际出片；共享代码变更按 `docs/QUALITY.md` 跑回归与临时工程smoke。
- 只改标题、简介或封面：直接更新out中的对应文件，重新运行package即可；前提是成片的生产记录仍然有效。
- 工程输入、文档位置或生产代码变化导致旧生产记录失配：按检查结果重新验证/渲染，不能手改旧哈希绕过门禁。

省略 `--video` 时使用根 `framecraft.json` 的默认工程；例如 `npm run render -- --offline`。预览仅按当前任务需要启动或停止，不自动操作其他工程。上传、公开发布及对外发送按用户授权执行。
