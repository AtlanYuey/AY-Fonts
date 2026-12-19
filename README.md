# AY-Fonts

## ProtoSans（代号）

以 **Inter** 为西文骨架、以**思源黑体（Noto Sans CJK）**为中日韩基础的界面 / 长文 / 字幕字体，同时提供**以黑体为底的圆体**。

> "ProtoSans" 只是开发代号，正式名称待定。名称里不能出现 "Source"（思源黑体的保留字体名），也不建议用 "Inter"。

![M0 样张](docs/m0-specimen.png)

### 字形规则（硬性）

| 规则 | 做法 |
|---|---|
| g 单层 | Inter 默认即单层 |
| a | 保留 Inter 默认的双层 a（小字号、字幕里不易和 o 混淆） |
| 数字等宽 | Inter 的 tnum 数字固化为默认；标点仍为比例宽度，正文间距不变；`pnum` 可切回比例数字 |
| I 与 l 可区分 | I 保持无衬线竖线；l 改为 Inter cv05 的带尾写法，ł ľ ĺ ļ ŀ 等所有含 l 的字母同步 |
| 中西文协调 | 按笔画粗细（而非字重名称）匹配 Inter 与思源黑体的字重 |

固化方式是改字符映射，并让所有读取原字形的 OpenType 查找同时读取新字形，所以分数（`frac`）、上下标（`sups`/`subs`）、斜杠零（`zero`）、加泰罗尼亚语 `locl` 等功能都保持可用（`scripts/check_shaping.py` 验证）。

### 范围与路线

- 地区：SC / TC / HK / JP / KR 五个版本（同一汉字各地写法不同）
- 字重：8 档，ExtraLight–Black（受思源黑体最细、最粗两档限制）
- 可变字体：仅字重轴；Inter 的光学尺寸轴固定在正文尺寸 14
- 圆体：同一骨架自动倒圆角 + 人工修整，独立成家族
- 用途：界面、长文、字幕（字幕必须同时提供静态字重，部分字幕渲染器对可变字体支持不完整）

| 阶段 | 内容 | 状态 |
|---|---|---|
| M0 | 简中 Regular/Bold 原型；圆体 200 字试做；样张 | ✅ |
| M1 | 简中全字重 + 可变字体；引号/间隔号的中西文自动切换 | |
| M2 | 扩展 TC / HK / JP / KR | |
| M3 | 圆体全量（含可变） | |
| M4 | 界面 / 长文 / 字幕实测，打包发布 | |

### M0 结果

**字重匹配**（`build/intermediate/weight_map.json`）：以思源黑体自带西文的笔画粗细为标尺。

| 思源黑体 wght | 100 | 300 | 350 | 400 | 500 | 700 | 900 |
|---|---|---|---|---|---|---|---|
| 匹配的 Inter wght | 162 | 262 | 363 | 408 | 534 | 697 | 828 |

常规体和粗体基本与名称一致；两端差异大：思源最细一档只相当于 Inter 162，最粗相当于 Inter 828。所以 Inter 的 Thin 100 和 Black 900 无法与汉字配对。

**字符来源**：西文、希腊文、西里尔文、越南文约 1,900 个码位来自 Inter；思源黑体画成全角的符号（中文引号、间隔号 ·、省略号、箭头、①②③ 等）保留思源黑体的写法。例外：± × ÷ ≈ ≠ ≤ ≥ 一律用 Inter，因为它们总和数字连用（1920×1080）。

**体积**：每个字重约 33,000 个字形（上限 65,535），TTF 约 11 MB。

**圆体算法**（`scripts/round_corners.py`）：
1. 先去除重叠，让笔画交接成为真实拐角，避免藏在其他笔画里的端头留下缺口；
2. 凸角的切线长度取一个竖笔宽度，短边上两个角在中点相遇，于是笔画端头成为半圆；
3. 凹角（笔画交接处）只倒很小的圆角（凸角的 15%）；
4. 每个圆角是真圆弧，用两段二次曲线绘制。

### 已知问题 / 下一步

- **中文引号与西文引号共用码位**：SC 版目前一律全角。M1 计划在拉丁文语境（`latn` 脚本）下自动换成 Inter 的引号，中文语境保持全角。
- **可变字体**：fontTools 的合并不支持可变字体。M1 改为在匹配好的字重上生成点结构一致的静态母版，再用 varLib 重建可变字体，并用 avar 修正非线性的字重映射。
- **圆体做成可变字体**：去重叠后，各字重的轮廓点结构可能不一致，无法插值。这是 M3 的核心技术难点。
- **其他**：发布版把 post 表改为 format 3 以减小体积；评估 Windows 小字号下西文的 hinting。

### 构建

```bash
pip install -r requirements.txt
scripts/build_m0.sh
```

`scripts/fetch_sources.sh` 下载固定版本的上游字体（Noto CJK `Sans2.004`、Inter `v4.1`）并校验 SHA-256。样张渲染需要 Node 与 Playwright。

| 脚本 | 作用 |
|---|---|
| `scripts/bake_inter.py` | 把带尾 l、等宽数字固化进 Inter 默认字形 |
| `scripts/match_weights.py` | 按笔画粗细计算字重对应关系 |
| `scripts/build_static.py` | 合并出一个静态字重 |
| `scripts/round_corners.py` | 从黑体生成圆体（测试子集） |
| `scripts/check_shaping.py` | 用 HarfBuzz 检查 OpenType 功能 |
| `specimen/` | 样张文本、生成与渲染 |

### 许可

SIL Open Font License 1.1，见 [OFL.txt](OFL.txt)。上游：Inter © The Inter Project Authors；Source Han Sans / Noto Sans CJK © Adobe，保留字体名 "Source"。
