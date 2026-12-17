import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

def set_cell_margins(cell, top=120, bottom=120, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def set_cell_shading(cell, color_hex):
    shading_xml = f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>'
    cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))

def set_table_borders(table, color="D3D3D3", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:left w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:right w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:insideV w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
        </w:tblBorders>
    ''')
    tblPr.append(borders)

def generate_project_diary():
    doc = Document()

    # Page Setup (A4 size: 8.27 x 11.69 inches)
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.7)
    section.right_margin = Inches(0.7)

    # Header styling
    p_dept = doc.add_paragraph()
    p_dept.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dept.paragraph_format.space_before = Pt(0)
    p_dept.paragraph_format.space_after = Pt(2)
    r_dept = p_dept.add_run("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING")
    r_dept.font.name = "Times New Roman"
    r_dept.font.size = Pt(13)
    r_dept.font.bold = True

    p_code = doc.add_paragraph()
    p_code.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_code.paragraph_format.space_after = Pt(3)
    r_code = p_code.add_run("23CSD415 PROJECT PHASE I — Project Diary")
    r_code.font.name = "Times New Roman"
    r_code.font.size = Pt(12)
    r_code.font.bold = True

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_meta.paragraph_format.space_after = Pt(12)
    r_meta = p_meta.add_run("Automated Coffee Bean Defect Detection | 2023–2027 Batch | July 2026 – Nov 2026")
    r_meta.font.name = "Times New Roman"
    r_meta.font.size = Pt(10)
    r_meta.font.bold = True

    # Student & Project Details
    details = [
        ("Name: ", "Suresh Babu"),
        ("Roll No.: ", "[Roll No.]          Reg. No.: [Reg. No.]"),
        ("Guide: ", "[Guide Name], Asst. Professor, Dept. of CSE"),
        ("Project Commencement: ", "13-07-2026"),
        ("Project Title: ", "Automated Coffee Bean Defect Detection and Fine-Grained Classification Using a Two-Stage YOLO11 and EfficientNet-B0 Hybrid Framework")
    ]

    for label, val in details:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        r1 = p.add_run(label)
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(10)
        r1.font.bold = True
        r2 = p.add_run(val)
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(10)

    # Official Evaluation Schedule Title
    p_sched = doc.add_paragraph()
    p_sched.paragraph_format.space_before = Pt(8)
    p_sched.paragraph_format.space_after = Pt(4)
    r_sched = p_sched.add_run("Official Evaluation Schedule (for reference — from the 23CSD415 Project Phase I circular)")
    r_sched.font.name = "Times New Roman"
    r_sched.font.size = Pt(10)
    r_sched.font.bold = True

    # Evaluation Schedule Table
    table_sched = doc.add_table(rows=6, cols=4)
    table_sched.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table_sched, color="B0B0B0")

    sched_headers = ["Sr.", "Date / Period", "Official Milestone (23CSD415 Project Phase I)", "Marks"]
    col_widths_sched = [Inches(0.45), Inches(1.5), Inches(4.3), Inches(0.65)]

    for i, h in enumerate(sched_headers):
        cell = table_sched.cell(0, i)
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
        set_cell_shading(cell, "EAEAEA")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i in [0, 3] else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(h)
        r.font.name = "Times New Roman"
        r.font.size = Pt(9)
        r.font.bold = True

    sched_data = [
        ("1", "6.7.2026 – 7.7.2026", "Discussion with guide and finalizing the topic. Daily/weekly activity diary maintained.", "10"),
        ("2", "8.7.2026 – 14.7.2026", "Project Proposal presentation. Abstract + base paper (SCI/Scopus, 2025/26) submitted to shared folder.", "—"),
        ("3", "3.8.2026 – 14.8.2026", "Interim Review 1 — literature survey, requirement analysis, feasibility study, system design, 20% implementation.", "20"),
        ("4", "14.9.2026 – 25.9.2026", "Interim Review 2 — 50% implementation, module demonstration.", "20"),
        ("5", "26.10.2026 – 28.10.2026", "Final Review — 80% implementation, 10-min presentation + 10-min demo. Report submitted 26.10.2026 (10) + Coordinator (10).", "30+10+10")
    ]

    for row_idx, row in enumerate(sched_data, start=1):
        for col_idx, text in enumerate(row):
            cell = table_sched.cell(row_idx, col_idx)
            set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_idx in [0, 3] else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(text)
            r.font.name = "Times New Roman"
            r.font.size = Pt(8.5)

    # Set column widths for sched table
    for row in table_sched.rows:
        for idx, width in enumerate(col_widths_sched):
            row.cells[idx].width = width

    # Timeline Section Header
    p_tl = doc.add_paragraph()
    p_tl.paragraph_format.space_before = Pt(10)
    p_tl.paragraph_format.space_after = Pt(4)
    r_tl = p_tl.add_run("Development Timeline")
    r_tl.font.name = "Times New Roman"
    r_tl.font.size = Pt(10)
    r_tl.font.bold = True

    # 17 Weeks Table
    # Columns: Week / Month | Development Work to be Done & Progress Status | Remarks | Signature of Project guide with Date
    weeks_data = [
        ("Week 1\n13–17 Jul 2026",
         "Topic discussed and finalized with guide. Industrial coffee quality grading standards (ICO / Specialty Coffee Association) reviewed. Public green coffee bean dataset accessed and inspected. Daily/weekly activity diary initiated. Core technology stack identified: PyTorch, Ultralytics YOLO11, torchvision, OpenCV.",
         ""),
        ("Week 2\n20–24 Jul 2026\n[Project Proposal Presentation]",
         "Project proposal presentation prepared and delivered to guide. Abstract and base paper on automated vision-based agricultural defect grading submitted to department portal. Problem definition, 9 defect taxonomy (Black, Broken, Brown, BigBroken, Immature, Insect-damaged, Mold, PartlyBlack, Light/Heavy Foreign Matter), and project objectives finalized.",
         ""),
        ("Week 3\n27–31 Jul 2026",
         "Literature survey deep-dive conducted on single-stage vs. two-stage vision architectures. Requirement analysis, hardware feasibility, and compute requirements assessed ahead of Interim Review 1. Training/validation/test split protocol formulated.",
         ""),
        ("Week 4\n03–07 Aug 2026",
         "System architecture design finalized: Stage 1 high-throughput spatial localization + Stage 2 fine-grained crop morphology classification. Dataset structuring, bounding box annotation format conversions (YOLO coordinate format), and image augmentation pipelines initiated.",
         ""),
        ("Week 5\n10–14 Aug 2026\n[Interim Review 1\n(20 Marks)]",
         "Dataset preprocessing and validation split finalized. Baseline data loaders and augmentation pipelines (mosaic, HSV jitter, random flips) verified. Literature survey, system design specification, and feasibility report submitted. ~20% implementation demonstrated to guide and evaluators.",
         ""),
        ("Week 6\n17–21 Aug 2026",
         "Stage 1 Object Detector setup: Pretrained YOLO11n backbone loaded. Configured multi-class YAML schema across 9 defect categories. Commenced initial anchor optimization and Phase 1 detector training at 640x640 resolution.",
         ""),
        ("Week 7\n24–28 Aug 2026",
         "Stage 1 YOLO11 fine-tuning completed. Hyperparameter tuning (learning rate scheduler, box loss gain, IoU thresholds). Validation evaluation conducted (mAP@0.5, mAP@0.5:0.95, precision, recall across all 9 defect classes).",
         ""),
        ("Week 8\n31 Aug–04 Sep 2026",
         "Stage 2 Fine Classifier design: EfficientNet-B0 backbone selected for high parameter efficiency and subtle morphological texture capture. Automated cropping module built to extract bounding box bean patches from localization results.",
         ""),
        ("Week 9\n07–11 Sep 2026",
         "Pretrained EfficientNet-B0 transfer learning setup. Modified classification head for 9 defect classes. Phase 1 feature extraction training with frozen convolutional backbone conducted using cross-entropy loss and AdamW optimizer.",
         ""),
        ("Week 10\n14–18 Sep 2026",
         "Phase 2 full-model fine-tuning of EfficientNet-B0 with discriminative learning rates and Cosine Annealing scheduler. Evaluated classification accuracy, macro F1-score, and confusion matrix on cropped validation beans.",
         ""),
        ("Week 11\n21–25 Sep 2026\n[Interim Review 2\n(20 Marks)]",
         "Stage 1 detector and Stage 2 classifier connected into a unified inference pipeline. Quantitative ablation study logged (detector-only vs. hybrid pipeline). ~50% implementation and module demonstration presented to guide and evaluators.",
         ""),
        ("Week 12\n28 Sep–02 Oct 2026",
         "Post-processing and confidence-threshold filtering implemented to minimize false alarms on foreign matter and lighting artifacts. Non-Maximum Suppression (NMS) tuning and edge-case boundary handling refined.",
         ""),
        ("Week 13\n05–09 Oct 2026",
         "Full-stack Web Application development: Flask backend REST API (`/predict`, `/health`) created to handle high-resolution image uploads, model inference dispatch, and JSON metric payloads. Interactive dashboard front-end initiated.",
         ""),
        ("Week 14\n12–16 Oct 2026",
         "Interactive UI finalized with annotated bounding box canvas visualization, defect distribution charts, and per-bean inspection tables. End-to-end latency benchmarks and memory footprint profiling completed on CPU/GPU environments.",
         ""),
        ("Week 15\n19–23 Oct 2026",
         "Project Phase I report drafted including comprehensive literature survey, mathematical formulation of hybrid pipeline, empirical results, confusion matrices, and ablation analyses. Report reviewed with guide; slide deck and live demo rehearsed.",
         ""),
        ("Week 16\n26–30 Oct 2026\n[Final Review\n(30+10+10 Marks)]",
         "Phase I project report (soft-bound) submitted on 26 October 2026. Final review presentation and live working web application demo delivered to department evaluation committee (27–28 Oct). ~80% implementation completed.",
         ""),
        ("Week 17\n02–06 Nov 2026",
         "Evaluation committee feedback incorporated. Repository documentation and checkpoint versioning finalized. Phase II (Semester 8) roadmap planned: edge deployment optimization (ONNX / TensorRT export) and real-time conveyor belt camera stream integration.",
         "")
    ]

    table_tl = doc.add_table(rows=len(weeks_data) + 1, cols=4)
    table_tl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table_tl, color="B0B0B0")

    tl_headers = ["Week / Month", "Development Work to be Done & Progress Status", "Remarks", "Signature of Project guide with Date"]
    col_widths_tl = [Inches(1.2), Inches(3.6), Inches(1.0), Inches(1.07)]

    # Header Row
    for i, h in enumerate(tl_headers):
        cell = table_tl.cell(0, i)
        set_cell_margins(cell, top=100, bottom=100, left=90, right=90)
        set_cell_shading(cell, "EAEAEA")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.font.name = "Times New Roman"
        r.font.size = Pt(9)
        r.font.bold = True

    # Data Rows
    for row_idx, (week_col, work_col, remarks_col) in enumerate(weeks_data, start=1):
        # Col 0: Week / Month
        c0 = table_tl.cell(row_idx, 0)
        set_cell_margins(c0, top=70, bottom=70, left=80, right=80)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for line_idx, line in enumerate(week_col.split('\n')):
            r = p0.add_run(line + ("\n" if line_idx < len(week_col.split('\n')) - 1 else ""))
            r.font.name = "Times New Roman"
            r.font.size = Pt(8.5)
            if "Week" in line or "Review" in line or "Presentation" in line:
                r.font.bold = True

        # Col 1: Development Work
        c1 = table_tl.cell(row_idx, 1)
        set_cell_margins(c1, top=70, bottom=70, left=90, right=90)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r1 = p1.add_run(work_col)
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(8.5)

        # Col 2: Remarks
        c2 = table_tl.cell(row_idx, 2)
        set_cell_margins(c2, top=70, bottom=70, left=60, right=60)
        p2 = c2.paragraphs[0]
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = p2.add_run(remarks_col)
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(8.5)

        # Col 3: Signature
        c3 = table_tl.cell(row_idx, 3)
        set_cell_margins(c3, top=70, bottom=70, left=60, right=60)

    # Set column widths
    for row in table_tl.rows:
        for idx, width in enumerate(col_widths_tl):
            row.cells[idx].width = width

    # Signature Block at Bottom
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.space_before = Pt(36)
    p_sig.paragraph_format.space_after = Pt(12)
    p_sig.paragraph_format.line_spacing = 1.2

    # Two column signature table
    sig_table = doc.add_table(rows=1, cols=2)
    sig_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    sig_table.autofit = False
    sig_col_w = Inches(3.4)
    sig_table.rows[0].cells[0].width = sig_col_w
    sig_table.rows[0].cells[1].width = sig_col_w

    c_sig_stud = sig_table.cell(0, 0)
    p_stud = c_sig_stud.paragraphs[0]
    p_stud.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_stud = p_stud.add_run("______________________________\nSignature of Student")
    r_stud.font.name = "Times New Roman"
    r_stud.font.size = Pt(10)
    r_stud.font.bold = True

    c_sig_guide = sig_table.cell(0, 1)
    p_guide = c_sig_guide.paragraphs[0]
    p_guide.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_guide = p_guide.add_run("______________________________\nSignature of Project Guide")
    r_guide.font.name = "Times New Roman"
    r_guide.font.size = Pt(10)
    r_guide.font.bold = True

    output_path = "Project_Diary_Phase_I.docx"
    doc.save(output_path)
    print(f"Project Diary saved successfully to {output_path}")

if __name__ == "__main__":
    generate_project_diary()
