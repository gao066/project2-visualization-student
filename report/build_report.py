"""Build the experiment report as a .docx that follows the SZU LaTeX template layout.

Cover page -> body (target: 7 pages including figures) -> marking page.
Run:  python report/build_report.py      (needs python-docx)
"""
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
FIGS = ROOT / "report" / "figs"
OUT = ROOT / "report" / "实验报告_高晨翔_2025681114.docx"

SONG, HEI, LATIN = "宋体", "黑体", "Times New Roman"
INK = RGBColor(0x1A, 0x1A, 0x1A)


# ---------------------------------------------------------------- low level helpers
def set_run_font(run, name=SONG, size=12, bold=False, color=INK):
    run.font.name = LATIN
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)


def cell_borders(cell, edges):
    """edges: dict like {'bottom': 8} (eighths of a point)."""
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    for edge, sz in edges.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single" if sz else "none")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:color"), "1A1A1A")
        borders.append(el)


TBLPR_ORDER = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
               "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd",
               "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook"]


def tblpr_insert(tblPr, element):
    """Insert into w:tblPr at the position the schema requires, or Word drops it."""
    tag = element.tag.split("}")[1]
    for child in tblPr:
        if TBLPR_ORDER.index(child.tag.split("}")[1]) > TBLPR_ORDER.index(tag):
            child.addprevious(element)
            return
    tblPr.append(element)


def table_borders(table, top=12, bottom=12, header=6):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge, sz in (("top", top), ("bottom", bottom),
                     ("left", 0), ("right", 0), ("insideH", 0), ("insideV", 0)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single" if sz else "none")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:color"), "1A1A1A")
        borders.append(el)
    tblpr_insert(tblPr, borders)
    for cell in table.rows[0].cells:
        cell_borders(cell, {"bottom": header})


def body_para(doc, text, indent=True, space_after=2):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.1
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Pt(24)
    set_run_font(p.add_run(text), SONG, 12)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph(style="Heading 1" if level == 1 else "Heading 2")
    pf = p.paragraph_format
    pf.space_before = Pt(8 if level == 1 else 6)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    pf.line_spacing = 1.1
    set_run_font(p.add_run(text), HEI, 14 if level == 1 else 12, bold=True)
    return p


def figure(doc, path, caption, width_cm):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_before = Pt(2)
    c.paragraph_format.space_after = Pt(4)
    set_run_font(c.add_run(caption), SONG, 10.5)


def table_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    set_run_font(p.add_run(text), SONG, 10.5, bold=True)


def data_table(doc, header, rows, widths):
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    tblPr = t._tbl.tblPr
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
    tblpr_insert(tblPr, tblW)
    for grid_col, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        grid_col.set(qn("w:w"), str(int(w * 567)))

    for r, values in enumerate([header] + rows):
        for c, value in enumerate(values):
            cell = t.cell(r, c)
            cell.width = Cm(widths[c])
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.05
            set_run_font(p.add_run(value), SONG, 10.5, bold=(r == 0))
    table_borders(t)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


# ---------------------------------------------------------------- cover page
def cover(doc, fields):
    for _ in range(2):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = p.add_run("深圳大学实验报告")
    set_run_font(title_run, HEI, 30, bold=True)
    spacing = OxmlElement("w:spacing")
    spacing.set(qn("w:val"), "160")   # character spacing, twentieths of a point
    title_run._element.get_or_add_rPr().append(spacing)

    doc.add_paragraph()
    doc.add_paragraph()

    t = doc.add_table(rows=len(fields), cols=4)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for r, (label, value, extra) in enumerate(fields):
        t.rows[r].height = Cm(1.15)
        if extra is None:
            cells = [(0, label), (1, value), (2, None), (3, None)]
            merged = t.cell(r, 1).merge(t.cell(r, 3))
            cells = [(0, label), (1, value)]
            target = [t.cell(r, 0), merged]
            values = [label, value]
        else:
            label2, value2 = extra
            target = [t.cell(r, c) for c in range(4)]
            values = [label, value, label2, value2]
        for c, cell in enumerate(target):
            cell.vertical_alignment = 1
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            if c in (1, 3):
                cell_borders(cell, {"bottom": 8})
            set_run_font(p.add_run(values[c]), SONG, 13, bold=(c % 2 == 0))

    for cell in t.columns[0].cells:
        cell.width = Cm(3.4)
    for cell in t.columns[2].cells:
        cell.width = Cm(2.0)

    for _ in range(3):
        doc.add_paragraph()
    tail = doc.add_paragraph()
    tail.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(tail.add_run("教务处制"), HEI, 15)


