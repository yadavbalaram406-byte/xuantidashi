#!/usr/bin/env python3
"""生成"职教产品选题论证大师 · 评分框架可行性分析"Word 文档"""

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import datetime

doc = Document()

# ── 全局样式 ──────────────────────────────────────────
style = doc.styles['Normal']
font = style.font
font.name = '微软雅黑'
font.size = Pt(10.5)
style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

# 页边距
for section in doc.sections:
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.8)

def heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = '微软雅黑'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    return h

def para(text, bold=False, italic=False, color=None, indent=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    if indent:
        p.paragraph_format.left_indent = Cm(0.8)
    run = p.add_run(text)
    run.font.name = '微软雅黑'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    if bold:
        run.bold = True
    if italic:
        run.italic = True
    if color:
        run.font.color.rgb = RGBColor(*color)
    return p

def bullet(text, level=0):
    p = doc.add_paragraph(style='List Bullet')
    p.clear()
    run = p.add_run(text)
    run.font.name = '微软雅黑'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    run.font.size = Pt(10.5)
    return p

def make_table(headers, rows, col_widths=None):
    """创建带样式的表格"""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # 表头
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ''
        p = cell.paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.name = '微软雅黑'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        # 蓝色背景
        shading = OxmlElement('w:shd')
        shading.set(qn('w:fill'), '004EA2')
        shading.set(qn('w:val'), 'clear')
        cell._element.get_or_add_tcPr().append(shading)

    # 数据行
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.rows[r + 1].cells[c]
            cell.text = ''
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            run.font.name = '微软雅黑'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
            run.font.size = Pt(9.5)
        # 斑马条纹
        if r % 2 == 1:
            for cell in table.rows[r + 1].cells:
                shading = OxmlElement('w:shd')
                shading.set(qn('w:fill'), 'F0F4FA')
                shading.set(qn('w:val'), 'clear')
                cell._element.get_or_add_tcPr().append(shading)

    doc.add_paragraph()  # spacer
    return table

def cell_bg(cell, color_hex):
    """设置单元格背景色"""
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), color_hex)
    shading.set(qn('w:val'), 'clear')
    cell._element.get_or_add_tcPr().append(shading)

# ══════════════════════════════════════════════════════════
#  文档正文
# ══════════════════════════════════════════════════════════

# ── 封面区 ──
doc.add_paragraph()
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run('职教产品选题论证大师')
run.bold = True
run.font.size = Pt(26)
run.font.color.rgb = RGBColor(0x00, 0x4E, 0xA2)
run.font.name = '微软雅黑'
run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = sub.add_run('评分框架可行性分析 · 讨论纪要')
run.font.size = Pt(16)
run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
run.font.name = '微软雅黑'
run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

meta = doc.add_paragraph()
meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = meta.add_run(f'教育科学出版社  ·  选题可行性智能论证平台\n文档日期：{datetime.date.today().strftime("%Y-%m-%d")}\n状态：供编辑部讨论反馈')
run.font.size = Pt(10)
run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
run.font.name = '微软雅黑'
run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_paragraph()
doc.add_paragraph()

# ── 一、背景 ──
heading('一、背景', level=1)
para('职教产品选题论证大师的目标是：把作者提交的 Word《选题申报单》，自动补齐市场竞品、读者画像、热点趋势、风险、效益五个维度的客观论证，生成可用于选题论证会的可行性报告。')
para('编辑部同事基于实际工作经验，手写了一版打分维度与权重框架。本文档针对这一框架，从"系统能否自动化实现"的角度逐项分析可行性，并提出改造建议，供编辑部讨论。')
para('核心问题：编辑日常的判断依赖大量外部信息检索与主观经验（如"去京东找同类书目录做人工对比"），系统能否替代或辅助这些环节？', bold=True)

# ── 二、原始框架总览 ──
heading('二、编辑部原始框架与权重', level=1)

make_table(
    ['一级维度', '权重', '子项', '子权重'],
    [
        ['1. 作者团队', '25%',
         '所属学校\n职称\n职务\n主编人数（≥3人）\n主编是否包含：学校专业带头人、企业技术专家、行业权威专家\n主编是否出版过国规、省规教材',
         '—'],
        ['2. 内容及特色', '45%',
         '① 内容（25%）：与国规、省规及大型出版社出版同类教材目录结构对比\n② 特色（20%）：岗课赛证、校企联合、精品课（国家级/省级/校级）、数字资源（视频/音频/文字/智能体）、呈现形式（活页式/工单式/手册式/项目任务式）',
         '内容 25% + 特色 20%'],
        ['3. 市场', '35%',
         '政策匹配度\n国家规划教材匹配程度\n开课院校数量及招生人数',
         '—'],
    ],
)

