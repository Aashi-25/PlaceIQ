# -*- coding: utf-8 -*-
"""
docx_builder_lib.py
Generates the complete, professionally formatted BPIT Minor Project Report Word Document (.docx)
strictly obeying BPIT guidelines and the exact page numbering / footer requirements:
- Section 1 (Cover Page):
  - No footer, no page number
  - Empty footer reference (footer0.xml / rId4), titlePg set
- Section 2 (Preliminary Pages - Vision/Mission through Abstract):
  - Footer: DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING, BPIT (left) ... Roman numeral (right)
  - Lowercase Roman numerals: ii, iii, iv, v...
  - Starts at ii on the second page (pgNumType fmt="lowerRoman" start="2")
- Section 3 (From Table of Contents Onward - TOC, LOF, LOT, Chapters 1-8, Bibliography, Appendices):
  - Starts with a section break at Table of Contents
  - Footer: DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING, BPIT (left) ... Arabic numeral (right)
  - Arabic numerals: 1, 2, 3, 4...
  - Starts at 1 on the first Table of Contents page (pgNumType fmt="decimal" start="1")
  - Continuous Arabic numbering through to the end of the report
- Footer formatting:
  - Left: DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING, BPIT
  - Right: dynamic PAGE field
  - Font: Times New Roman, 10 pt (sz 20)
  - Single line using right tab stop at 8306 dxa
"""

import io
import zipfile
import xml.sax.saxutils as saxutils
import os

def escape(text):
    return saxutils.escape(str(text))

