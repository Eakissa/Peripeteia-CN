# Peripeteia 简体中文补丁

适用于 **Windows Steam Build 22841583** 的玩家简体中文补丁。启用后，可以直接从 Steam 启动汉化版。

[下载 v0.4.0 补丁 ZIP](https://github.com/Eakissa/Peripeteia-CN/releases/download/v0.4.0/Peripeteia-CN-Patch-v0.4.0.zip) · [版本说明](https://github.com/Eakissa/Peripeteia-CN/releases/tag/v0.4.0)

## 安装

1. 退出游戏。在 Steam 库右键点击 Peripeteia，选择 **管理 → 浏览本地文件**。
2. 把发布包内的文件和文件夹都解压到 `Peripeteia.exe` 旁边。解压后，`install.cmd` 应与游戏程序放在同一层。
3. 双击 `install.cmd`，选择 **1. 启用汉化**。出现“汉化已启用”后，从 Steam 正常启动游戏。

发布包内置 Windows x64 版 Python 运行时。直接使用仓库源码时，需要本机已安装 Python 3.9 或更新版本。

## 恢复原版和更新补丁

1. 退出游戏，双击同一个 `install.cmd`，选择 **2. 取消汉化**。出现“汉化已取消”后，从 Steam 启动即是原版。
2. 同一 Steam Build 上升级汉化包时，先用旧包取消汉化，再解压新包并选择 **1. 启用汉化**。
3. 如果 Steam 已更新且旧补丁提示版本或文件校验不符，在 Steam 的 **属性 → 已安装文件 → 验证游戏文件的完整性** 恢复官方文件，随后使用支持新 Build 的补丁。

启用期间请保留 `.peripeteia-cn`，里面存放原版备份与切换记录。切换中断后，可重新打开 CMD，选择 **2. 取消汉化** 恢复。安装器只处理清单中的游戏资源。

## v0.4.0 更新内容

- 逐段对照原文和对话分支，重译 **258 段长对话**。以去掉首尾空白后达到 180 个字符为排查门槛，其中一处界面滚动占位文保留原样。另外校订了相关短选项和地名用法。
- 沿用上一轮精校的 190 条任务提示、互动标签、义体说明、剧情文档及教学对话。仍有部分短对白、任务与物品文字沿用早期译稿。
- 共复查 195 组含字贴图，目前汉化 **93 组、107 条纹理资源**，涵盖终端、地图、标识、告示、海报和涂鸦。难辨认的小字和部分品牌、装饰保留原图。
- 保留列车闲谈、俱乐部闲谈及匿名论坛的 **351 行**中文随机文字语料。

对话回填、中文字体覆盖和 CMD 启用与恢复已离线校验。游戏内显示待玩家实测。

## 汉化贴图展示

下图直接提取自补丁中的贴图资源。

| 反应堆控制室终端 | 休闲区二层导览 |
| --- | --- |
| ![反应堆控制室终端](docs/previews/reactor-terminal.png) | ![休闲区二层导览](docs/previews/belgrade-map.png) |
| **宵禁告示** | **演出海报** |
| ![宵禁告示](docs/previews/curfew-sign.png) | ![演出海报](docs/previews/concert-poster.png) |

## 贡献者

- **Eakissa** 负责项目维护、版本发布和汉化方向。
- **[OpenAI Codex](https://github.com/codex)（AI 协助）** 参与翻译初稿、按对话语境校订、贴图文字本地化、安装工具及离线校验。

## 字体

嵌入的中文字体来自 Noto Sans SC，按随包的 `OFL.txt` 分发。Python 运行时按其目录中的 `LICENSE.txt` 分发。