para('⚠️ 总权重：25% + 45% + 35% = 105%，需调整为 100%。', bold=True, color=(200, 50, 50))

# ── 三、逐维度可行性分析 ──
heading('三、逐维度可行性分析', level=1)

# 3.1 作者团队
heading('3.1 作者团队（25%）—— 可自动化程度：较高', level=2)
make_table(
    ['子项', '数据来源', '能否自动获取', '自动化难度', '备注'],
    [
        ['所属学校', '申报单 → "作者单位"字段', '✅ 可直接抽取', '低', 'Word 解析 + LLM 字段抽取'],
        ['职称', '申报单 → "职务职称"字段', '✅ 可直接抽取', '低', '同上'],
        ['职务', '申报单 → "职务职称"字段', '✅ 可直接抽取', '低', '同上'],
        ['主编人数 ≥3', '申报单可能只列第一主编', '⚠️ 部分可提取', '中', '需申报单增加"合作者信息"填写项；或外部搜索补充'],
        ['是否包含专业带头人/企业专家/行业权威', '申报单不会标注此类身份', '❌ 需外部验证', '中高',
         '需检索：学校官网师资页、知网作者成果、行业学会名录'],
        ['是否出版过国规/省规教材', '申报单一般不列完整著作清单', '❌ 需外部检索', '中高',
         '需对照教育部历次国规教材公示名单、电商/图书馆检索'],
    ],
)

para('小结：作者团队是三个维度中最"可自动化"的。前半段（学校/职称/职务）系统可直接从申报单抽取；后半段（权威性验证、国规经历）需要外部数据源检索 + LLM 综合判断，但逻辑线清晰，技术上可行。',
     bold=True)

# 3.2 内容及特色
heading('3.2 内容及特色（45%）—— 可自动化程度：困难', level=2)
para('这是整个框架中权重最高的维度（45%），但恰恰是最依赖人工经验判断、最难获取原始数据的环节。下面分两个子项讨论。',
     bold=True, color=(200, 50, 50))

heading('子项① 目录结构对比（25%）—— 全维度最大难点', level=3)
para('编辑的实际做法：去京东图书找同类书 → 找到目录 → 人工对比判断好坏。')
para('拆解为三步：')
make_table(
    ['步骤', '自动化难度', '详细说明'],
    [
        ['1. 找到同类书', '🟡 中等',
         'LLM + 电商搜索 API 可以做到，准确率取决于数据源覆盖度。但若选题方向较新或冷门，同类书样本可能很少。'],
        ['2. 获取完整目录', '🔴 困难',
         '京东/当当/天猫商品详情页通常不展示完整目录；豆瓣读书只展示简介和目录快照，且覆盖率参差不齐。完整目录一般只有出版社内部资料或部分图书的"试读页"才有。这是数据获取层面的硬伤。'],
        ['3. 对比判断"目录好不好"', '🔴 极难',
         '目录结构是否合理、知识覆盖是否全面、章节逻辑是否清晰——这些判断没有客观标准，高度依赖编辑对学科体系的深刻理解。LLM 可以做表面比较（如"覆盖了哪些主题"），但无法做出可靠的"好坏"判断。'],
    ],
)
para('核心矛盾：这是整个评分体系中权重最高的单项（独占 25%），但数据不可得 + 判断纯主观，系统最难做好。',
     bold=True, color=(200, 50, 50))