class DocxBuilder:
    def __init__(self):
        self.doc_xml_parts = []
        
    def add_p(self, text="", jc="both", sz=24, b=False, i=False, space_before=120, space_after=120, line_spacing=360, indent=0, font="Times New Roman", is_heading=False):
        p_pr = []
        if jc:
            p_pr.append(f'<w:jc w:val="{jc}"/>')
        if space_before or space_after or line_spacing:
            p_pr.append(f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="{line_spacing}" w:lineRule="auto"/>')
        if indent > 0:
            p_pr.append(f'<w:ind w:firstLine="{indent}"/>')
            
        r_pr = [
            f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>',
            f'<w:sz w:val="{sz}"/>'
        ]
        if b:
            r_pr.append('<w:b/>')
        if i:
            r_pr.append('<w:i/>')
            
        p_pr_xml = f"<w:pPr>{''.join(p_pr)}</w:pPr>" if p_pr else ""
        r_pr_xml = f"<w:rPr>{''.join(r_pr)}</w:rPr>"
        
        xml = f"<w:p>{p_pr_xml}<w:r>{r_pr_xml}<w:t xml:space=\"preserve\">{escape(text)}</w:t></w:r></w:p>"
        self.doc_xml_parts.append(xml)

    def add_multi_run_p(self, runs, jc="both", space_before=120, space_after=120, line_spacing=360, indent=0):
        p_pr = []
        if jc:
            p_pr.append(f'<w:jc w:val="{jc}"/>')
        if space_before or space_after or line_spacing:
            p_pr.append(f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="{line_spacing}" w:lineRule="auto"/>')
        if indent > 0:
            p_pr.append(f'<w:ind w:firstLine="{indent}"/>')
            
        p_pr_xml = f"<w:pPr>{''.join(p_pr)}</w:pPr>" if p_pr else ""
        
        runs_xml = []
        for r in runs:
            r_font = r.get("font", "Times New Roman")
            r_sz = r.get("sz", 24)
            r_b = r.get("b", False)
            r_i = r.get("i", False)
            r_text = r.get("text", "")
            
            r_pr = [
                f'<w:rFonts w:ascii="{r_font}" w:hAnsi="{r_font}" w:cs="{r_font}"/>',
                f'<w:sz w:val="{r_sz}"/>'
            ]
            if r_b:
                r_pr.append('<w:b/>')
            if r_i:
                r_pr.append('<w:i/>')
                
            r_pr_xml = f"<w:rPr>{''.join(r_pr)}</w:rPr>"
            runs_xml.append(f"<w:r>{r_pr_xml}<w:t xml:space=\"preserve\">{escape(r_text)}</w:t></w:r>")
            
        xml = f"<w:p>{p_pr_xml}{''.join(runs_xml)}</w:p>"
        self.doc_xml_parts.append(xml)

    def add_leader_entry(self, left_text, right_text, is_bold=False, is_sub=False):
        # Dotted tab leader for Table of Contents, List of Figures, List of Tables
        p_pr = [
            '<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="8306"/></w:tabs>',
            '<w:spacing w:before="60" w:after="60" w:line="320" w:lineRule="auto"/>'
        ]
        if is_sub:
            p_pr.append('<w:ind w:left="432"/>')
            
        sz = 24
        b_xml = "<w:b/>" if is_bold else ""
        
        xml = f"""<w:p>
  <w:pPr>{''.join(p_pr)}</w:pPr>
  <w:r>
    <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="{sz}"/>{b_xml}</w:rPr>
    <w:t xml:space="preserve">{escape(left_text)}</w:t>
  </w:r>
  <w:r>
    <w:t xml:space="preserve">	</w:t>
  </w:r>
  <w:r>
    <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="{sz}"/>{b_xml}</w:rPr>
    <w:t xml:space="preserve">{escape(right_text)}</w:t>
  </w:r>
</w:p>"""
        self.doc_xml_parts.append(xml)

    def add_chapter_title(self, text):
        # Bold- 16 points, Font- Times New Roman, Center Aligned
        self.add_p(text, jc="center", sz=32, b=True, space_before=240, space_after=240, line_spacing=360)

    def add_prelim_title(self, text):
        self.add_p(text, jc="center", sz=30, b=True, space_before=200, space_after=200, line_spacing=360)

    def add_main_heading(self, text):
        # Bold- 14 points, Font- Times New Roman, Left Aligned
        self.add_p(text, jc="left", sz=28, b=True, space_before=200, space_after=100, line_spacing=360)

    def add_sub_heading(self, text):
        # Italics- 12 points, Font- Times New Roman, Left Aligned
        self.add_p(text, jc="left", sz=24, b=True, i=True, space_before=140, space_after=80, line_spacing=360)

    def add_body_p(self, text):
        # Normal- 12 points, Font- Times New Roman, Justified, 1.5 line spacing, indent 0.3" (432 dxa)
        self.add_p(text, jc="both", sz=24, b=False, i=False, space_before=80, space_after=80, line_spacing=360, indent=432)

    def add_bullet(self, bold_prefix, text):
        runs = []
        if bold_prefix:
            runs.append({"text": bold_prefix + " ", "b": True, "sz": 24})
        runs.append({"text": text, "b": False, "sz": 24})
        
        p_pr = [
            '<w:jc w:val="both"/>',
            '<w:spacing w:before="60" w:after="60" w:line="360" w:lineRule="auto"/>',
            '<w:ind w:left="432" w:hanging="288"/>'
        ]
        p_pr_xml = f"<w:pPr>{''.join(p_pr)}</w:pPr>"
        
        runs_xml = [
            '<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="24"/></w:rPr><w:t xml:space="preserve">•  </w:t></w:r>'
        ]
        for r in runs:
            b_xml = "<w:b/>" if r["b"] else ""
            i_xml = "<w:i/>" if r.get("i", False) else ""
            runs_xml.append(f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="{r["sz"]}"/>{b_xml}{i_xml}</w:rPr><w:t xml:space="preserve">{escape(r["text"])}</w:t></w:r>')
            
        self.doc_xml_parts.append(f"<w:p>{p_pr_xml}{''.join(runs_xml)}</w:p>")

    def add_table_caption(self, text):
        # Table Numbers: Normal- 10 points, Font- Times New Roman, Centre Aligned, Above the table
        self.add_p(text, jc="center", sz=20, b=True, space_before=160, space_after=80, line_spacing=280)

    def add_figure_caption(self, text):
        # Figure Numbers: Normal- 10 points, Font- Times New Roman, Centre Aligned, Below the figure
        self.add_p(text, jc="center", sz=20, b=True, space_before=80, space_after=180, line_spacing=280)

    def add_ascii_diagram(self, diagram_text):
        lines = diagram_text.strip().split("\n")
        self.add_p("-----------------------------------------------------------------------------------------", jc="center", sz=18, font="Courier New", space_before=120, space_after=40, line_spacing=240)
        for line in lines:
            self.add_p(line, jc="left", sz=17, font="Courier New", space_before=20, space_after=20, line_spacing=220)
        self.add_p("-----------------------------------------------------------------------------------------", jc="center", sz=18, font="Courier New", space_before=40, space_after=120, line_spacing=240)

    def add_table(self, headers, rows, col_widths=None):
        total_w = 8306  # dxa available
        n_cols = len(headers)
        if not col_widths:
            w_per_col = total_w // n_cols
            col_widths = [w_per_col] * n_cols
            col_widths[-1] = total_w - sum(col_widths[:-1])
            
        xml_rows = []
        
        # Header Row
        tc_xmls = []
        for idx, h in enumerate(headers):
            tc_xmls.append(f"""<w:tc>
  <w:tcPr>
    <w:tcW w:w="{col_widths[idx]}" w:type="dxa"/>
    <w:shd w:val="clear" w:color="auto" w:fill="E8E8E8"/>
    <w:tcMar><w:top w:w="120" w:type="dxa"/><w:bottom w:w="120" w:type="dxa"/><w:left w:w="160" w:type="dxa"/><w:right w:w="160" w:type="dxa"/></w:tcMar>
  </w:tcPr>
  <w:p>
    <w:pPr><w:jc w:val="center"/><w:spacing w:before="60" w:after="60" w:line="260" w:lineRule="auto"/></w:pPr>
    <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="21"/><w:b/></w:rPr><w:t xml:space="preserve">{escape(h)}</w:t></w:r>
  </w:p>
</w:tc>""")
        xml_rows.append(f"<w:tr><w:trPr><w:tblHeader/></w:trPr>{''.join(tc_xmls)}</w:tr>")
        
        # Data Rows
        for r_idx, r in enumerate(rows):
            tc_xmls = []
            shd_fill = "F9F9F9" if r_idx % 2 == 1 else "FFFFFF"
            for idx, c in enumerate(r):
                align = "center" if len(str(c)) <= 6 or str(c).isdigit() else "left"
                tc_xmls.append(f"""<w:tc>
  <w:tcPr>
    <w:tcW w:w="{col_widths[idx]}" w:type="dxa"/>
    <w:shd w:val="clear" w:color="auto" w:fill="{shd_fill}"/>
    <w:tcMar><w:top w:w="100" w:type="dxa"/><w:bottom w:w="100" w:type="dxa"/><w:left w:w="140" w:type="dxa"/><w:right w:w="140" w:type="dxa"/></w:tcMar>
  </w:tcPr>
  <w:p>
    <w:pPr><w:jc w:val="{align}"/><w:spacing w:before="40" w:after="40" w:line="260" w:lineRule="auto"/></w:pPr>
    <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="21"/></w:rPr><w:t xml:space="preserve">{escape(str(c))}</w:t></w:r>
  </w:p>
</w:tc>""")
            xml_rows.append(f"<w:tr>{''.join(tc_xmls)}</w:tr>")
            
        tbl_xml = f"""<w:tbl>
  <w:tblPr>
    <w:tblW w:w="{total_w}" w:type="dxa"/>
    <w:jc w:val="center"/>
    <w:tblBorders>
      <w:top w:val="single" w:sz="6" w:space="0" w:color="444444"/>
      <w:left w:val="single" w:sz="6" w:space="0" w:color="444444"/>
      <w:bottom w:val="single" w:sz="6" w:space="0" w:color="444444"/>
      <w:right w:val="single" w:sz="6" w:space="0" w:color="444444"/>
      <w:insideH w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>
      <w:insideV w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>
    </w:tblBorders>
  </w:tblPr>
  {''.join(xml_rows)}
</w:tbl>"""
        self.doc_xml_parts.append(tbl_xml)

    def add_page_break(self):
        self.doc_xml_parts.append("<w:p><w:r><w:br w:type=\"page\"/></w:r></w:p>")

    def add_section_break(self, section_type="prelim"):
        # cover: Section 1 (Cover Page) - empty footer rId4, no page number, titlePg set
        # prelim: Section 2 (Preliminary Pages) - footer1 rId2, Roman numerals starting at ii (start="2")
        # main: Section 3 (Main content from TOC onwards) - footer2 rId3, Arabic numerals starting at 1 (start="1")
        if section_type == "cover":
            sect_xml = """<w:sectPr>
  <w:type w:val="nextPage"/>
  <w:pgSz w:w="11906" w:h="16838"/>
  <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="2160" w:header="720" w:footer="720" w:gutter="0"/>
  <w:footerReference w:type="default" r:id="rId4"/>
  <w:footerReference w:type="first" r:id="rId4"/>
  <w:titlePg/>
</w:sectPr>"""
        elif section_type == "prelim":
            sect_xml = """<w:sectPr>
  <w:type w:val="nextPage"/>
  <w:pgSz w:w="11906" w:h="16838"/>
  <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="2160" w:header="720" w:footer="720" w:gutter="0"/>
  <w:footerReference w:type="default" r:id="rId2"/>
  <w:pgNumType w:fmt="lowerRoman" w:start="2"/>
</w:sectPr>"""
        else: # main
            sect_xml = """<w:sectPr>
  <w:type w:val="nextPage"/>
  <w:pgSz w:w="11906" w:h="16838"/>
  <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="2160" w:header="720" w:footer="720" w:gutter="0"/>
  <w:footerReference w:type="default" r:id="rId3"/>
  <w:pgNumType w:fmt="decimal" w:start="1"/>
</w:sectPr>"""
        self.doc_xml_parts.append(f"<w:p><w:pPr>{sect_xml}</w:pPr></w:p>")

    def save(self, output_path):
        self._write_zip(output_path)

    def save_to_bytes(self) -> bytes:
        """Render the complete DOCX archive directly into an in-memory bytes buffer."""
        buffer = io.BytesIO()
        self._write_zip(buffer)
        return buffer.getvalue()

    def _write_zip(self, output):
        body_content = "".join(self.doc_xml_parts)
        
        # Final section is Section 3 (From TOC onward, Arabic numerals starting at 1, footer2 rId3)
        final_sect = """<w:sectPr>
  <w:type w:val="nextPage"/>
  <w:pgSz w:w="11906" w:h="16838"/>
  <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="2160" w:header="720" w:footer="720" w:gutter="0"/>
  <w:footerReference w:type="default" r:id="rId3"/>
  <w:pgNumType w:fmt="decimal" w:start="1"/>
</w:sectPr>"""
        
        doc_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:body>
    {body_content}
    {final_sect}
  </w:body>
</w:document>"""

        content_types_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/footer0.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
  <Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
  <Override PartName="/word/footer2.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
</Types>"""

        rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

        doc_rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer2.xml"/>
  <Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer0.xml"/>
</Relationships>"""

        styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:eastAsia="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
        <w:sz w:val="24"/>
        <w:szCs w:val="24"/>
        <w:lang w:val="en-US"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:line="360" w:lineRule="auto"/>
        <w:jc w:val="both"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
</w:styles>"""

        # footer0.xml: Empty footer for Cover Page (Section 1)
        footer0_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr>
      <w:spacing w:line="240" w:lineRule="auto" w:before="0" w:after="0"/>
    </w:pPr>
  </w:p>
</w:ftr>"""

        # footer1.xml: Preliminary footer (Section 2)
        # Left: DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING, BPIT (10 pt, Times New Roman)
        # Right: Page number in lowercase Roman (ii, iii, iv...)
        footer1_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr>
      <w:tabs>
        <w:tab w:val="right" w:pos="8306"/>
      </w:tabs>
      <w:spacing w:line="240" w:lineRule="auto" w:before="0" w:after="0"/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>
        <w:sz w:val="20"/>
      </w:rPr>
      <w:t>DEPARTMENT OF COMPUTER SCIENCE &amp; ENGINEERING, BPIT</w:t>
    </w:r>
    <w:r>
      <w:t xml:space="preserve">	</w:t>
    </w:r>
    <w:fldSimple w:instr="PAGE">
      <w:r>
        <w:rPr>
          <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>
          <w:sz w:val="20"/>
        </w:rPr>
        <w:t>ii</w:t>
      </w:r>
    </w:fldSimple>
  </w:p>
</w:ftr>"""

        # footer2.xml: Main content footer (Section 3 - from Table of Contents onward)
        # Left: DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING, BPIT (10 pt, Times New Roman)
        # Right: Page number in Arabic numerals (1, 2, 3...) starting at 1
        footer2_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr>
      <w:tabs>
        <w:tab w:val="right" w:pos="8306"/>
      </w:tabs>
      <w:spacing w:line="240" w:lineRule="auto" w:before="0" w:after="0"/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>
        <w:sz w:val="20"/>
      </w:rPr>
      <w:t>DEPARTMENT OF COMPUTER SCIENCE &amp; ENGINEERING, BPIT</w:t>
    </w:r>
    <w:r>
      <w:t xml:space="preserve">	</w:t>
    </w:r>
    <w:fldSimple w:instr="PAGE">
      <w:r>
        <w:rPr>
          <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>
          <w:sz w:val="20"/>
        </w:rPr>
        <w:t>1</w:t>
      </w:r>
    </w:fldSimple>
  </w:p>
</w:ftr>"""

        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", content_types_xml)
            z.writestr("_rels/.rels", rels_xml)
            z.writestr("word/_rels/document.xml.rels", doc_rels_xml)
            z.writestr("word/styles.xml", styles_xml)
            z.writestr("word/footer0.xml", footer0_xml)
            z.writestr("word/footer1.xml", footer1_xml)
            z.writestr("word/footer2.xml", footer2_xml)
            z.writestr("word/document.xml", doc_xml)
