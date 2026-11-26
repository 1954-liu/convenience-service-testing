# -*- coding: utf-8 -*-
"""实验报告 docx 生成库（供 10 份报告复用）。

用法：
    from report_lib import ReportBuilder
    b = ReportBuilder()
    b.cover("软件构造实验报告", "实验四　用户交互的软件构造", "—— 便民服务系统 ——",
            ["姓　　名：张　洪", "学　　号：（请填写）", "班　　级：（请填写）", "日　　期：2026 年 11 月 26 日"])
    b.h1("一、实验目的"); b.p("……"); b.table([...], [...], [4, 11]); b.code("……")
    b.save(path)
"""
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


class ReportBuilder:
    def __init__(self, body_size=10.5):
        self.doc = Document()
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(2.5)
        sec.top_margin = sec.bottom_margin = Cm(2.5)

        normal = self.doc.styles["Normal"]
        normal.font.name = "Times New Roman"
        normal.font.size = Pt(body_size)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
        normal.paragraph_format.line_spacing = 1.4
        normal.paragraph_format.space_after = Pt(3)

        for lvl in (1, 2, 3):
            st = self.doc.styles[f"Heading {lvl}"]
            st.font.name = "黑体"
            st.font.bold = True
            st.font.color.rgb = RGBColor(0, 0, 0)
            st.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")

    # ---------------- 基础排版 ----------------

    @staticmethod
    def _cn_font(run, name="宋体", size=None, bold=None, color=None):
        run.font.name = name
        run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
        if size is not None:
            run.font.size = Pt(size)
        if bold is not None:
            run.bold = bold
        if color is not None:
            run.font.color.rgb = RGBColor(*color)

    def h1(self, text):
        p = self.doc.add_heading(level=1)
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        self._cn_font(p.add_run(text), "黑体", 15, True, (0, 0, 0))

    def h2(self, text):
        p = self.doc.add_heading(level=2)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)
        self._cn_font(p.add_run(text), "黑体", 12.5, True, (0, 0, 0))

    def h3(self, text):
        p = self.doc.add_heading(level=3)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        self._cn_font(p.add_run(text), "黑体", 11, True, (0, 0, 0))

    def p(self, text, indent=True, bold=False, size=10.5):
        para = self.doc.add_paragraph()
        if indent:
            para.paragraph_format.first_line_indent = Pt(21)
        self._cn_font(para.add_run(text), "宋体", size, bold)
        return para

    def li(self, items):
        """编号条目列表。"""
        for i, text in enumerate(items, start=1):
            self.p(f"{i}. {text}")

    def code(self, text, size=8.0):
        lines = text.strip("\n").split("\n")
        for i, line in enumerate(lines):
            para = self.doc.add_paragraph()
            pf = para.paragraph_format
            pf.line_spacing = 1.0
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.left_indent = Pt(6)
            pf.keep_together = True
            pf.keep_with_next = i < len(lines) - 1
            pPr = para._p.get_or_add_pPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), "F4F4F4")
            pPr.append(shd)
            self._cn_font(para.add_run(line if line else " "), "Consolas", size)

    def table(self, headers, rows, widths, size=8.5):
        doc = self.doc
        t = doc.add_table(rows=1 + len(rows), cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False

        def fill(cell, text, bold=False):
            cell.text = ""
            para = cell.paragraphs[0]
            for k, line in enumerate(str(text).split("\n")):
                if k > 0:
                    para = cell.add_paragraph()
                para.paragraph_format.space_after = Pt(1)
                para.paragraph_format.space_before = Pt(1)
                self._cn_font(para.add_run(line), "宋体", size, bold)

        for j, hd in enumerate(headers):
            fill(t.rows[0].cells[j], hd, True)
        for i, row in enumerate(rows, start=1):
            for j, val in enumerate(row):
                fill(t.rows[i].cells[j], val)
        for i in range(len(t.rows)):
            for j, w in enumerate(widths):
                t.rows[i].cells[j].width = Cm(w)
        for i, row in enumerate(t.rows):
            trPr = row._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
            if i == 0:
                trPr.append(OxmlElement("w:tblHeader"))
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    def pagebreak(self):
        self.doc.add_page_break()

    def save(self, path):
        self.doc.save(path)
        return path

    # ---------------- 封面 ----------------

    def cover(self, report_title, lab_title, tagline, info_items, tag_color=(90, 90, 90)):
        doc = self.doc
        for _ in range(5):
            doc.add_paragraph()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._cn_font(p.add_run(report_title), "黑体", 26, True)

        doc.add_paragraph()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._cn_font(p.add_run(lab_title), "黑体", 16, True)

        doc.add_paragraph()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._cn_font(p.add_run(tagline), "楷体", 13, False, tag_color)

        for _ in range(6):
            doc.add_paragraph()
        for item in info_items:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.first_line_indent = Pt(0)
            self._cn_font(p.add_run(item), "宋体", 14)
        doc.add_page_break()
