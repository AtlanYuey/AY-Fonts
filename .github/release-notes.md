AtlanYuey-Sans {VERSION}：以 Inter 为西文、思源黑体（Noto Sans CJK）为汉字的界面与阅读字体，另有以黑体为底的圆体。

## 下载哪个

| 文件 | 内容 |
|---|---|
| `AtlanYuey-Sans-{VERSION}.zip` | 黑体，简体中文（默认） |
| `AtlanYuey-Sans-R-{VERSION}.zip` | 圆体，简体中文（默认） |
| `AtlanYuey-Sans-TC-{VERSION}.zip` / `AtlanYuey-Sans-R-TC-{VERSION}.zip` | 繁体中文（台湾） |
| `AtlanYuey-Sans-HK-{VERSION}.zip` / `AtlanYuey-Sans-R-HK-{VERSION}.zip` | 繁体中文（香港） |
| `AtlanYuey-Sans-JP-{VERSION}.zip` / `AtlanYuey-Sans-R-JP-{VERSION}.zip` | 日文 |
| `AtlanYuey-Sans-KR-{VERSION}.zip` / `AtlanYuey-Sans-R-KR-{VERSION}.zip` | 韩文 |

简体版覆盖 GB2312、GBK、通用规范汉字表 8105 字和 Big5，中日韩混排时优先用简体版。每个压缩包里有：

- `static/`：Thin 到 Black 共 9 个字重
- `variable/`：可变字体
- `OFL.txt`：许可证
- `README.txt` 和 Windows 安装脚本

## 字形

- g 单层，a 双层。
- I 是无衬线竖线，l 带尾，两者可区分。
- 数字等宽（0.600 em），`pnum` 可切回比例数字。
- 1 用弯旗写法、没有底横；6、9 开口；4 封口；3 圆顶。`cv01`、`cv03`、`cv04` 可换回直旗 1 和封口 6、9。
- 汉字字面比思源黑体略收紧。中西文标点按上下文自动切换。

## 清晰度

- 静态字体的西文用 ttfautohint 做了 hinting，Windows 小字号下更清楚。
- 汉字不加 hinting，与思源原版一致。
- 可变字体不带 hinting。替换系统字体或在小字号下使用时，建议安装静态字体。

## 安装（Windows）

解压后双击 `install-for-all-users.bat`（推荐，给所有用户安装，会请求管理员权限），或者 `install-for-current-user.bat`（只装给当前用户）。也可以打开 `static` 文件夹全选，右键"为所有用户安装"。装过旧版本的话，先在 设置 → 个性化 → 字体 里卸载旧版本并重启。

平时写简体中文，装简体版的黑体和圆体就够了；字体里没有的字（比如韩文）Windows 会用系统字体补上。

安装脚本还没有在真实的 Windows 上运行过（只在 PowerShell 7 里检查过语法）。

## 许可

SIL Open Font License 1.1。上游：Inter © The Inter Project Authors；Source Han Sans / Noto Sans CJK © Adobe。
