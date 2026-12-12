# FactLens beta 冲刺发布会 PPT 生成脚本
# 输出: docs/beta/FactLens-beta冲刺发布会.pptx
# 用法: python tools/ppt/build_ppt.py

import pathlib
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = pathlib.Path(__file__).resolve().parents[2]
ASSETS = ROOT / "docs" / "beta" / "assets"
OUT = ROOT / "docs" / "beta" / "FactLens-beta冲刺发布会.pptx"

# ---- 品牌色 ----
DARK = RGBColor(0x34, 0x4B, 0x40)      # 深绿
DARK2 = RGBColor(0x2A, 0x3D, 0x34)
CREAM = RGBColor(0xF7, 0xF6, 0xF2)     # 米白
ACCENT = RGBColor(0x7FB, 0x69) if False else RGBColor(0x4A, 0x8C, 0x6F)  # 中绿
GOLD = RGBColor(0xD9, 0xA4, 0x41)      # 点缀金
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GRAY = RGBColor(0x8A, 0x97, 0x90)
RED = RGBColor(0xC0, 0x5B, 0x4E)

FONT = "微软雅黑"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

SW, SH = prs.slide_width, prs.slide_height


def add_slide(bg=CREAM):
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    r.fill.solid()
    r.fill.fore_color.rgb = bg
    r.line.fill.background()
    r.shadow.inherit = False
    return s


def txbox(slide, x, y, w, h, text, size=18, color=DARK, bold=False,
          align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.15, font=FONT):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = align
    p.line_spacing = line_spacing
    for run in p.runs:
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
    return tb


def rect(slide, x, y, w, h, fill, line_color=None, shape=MSO_SHAPE.RECTANGLE):
    r = slide.shapes.add_shape(shape, x, y, w, h)
    r.fill.solid()
    r.fill.fore_color.rgb = fill
    if line_color is None:
        r.line.fill.background()
    else:
        r.line.color.rgb = line_color
        r.line.width = Pt(1)
    r.shadow.inherit = False
    return r


def chip(slide, x, y, w, h, text, fill, color=WHITE, size=13, bold=True):
    r = rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    r.adjustments[0] = 0.5
    tf = r.text_frame
    tf.word_wrap = False
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = PP_ALIGN.CENTER
    for run in p.runs:
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
    return r


def title_bar(slide, kicker, title, num=None):
    rect(slide, 0, 0, SW, Inches(0.14), ACCENT)
    txbox(slide, Inches(0.7), Inches(0.45), Inches(11.9), Inches(0.4), kicker,
          size=13, color=ACCENT, bold=True)
    txbox(slide, Inches(0.7), Inches(0.78), Inches(11.9), Inches(0.9), title,
          size=34, color=DARK, bold=True)
    if num:
        txbox(slide, Inches(12.2), Inches(0.5), Inches(0.8), Inches(0.6), num,
              size=14, color=GRAY, bold=True, align=PP_ALIGN.RIGHT)


def pic(slide, path, x, y, w=None, h=None):
    return slide.shapes.add_picture(str(path), x, y, width=w, height=h)


# ============ 1. 封面 ============
s = add_slide(DARK)
rect(s, 0, Inches(7.36), SW, Inches(0.14), GOLD)
txbox(s, Inches(1.0), Inches(1.6), Inches(11.3), Inches(0.6),
      "SOFTWARE ENGINEERING · BETA SPRINT", size=16, color=GOLD, bold=True)
txbox(s, Inches(1.0), Inches(2.15), Inches(11.3), Inches(1.6),
      "FactLens 事实透镜", size=66, color=WHITE, bold=True)
txbox(s, Inches(1.0), Inches(3.55), Inches(11.3), Inches(0.7),
      "AI 多领域虚假信息鉴别智能体", size=28, color=RGBColor(0xCD, 0xD6, 0xF4))
txbox(s, Inches(1.0), Inches(4.35), Inches(11.3), Inches(0.5),
      "让真相，清晰一点。", size=20, color=RGBColor(0x9E, 0xAB, 0xA4))
txbox(s, Inches(1.0), Inches(5.6), Inches(11.3), Inches(0.5),
      "团队 FactLens · 计科 24 级 56 班 · 2026 年 12 月", size=15, color=GRAY)