# ---------------------------------------------------------------- marking page
def marking_page(doc):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = t.cell(0, 0)
    cell.width = Cm(12.4)
    t.rows[0].height = Cm(22.0)
    cell_borders(cell, {"top": 14, "bottom": 14, "left": 14, "right": 14})
    cell.paragraphs[0]._element.getparent().remove(cell.paragraphs[0]._element)

    def line(text, size=12, bold=False, before=0, after=0, align=WD_ALIGN_PARAGRAPH.LEFT):
        p = cell.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.2
        set_run_font(p.add_run(text), SONG, size, bold=bold)

    line("指导教师批阅意见：", 12, bold=True, before=10, after=150)
    line("成绩评定：", 12, bold=True, after=70)
    line("指导教师签字：", 12, align=WD_ALIGN_PARAGRAPH.RIGHT, after=18)
    line("年        月        日", 12, align=WD_ALIGN_PARAGRAPH.RIGHT, before=6)
    line("备注：", 12, bold=True, before=120, after=6)
    line("1、报告内的项目或内容设置，可根据实际情况加以调整和补充。", 9.5)
    line("2、教师批改学生实验报告时间应在学生提交实验报告时间后 10 日内。", 9.5)


def new_page(doc):
    """Start a new page with a section break: no stray empty paragraph is left behind."""
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    for attr in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, attr, Cm(2.54))
    return sec