heading('子项② 特色（20%）—— 可自动化程度：中等', level=3)
make_table(
    ['子项', '能否自动判断', '说明'],
    [
        ['岗课赛证', '🟡 可抽取关键词', '申报单"选题特色"中可能提到"对接岗位""赛教融合"，LLM 可识别。但提到 ≠ 做到，需后期验证。'],
        ['校企联合', '🟡 可抽取关键词', '看申报单是否写明合作企业名称与参与方式。'],
        ['精品课（国家/省/校级）', '🟢 可抽取申报单文本\n🟡 验证需外部数据',
         '识别作者是否声称有精品课容易，但最终验证需查教育部/省级精品课公示名单。'],
        ['数字资源\n（视频/音频/文字/智能体）', '🟢 较易识别', '申报单通常会列配套资源清单，LLM 可做多标签分类。'],
        ['呈现形式\n（活页式/工单式/手册式/项目任务式）', '🟢 较易识别', '申报单或"选题特色"中通常会明确提及，LLM 可做多标签分类。'],
    ],
)
para('小结：特色维度相对可自动化——本质是从申报单文本做多标签分类。但需注意"声称有"和"已验证有"之间的差异，系统打分时应对二者做出区分。', bold=True)

# 3.3 市场
heading('3.3 市场（35%）—— 可自动化程度：中等（严重依赖外部数据源）', level=2)
make_table(
    ['子项', '可行性', '说明'],
    [
        ['政策匹配度', '🟡 中等',
         'LLM 可以将选题主题与政策文件库做语义匹配，输出匹配度分数并引用政策依据。前提：需要维护一个实时更新的政策文件索引库（至少涵盖教育部/卫健委/人社部等部委近 3-5 年文件）。没有这个库，LLM 只能"凭记忆猜测"，产出不可信。'],
        ['国规教材匹配程度', '🟡 中等',
         '需要对照教育部历次"十四五"职业教育国家规划教材目录，看选题方向是否在列、重叠度如何。需要获取并结构化国规教材目录数据（公开但需整理）。'],
        ['开课院校数量及招生人数', '🟡 中等偏难',
         '需要教育部专业备案数据 + 招生统计数据。高职专业开设情况可从专业备案公开数据获取，但数据采购和维护是持续成本。招生人数数据颗粒度因省份而异。'],
    ],
)
para('小结：市场维度的逻辑清晰可实现，但三个子项都严重依赖外部数据源。没有数据源时 LLM 只能"猜测"，产出不可信。数据源的获取与维护成本需要纳入项目预算。', bold=True)

# ── 四、核心矛盾总结 ──
heading('四、核心矛盾总结', level=1)

para('以下是按"系统可自动化程度"对三个维度的重新审视：', bold=True)

make_table(
    ['维度', '原始权重', '可自动化程度', '核心瓶颈'],
    [
        ['1. 作者团队', '25%', '⭐⭐⭐⭐ 较高', '后两个子项需外部检索，但逻辑清晰，可解'],
        ['2. 内容及特色\n　① 目录对比\n　② 特色识别', '45%\n　25%\n　20%',
         '⭐⭐ 较低\n　⭐ 极低\n　⭐⭐⭐ 中等',
         '目录数据不可得 + 好坏无客观标准\n特色标签识别可行，需区分"声称"与"已验证"'],
        ['3. 市场', '35%', '⭐⭐⭐ 中等（条件：有数据源）', '三个子项均依赖外部数据源采购与维护'],
    ],
)

para('')
para('关键发现：编辑部框架中权重最大的两个部分——"目录结构对比"（25%）和"市场"（35%），合计 60%，恰好是系统最难自动做好的环节。而系统能比较可靠做好的——作者团队基本信息抽取、特色标签识别——加起来权重只有约 45%。',
     bold=True, color=(200, 50, 50))
para('这说明：当前的权重分配与系统的自动化能力存在结构性错配，需要在框架设计层面做出调整。')

# ── 五、改造建议 ──
heading('五、改造建议', level=1)

heading('建议一：区分三种评分模式', level=2)
para('不要试图让系统在所有维度上都"自动打分"。把每个子项标记为三种模式之一：')
make_table(
    ['模式', '含义', '适用子项举例'],
    [
        ['🤖 系统自动', '系统从申报单抽取 + 外部数据佐证，直接给出分数', '学校、职称、职务、特色标签识别'],
        ['🤝 系统初判 + 人工确认', '系统给出初步判断和依据，编辑在论证会上确认或调整', '作者权威性、国规经历、政策匹配度'],
        ['👤 纯人工', '系统只整理展示申报单相关内容，分数由编辑填入', '目录结构对比（如果数据不可得）'],
    ],
)

heading('建议二："目录结构对比"需要降维或替换', level=2)
para('当前"目录结构对比"独占 25%，但数据获取和判断都极难。提供两个替代思路：', bold=True)