# ============ 2. 痛点 ============
s = add_slide()
title_bar(s, "WHY", "一条传言，可以造成真实的伤害", "02")
cases = [
    ("塑料紫菜", "2017 年", "企业遭退货、行业受损", RED),
    ("抢盐风波", "2023 年", "部分地区集中抢购食盐", RED),
    ("双黄连", "2020 年", "公众连夜排队抢购", RED),
]
for i, (name, year, impact, c) in enumerate(cases):
    x = Inches(0.7 + i * 4.15)
    card = rect(s, x, Inches(2.1), Inches(3.75), Inches(3.3), WHITE)
    chip(s, x + Inches(0.25), Inches(2.35), Inches(1.5), Inches(0.42), year, DARK)
    txbox(s, x + Inches(0.25), Inches(2.95), Inches(3.25), Inches(0.7), name,
          size=26, bold=True, color=DARK)
    txbox(s, x + Inches(0.25), Inches(3.75), Inches(3.25), Inches(1.4), impact,
          size=17, color=c)
txbox(s, Inches(0.7), Inches(5.85), Inches(11.9), Inches(0.9),
      "核实一条信息的成本很高：搜什么？信哪个来源？结论敢不敢下？", size=22, color=DARK, bold=True,
      align=PP_ALIGN.CENTER)
txbox(s, Inches(0.7), Inches(6.55), Inches(11.9), Inches(0.6),
      "FactLens 把「拆解断言 → 多源检索 → AI 判定 → 透明报告」变成一次点击。", size=18, color=ACCENT,
      align=PP_ALIGN.CENTER, bold=True)

# ============ 3. 产品定位 ============
s = add_slide()
title_bar(s, "WHAT", "一句话，换一份带证据链的核查报告", "03")
steps = [
    ("01", "输入说法", "一句话 / 一段文字，不超过 2000 字"),
    ("02", "拆解断言", "AI 把说法拆成 1~3 条可核查断言"),
    ("03", "多源检索", "搜索引擎 + 百科多源交叉检索证据"),
    ("04", "AI 判定", "四类结论：属实 / 不实 / 部分属实 / 无法核实"),
    ("05", "透明报告", "支持与反驳证据、不确定因素、全部来源可点开复核"),
]
for i, (n, t, d) in enumerate(steps):
    x = Inches(0.7 + i * 2.44)
    rect(s, x, Inches(2.2), Inches(2.14), Inches(2.7), WHITE)
    rect(s, x, Inches(2.2), Inches(2.14), Inches(0.1), ACCENT)
    txbox(s, x + Inches(0.2), Inches(2.5), Inches(1.7), Inches(0.5), n,
          size=24, bold=True, color=ACCENT)
    txbox(s, x + Inches(0.2), Inches(3.05), Inches(1.8), Inches(0.6), t,
          size=19, bold=True)
    txbox(s, x + Inches(0.2), Inches(3.7), Inches(1.8), Inches(1.1), d,
          size=12.5, color=GRAY, line_spacing=1.25)
txbox(s, Inches(0.7), Inches(5.6), Inches(11.9), Inches(1.0),
      "报告八大模块：核查内容 / 分析摘要 / 分析理由 / 支持证据 / 反驳证据 / 不确定因素 / 现实影响 / 参考来源",
      size=16, color=DARK, align=PP_ALIGN.CENTER)
txbox(s, Inches(0.7), Inches(6.35), Inches(11.9), Inches(0.6),
      "免费、无需注册、浏览器即开即用", size=16, color=ACCENT, bold=True, align=PP_ALIGN.CENTER)

# ============ 4. 杀手级功能 ①：现实影响 ============
s = add_slide(DARK)
rect(s, 0, Inches(7.36), SW, Inches(0.14), GOLD)
chip(s, Inches(0.7), Inches(0.5), Inches(2.6), Inches(0.45), "杀手级功能 ①", GOLD, color=DARK)
txbox(s, Inches(0.7), Inches(1.15), Inches(11.9), Inches(0.8),
      "别的工具告诉你「是真是假」，FactLens 告诉你「信了它会怎样」", size=30, color=WHITE, bold=True)
points = [
    ("历史相关事件", "被检索证据证实、真实发生过的相关事件，每条都链接到本次核查的来源，对不上的条目一律丢弃"),
    ("潜在影响", "相信该说法可能带来的现实后果，统一标注「推测」，与已证实的事实严格区分"),
    ("资料不足说明", "没有可靠资料时明确说明缺口，绝不凑一段没有依据的内容"),
]
for i, (t, d) in enumerate(points):
    y = Inches(2.35 + i * 1.05)
    txbox(s, Inches(0.7), y, Inches(2.6), Inches(0.5), t, size=20, bold=True, color=GOLD)
    txbox(s, Inches(3.45), y, Inches(5.6), Inches(0.9), d, size=15, color=RGBColor(0xE3, 0xE8, 0xE4),
          line_spacing=1.3)