# ---------------------------------------------------------------- body
def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    for attr in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, attr, Cm(2.54))

    normal = doc.styles["Normal"]
    normal.font.name = LATIN
    normal.font.size = Pt(12)
    normal.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), SONG)

    for name, size in (("Heading 1", 14), ("Heading 2", 12)):
        st = doc.styles[name]
        st.font.name = HEI
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = INK
        st.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), HEI)

    cover(doc, [
        ("课程名称", "Python 程序设计", None),
        ("项目名称", "Project 2 · 分类器可视化", None),
        ("学　　院", "人工智能学院", None),
        ("专　　业", "人工智能", None),
        ("指导教师", "舒婷", None),
        ("", "高晨翔", ("学号", "2025681114")),
        ("实验时间", "2026 年 12 月 5 日", None),
        ("提交时间", "2026 年 12 月 10 日", None),
    ])
    # The name row needs its label "报告人" on the left.
    tbl = doc.tables[0]
    tbl.cell(5, 0).paragraphs[0].runs[0].text = "报告人"

    new_page(doc)

    # ---------------------------------------------------------------- 1 目的
    heading(doc, "1  实验目的")
    body_para(doc, "前面几个实验里，分类器好不好，往往只用准确率或者混淆矩阵上的一个数字来概括。"
                   "这次我换了个看法：用 Matplotlib 把模型在特征空间里的判断画出来，看它到底在哪儿划线、"
                   "线附近的样本长什么样子、换一个模型这条线又会怎么变。图画出来之后，有些数字上不明显的问题"
                   "会变得很明显——比如两个模型都分错的那几朵花，在区域图上能一眼看出它们挤在交界处。")
    body_para(doc, "具体要完成四件事：在花瓣长度—花瓣宽度平面上画出两个分类器的预测区域和三个物种的概率"
                   "分布；在三维特征空间里找出一条二分类边界，再把同一个模型的概率铺满整个空间；最后自己"
                   "设计一个扩展。我选的问题是：训练过程中，分类器划的区域是怎么一步步变成现在这样的。")
    body_para(doc, "另外我还给自己定了两条要求：拟合与画图分开，绘图函数只接受已经算好的数组和模型；"
                   "每一个颜色、每一条轴都要能说清含义。")

    # ---------------------------------------------------------------- 2 概述
    heading(doc, "2  实验概述")
    heading(doc, "2.1  数据与两套评估口径", 2)
    body_para(doc, "数据是 scikit-learn 自带的 Iris，共 150 条记录。二维部分只取花瓣长度 x3 与花瓣宽度 x4"
                   "（单位 cm），按类别分层、random_state=42 抽出 105 条训练、45 条验证；StandardScaler 只用"
                   "训练集拟合，再把这个 scaler 用到验证集与探针坐标上，避免把验证样本的信息带进标准化。"
                   "探针网格取 x3 ∈ [0.6, 7.3]、x4 ∈ [−0.1, 2.8]，共 160 × 120 个点。")
    body_para(doc, "三维部分换了口径：只取 versicolor 与 virginica 共 100 朵，用花萼宽度 x2、花瓣长度 x3、"
                   "花瓣宽度 x4 三个特征，在原始厘米上拟合一个二分类 logistic 回归。这里不做训练/验证划分，"
                   "因为这两个任务要看的是已拟合模型的几何形状，而不是评价它的泛化能力。两套口径不能混着说，"
                   "表 1 把它们分开列出。")

    table_caption(doc, "表 1  两套评估口径")
    data_table(doc,
               ["口径", "样本与特征", "模型与评估"],
               [["Task 1  二维区域与概率",
                 "105 训练 / 45 验证；特征 x3、x4（标准化）",
                 "logistic、随机森林；45 朵验证样本的准确率"],
                ["Task 2、3  三维边界与概率",
                 "100 朵（versicolor + virginica）；特征 x2、x3、x4（原始 cm）",
                 "logistic；不评估，只描述几何"]],
               [4.3, 6.3, 5.0])

    heading(doc, "2.2  四张图之间的关系", 2)
    body_para(doc, "四张图其实是同一个问题的四个切面：先让模型对网格上每一点给出一个类别（区域图），"
                   "再让它给出每个类别的概率（概率图），然后把同样两件事放到三个特征上做（三维边界、"
                   "三维概率）。颜色在整个过程中承担同一个角色——类别固定用三种颜色（setosa 蓝、"
                   "versicolor 橙棕、virginica 墨绿），概率用 0 到 1 的连续色阶。这样在几张图之间来回看时，"
                   "不需要重新学一套颜色。")

    heading(doc, "2.3  复现方式：环境、参数与运行步骤", 2)
    body_para(doc, "环境是 Python 3.13 配 numpy 2.5、matplotlib 3.11、scikit-learn 1.9，依赖见 "
                   "requirements.txt。复现三步：装依赖后跑 python main.py --completed（图 1–4 与表 2），"
                   "再跑 python task4_learning_replay.py（图 5、图 6 与 GIF）；前者打印 "
                   "Unfinished plotting calls: 0 即四个函数都已实现。参数全在 main.py 里：7:3 分层划分、"
                   "random_state=42、n_estimators=100、logistic 的 max_iter（二维 500、三维 1000），"
                   "探针网格 160×120；这些没动过，重复运行结果一致。")

    # ---------------------------------------------------------------- 3 实现
    heading(doc, "3  实现")
    body_para(doc, "代码分三块：main.py 管数据与拟合（课程提供），tasks.py 只放绘图函数，"
                   "task4_learning_replay.py 做回放。下面按函数说关键决定。")
    heading(doc, "3.1  plot_regions：把类别网格画成三条带", 2)
    body_para(doc, "main.py 传进来的 region 已经是算好的类别 ID 网格（先 predict_proba 再 argmax，"
                   "然后用 model.classes_ 映射成物种编号，最后 reshape 回网格形状）。我用 contourf 配 "
                   "levels=[−0.5, 0.5, 1.5, 2.5]，让 0、1、2 三个编号各占一条带，颜色取三个浅色，"
                   "这样散点压上去仍然清楚。另外用 contour 在 0.5 与 1.5 处补了一条 0.8 pt 的细线："
                   "浅色块之间的过渡在缩小或打印时很容易糊在一起，有这条线才能读准边界落在哪一格。"
                   "散点用 s=12、白色描边，是为了让花瓣数据密集的地方不粘成一团。")

    heading(doc, "3.2  plot_probabilities：三张图必须共用同一把尺", 2)
    body_para(doc, "probabilities 的形状是 (120, 160, 3)，最后一维是类别。三张子图共用 "
                   "np.linspace(0, 1, 11) 这组 levels，并把 vmin=0、vmax=1 写死。如果让每张图按自己的数据"
                   "范围自适应，同一个黄绿色在 setosa 面板和 virginica 面板里会代表完全不同的概率，"
                   "比较就失去意义——这是这类图最常见的错误。列序同样不写死：传进来的概率数组是按 "
                   "model.classes_ 排列的，配套的 class_names 是同一个顺序，函数里按 k 取列即可。")
    body_para(doc, "这里有一个取舍：main.py 只把概率数组和类别名传进来，没有传样本坐标，所以三个面板里没有"
                   "散点。我没有为了好看而在函数里重新加载数据或再 fit 一次模型，那会破坏绘图与拟合分离，"
                   "也会让图与传入的数组脱钩。想知道每朵花落在哪，请看区域图。")

    heading(doc, "3.3  plot_boundary_3d：从系数直接解出平面", 2)
    body_para(doc, "二分类 logistic 的分数是 s = w2·x2 + w3·x3 + w4·x4 + b，P(virginica) = 0.5 就等价于 "
                   "s = 0。这个模型是在原始厘米上拟合的，所以平面可以直接从 coef_ 和 intercept_ 反解："
                   "x4 = −(w2·x2 + w3·x3 + b) / w4，不必再经过 scaler。代入 x2 = 3.00、x3 = 5.00 得到 "
                   "x4 = 1.57 cm，与讲义第 2 页的表格一致，这也顺便确认了系数读取的顺序没有搞反。")
    body_para(doc, "平面本身是无限大的。第一版我按网格直接 plot_surface，结果整张图被一张薄片糊住，"
                   "后面的点全看不见。后来改成在 z 方向裁剪：坐标盒外的顶点置为 NaN，只保留穿过点云的"
                   "那一块。平面取中性灰、透明度 0.22，是为了让它既压不住两个物种的点，又能透出后面的"
                   "花朵。视角固定在 elev=18、azim=−55，这个角度下平面、点云和三条轴互不遮挡。")

    heading(doc, "3.4  plot_probability_3d：探针、列序与配色", 2)
    body_para(doc, "在三个特征上取 15 × 11 × 11 个探针（1815 个点），一次性交给 predict_proba，"
                   "得到 (1815, 2)。列序在这里要特别小心：三分类时 virginica 是第 2 列，但这个二分类模型的 "
                   "classes_ 是 [1, 2]，virginica 在第 1 列。我一开始按三分类的习惯写了 p[:, 2]，"
                   "图出来整片是 0，排查后才发现只有两列。最后改成 np.where(model.classes_ == 2) 按类名取列，"
                   "换模型也不会错。")
    body_para(doc, "探针用小点、alpha=0.45，颜色按 P(virginica)、色标固定 0–1；100 朵真实花改成空心圈，"
                   "否则实心小点与探针混在一起就分不清了。空心圈外面再套一圈白色描边，因为 viridis 的"
                   "中段本身就是青绿色，virginica 的墨绿圈落在上面时单靠颜色分不开。")

    heading(doc, "3.5  Task 4：用保存的状态回放学习过程", 2)
    body_para(doc, "要回答的问题是：训练过程中，分类器划的区域是怎么变的。data/ 里存了 301 个 epoch 的"
                   "权重 W(2,3) 与偏置 b(3,)，以及每个 epoch 的训练/验证准确率。回放不重新训练：花朵位置"
                   "固定，只把 (W, b) 逐帧换掉，对每一帧算 argmax(scaler.transform(probe) @ W + b)。"
                   "探针网格与 main.py 完全一致，scaler 用的是在训练集上拟合的那个；每 3 个 epoch 取一帧，"
                   "共 101 帧，用 Pillow 写成 GIF。")
    body_para(doc, "tasks.py 里留的 draw_frame(ax, state, grid, shape, X, y) 正好是这个钩子：它接受一个"
                   "保存状态和一块网格，画出这一帧并返回预测区域，标题由调用方加。标准化需要 scaler，"
                   "而签名里没有这个参数，我用 tasks.use_scaler() 在脚本开头注册一次，函数内部不再有"
                   "第二次 fit。")

    # ---------------------------------------------------------------- 4 结果
    heading(doc, "4  结果")
    heading(doc, "4.1  两个模型画出两种边界", 2)
    body_para(doc, "图 1 是两个模型在同一划分、同一坐标、同一批花朵上的区域图。logistic 的边界是几条直线段："
                   "setosa 被一条几乎竖直的线完整分开，versicolor 与 virginica 之间是一条从左下到右上的斜线。"
                   "随机森林的边界是台阶状的，它只在某个特征超过阈值时切一刀，所以区域的边沿沿坐标轴方向走。"
                   "在两个物种交界的那一小块，森林给出的是几块矩形拼起来的锯齿，而不是一个斜平面。")
    figure(doc, FIGS / "fig1_regions.png",
           "图 1  两个分类器在同一划分与同一坐标下的预测区域：(a) logistic 回归，(b) 随机森林。"
           "浅色为预测类别，散点为实测花朵", 12.4)
    body_para(doc, "45 朵验证样本上，logistic 对 41 朵（91.1%），森林对 43 朵（95.6%），setosa 的 15 朵两个"
                   "模型全对（表 2）。从图上看，森林多对的两朵是小尺寸的 virginica，它靠花瓣宽度上的一刀把"
                   "它们划了回来，代价是边界更\"硬\"。")

    table_caption(doc, "表 2  45 朵验证样本上的表现")
    data_table(doc,
               ["模型", "正确 / 45", "准确率", "错分样本编号"],
               [["logistic 回归", "41", "91.1%", "77、106、133、134"],
                ["随机森林", "43", "95.6%", "77、106"]],
               [3.4, 2.6, 2.4, 6.8])

    heading(doc, "4.2  概率不是一条线，而是一条带", 2)
    body_para(doc, "图 2 上半部分是 logistic 的三个概率面板，下半部分是森林的同一组面板，六张图共用一条 "
                   "0–1 色标。logistic 的 setosa 面板在左下角接近 1，其余区域被压到接近 0；versicolor 面板"
                   "有一条从左下斜向右上的高概率带；virginica 面板正好相反。三个面板的过渡带落在同一条斜线"
                   "上，这条线就是图 1(a) 里的那条边界——概率图把它\"加宽\"了：读者不仅知道线在哪，"
                   "还能看出离线多远时模型就已经很确定。")
    figure(doc, FIGS / "fig2_probabilities.png",
           "图 2  三个物种的类别概率（上：logistic 回归；下：随机森林）。六张图共用 0–1 色标",
           13.6)
    body_para(doc, "森林的面板几乎没有连续过渡，颜色是一块一块跳变的，因为它给出的是叶子里同类样本的比例，"
                   "而不是一个连续的 sigmoid。这也解释了它的区域图为什么是台阶状：概率的台阶与区域的台阶"
                   "本来就是同一件事。")

    heading(doc, "4.3  三维边界：一条平面，两种斜率", 2)
    body_para(doc, "图 3 里，平面上每一点都满足 s = 0。它的几何可以用两个数字说清：固定 x2 从 2.8 加到 "
                   "3.2 cm，边界对应的 x4 只抬高约 0.1 cm；而 x3 从 4.5 加到 5.5 cm，对应的 x4 下降约 "
                   "1.14 cm。也就是说，这条平面相对 x4 轴很\"平\"，相对 x2、x3 却很陡。这正好解释了二维图里"
                   "那条边界为什么接近竖直：区分 versicolor 与 virginica 主要靠花瓣长度，花瓣宽度只是微调。")
    body_para(doc, "平面上方（x4 更大）是 virginica 一侧。图里墨绿色的花大多在平面之上，橙棕色的在下方，"
                   "交界处两种颜色交错——平面是\"最合理的直线\"，不是绝对的分隔。")
    figure(doc, FIGS / "fig3_boundary3d.png",
           "图 3  P(virginica) = 0.5 的决策平面与 100 朵实测花（x2 花萼宽、x3 花瓣长、x4 花瓣宽，单位 cm）",
           9.2)

    heading(doc, "4.4  三维概率：置信度在空间里怎么衰减", 2)
    body_para(doc, "图 4 用颜色表示每个探针点的 P(virginica)，从底部的深紫（接近 0）过渡到顶部的浅黄"
                   "（接近 1）。0.5 的那一层大致就是图 3 的平面，但概率的过渡并非一条锐利的线：沿 x4 方向"
                   "从 0.2 升到 0.8 大约要跨 0.7–1.1 cm。颜色同时给出两件事——平面的位置，以及模型"
                   "在平面附近有多不确定。")
    figure(doc, FIGS / "fig4_probability3d.png",
           "图 4  三维探针网格上的 P(virginica)（15 × 11 × 11 个探针，空心圈为实测花）", 9.2)

    heading(doc, "4.5  区域是怎么长出来的", 2)
    body_para(doc, "epoch 0 时权重几乎随机，三条区域带斜切过整个平面，150 朵花里有 110 朵落在自己区域"
                   "外面；到 epoch 15，setosa 已经被完整分出来，边界大致成形，剩下 45 朵；到 epoch 300，"
                   "边界稳定下来，只剩 7 朵（表 3、图 5）。图 6 的曲线显示，头 20 个 epoch 训练与验证几乎"
                   "重合着上升；到 epoch 40，训练已经到 84.8%，验证只有 73.3%，差了 11 个百分点，分叉就是"
                   "从这里开始的。之后训练继续爬到 97.1%，验证在 80%–95.6% 之间起伏，epoch 155、171、285 "
                   "处各掉了一档，最后停在 91.1%。验证曲线这种非单调的走法，说明分类器在相邻状态之间还会反复横跳。")
    figure(doc, FIGS / "fig5_replay.png",
           "图 5  用保存的 (W, b) 回放：epoch 0、15、300 的预测区域（花朵位置固定，只有参数在动）", 12.4)
    figure(doc, FIGS / "fig6_curves.png",
           "图 6  301 个保存状态上的训练/验证准确率", 7.6)
    body_para(doc, "还有一个检查一致性的数字：epoch 300 的预测区域与 main.py 里 logistic 的区域有 94.2% 的"
                   "网格点相同，其余差异集中在边界两侧一两个网格宽的窄带内，说明回放用的确实是同一套划分"
                   "与标准化。")

    table_caption(doc, "表 3  三个保存状态的准确率与区域外花朵数")
    data_table(doc,
               ["epoch", "训练准确率", "验证准确率", "落在区域外的花（共 150 朵）"],
               [["0", "26.7%", "26.7%", "110"],
                ["15", "70.5%", "68.9%", "45"],
                ["300", "97.1%", "91.1%", "7"]],
               [2.6, 3.0, 3.0, 6.4])

    # ---------------------------------------------------------------- 5 讨论
    heading(doc, "5  讨论与反思")
    heading(doc, "5.1  两朵谁都分错的花", 2)
    body_para(doc, "77 号是 versicolor，花瓣 5.0 × 1.7 cm；106 号是 virginica，4.5 × 1.7 cm。两朵宽度一样，"
                   "长度差 0.5 cm，logistic 把前者判成 virginica、后者判成 versicolor，两个错误正好相反。"
                   "看概率图就能明白：在 x4 = 1.7 这条水平线上，logistic 的 0.5 点落在 x3 ≈ 4.8，"
                   "77 号在它右边、106 号在它左边，一条直线只能这么切。森林也错这两朵，说明问题不在"
                   "\"线性模型不够好\"，而是这两朵花在测量上就落在两类分布的交叠区。")
    body_para(doc, "这件事说明只看准确率会丢掉信息：4 个错误里有两个是互相抵消的\"对调\"，只读 91.1% "
                   "容易以为模型\"错得比较多\"，实际是交界处一小片区域整体偏了。")

    heading(doc, "5.2  线性与非线性的差别在哪", 2)
    body_para(doc, "logistic 多错的两朵是 133（5.1 × 1.5）与 134（5.6 × 1.4），都是小尺寸的 virginica："
                   "花瓣窄，但不算短。线性边界是一条斜线，为了让 106 号（4.5 × 1.7）落在 versicolor 一侧，"
                   "这条线必须往右下压，代价就是把 133、134 也划了过去。随机森林没有这个约束：它可以先在 "
                   "x4 ≈ 1.55 处切一刀，再在 x3 上补一刀，两块区域互不影响，所以它把这两朵分对了，"
                   "同时没有改变对 77、106 的判断。")
    body_para(doc, "台阶状的边界就是代价：它更\"硬\"，样本一多就可能切出很碎的块（图 1(b) 右侧那些细长"
                   "竖条）。区域图的价值正在这里——它把两类模型\"用什么形状划分空间\"画了出来，而不只是"
                   "一个准确率。")

    heading(doc, "5.3  三维图的读法及其局限", 2)
    body_para(doc, "三维图最容易被过度解读。投影会遮挡：平面背后的点在图上\"穿过来\"了，看起来在平面一侧，"
                   "实际可能在另一侧。所以我把视角固定下来（elev=18、azim=−55），并给出投影数值（x2 方向 "
                   "0.1 cm、x3 方向 1.14 cm），让读者能凭数字判断平面的陡缓。")
    body_para(doc, "另一个局限是探针本身。15 × 11 × 11 的格点里，绝大多数组合在数据中并不存在（比如花瓣"
                   "宽度 0.9 cm 而长度 7 cm 的花）。颜色再平滑，也只说明模型在这些虚构坐标上外推得平滑，"
                   "不能当作生物学结论。所以图注里特意用了 probe 这个词。")

    heading(doc, "5.4  关于评估本身", 2)
    body_para(doc, "45 朵验证样本太少：两个模型差 2 朵就是 4.4 个百分点，换个 random_state 名次就可能"
                   "反过来，所以表 2 写的是 41/45 与 43/45。更稳妥的做法是多次划分取平均或直接用交叉验证；"
                   "main.py 固定划分是为了让不同人的图可比，我没改它，但这是我对这份评估最不放心的地方。")

    heading(doc, "5.5  我的贡献", 2)
    body_para(doc, "四个绘图函数由我实现；三维平面从\"溢出坐标盒\"改成裁剪到盒内，视角与配色是看了"
                   "第一版图之后调的；Task 4 的题目、回放脚本、GIF 与两张辅助图由我完成；README 与这份报告"
                   "由我整理。main.py、数据划分与模型拟合是课程提供的，我没有改动，报告里的数字都来自"
                   "实际运行。代码与出图脚本："
                   "https://github.com/gao066/project2-visualization-student")

    new_page(doc)
    marking_page(doc)

    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    path = build()
    print("written:", path, path.stat().st_size // 1024, "KB")
