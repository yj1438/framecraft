# FrameCraft 生产入口

在本库先读根 `README.md`，按任务读 `docs/WORKFLOW.md`、`docs/PROJECTS.md`、`docs/TOOLKITS.md`。仓库文件引用从项目根目录解析，规则以 `AGENTS.md` 为准。

## 文档与产物约定

仓库文档按 `AGENTS.md` 分三层。视频制作文档放在 `videos/<id>/docs/`，工程根README是入口。发布文案与双封面直接维护out中的最终文件，不设publishing目录；out只保留7个用户文件，raw/pending在工程 `.cache/`，证据在qa；package不生成ZIP。交付标准见 `.agents/skills/framecraft-video/SKILL.md`，文件约定见 `docs/PROJECTS.md`。

## 工具选择

六个真实Git submodule指针位于toolkits，按需初始化；基础渲染的HyperFrames CLI来自npm，不依赖源码检出。入口在 toolkits/registry.json。直接读取选定工具的 skill，不复制整份规则到主 skill，也不全局安装。HyperFrames/花叔组合已经验证；另外四个项目尚未完成整片验证。各视频 project.json 列出所用工具，production.json 记录实际版本。

## 命令

从根执行 npm run new/list/doctor/build/check/render/verify/preview/package/toolkits。生产阶段用 --video 指定工程，默认在 framecraft.json 中配置。

新片：npm run new -- --video product-intro --title "产品介绍"，可加 --portrait 或 --no-narration。它创建可运行的原生解说模板，文稿句数可变；正式画面仍需设计。


修改输入或实现，不只改生成的 index/timeline/SRT。先按真实旁白定时，再安排局部片段；主控统一音轨。Windows 浏览器用本项目 headless shell，保持字体及许可随工程。

## 验证

结构/制作链变化运行 npm test，并按影响跑实际出片。scripts/production_smoke.py 在临时工程验证四句竖屏，不覆盖现有视频。check 必须 ok=true、browserSkipped=false；核对最终音轨、画幅、时长、解码和抽帧。完整观看与试听另记。

## 公开项目边界

本地视频通过new创建，videos默认不公开；初始没有默认视频，制作阶段显式传--video。setup和无--video的doctor可在空项目库执行。不要引入作者个人工程、原始会话或旧生产历史，发布范围见 `docs/PUBLISHING.md`。