if (ASSETS / "04-impact.png").exists():
    pic(s, ASSETS / "04-impact.png", Inches(9.2), Inches(2.1), h=Inches(4.9))
txbox(s, Inches(0.7), Inches(6.3), Inches(8.3), Inches(0.7),
      "“核查工具不该只给结论，还要让人看清信错一次的代价。”", size=16, color=GRAY)

# ============ 5. 杀手级功能 ②：证据链透明 + 防编造 ============
s = add_slide()
title_bar(s, "杀手级功能 ②", "每一句结论，都能点开证据复核", "05")
txbox(s, Inches(0.7), Inches(1.85), Inches(11.9), Inches(0.6),
      "大模型会幻觉，FactLens 用工程手段管住它：", size=18, color=GRAY)
items = [
    ("来源强约束", "历史事件必须逐字对上本次检索到的链接，对不上就丢弃；潜在影响没有可靠依据时禁止附来源"),
    ("判定有门槛", "结论只有四档，证据不足一律「暂无法核实」；间接推理必须写明中间环节"),
    ("报告可复核", "全部参考来源列在报告末尾，支持/反驳证据与来源一一对应，点开即可核对原文"),
]
for i, (t, d) in enumerate(items):
    y = Inches(2.6 + i * 1.25)
    rect(s, Inches(0.7), y, Inches(11.9), Inches(1.05), WHITE)
    rect(s, Inches(0.7), y, Inches(0.09), Inches(1.05), ACCENT)
    txbox(s, Inches(1.0), y + Inches(0.12), Inches(2.4), Inches(0.8), t, size=20, bold=True, color=DARK)
    txbox(s, Inches(3.6), y + Inches(0.12), Inches(8.8), Inches(0.85), d, size=15, color=GRAY,
          line_spacing=1.3)
if (ASSETS / "05-sources.png").exists():
    pic(s, ASSETS / "05-sources.png", Inches(8.9), Inches(5.35), h=Inches(1.9))

# ============ 6. 杀手级功能 ③：诚实的「不知道」 ============
s = add_slide()
title_bar(s, "杀手级功能 ③", "查不到就说查不到——诚实也是卖点", "06")
txbox(s, Inches(0.7), Inches(1.9), Inches(11.9), Inches(0.6),
      "当检索证据与说法无关或不足时，FactLens 宁可给「暂无法核实」，也不编一个看起来漂亮的结论。",
      size=18, color=DARK, bold=True)
if (ASSETS / "07-error-banner.png").exists():
    pic(s, ASSETS / "07-error-banner.png", Inches(0.7), Inches(2.7), h=Inches(3.0))
txbox(s, Inches(6.6), Inches(2.8), Inches(6.0), Inches(3.0),
      "✓ 请求失败 / 超时 → 错误横幅 + 一键重试（beta 新增）\n\n"
      "✓ 后端服务不可用 → 前端明确提示，不装死\n\n"
      "✓ 发布会现场网络抖动也不翻车", size=17, color=DARK, line_spacing=1.5)

# ============ 7. 工程亮点 ============
s = add_slide()
title_bar(s, "ENGINEERING", "不只会做演示，工程质量也拿得出手", "07")
stats = [
    ("62", "pytest 自动化单元测试\n5 个关键模块全部覆盖"),
    ("185 KB", "JS 单包体积\n（500 KB → 185 KB，gzip 70 KB）"),
    ("8 / 8", "TXT 报告模块完整性\n下载文件与页面逐项核对"),
]
for i, (num, desc) in enumerate(stats):
    x = Inches(0.7 + i * 4.15)
    rect(s, x, Inches(2.1), Inches(3.75), Inches(2.2), WHITE)
    txbox(s, x + Inches(0.25), Inches(2.3), Inches(3.2), Inches(0.9), num,
          size=40, bold=True, color=ACCENT)
    txbox(s, x + Inches(0.25), Inches(3.25), Inches(3.2), Inches(0.95), desc,
          size=14, color=GRAY, line_spacing=1.3)
if (ASSETS / "09-pytest.png").exists():
    pic(s, ASSETS / "09-pytest.png", Inches(0.7), Inches(4.6), h=Inches(2.5))
