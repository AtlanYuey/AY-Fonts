# AY-Fonts

## AtlanYuey Sans

一套用于界面、长文阅读和字幕的中日韩字体：西文用 **Inter**，汉字用**思源黑体（Noto Sans CJK）**，另有一套以黑体为底的**圆体**。

![样张](docs/specimen.png)

### 做了什么

- **两套字体**：黑体 AtlanYuey Sans 和圆体 AtlanYuey Sans R（R 即 Rounded）。
  - 圆体是在黑体上把笔画端头和拐角磨圆，字形和字宽与黑体完全一致。
  - 两套可以直接互换，排版不会变。
- **五个地区版本**：简体中文 SC、繁体中文（台湾 TC、香港 HK）、日文 JP、韩文 KR。各用本地区的汉字写法。
- **九个字重**：从 Thin 到 Black，每套都有静态字体和可变字体。
- **中西文粗细一致**：西文和汉字按实际笔画粗细配对，不按字重名称，所以混排时不会一边粗一边细。
- **易混字符一眼可分**：
  - I 是无衬线竖线，l 带尾，和数字 1 也不像。
  - g 单层，0 和 O 宽窄不同。
  - 1 用弯旗、没有底横。6、9 开口，小字号下和 8 不容易看混。
  - 4 封口，3 圆顶。
- **数字等宽**：0–9 宽度相同，表格、时间、价格上下对齐，跳动的数字（计时、进度）也不会晃。
  - 宽度收窄到 0.6 em，日期和金额不会显得松散。
- **汉字更利落**：比思源黑体略小、略窄，字间更透气，长文不显得臃肿。
- **中西文标点自动切换**：同一个引号、省略号、间隔号，在中文里显示全角写法，在英文里显示西文写法。
- **小字号更清楚**：静态字体的西文和数字带 hinting，Windows 下 12–16 px 明显更锐利。
- **网页可用**：所有字体都通过浏览器的字体校验（OTS），可以直接用作网页字体。

### 优点

- 一套字体覆盖界面、长文、字幕，中英日韩混排粗细协调。
- 字符很全：
  - 简体版完整覆盖 GB2312、GBK、《通用规范汉字表》8105 字和 Big5。
  - 香港版完整覆盖 Big5-HKSCS。
  - 韩文版含全部 11,172 个韩文音节。
- 黑体和圆体同宽，换字体不用重新排版。
- 数字、Il1、0O 这些容易认错的地方都处理过，适合表格、代码旁注、字幕。
- 开源，可自由使用、修改和再发布（SIL OFL 1.1）。

### 不足

- **文件大**：
  - 静态字体每个 7–24 MB，可变字体最大 77 MB（简中圆体）。
  - 做网页字体时建议先子集化（只保留用到的字），或者按 unicode-range 分片加载。
- **汉字没有 hinting**：小字号下汉字靠系统平滑，显示偏柔和，和思源黑体原版一样。
- **可变字体没有 hinting**：替换 Windows 系统字体、在老程序里用小字号时，建议装静态字体。
- **可变圆体的粗字重略有差别**：可变圆体在 Bold、Black 的部分笔画交接处，和静态圆体有细微差别，放大才看得出来。
- **西文最细、最粗两档收敛**：为了配合汉字的粗细，Thin 的西文没有 Inter 原版那么细，Black 也没有那么粗。
- **GB18030 缺 26 个较新的汉字**：U+9FF0–9FFF、U+4DB6–4DBF，上游思源 2.004 还没有收录。
- **地区版本只覆盖本地区字集**：繁中、日文、韩文版只覆盖本地区常用字集，混排简体字时请用简体版。
- **老程序不支持 OpenType 功能**：中西文标点切换不起作用，标点一律显示全角。
- **行高偏大**：Windows 旧式（GDI）程序里行高约为字号的 1.5 倍，沿用思源的设定。
- **字幕**：部分字幕渲染器对可变字体支持不完整，做字幕请用静态字体。
- **未经实机测试**：Windows 安装程序还没有在真实的 Windows 上测试过。

### 下载哪个

