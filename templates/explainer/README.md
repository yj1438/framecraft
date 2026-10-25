# {{title}}

工程 ID：`{{video_id}}`。本工程由 FrameCraft 模板生成，正式制作前先补充需求和镜头设计。

## 修改入口

- 制作需求：`videos/{{video_id}}/docs/{{brief_file}}`。
- 工程内的 `script.json`：文稿、旁白参数、留白与画幅；`text` 用于字幕，`say` 仅用于修正朗读。
- 工程内的 `scene.js`、`index.html.in`、`build.py`：场景、布局和构建逻辑。
- 工程内的 `assets/`：字体、声音和素材及其许可。

`timeline.json`、`index.html` 和字幕由构建生成，持久修改应落在上述源输入中。

## 构建与预览

以下命令从 FrameCraft 仓库根目录执行：

```powershell
npm run build -- --video {{video_id}}
npm run preview -- --video {{video_id}}
npm run render -- --video {{video_id}} --quality delivery
npm run package -- --video {{video_id}}
```

启用旁白时首次构建需要在线合成；配音缓存有效或旁白关闭时可以加 `--offline`。修改发音文本后不能复用失效缓存。

## 交付与证据

先将标题、简介和双封面保存到工程 `out/`，再执行 package。最终仅交付 `{{video_id}}.mp4`、`script.txt`、`captions.srt`、`title.txt`、`description.txt`、`cover-4x3.png` 和 `cover-16x9.png`；封面也支持对应的 JPEG/WebP 扩展名。

工程 `qa/` 保存生产及验收证据，`.cache/` 保存渲染中间文件。技术验证、抽帧、完整观看和试听分别记录；package 成功不代表已完成人工审片。

完整规约见仓库根路径 `docs/PROJECTS.md`、`docs/WORKFLOW.md` 和 `docs/QUALITY.md`。
