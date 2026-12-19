"""Write specimen/specimen.html: rule checks, UI, long-form, subtitles, weights, regions, variable."""
import html
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sample_text as T  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from naming import REGIONS, WEIGHTS, family_name, ps_family, ps_name  # noqa: E402

STYLES = [s for s, _ in WEIGHTS]
FACES = {"NOTO": "../sources/download/NotoSansSC-VF.ttf"}
for _s in STYLES:
    FACES[f"H-{_s}"] = f"../build/fonts/SC/{ps_name('SC', _s)}.ttf"                # 黑体 (gothic)
    FACES[f"Y-{_s}"] = f"../build/fonts/SC/{ps_name('SC', _s, rounded=True)}.ttf"  # 圆体 (rounded)
for _r in REGIONS:
    FACES[f"H-{_r}"] = f"../build/fonts/{_r}/{ps_name(_r, 'Regular')}.ttf"
    FACES[f"Y-{_r}"] = f"../build/fonts/{_r}/{ps_name(_r, 'Regular', rounded=True)}.ttf"
FACES["H-VF"] = f"../build/fonts/SC/{ps_family('SC', variable=True)}.ttf"
FACES["Y-VF"] = f"../build/fonts/SC/{ps_family('SC', rounded=True, variable=True)}.ttf"
HEI, YUAN = family_name("SC"), family_name("SC", rounded=True)

# Characters whose standard form differs between the regions, then a line in each script.
REGION_CHARS = "骨 直 角 次 令 写 返 述 叶 门 鼻"
REGION_LINE = {"SC": "简体中文", "TC": "繁體中文（臺灣）", "HK": "繁體中文（香港）",
               "JP": "日本語のテキスト", "KR": "한국어 텍스트"}
VF_WEIGHTS = [100, 250, 400, 550, 700, 900]

e = html.escape


def ui_card(font_r, font_b, title):
    rows = "".join(
        f'<div class="row"><span>{e(t)}</span></div>' for t in T.UI
    )
    return f"""<div class="card" style="font-family:{font_r}">
  <div class="cap">{e(title)}</div>
  <div class="ttl" style="font-family:{font_b}">账户与安全</div>
  {rows}
  <div class="btns"><span class="btn" style="font-family:{font_b}">确定</span><span class="btn ghost">取消</span></div>
</div>"""


def subtitle(font, title):
    lines = "<br>".join(e(s) for s in T.SUBTITLES)
    return f"""<div class="video"><div class="cap light">{e(title)}</div>
  <div class="sub" style="font-family:{font}">{lines}</div></div>"""


def outline(px=2.5, color="#000"):
    """Subtitle-style outline from 16 shadows (text-stroke would eat into the glyph)."""
    import math
    parts = [f"{px*math.cos(a*math.pi/8):.2f}px {px*math.sin(a*math.pi/8):.2f}px 0 {color}" for a in range(16)]
    return ",".join(parts + ["0 2px 6px #0008"])


