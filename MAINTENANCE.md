# Peripeteia 汉化补丁维护

安装器与 Unity 资源制作分开。安装器读取 `game-patch.zip` 中的 Build、原版 SHA-256、重建后 SHA-256 和各文件的差分操作。改译文或贴图时，重做对应 Build 的差分包即可。启用时只替换清单里的游戏资源，取消时从本机备份恢复。

## 本机制作资料

当前制作工作目录为 `D:\0AGENT\stuff\tmp\peripeteia-localize`。

- `translation.zh.json` 是既有译文，`refined.zh.json` 是任务、教学等内容的校订，`dialogue-v04-review.zh.json` 是长对话校订，后者优先。回填按完整原文匹配。
- `dialogue-review/long-dialogue-source.json` 给每段待校原文保留对话资源及节点位置；`long-*.tsv` 保存逐段译文，`branch-options.tsv` 按节点记录相关短分支，`place-names.tsv` 保存相关译名修订。编辑后用 `dialogue-review/build_review.py` 导出，它会验证条目覆盖、控制标记和换行。
- `dialogue-review/filemon-v041.tsv` 按费莱蒙对话资源的节点记录这条支线的修订。`dialogue-review/build_hotfix.py` 构建 v0.4.1，按原文和索引双重核验动态 HUD 文本片段，并验证中文备用字体使用独立材质。Steam 更新后需重新定位这些运行时文本。
- `dialogue-review/early-review/` 按对话资源编号存放前期分支译文。`dialogue-review/build_early_release.py` 构建 v0.5.0，按资源、节点、选项及原文核对回填，同步检查已缓存进场景的对白。新 Build 需复核对话名、原文和分支位置。
- `markov.zh.json` 维护三套随机语料。改动后检查分词和行结构，并用新语料重新生成中文字形。
- `texture-survey/贴图文字清单.csv` 记录纹理位置。布局在 `wave1/layouts.py` 与 `refinement/render_extra.py`。底图从本机原版提取。
- v0.5.0 使用 `dialogue-review/build_release.py` 重新编译游戏文本、字体和差分包，并核对保留的贴图资源。需要调整贴图时，先在隔离副本用 `refinement/assemble.py` 更新贴图工作文件，再重新构建。原版提取资料、Unity 类型树和构建依赖保存在本机工作目录。

## v0.6.0 基线

Windows Steam Build 27509147。对照 Steam 当前 depot 清单核对全部 66 个游戏文件，再从当前资源生成差分。在本机工作目录 `b27509147` 中运行 `rebase.py`，再用 `check.py` 回读资源，用 `test_release.py pack` 打包并用 `test_release.py test` 在独立副本测试。重新提取 IL2CPP 类型树和场景字段后，按原始字符串唯一匹配运行时条目，按纹理名和实际图像复核贴图。字体回退资产与材质按当前版本重新定位。原有安装器继续读取第 1 版差分格式。

验证时对照 29 个输入文件的 SHA-256，重建 20 个目标文件。安装和还原测试覆盖 66 个游戏文件，包含版本不匹配、文件内容不匹配和旧版安装记录。正式发布前核对包内清单、发布标签及下载文件的哈希。

## Steam 更新后的处理

1. 从当前 Steam Build 的干净安装读取资源，保存原版哈希。
2. 重新提取对象位置和类型树。按文本的原文和上下文迁移既有译文。旧对象编号、地址、字符偏移和布局坐标都要重新核对。
3. 复查新增、删除和改写的对话、任务及纹理。贴图按来源、内容和版式匹配，动画帧和发光贴图一并检查。保留需要人工确认的冲突记录。
4. 在隔离副本生成新版资源与差分，更新包内 Build 和内容版本。跑一遍启用和取消，并用错误版本试一次拒绝写入。核对存档目录及游戏可执行文件的处理范围。用新版 ZIP 和新版发行标签发布。

当前版的安装器只处理第 1 版差分格式。保留游戏目录中的 `.peripeteia-cn`，使旧包的取消操作可以独立于新包的安装数据运行。同一 Build 换包时先取消现有汉化。Steam 已升级时用 Steam 验证完整性，再用新 Build 的包。
