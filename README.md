# 风暴小本本

[下载 Windows 免安装版](https://github.com/worcher/StormNotebook/releases/download/v1.0.0/StormNotebook-v1.0.0-windows-x64.zip) · [查看版本](https://github.com/worcher/StormNotebook/releases) · [使用指南](docs/使用指南.md)

**“这名字我有印象，上次我们赢了吗？”**

玩《风暴英雄》时，把小本本开在后台。进加载界面，它会找出这局的老队友、老对手，把你上次写的标签和交手记录一起摆出来。打完再补一句，下次就不用猜了。

![赛前私人浮窗，显示标签、偏好英雄和相遇胜率。图中用的是示例数据。](docs/pregame.jpg)

## 第一次用

1. 下载 [StormNotebook-v1.0.0-windows-x64.zip](https://github.com/worcher/StormNotebook/releases/download/v1.0.0/StormNotebook-v1.0.0-windows-x64.zip)，整个解压到一个平时能存文件的目录。
2. 双击 **启动风暴小本本.cmd**。浏览器会自己打开。小黑窗留着，最小化就行。
3. 确认录像目录，点 **开始导入**。没找到的话，选「文档 → Heroes of the Storm → Accounts」，或者选你自己存录像的文件夹。

平时用 Windows 10 / 11 的 64 位电脑版就行。用发布包不用自己装 Python 或 .NET SDK。浏览器没弹出来就打开 [本机小本本](http://127.0.0.1:18764/)。

## 能查什么

- **赛前看熟人**　他爱玩什么、一起打过几局、站到对面时你赢过几次。
- **赛后写标签**　录像落盘后自动入库。一次给多人写备注，下次加载就能看到。
- **查开黑组合**　选一到四位搭子，看看这几个人一起打的胜率和对局。
- **翻战绩和聊天**　按英雄、地图、模式和时间筛选。点进一局，看看两边当时说了什么。
- **接 OBS**　赛前阵容带地图开场，观众能看战绩，个人标签和聊天留在本机详情页。

![OBS 里的黑心湾，双方各五人，观众看不到私人标签。图中用的是示例数据。](docs/broadcast.jpg)

数据来自你选的录像。保留原录像，想回看聊天时还会用到。项目是玩家制作的本地工具。

[详细玩法](docs/使用指南.md) · [从源码运行与打包](CONTRIBUTING.md) · [第三方组件](THIRD_PARTY.md) · [MIT 许可](LICENSE)
