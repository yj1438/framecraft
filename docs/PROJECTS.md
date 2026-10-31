# 视频工程契约

工程路径为 `videos/<slug>/`。slug 使用小写字母、数字和连字符，禁止路径穿越、Windows 保留名称或覆盖已有工程。

`project.json` 的 schema_version 当前为1：

```json
{
  "schema_version": 1,
  "id": "product-intro",
  "title": "产品介绍",
  "renderer": "hyperframes",
  "toolkits": ["hyperframes"],
  "profile": {"width": 1280, "height": 720, "fps": 24},
  "build_hook": "build.py",
  "entry": "index.html",
  "outputs": {"video": "out/product-intro.mp4", "captions": "out/captions.srt"}
}
```

| 文件/目录 | 性质 |
|---|---|
| `README.md` | 工程入口说明 |
| `docs/` | 制作文档：创建日期+小写英文命名（如 `2026-10-25-brief.md`）；常见有 brief/plan/design/storyboard/review |
| `script.json` | 文稿、声音参数、留白；与 project profile 保持一致 |
| `build.py`、场景代码、HTML模板、手写spec | 可编辑实现 |
| `assets/` | 工程自带字体、录音、音轨、专项片段及来源许可 |
| `timeline.json`、`index.html`、`*.generated.json` | 可再生成，不作为主要编辑入口 |
| `out/` | 只放7个直接交付文件：MP4、script.txt、captions.srt、title.txt、description.txt、4:3与16:9封面 |
| `qa/` | check、元数据、解码、抽帧、响度、production.json |
| `.cache/` | raw/pending视频等中间文件，不参与交付 |

本节工程文件名相对于当前视频工程。`npm run new` 生成包含工程标题、ID、修改入口与根目录执行命令的README，并将brief落位为工程 `docs/<创建日期>-brief.md`。最终文件名及验收标准见 `.agents/skills/framecraft-video/SKILL.md`；`package` 保留命令名，行为是验证并整理交付文件，不生成ZIP。

标题、简介和双封面直接维护在out，不设publishing目录或current.json，不在别处另存一份最终素材。历史版本由Git保留；提示词、工具、来源及必要的生成原图记录在qa，常用记录文件为可选的 `qa/publication.json`。

`title.txt`、`description.txt` 必须为非空UTF-8文本，默认最多20/100个Unicode字符（含空格、数字、标点；忽略文件首尾空白）。用户明确要求其他字数时，可在 `qa/publication.json` 写入 `{"limits":{"title":30,"introduction":150}}`。

完整发布素材还包括标签（关键字），默认1至8个、每个不超过5个Unicode字符（英文、数字、标点、空格均逐字符计数）。保存到 `qa/publication.json` 的 `tags` 字符串数组，例如 `{"tags":["技术分享","动画制作"]}`，与已有生成记录字段共存；不在out新增文件。agent负责检查相关性、去重、数量和每项长度，并在交付时给出可复制标签；现有package不校验此字段。旧工程不因缺tags而被package拒绝，后续补做发布素材时再按规范补齐；只改标签无需重渲染。

`package` 直接检查out中的文案与两张PNG/JPEG/WebP封面；每个比例必须且只能有一个文件，文件名为cover-4x3或cover-16x9加实际扩展名，真实尺寸须精确符合比例。成功后由script.json导出script.txt，并在 `qa/delivery.json` 记录7个文件的SHA-256和文案字符数；不复制另一套发布文件。只改标题、简介或封面后重新运行package即可，前提是生产记录仍有效。字幕哈希单独记录，渲染后改动字幕会拒绝交付。out中若仍有raw、ZIP或其他多余文件，会明确报错。

script.json的lines必须是非空列表，兼容字符串与结构化句子，例如：

```json
["普通句子。", {"text":"一行命令。","say":"一航命令。"}, {"text":"默认读原文。"}]
```

对象必须提供非空字符串text，say可省略；提供say时必须是非空字符串，不接受null或空白。字幕、timeline与script.txt使用text，只有TTS与配音缓存签名使用实际say文本。say省略时沿用text，与旧字符串输入兼容。显式say不变时修改text可以复用MP3；修改say或未覆盖时修改text会使声音缓存失效，离线模式须拒绝旧缓存。显示文字变化仍须重建字幕和成片。

build hook 是受信任的本地 Python 文件，接受 `--offline`，在工程目录运行，并继承项目 src/Python 环境。它必须生成 timeline.json、entry、所需媒体和字幕；时间轴包含 duration、fps、cues，每条 cue 包含 text/start/end。

路径字段必须位于工程内，不能逃逸到其他工程。共享 HTML 资源若需要引用仓库内部其他位置，检查阶段仍会限制在仓库内；交付前应使素材随工程保存。
