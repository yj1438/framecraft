# 上游skill子模块更新

2026-12-15核对六个上游子模块。animate与xilo-opus-video已是上游最新；hyperframes与lemo-opuscar本次保持原固定提交，原因见下。

| 子模块 | 原固定提交 | 新固定提交 | 选定依据 |
|---|---|---|---|
| huashu-art-motion | 8a0d7d7（2026-10-17） | v1.3.2 / ca7faa6（2026-12-11） | 上游发布标签，同时是主干顶端；13个提交 |
| opus-video-skills | 59744a6（2026-09-26） | dafed5b（2026-11-16） | 上游没有发布标签，取主干顶端；5个提交 |

两者的LICENSE文件与原固定版本逐字节相同，均为MIT。huashu的变更涉及引擎的clip.html、render.js、post.js和transitions.js，并新增painted_room参考片；opus修正kinetic-reel的描述YAML与painted-animation的淡入参数，新增一个示例及其媒体文件。

## 验证

在已初始化子模块的个人工作区完成：npm run toolkits显示新提交且无修改；doctor对花叔引擎资源的检查通过；用新引擎按自带示例spec实渲y3_whiteboard片段，1920×1080、30fps、300帧、10.000秒，完整解码通过，抽帧可见手绘图标、要点、铅笔手势与结尾高亮；37项回归与临时竖屏工程七文件出片通过。

这是片段级验证，不代表用新引擎完成过整片。默认模板与现有工程只声明hyperframes，npm运行包未变，已有工程的生产记录不受影响。

## 本次未更新

- hyperframes：运行包固定为npm的0.8.170。源码固定提交834e90a的skills/hyperframes目录与标签v0.8.170是同一个树对象，二者本就一致。上游已到v0.10.46，skill目录由31个文件增至87个；跟进需要同时升级运行包并重验全部工程，另行决定。
- lemo-opuscar：上游自2.0.0（2026-11-12）起改为分层许可。全部Markdown文档（含skill本身）为CC BY-NC 4.0，代码仍为MIT，示例影片为CC BY 4.0；另说明允许阅读、参照、改编文档来制作影片（含商业影片），其余商业使用需要商业许可。当前固定提交早于2.0.0，保持MIT。是否接受新许可待决定。