para('方案 A（务实可行）：改为"选题内容完整度"', bold=True)
bullet('系统的做法：从申报单中提取"内容提要"和"目录"（如果申报单附了目录信息），LLM 评估知识体系覆盖是否合理、结构是否完整。')
bullet('优点：不需要外部竞品目录数据，完全基于申报单自身内容判断。')
bullet('缺点：失去了"横向对比"的维度，更偏向"自洽性检查"。')

para('方案 B（理想但依赖数据）：保留对比逻辑，改用已知标准框架',
     bold=True)
bullet('不扒电商竞品目录，改为对照"专业教学标准"中规定的课程内容要求做对比。')
bullet('例如：高职"婴幼儿托育服务与管理"专业教学标准里明确了哪些核心课程和知识点，系统将选题目录与这些标准做覆盖度对比。')
bullet('优点：对比基准客观、公开、权威。')
bullet('缺点：依赖教学标准的结构化数据，需要人工整理一次，后续更新频率低。')

heading('建议三：权重重新分配（供讨论的参考方案）', level=2)
para('调整为 100%，且与"可自动化程度"对齐：')

make_table(
    ['维度', '建议权重', '模式', '说明'],
    [
        ['作者团队', '20%', '系统自动 + 人工确认', '前半段自动，权威性/国规经历需检索后人工确认'],
        ['内容质量（原"目录对比"改造）', '20%', '系统初判 + 人工确认',
         '改为"内容完整度与结构合理性"，基于申报单自身 + 教学标准对照'],
        ['特色与创新', '20%', '系统自动识别 + 人工确认', '标签自动识别，提供证据引用；编辑确认有效性'],
        ['市场匹配', '25%', '系统初判 + 人工确认', '需外部数据源支撑，系统出参考分，编辑讨论定分'],
        ['政策与国规契合', '15%', '系统初判 + 外部数据', '需政策文件库 + 国规目录数据'],
    ],
)

# ── 六、待讨论的关键问题 ──
heading('六、请编辑部同事重点讨论的问题', level=1)

para('1. 产品定位确认', bold=True)
bullet('系统是"直接打出最终分数"，还是"给出每个维度的参考分数和依据，编辑讨论调整后定分"？')
bullet('注：产品设计文档的初衷是后者——系统是"论证助手"而非"决策机器"，最终拍板权始终在编辑。')

para('')
para('2. 目录结构对比怎么处理？', bold=True)
bullet('接受方案 A（改为内容完整度），还是方案 B（对照教学标准），还是坚持保留电商竞品目录对比？')
bullet('如果坚持保留，编辑部是否有已知的数据来源可以获得完整目录？')

para('')
para('3. 打分粒度需要细化到什么程度？', bold=True)
bullet('目前只有维度框架，没有每个子项的具体打分尺度。')
bullet('例如："主编有国规教材"是加多少分（+5/+10）？"学校为双高院校"是否有加分？')
bullet('需要编辑部出一个更细的打分细则（哪怕是一版草稿），才能进入技术实现阶段。')

para('')
para('4. 外部数据源的优先级', bold=True)
bullet('市场维度的落地需要采购/接入外部数据。优先搞定哪些数据源？')
bullet('建议优先级：① 教育部国规教材目录（公开，需整理）→ ② 政策文件库索引 → ③ 专业备案与招生数据 → ④ 电商/行业销售数据')

# ── 七 ──
heading('七、下一步', level=1)
bullet('编辑部反馈讨论结果（特别是第六部分的四个问题）。')
bullet('基于反馈，我们出一版修正后的评分框架 + 打分细则草案。')
bullet('细则确认后，进入技术方案设计——评分引擎的数据结构、LLM Prompt 设计、外部数据接入方案。')

doc.add_paragraph()
doc.add_paragraph()

# 分隔线
hr = doc.add_paragraph()
hr.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = hr.add_run('— — —')
run.font.color.rgb = RGBColor(0xAA, 0xAA, 0xAA)

footer = doc.add_paragraph()
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = footer.add_run('本文档由职教产品选题论证大师项目组生成，供编辑部内部讨论使用。\n教育科学出版社')
run.font.size = Pt(9)
run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
run.font.name = '微软雅黑'
run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

# ── 保存 ──
output_path = '/Users/gemini/vscode/xuantidashi/评分框架可行性分析_讨论纪要.docx'
doc.save(output_path)
print(f'✅ Word 文档已生成: {output_path}')
