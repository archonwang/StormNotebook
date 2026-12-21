# 从源码跑起来

当前源码包和仓库里的 Windows x64 依赖已经配齐。完整解压到可写目录，双击「启动风暴小本本.cmd」即可离线运行。也可在根目录执行 `.\runtime\python.exe -E -s -B -X utf8 app.py` 直接运行本地代码。原 v1.2.2 源码包仍需自行构建，玩家可以下载 [Windows 免安装版](https://github.com/worcher/StormNotebook/releases/latest)。

修改 Python 或网页文件后重启或刷新即可。要检查随包依赖和空库启动，在根目录运行 `.\runtime\python.exe -E -s -B -X utf8 tools/smoke.py --bundled`。

## 重新构建运行组件

在 Windows x64 上准备 Python 3.13 x64（带 Tk 和 pip）、.NET 10 SDK 和 Windows 自带的 .NET Framework 4.x 编译器。打开 PowerShell，切到源码根目录。

```powershell
.\tools\build.ps1
.\启动风暴小本本.cmd
```

脚本通过 pip 装 requirements.txt 里的四个固定版本，通过 NuGet 恢复解析库。Chat.cs 和 Lobby.cs 分别编成两个命令行工具，Overlay.cs 编成本机浮窗。没有 py 启动器时，脚本会找 PATH 里的 python.exe，下面命令里的 `py -3.13` 也改成 `python` 就好。构建完成后，跑下面的命令检查首次设置、旧库合并、聊天、局中简报、直播隐私和更新流程。

```powershell
py -3.13 -B tools/smoke.py
py -3.13 -B tools/test_migration.py
py -3.13 -B tools/test_updates.py
py -3.13 -B tools/test_situation.py
py -3.13 -B tools/test_brief.py
py -3.13 -B tools/test_i18n.py
```

## 去哪里改

- situation/stream.py 读局中临时事件，service.py 管直播和回看。core 里是两边共用的计算逻辑，model 里是规则和离线训练好的参数。回看只接受已入库的对局编号。
- situation/widget.js 负责局势小窗的样式和绘制。overlay.js 控制直播入场、试播和终局回顾，analysis.js 把时间轴选中的分数传给小窗。
- reader.py 读录像，按对局去重，保存本机数据。app.py 负责本机 HTTP 接口和扫描任务。
- migration.py 预览旧库、备份当前数据库并合并战绩、标签和白名单内的设置。用两份测试库检查取消、重复导入、冲突和回退。backups 里是个人数据，不能随包分发。
- index.html、style.css、app.js 是浏览器界面。choose_folder.py 选目录。
- live.py 和 Lobby.cs 管加载时识别，Overlay.cs 画私人浮窗。
- situation/brief.py 管局中简报配置和本地管道。Overlay.exe 的 --brief 模式负责注册快捷键和显示鼠标可穿透的短时窗口。简报与直播共用一份实时事件流，关闭直播时公开数据接口应保持为空。
- postgame.py、tag_editor.py 负责新录像和赛后标签。chat.py 和 Chat.cs 在打开详情时读聊天。
- updater.py 负责检查版本、下载和校验。launcher.py 在启动时切换版本，失败就回退。直接运行 app.py 可启动当前源码，双击启动脚本才会切换到已下载的新版本。
- obs.html、obs.css、obs.js、obs-scenes.js 是直播画面。新增直播字段只改公开字段的白名单，别把私人面板整个转给 OBS。
- obs-tracks.js 已经有兵线位置数据，正常编译不用再生成。build_obs_tracks.py 只用于有足够多地图样本时重建示意图。

## 打发布包

1. 在 version.txt 里写三段版本号，比如 `1.2.3`。同步更新 README.md 和 README.en.md 的下载链接、CHANGELOG.md 和使用指南。
2. 在干净的源码目录里完成上面的构建和测试。换过依赖的话，把组件版本和许可一起更新。
3. 在同一个目录里运行下面两条命令。

```powershell
.\tools\python.ps1
py -3.13 -B tools/release.py
```

第一步校验 Python 官方组件的 SHA-256 和签名，文件只解到 .build。第二步从本机的 Program Files 选用已安装的 .NET 10 x64 运行时。打好的文件在 release/v1.2.3 这样的版本目录里。

| 文件 | 用来做什么 |
| --- | --- |
| StormNotebook-v1.2.3-windows-x64.zip | Windows 玩家解压即用，更新器也下载这一份 |
| StormNotebook-v1.2.3-source.zip | 新打的源码包包含可编辑源码、文档、测试、打包脚本和 Windows x64 运行组件 |
| SHA256SUMS.txt | 核对上面两个压缩包的 SHA-256 |
| 手动更新与数据迁移.txt | 从使用指南自动生成，可与 Windows 包一起放在网盘，旧版用户可在解压前阅读 |

两个包共用 `tools/release.py` 的 `dependencies()` 清单。源码包保留完整的模型导出文件，依赖放在根目录的 `vendor`、`runtime`、`dotnet` 和 `Overlay.exe`，打包时会自动解压到临时目录并用随包 Python 测试。Windows 包把运行文件放在 `program` 下，只带模型推理需要的字段。两份包都不需要原始训练录像。

更新开源仓库时，从已验证的源码包同步上述运行组件，核对清单并移除已淘汰的旧组件。GitHub 的 Download ZIP 取自提交的文件，单独上传 Release 附件不会改变它。不要将开发机的整个运行目录或 pip 缓存提交到仓库。

## 发版前走一遍

- **试用**　把 Windows 包解压到新文件夹。先选空目录，再读两三份录像。写条标签，重启后看它还在不在。预览直播源，确认开场和阵容都有底色，标签和聊天都没出现在画面里。
- **检查文件**　只分发原始 ZIP、校验文件和公开说明。自己用过的 data、数据库、录像、聊天、导出文件和 .updates 都留在本机。提交问题时，用虚构昵称复现就好。
- **检查配图**　首页三张图用的是示例数据。换图前检查昵称、路径、标签和聊天，确认没有个人信息。用 `Get-FileHash` 核对新图，把 tools/release.py 里 PREVIEWS 对应的值换成小写 SHA-256。
- **发正式版**　在 GitHub 新建 Release 草稿，标签和包名保持一致，比如 `v1.2.3`。上传两个 ZIP 和 SHA256SUMS.txt，核对后发布成最新正式版。发布后，在「录像管理」点「检查并更新」验证一次。
- **维护备用下载**　将同一份 Windows 原始 ZIP 和迁移说明放入夸克网盘的「风暴小本本」目录，核对文件名、版本和校验值。网盘只供手动下载，自动更新继续使用 GitHub。

更新器从 [GitHub 正式版接口](https://api.github.com/repos/worcher/StormNotebook/releases/latest) 取版本和附件信息，按接口返回的长度与 SHA-256 校验 Windows 包。它只把 program 解到 .updates 的独立目录，原启动脚本和数据留在原位。改打包布局时，记得用上一版启动脚本试一次升级和回退。
