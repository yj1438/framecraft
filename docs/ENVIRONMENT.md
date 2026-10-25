# 环境与依赖

系统前提：Git、Node.js 22+、uv、Python 3.12、FFmpeg/ffprobe。当前实际验证平台为Windows；不要将源代码中的平台分支视为其他系统已通过出片验证。

```powershell
npm ci
uv sync --frozen
npm run setup
npm run doctor
```

setup与不带--video的doctor不依赖任何视频工程。doctor --video可额外检查所选工程的专项工具。基础HyperFrames渲染使用package-lock锁定的npm运行包，上游源码子模块不是基础安装前提。

setup通过锁定的Python Playwright安装Chromium和headless shell，安装前会提示下载目标，子进程进度直接输出，结束后执行doctor。下载需要网络；长时间无进度时可以取消并重新运行npm run setup。不改用npx playwright或直接安装到用户全局浏览器缓存，否则版本或路径可能与本项目不一致。提示不代表下载已经成功，只有最终环境检查通过才表示setup完成。

| 依赖 | 管理方式 |
|---|---|
| HyperFrames CLI 0.8.170 | package-lock.json，根node_modules |
| edge-tts 7.3.1、NumPy 2.4.4、Playwright 1.58.0 | uv.lock，根.venv |
| Chromium及headless shell | setup安装到根.cache/ms-playwright |
| 六个工具的源码/skill | 按所选路线初始化toolkits子模块，版本以gitlink为准 |
| Node、uv、Python解释器、FFmpeg | 使用者系统前提 |

安装需要网络；已有匹配旁白和本地素材的工程可以离线重渲染。关闭旁白的模板可用于不依赖在线TTS的初次验证。在线TTS服务可能超时或拒绝请求，修改文稿必须取得匹配的新配音，不能沿用旧声音配新字幕。

Windows普通Chromium的CLI版本探测可能超时，本项目使用同一Playwright分发中的headless shell。

按需初始化源码子模块见 `docs/TOOLKITS.md`。不建立另一套toolkits源码缓存、不全局安装六个skill、不修改全局Git配置。
