# 组件和许可

风暴小本本自己写的代码使用 MIT 许可，见 LICENSE。第三方组件保留各自的作者、版权和许可，随包一起提供。这个工具由玩家制作，与暴雪没有隶属关系。

| 组件 | 用来做什么 | 许可文件 |
|---|---|---|
| [heroprotocol 2.55.4.91756](https://github.com/Blizzard/heroprotocol) | 读取录像事件 | licenses/heroprotocol.txt |
| [mpyq 0.2.5](https://github.com/arkx/mpyq) | 打开录像容器 | licenses/mpyq.txt |
| [six 1.17.0](https://github.com/benjaminp/six) | Python 兼容层 | licenses/six.txt |
| [Heroes.StormReplayParser 2.5.0](https://github.com/HeroesToolChest/Heroes.StormReplayParser) | 解析加载阵容、聊天 | licenses/Heroes.StormReplayParser.txt |
| [Heroes.MpqTool 1.5.0](https://github.com/HeroesToolChest/Heroes.MpqTool) | 解析库的 MPQ 支持 | licenses/Heroes.MpqTool.txt |
| [HeroesDecode 1.7.0](https://github.com/HeroesToolChest/HeroesDecode) | 早期版本解析库的来源，本版直接从 NuGet 构建，保留原目录名和声明 | licenses/HeroesDecode.txt |
| [NumPy 2.3.5](https://github.com/numpy/numpy) | 局势计算和决策树推理，包含随轮子分发的库 | licenses/numpy.txt |
| [LightGBM](https://github.com/microsoft/LightGBM) | 训练时使用，成品包只带导出的模型，由本地代码推理 | licenses/LightGBM.txt |

两个包都移除了 NumPy 配置里构建机器的临时路径，保留了版本和依赖说明。

Windows 免安装包和当前源码包都附带以下 Windows x64 运行组件。下列路径以源码包根目录为准，在免安装包中请先进入 program 目录。

- [Python 3.13.17 x64](https://www.python.org/ftp/python/3.13.17/amd64/) 和随附的 Tcl/Tk、OpenSSL、SQLite、Microsoft C 运行库等。许可和声明在 runtime/LICENSE.txt、runtime/tcl/tk8.6/license.terms。
- [.NET 10 x64](https://dotnet.microsoft.com/download/dotnet/10.0) 的 Microsoft 软件许可和第三方声明在 dotnet/LICENSE.txt、dotnet/ThirdPartyNotices.txt。请按随附条款使用和再分发这些组件。

英雄和地图的名字用来标明录像里的内容。浮窗、网页和直播源里的英雄头像取自游戏素材，只用于标明录像中出场的英雄，版权归 Blizzard Entertainment 所有，素材放在 assets/heroes 下随包发布。OBS 背景用代码绘制，兵线示意图使用汇总后的位置点。发布包没有打包游戏客户端、游戏配乐、模型或玩家录像。