def main():
    faces = "\n".join(f"@font-face{{font-family:'{k}';src:url('{v}')}}" for k, v in FACES.items())
    check_rows = ""
    for label, fam, feat in [("思源黑体原版", "NOTO", ""), (f"{HEI}", "H-Regular", ""),
                             (f"{YUAN}", "Y-Regular", "")]:
        check_rows += f"""<tr><td class="lab">{label}</td>
<td style="font-family:'{fam}'" class="big">I l 1 a g 0 O</td>
<td style="font-family:'{fam}'" class="nums">1111.11<br>8888.88<br>¥1,369.40</td></tr>"""

    ladder = "".join(
        f"""<tr><td class="lab">{st} {w}</td><td style="font-family:'H-{st}'">黑体 永国慧 Rag 1280</td>
<td style="font-family:'Y-{st}'">圆体 永国慧 Rag 1280</td></tr>""" for st, w in WEIGHTS)

    regions = "".join(
        f"""<tr><td class="lab">{e(family_name(r))}</td>
<td style="font-family:'H-{r}'">{REGION_CHARS}<div class="loc">{e(REGION_LINE[r])}</div></td>
<td style="font-family:'Y-{r}'">{REGION_CHARS}<div class="loc">{e(REGION_LINE[r])}</div></td></tr>"""
        for r in REGIONS)

    variable = "".join(
        f"""<tr><td class="lab">wght {w}</td>
<td style="font-family:'H-VF';font-variation-settings:'wght' {w}">永国慧 Rag 1280</td>
<td style="font-family:'Y-VF';font-variation-settings:'wght' {w}">永国慧 Rag 1280</td></tr>"""
        for w in VF_WEIGHTS)

    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>
{faces}
body{{margin:0;padding:28px 36px;background:#f4f4f2;color:#1b1b1b;font-family:'H-Regular'}}
h2{{font:600 15px 'H-Bold';letter-spacing:.04em;color:#555;margin:34px 0 12px}}
table{{border-collapse:collapse;background:#fff}} td{{padding:10px 18px;border-bottom:1px solid #e5e5e5}}
.lab{{font-size:14px;color:#555;width:230px}} .big{{font-size:56px;letter-spacing:.06em}}
.nums{{font-size:22px;text-align:right;line-height:1.3;background:#fff7d6}}
.grid{{display:flex;gap:22px;flex-wrap:wrap}}
.card{{background:#fff;border-radius:14px;padding:18px 22px;width:390px;box-shadow:0 1px 3px #0001;font-size:15px}}
.cap{{font:12px 'H-Regular';color:#888;margin-bottom:8px}} .cap.light{{color:#bbb}}
.ttl{{font-size:20px;margin-bottom:6px}} .row{{padding:9px 0;border-bottom:1px solid #eee;font-variant-numeric:normal}}
.btns{{margin-top:14px;display:flex;gap:10px}} .btn{{background:#1b1b1b;color:#fff;border-radius:8px;padding:7px 18px}}
.btn.ghost{{background:#eee;color:#1b1b1b}}
.long{{background:#fff;padding:22px 28px;border-radius:14px;width:764px;font-size:17px;line-height:1.8}}
.video{{width:820px;height:190px;border-radius:14px;position:relative;
  background:linear-gradient(135deg,#6b8fb5 0%,#e9d7a8 45%,#f4f1ea 60%,#3d5c3a 100%);padding:10px 16px;box-sizing:border-box}}
.sub{{position:absolute;left:0;right:0;bottom:18px;text-align:center;font-size:30px;line-height:1.35;color:#fff;
  text-shadow:{outline()}}}
.mix{{background:#fff;padding:14px 22px;border-radius:14px;font-size:46px;width:776px}}
.ladder td{{font-size:34px;padding:8px 18px}}
.regions td{{font-size:30px;padding:10px 18px;letter-spacing:.05em}} .loc{{font-size:17px;color:#666;letter-spacing:0;margin-top:4px}}
</style></head><body>
<h2>1　字形规则：I 无衬线、l 带尾、g 单层、1 弯旗、6 9 开口、数字等宽（黄底右对齐）</h2>
<table>{check_rows}</table>

<h2>2　界面</h2>
<div class="grid">{ui_card("'H-Regular'", "'H-Bold'", HEI)}{ui_card("'Y-Regular'", "'Y-Bold'", YUAN)}</div>

<h2>3　长文阅读（17px，行距 1.8）</h2>
<div class="grid"><div class="long" style="font-family:'H-Regular'"><div class="cap">{HEI} Regular</div>{e(T.LONG)}</div>
<div class="long" style="font-family:'Y-Regular'"><div class="cap">{YUAN} Regular</div>{e(T.LONG)}</div></div>

<h2>4　字幕（Bold，30px，黑色描边）</h2>
<div class="grid">{subtitle("'H-Bold'", HEI + " Bold")}{subtitle("'Y-Bold'", YUAN + " Bold")}</div>

<h2>5　中西文混排：基线与字高</h2>
<div class="grid"><div class="mix" style="font-family:'H-Regular'">字体 Typography 2026 年 Il1 混排</div>
<div class="mix" style="font-family:'Y-Regular'">字体 Typography 2026 年 Il1 混排</div></div>

<h2>6　字重：Thin 到 Black 九档（左黑体，右圆体）</h2>
<table class="ladder">{ladder}</table>

<h2>7　地区字形：同一批字在五个地区版本里的写法（Regular）</h2>
<table class="regions">{regions}</table>

<h2>8　可变字体：{e(family_name("SC", variable=True))} / {e(family_name("SC", rounded=True, variable=True))}，任意字重</h2>
<table class="ladder">{variable}</table>
</body></html>"""
    with open(os.path.join(HERE, "specimen.html"), "w", encoding="utf-8") as f:
        f.write(page)


if __name__ == "__main__":
    main()
