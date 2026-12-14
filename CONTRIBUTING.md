# 从源码跑起来

想直接用就下 Windows 版。想改功能，再按下面几步走。

## 开发

在 Windows x64 上准备 Python 3.13 x64（带 Tk 和 pip）、.NET 10 SDK 和 Windows 自带的 .NET Framework 4.x 编译器。打开 PowerShell，切到源码根目录。

```powershell
.\tools\build.ps1
.\启动风暴小本本.cmd
```

脚本通过 pip 装 requirements.txt 里的三个固定版本，通过 NuGet 恢复解析库。Chat.cs 和 Lobby.cs 分别编成两个命令行工具，Overlay.cs 编成本机浮窗。没有 py 启动器时，脚本会找 PATH 里的 python.exe，下面命令里的 `py -3.13` 也改成 `python` 就好。构建完成后也能单独跑检查。

```powershell
py -3.13 -B tools/smoke.py
```

## 去哪里改

- reader.py 读录像，按对局去重，保存本机数据。app.py 负责本机 HTTP 接口和扫描任务。
- index.html、style.css、app.js 是浏览器界面。choose_folder.py 选目录。
- live.py 和 Lobby.cs 管加载时识别，Overlay.cs 画私人浮窗。
- postgame.py、tag_editor.py 负责新录像和赛后标签。chat.py 和 Chat.cs 在打开详情时读聊天。
- obs.html、obs.css、obs.js、obs-scenes.js 是直播画面。新增直播字段只改公开字段的白名单，别把私人面板整个转给 OBS。
- obs-tracks.js 已经有兵线位置数据，正常编译不用再生成。build_obs_tracks.py 只用于有足够多地图样本时重建示意图。

## 打发布包

在干净的源码目录里完成构建。接着跑下面两行。

```powershell
.\tools\python.ps1
py -3.13 -B tools/release.py
```

第一步会校验 Python 官方组件的 SHA-256 和签名，只在 .build 解出文件。第二步会从这台机器的 Program Files 里选用已安装的 .NET 10 x64 运行时。成品在 release。换了依赖版本，记得一起更新许可和版本说明。

源码包解压后就是可以放进新仓库的项目根目录。不要把已经用了很久的整个工作目录拖去上传。自己跑过的 data、旧版数据库、录像、截图、聊天和导出文件都留在本机。提交问题时，用虚构昵称复现就好。

首页两张演示图只用了虚构数据。换图时先看一遍昵称、路径、标签和聊天，确认没有真人信息，再用 Get-FileHash 核对新图，把 tools/release.py 里 PREVIEWS 对应的值换成小写 SHA-256。

发版前，用新文件夹解压 Windows 包。先看初次引导，试个空目录，再试两三份录像。检查重新打开后标签还在，OBS 只显示公开字段。发布附件用原始 ZIP，不用试跑过的文件夹。