在 [Releases](https://github.com/AtlanYuey/AY-Fonts/releases) 下载。不确定就下载 **Complete**，安装时再选要装哪些。

| 文件 | 内容 |
|---|---|
| `AtlanYuey-Sans-Complete-1.0.zip` | 全部：黑体和圆体，五个地区，安装时选择 |
| `AtlanYuey-Sans-All-1.0.zip` | 黑体，五个地区 |
| `AtlanYuey-Sans-R-All-1.0.zip` | 圆体，五个地区 |
| `AtlanYuey-Sans-SC-1.0.zip` / `AtlanYuey-Sans-R-SC-1.0.zip` | 简体中文，黑体 / 圆体 |
| `AtlanYuey-Sans-TC-1.0.zip` / `AtlanYuey-Sans-R-TC-1.0.zip` | 繁体中文（台湾） |
| `AtlanYuey-Sans-HK-1.0.zip` / `AtlanYuey-Sans-R-HK-1.0.zip` | 繁体中文（香港） |
| `AtlanYuey-Sans-JP-1.0.zip` / `AtlanYuey-Sans-R-JP-1.0.zip` | 日文 |
| `AtlanYuey-Sans-KR-1.0.zip` / `AtlanYuey-Sans-R-KR-1.0.zip` | 韩文 |

每个地区的文件夹里有：

- `static/`：九个字重。日常使用、Office、字幕、替换系统字体用这些。
- `variable/`：可变字体，一个文件包含 100–900 之间的所有字重，主要给网页和设计软件用。名称带 "Variable"，可以和静态字体同时安装。

压缩包最外层是安装程序 `install.bat`、说明和许可证。

**字体名称**：

| 名称 | |
|---|---|
| AtlanYuey Sans SC | 黑体，简体中文 |
| AtlanYuey Sans TC / HK | 黑体，繁体中文（台湾 / 香港） |
| AtlanYuey Sans JP / KR | 黑体，日文 / 韩文 |
| AtlanYuey Sans R SC …… | 对应的圆体 |
| AtlanYuey Sans SC Variable …… | 可变字体 |

- 在 Word 里选 "AtlanYuey Sans SC" 再按加粗，得到的是 Bold。
- 其他字重在 Windows 里显示为单独的名字，如 "AtlanYuey Sans SC Medium"。

### 安装（Windows）

1. 关闭 Office、浏览器、设计软件等正在使用字体的程序。
2. 装过旧版本的话，先在 设置 → 个性化 → 字体 里卸载旧版本，然后重启电脑。
3. 解压，双击 `install.bat`，按提示选择：
   - 地区：简体 / 繁体（台湾）/ 繁体（香港）/ 日文 / 韩文，可多选，也可全选；
   - 字体：黑体、圆体，或两个都装；
   - 是否加装可变字体（一般不需要）；
   - 装给所有用户（推荐，会弹出管理员权限确认）还是只给当前用户。

   每一步直接回车就是推荐选项：简体、黑体和圆体、不装可变字体、所有用户。包里只有一种可选的问题会自动跳过。
   装给所有用户时，所有程序都能看到，这也是替换系统字体的前提；只给当前用户的话，少数老程序、以管理员身份运行的程序看不到。

也可以不用安装程序：打开 `static` 文件夹，全选，右键（Windows 11 先点"显示更多选项"），选"为所有用户安装"。

**要装几个**：平时写简体中文，装简体（SC）的黑体和圆体就够了，繁体字和日文假名也能显示。字体里没有的字（比如韩文），Windows 会自动用系统字体补上。其他地区版本只在想要那个地区的汉字写法时才需要，韩文要用本字体的风格显示就装 KR。

### 可切换的写法

在支持 OpenType 的程序里（浏览器的 `font-feature-settings`、InDesign、Affinity 等）可以打开：

| 功能 | 效果 |
|---|---|
| `pnum` | 比例数字（数字按各自宽度排） |
| `cv01` | 1 换成直旗 |
| `cv03` / `cv04` | 6 / 9 换成封口 |
| `ss01` | 3 平顶、4 开口、6 和 9 封口 |
| `zero` | 带斜线的 0 |
| `frac` | 分数，如 1/2 |
| `sups` / `subs` | 上标 / 下标 |

### 从源码构建

```bash
pip install -r requirements.txt
scripts/build.sh                      # 全部地区、字重、可变字体和样张
REGIONS="SC" JOBS=4 scripts/build.sh  # 只构建简体中文
scripts/package.sh                    # 每个地区、每种字体各打一个包，放到 dist/
scripts/package_all.sh                # 再打 All 和 Complete 合集
```

- 构建会自动下载固定版本的上游字体（Inter 4.1、Noto Sans CJK 2.004），并校验文件。
- 全部构建在 4 核机器上约 2 小时，大部分时间花在圆体可变字体上。
- 输出在 `build/fonts/<地区>/`。
- 生成样张需要 Node 和 Playwright。
- **自动发布**：推送到 main 的提交只要改了构建相关的文件（`scripts/`、`tools/windows/`、依赖、许可证、发布说明），GitHub Actions 就会自动构建全部字体、检查、打包，并发布到 Releases，不需要手动上传。版本号取自 `scripts/naming.py`：新版本会新建一个 Release，同一版本则原地更新。也可以在 Actions 页面手动运行。

### 许可

SIL Open Font License 1.1，见 [OFL.txt](OFL.txt)。

- "AtlanYuey" 是保留字体名：修改后再发布的版本需要换一个名字。
- Inter © The Inter Project Authors。
- Source Han Sans / Noto Sans CJK © Adobe，保留字体名 "Source"。
- 圆角处理参考了 [Resource Han Rounded](https://github.com/CyanoHao/Resource-Han-Rounded) 的思路，代码为独立实现。
