# 符文之地 · 英雄传承

在 Minecraft 中寻找《英雄联盟》的 14 位英雄导师，完成试炼，学会他们的技能。每位导师都有自己的驻地、工坊和街区。阿狸住在樱月狐祠，娜美的水庭临近海湾，奥恩的锻堂围绕山心熔炉而建。探索时还会遇到旅人驿站、商队集市、公会训练场和公会图书馆。

![樱月狐祠的月见大殿，四层翘檐与两座侧殿由观景廊相连](docs/ahri-shrine.png)

## 安装与游玩

1. 准备 Minecraft Java 版 **1.21.1** 和 NeoForge **21.1.266**。
2. 下载 `runeterra-1.0.jar`，放入对应游戏实例的 `mods` 文件夹。升级时移出旧版 `runeterra` JAR。联机时，客户端和服务端都安装同一版本。[下载 v1.0 安装包](https://github.com/shAdom666/runeterra-hero-legacy/releases/download/v1.0/runeterra-1.0.jar)
3. 在主世界探索新生成的区块，找到导师后右键交谈，按提示进行试炼。开启命令的世界可以用 `/locate structure runeterra:ahri_shrine` 寻找阿狸。

默认用 **Z、X、C、V** 施放四个技能。职业面板显示技能数值、经验和可分配的点数。面板默认键是 **K**，安装 Iris 时是 **J**。可在游戏的按键设置中修改。

## 从源码构建

使用 JDK 21，在仓库根目录运行对应命令。

| 平台 | 命令 |
| --- | --- |
| Windows PowerShell | `.\gradlew.bat build` |
| macOS 或 Linux | `./gradlew build` |

构建产物位于 `build/libs/runeterra-1.0.jar`。角色模型、贴图和结构模板已包含在 `src/main/resources` 中，制作这些资源的脚本位于 `art`。