txbox(s, Inches(6.3), Inches(4.9), Inches(6.3), Inches(1.5),
      "测试隔离外部网络（mock 检索接口），每次改动都能稳定回归；\n"
      "每个 alpha 遗留缺陷都有对应的测试用例，防止悄悄复发。", size=15, color=GRAY, line_spacing=1.4)

# ============ 8. 现场演示 ============
s = add_slide(DARK)
rect(s, 0, Inches(7.36), SW, Inches(0.14), GOLD)
txbox(s, Inches(0.7), Inches(2.3), Inches(11.9), Inches(1.2),
      "接下来，请两位同学上台体验", size=44, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
txbox(s, Inches(0.7), Inches(3.8), Inches(11.9), Inches(0.7),
      "输入任意想核查的说法，或从「塑料紫菜 / 抢盐 / 双黄连」案例卡片一键填入",
      size=19, color=RGBColor(0xCD, 0xD6, 0xF4), align=PP_ALIGN.CENTER)
txbox(s, Inches(0.7), Inches(5.0), Inches(11.9), Inches(0.7),
      "factlens-dn7.pages.dev · doinb1234.github.io/FactLens/app/", size=16, color=GOLD,
      align=PP_ALIGN.CENTER)

# ============ 9. 未来计划 ============
s = add_slide()
title_bar(s, "ROADMAP", "未来改进方向和发展计划", "09")
plans = [
    ("多源交叉核实", "接入更多稳定公开检索源，让「多条来源」真正来自多个独立渠道"),
    ("统计面板", "核查次数、结论分布、热门谣言排行（alpha 已列入，后续迭代排期）"),
    ("账号体系", "历史记录上云、跨设备同步、管理后台与证据源注册表"),
    ("分享卡片", "一键生成核查报告长图，方便传播澄清结论"),
    ("谣言案例库", "沉淀常见谣言与权威辟谣链接，为新核查提供先验参考"),
]
for i, (t, d) in enumerate(plans):
    y = Inches(2.0 + i * 0.95)
    rect(s, Inches(0.7), y, Inches(11.9), Inches(0.78), WHITE)
    txbox(s, Inches(1.0), y + Inches(0.14), Inches(2.6), Inches(0.5), t, size=17, bold=True, color=DARK)
    txbox(s, Inches(3.8), y + Inches(0.14), Inches(8.6), Inches(0.55), d, size=13.5, color=GRAY)

# ============ 10. 团队 ============
s = add_slide()
title_bar(s, "TEAM", "团队 FactLens", "10")
members = [
    ("刘心怡", "智能体与后端"), ("杨添媛", "前端开发与测试"), ("吴纯瑶", "产品设计"),
    ("李晨昀", "智能体与后端"), ("依木拉木·阿不都苏力", "检索与证据"), ("艾力夏提·艾海买提", "前端与测试"),
    ("杨宗林", "前端与测试"),
]
for i, (name, role) in enumerate(members):
    x = Inches(0.7 + (i % 4) * 3.1)
    y = Inches(2.2 + (i // 4) * 1.9)
    rect(s, x, y, Inches(2.8), Inches(1.6), WHITE)
    txbox(s, x + Inches(0.2), y + Inches(0.25), Inches(2.4), Inches(0.6), name,
          size=19, bold=True, color=DARK)
    txbox(s, x + Inches(0.2), y + Inches(0.85), Inches(2.4), Inches(0.5), role,
          size=13, color=ACCENT)
txbox(s, Inches(0.7), Inches(6.3), Inches(11.9), Inches(0.6),
      "GitHub: github.com/yyue62353-lab/FactLens", size=15, color=GRAY, align=PP_ALIGN.CENTER)

# ============ 11. 结尾 ============
s = add_slide(DARK)
rect(s, 0, Inches(7.36), SW, Inches(0.14), GOLD)
txbox(s, Inches(0.7), Inches(2.6), Inches(11.9), Inches(1.0),
      "谢谢 · 欢迎提问", size=48, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
txbox(s, Inches(0.7), Inches(3.9), Inches(11.9), Inches(0.6),
      "体验入口：factlens-dn7.pages.dev · doinb1234.github.io/FactLens/app/",
      size=16, color=GOLD, align=PP_ALIGN.CENTER)
txbox(s, Inches(0.7), Inches(4.7), Inches(11.9), Inches(0.6),
      "仓库：github.com/yyue62353-lab/FactLens", size=14, color=GRAY, align=PP_ALIGN.CENTER)

prs.save(OUT)
print("PPT 已生成:", OUT)
