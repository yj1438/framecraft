# 六个三方项目：入口、状态与许可

全部以toolkits中的真实Git submodule指针注册，按需初始化后直接读取与调用。基础HyperFrames运行包由npm提供，不要求提前初始化源码子模块。注册表 `toolkits/registry.json` 提供入口位置和能力状态；实际固定版本以主仓库 gitlink 为准。

| 子模块 | 入口 | 许可 | 当前生产状态 |
|---|---|---|---|
| hyperframes | `toolkits/hyperframes/skills/hyperframes/SKILL.md` | Apache-2.0（`toolkits/hyperframes/LICENSE`；运行包在 node_modules/hyperframes） | 整片编排与渲染已验证；运行 CLI 使用根 npm 包 |
| huashu-art-motion | `toolkits/huashu-art-motion/SKILL.md` | MIT（`toolkits/huashu-art-motion/LICENSE`） | y3_whiteboard 曾接入缓存小样验证（样片已移除） |
| lemo-opuscar | `toolkits/lemo-opuscar/plugin/skills/lemo-opuscar/SKILL.md` | MIT（保留子模块LICENSE及内部模板的额外版权声明） | 尚未验证完整新片 |
| animate | `toolkits/animate/plugins/animate/skills/animate/SKILL.md` | MIT（保留子模块LICENSE及内部模板的额外版权声明） | 尚未验证完整新片 |
| opus-video-skills | `toolkits/opus-video-skills/skills/painted-animation/SKILL.md`、`toolkits/opus-video-skills/skills/kinetic-reel/SKILL.md` | MIT（保留子模块LICENSE及内部模板的额外版权声明） | 两条专用路线，尚未验证完整新片 |
| xilo-opus-video | `toolkits/xilo-opus-video/skills/xilo-opus-video/SKILL.md` | MIT（保留子模块LICENSE及内部模板的额外版权声明） | 策划与路由可参考，尚未验证完整新片 |

## 选型依据

现有选型依据：

- **按用途选择**：长期多场景生产的统一底座用 HyperFrames；单片艺术短片可用 Lemo；中文图解/白板片段用花叔；先审后做的分镜动画用 Animate；水彩/作品集等窄风格用 Opus 双技能；三方向策划探索用 Xilo。
- **推荐组合**：HyperFrames＋花叔片段（已出片验证）；HF＋Xilo 策划；HF＋Lemo 导演/风格。绝不为同一任务同时激活六套总控。
- **配合方式是媒体级的**：花叔先产出局部 MP4，再由 HyperFrames 编排进总时间线——不是两个工具的原生插件集成，也不是整片都由专项引擎生成。
- **可编辑性三档**：原生 DOM 图层强；Canvas/iframe 保留场景级编辑；烘焙 MP4 无法还原内部文字与人物为图层。频繁变化的字与数据必须留在原生图层。
- **边界**：开源本地渲染不要求 HeyGen 账号或生图云服务；check 是真门禁但覆盖不了 Canvas 内部语义与艺术质量。花叔组合的验证来自早期样片，不随公开仓库提供；新路线仍需在自己的工程实际验证，未做六路线同题盲评。

## 使用规则

项目 skill 按需求读取选中工具的入口，不把六套规则同时注入一个制作任务。根 `.ignore` 默认排除子模块内部；需要检索时显式使用如 `rg --no-ignore "关键词" toolkits/huashu-art-motion/references`。

查看选择与版本：`npm run list`、`npm run toolkits`。每支片的 project.json 声明 toolkits，渲染会将实际 HEAD、工作树状态、输入哈希和依赖锁哈希写入 qa/production.json。

## 更新流程

```powershell
git -C toolkits/huashu-art-motion fetch origin
git -C toolkits/huashu-art-motion checkout <明确选定的提交>
npm run doctor
npm run render -- --video <受影响的本地工程> --offline
git add toolkits/huashu-art-motion
```

先检查子模块是否有修改，更新后读变更并验证相关工程，再提交主仓库指针。不要静默批量更新到最新；上游 HEAD 更新也不会自动升级 package-lock 中的 HyperFrames CLI，二者应协调验证。lemo-opuscar自上游2.0.0起文档改为CC BY-NC 4.0（代码仍为MIT），当前固定版本早于该变更，跨过它更新前先核对LICENSE并记录。浅/部分克隆可能需要联网补对象；本项目不承诺六套完整上游历史均离线可用。

自有适配保留在 src 或视频工程中，不改三方源码来隐藏失败。需要上游补丁时明确使用 fork/分支并记录来源。

## 许可与素材边界

- 本地字体：字体作者，SIL OFL 1.1；工程/模板 assets 内的 OFL.txt 和 FONT-LICENSES.md，引擎字体也保留原声明。
- Python/Node 依赖：各自许可证，见锁定依赖分发文件。
- 各视频配乐均由程序合成，旁白使用 edge-tts。
- 代码许可不自动覆盖上游角色、示例影片、歌曲等素材；新增素材记录来源和使用条件。
- 本库自有代码和文档采用MIT，见根LICENSE；第三方组件与字体沿用原许可，见根THIRD_PARTY_NOTICES.md。

HyperFrames源码子模块的当前固定提交有64个compiled.html测试夹具的原始blob与LFS属性不一致。只有需要该源码时才初始化；如遇LFS smudge失败，可在该次初始化设置GIT_LFS_SKIP_SMUDGE=1，再运行npm run setup应用限定提交的本地兼容规则。规则不改tracked源码或全局Git配置，不影响npm运行包。
