# 🦟 屏幕上有只蚊子 · Screen Mosquito

**你的屏幕上，有一只蚊子。也是一键摸鱼开关。**

[![release](https://img.shields.io/github/v/release/yu368yy-lab/screen-mosquito?label=%E4%B8%8B%E8%BD%BD&color=E2603F)](../../releases/latest)
[![platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-3c4048)](#支持哪些电脑)
[![license](https://img.shields.io/badge/license-MIT-3c4048)](LICENSE)

它从屏幕边缘飞进来，绕着你的窗口打转，时不时停下来歇一会儿。鼠标一靠近它就加速逃开。拍中它会掉在屏幕上变成一具尸体，歪着、腿蜷着，一直在那儿。拍不中它会受惊窜走。

纯 Python 绘制，没有任何图片素材，蚊子、振翅、尸体、嗡嗡声全部是代码实时算出来的。Windows / macOS / Linux 都能跑。

开局会把桌面整个清干净，Esc 一键还原——所以它同时是一键摸鱼开关。不联网、不上传、不写注册表，成绩和壁纸全在本地。

![preview](docs/preview.png)

## 摸鱼是怎么用的

点「无限模式」那一刻，屏幕上所有窗口自动收起，只剩一张干净的桌面和那只蚊子——看起来就像你刚好切到了桌面。老板走过去，按一下 **Esc**，桌面原样还回来，本局作废、不留成绩。

- 开局自动清空桌面（可在托盘里关掉）：其它窗口全部收起，桌面图标也一起藏掉，只剩一张干净的壁纸
- 开局会盖一层自己的浅米色壁纸，把原来的桌面盖住——不然壁纸颜色跟蚊子撞色，蚊子飞过去根本看不见（**不改你的系统设置**，只是盖了一层，退出就收掉）
- 想换成自己的图：把一张 PNG 放到 `%LOCALAPPDATA%\ScreenMosquito\wallpaper.png`，开局就用它
- **Esc** 随时收工，被收起的窗口逐个还原、图标回到原位，位置和状态都不变，桌上的蚊子尸体也一起清干净
- 本局作废不算成绩，所以临时跑路不会污染排行榜

![清空后的桌面](docs/clean.png)

拍死的蚊子就留在这一层上，跟壁纸一起，Esc 时一起收走：

![尸体留在桌面上](docs/corpses.png)

> 托盘菜单里「结束本局（Esc）」和它是一回事，只是 Esc 不用去点。

## 两种模式

| 模式 | 规则 |
| --- | --- |
| **无限模式** | 一直打，累计到 500 只结束 |
| **限时模式** | 30 秒内你能拍死几只 |

开局在悬浮面板里选难度和模式，之后右上角会出现一条实时计分，同一块卡片右上角还有个 ✕：点一下就是"这局打完了"——正常结算、成绩进榜、弹结算卡；想跑路不记成绩就用 Esc。

计数条左边的数字是本局已拍死几只，右边的数字：无限模式显示**已经打了多久**（`02:31`），限时模式显示**还剩多少秒**（`28s`）。

结束会弹结算卡，写着本局成绩、名次和历史最好成绩，还有一颗「存成图」按钮——把结算卡存成 PNG，可以直接发出去。

![start](docs/start.png)

## 四档难度

| 难度 | 速度 | 怕鼠标 | 落脚概率 | 判定范围 |
| --- | --- | --- | --- | --- |
| **悠闲** | 80–380 | 90 像素 | 75% | 40 像素 |
| **普通** | 110–600 | 130 像素 | 55% | 34 像素 |
| **困难** | 140–800 | 180 像素 | 30% | 27 像素 |
| **地狱** | 160–980 | 240 像素 | 10% | 21 像素 |

四项参数是一起变的：地狱里它又快又怕人、几乎不停、判定还小，只能靠预判甩鼠标；悠闲里它经常落地歇脚，等它停下再拍就行。默认普通。

## 排行榜

排行榜是**两列并排**的：左边无限模式，右边限时模式，一屏就能对比。榜顶一排难度按钮，切换后两列一起换，各看各的成绩。

成绩按「模式 × 难度」分开记，一共 8 张榜，每个榜各存前十名，带日期。数据只写在本地（Windows `%LOCALAPPDATA%\ScreenMosquito\`，macOS `~/Library/Application Support/ScreenMosquito/`，Linux `~/.config/ScreenMosquito/`），不上传、不联网。地狱的 40 只和悠闲的 40 只不会挤进同一个名次里。

同一台电脑只有一个榜，因为它就是给一个人玩的。想做成全网榜需要一台服务器，那是另一个故事了。

![leaderboard](docs/leaderboard.png)

## 下载

到 [Releases](../../releases/latest) 下载，**看文件名里的平台后缀挑自己那个**：

| 你的电脑 | 下载这个 | 怎么用 |
| --- | --- | --- |
| Windows 10 / 11 (x64) | `ScreenMosquito-windows-x64.exe` | 双击即用，约 57 MB，不用装 Python；第一次启动卡 3 秒解压运行时是正常的 |
| Mac（M1 / M2 / M3 / M4） | `ScreenMosquito-macos-arm64` | 终端里 `chmod +x ScreenMosquito-macos-arm64` 后运行 |
| Mac（Intel） | `ScreenMosquito-macos-x64` | 同上 |
| Linux (x64) | `ScreenMosquito-linux-x64` | 同上；清空桌面要装 `wmctrl` |

每个包旁边都有对应的 `SHA256-<平台>.txt`，想校验就 `shasum -a 256 -c`（Linux 是 `sha256sum -c`）。

Mac 那两个是没签名的单文件程序，第一次打开会被系统拦一次，到「系统设置 → 隐私与安全性」点「仍要打开」即可。想双击就能开，可以在本机自己打一次 `.app`：

```bash
pip3 install -r requirements.txt pyinstaller
python3 -m PyInstaller --noconfirm --clean --onefile --windowed --name ScreenMosquito main.py
```

## 支持哪些电脑

| 系统 | 状态 | 说明 |
| --- | --- | --- |
| **Windows 10 / 11 (x64)** | 已实测 | 托盘、置顶、点击穿透、清空桌面、Esc 全部验证过 |
| **macOS 13+（Apple Silicon / Intel）** | 已实测（v0.5.2 起） | 拍蚊子、计分条 ✕、Esc 都验证过；清空桌面走 AppleScript 的 Hide Others，第一次会请求「自动化」授权，没授权就只是不清桌面，游戏照常 |
| **Linux（X11）** | 代码已适配，未实机验证 | 清空桌面需要装 `wmctrl`；Wayland 下桌面管理受限，可能只能玩不能清桌面 |

打包产物是各平台自己的：Windows 是 `.exe`，macOS 是单文件可执行（`.app` 顺手生成，仓库里不带），Linux 是 ELF 可执行文件。**PyInstaller 不能跨平台编译**，所以在哪个系统上跑就要在哪里打一次包。仓库里的 `.github/workflows/build.yml` 已经配好，打一个 tag 就自动出四份产物（Win x64、mac arm64、mac Intel、Linux x64），四个平台各有自己的校验值文件。

Mac / Linux 上第一次运行可能需要在系统设置里允许：
- macOS：系统设置 → 隐私与安全性 → 辅助功能 / 自动化，勾上你的终端或 ScreenMosquito
- Linux：确保 `wmctrl` 已安装（`sudo apt install wmctrl`）

## 它做了什么

- 沿着不规则轨迹飞行，速度、转向、抖动都带随机，不会像动画一样绕圈
- 鼠标进入 130 像素内会明显加速逃离，但它时不时会落地歇一两秒，那是你唯一的机会
- 拍中：一声闷响，蚊子从半空掉到桌面上，歪着躺下，六条腿蜷在背上
- 尸体就一直留在屏幕上，右下角托盘会记你拍死了几只
- 拍空：它受惊朝反方向窜出去，速度翻倍

> 没有血，只有尸体。留在地上的是一具小标本，不是一摊东西。

## 运行

```bash
pip install -r requirements.txt
python main.py
```

然后去点它。退出请用任务栏右下角的托盘图标 —— 右键 → **放过我**。

> 注意：蚊子所在的那一小块方形区域会拦截鼠标点击，因为它需要知道你点中了没有。尸体层完全不拦截点击，桌面照常用。

## 托盘菜单

| 菜单项 | 说明 |
| --- | --- |
| 无限模式 / 限时 30 秒 | 随时开一局 |
| 结束本局（Esc） | 提前收工，成绩照常记（Esc 键是作废）；局中右上角的 ✕ 效果相同 |
| 开局清空桌面 | 默认开。开一局先把别的窗口收起来 |
| 难度 | 悠闲 / 普通 / 困难 / 地狱，随时切 |
| 排行榜 | 两列看无限和限时各自的前十 |
| 1 / 2 / 3 只同时飞 | 一次多放几只，自己给自己加码 |
| 嗡嗡声 | 合成的高频振翅声，关掉会安静很多 |
| 拍不死模式 | 点击无效，只能看着它飞 |
| 清扫尸体 | 一键清理战场 |
| 放过我 | 退出 |

## 调参

手感全部集中在 `mosquito/config.py`：

- `DIFFICULTIES` —— 四档难度表。每档四个值：`speed` 速度区间、`fear` 恐惧半径与斥力、`land` 落脚概率、`hit` 判定半径。改这里就能造出第五档
- `DEFAULT_DIFFICULTY` —— 启动时的默认难度，默认 `normal`
- `LAND_TIME` —— 落地后歇多久，默认 0.9~2.2 秒
- `RESPAWN_DELAY` —— 拍死一只后隔多久补下一只，默认 1 秒。调大就是"拍完还得等"，调小更爽
- `CORPSE_LIMIT` —— 屏幕上最多堆几具尸体，默认 40
- `FPS` —— 渲染帧率，默认 60

偏好（难度、要不要清空桌面）存在同目录下的 `prefs.json`，在托盘里改了会立刻写盘。

录屏/调试时可以设环境变量 `MOSQUITO_AUTOSTART=infinite`（或 `timed`），启动直接开一局，省得点。

## 打包

同一个命令，三个平台各跑一次（PyInstaller 不能跨平台编译）：

```bash
pip install pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed \
  --name ScreenMosquito --icon app.ico main.py
```

- Windows：产物 `dist/ScreenMosquito.exe`，加 `--icon app.ico` 才有图标
- macOS：产物是 `dist/ScreenMosquito` 可执行文件，想让用户双击就能开，还要再包一层 `.app`（`--windowed` 会顺带生成 `dist/ScreenMosquito.app`）
- Linux：产物是 ELF 可执行文件，记得 `chmod +x`

单文件打完约 50–70 MB，主要体积来自 PySide6。想省体积就在命令里加上 `--exclude-module tkinter --exclude-module numpy --exclude-module PIL`。

懒人版：仓库里带了 GitHub Actions（`.github/workflows/build.yml`），推一个 `v*` tag 就自动出四份产物——Windows x64、macOS arm64、macOS x64（在 arm64 机器上装 Rosetta 交叉构建，因为 GitHub 的 `macos-13` Intel 镜像已下线）、Linux x64——产物名自带平台后缀，并各附一份按平台命名的校验值。

## 原理

| 部分 | 做法 |
| --- | --- |
| 飞行 | 速度积分 + 朝向目标点的转向力 + 每帧随机扰动 + 鼠标斥力 + 落脚状态机，最后对速度限幅 |
| 窗口 | 每只蚊子是一个 150×150 的无边框置顶透明窗口，跟着坐标移动；点击只在这个小方块内被拦截 |
| 尸体 | 单独一层铺满桌面的全透明窗口，声明 `WindowTransparentForInput`，完全不接收鼠标事件，桌面照常可点 |
| 掉落 | 拍中瞬间记录位置与朝向，尸体用三次缓出从半空落到位置，同时旋转到歪着的角度 |
| 画法 | `QPainter` 逐笔绘制：腹部贝塞尔曲线、蜷起的腿、平摊的翅膀、复眼和口器。活/死两套姿势 |
| 音效 | 用 `wave` 模块现场合成 WAV，频率取整数赫兹保证 1 秒循环无缝 |
| 摸鱼 | Windows 枚举顶层窗口逐个最小化，再把桌面图标的 `SysListView32` 藏起来；macOS 用 AppleScript 的 Hide Others；Linux 走 `wmctrl`。都记下自己动过谁，退出时逐个还原 |
| 干净壁纸 | 不改系统壁纸（Windows 聚焦桌面会把 `SPI_SETDESKWALLPAPER` 顶回去）。壁纸直接画在尸体层上——同一个窗口先铺壁纸再画尸体，两个透明层抢 z 顺序时输的那层会被整片盖住 |
| Esc | Windows 装底层键盘钩子（`SetWindowsHookEx` + `WH_KEYBOARD_LL`），不需要任何窗口有焦点；macOS / Linux 铺一层不拦截鼠标的透明全屏窗口收键盘 |

## 已知限制

- Windows 是唯一实机验证过的平台。macOS / Linux 的代码路径写了，但没在真机上跑过，置顶与点击穿透的具体表现可能还要调
- macOS 的 Hide Others 需要「自动化」授权；没授权的话只是不清空桌面，游戏正常
- Linux Wayland 下没有任何办法可靠地最小化别人的窗口，只能玩，享受不到清桌面
- 多显示器按逻辑坐标的并集处理，混合缩放比例（比如 100% + 150%）时位置可能偏移
- 全屏游戏里不建议开，置顶层会干扰
- 壁纸层盖不到任务栏，也盖不住 Windows 右下角的「激活 Windows」水印
- 壁纸是盖上的一层，所以截图工具抓全屏时会拍到它，但游戏不在桌面右键里改任何东西
- Esc 是全局的：只要开着一局，任何地方按 Esc 都会结束本局（这也正是摸鱼想要的效果）

## 常见问题

**双击后 Windows 弹「已保护你的电脑」怎么办？**
exe 没有代码签名证书（一张要几百到几千块一年），SmartScreen 对没下载量的新程序默认拦。点「更多信息」→「仍要运行」。

**会被杀毒软件报毒吗？**
单文件打包的 exe 容易进启发式黑名单（PyInstaller 的老问题）。源码全在仓库里，`pip install -r requirements.txt && python main.py` 直接跑，不用信任二进制。

**第一次启动黑屏几秒？**
单文件 exe 要先把自己解压到临时目录，3 秒左右正常。

**怎么彻底删掉？**
删掉 exe，再删 `%LOCALAPPDATA%\ScreenMosquito\`（macOS `~/Library/Application Support/ScreenMosquito/`，Linux `~/.config/ScreenMosquito/`），成绩、偏好、壁纸都在那儿，没有别的地方。

**为什么排行榜不能联网比？**
联网榜要一台服务器，也就意味着要账号、要上传数据。这个项目的取舍是：全程离线，成绩只属于这台电脑。

**它会不会偷偷截屏 / 上传？**
代码里没有任何联网调用。清桌面靠枚举窗口最小化，Esc 靠全局键盘钩子，两者都不碰你的数据。

## 为什么做这个

视频会议里被蚊子绕着头飞，拍又拍不到，只能看着它在屏幕上晃。既然现实里打不着，就做一只在桌面上能打的。

顺便解决一个更实际的问题：上班想歇两分钟，桌面上摊着八个窗口不好看。按一下开始，窗口全收起来，只剩一张干净桌面和一只蚊子——有人过来就 Esc。

## License

MIT
