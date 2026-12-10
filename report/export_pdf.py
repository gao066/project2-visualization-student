"""Export the report .docx to .pdf with Word, and print the page count.

build_report.py 只负责生成 docx；PDF 需要一台装了 Word 的机器（本脚本用 COM 调用
Word 的 ExportAsFixedFormat）。页码统计用来确认正文仍在 8 页以内：封面 1 页、正文
7 页、批阅页 1 页，合计 9 页。

Run:  python report/export_pdf.py            # report/ 下的 docx -> 同名 pdf
      python report/export_pdf.py path.docx  # 指定文件
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main(src: Path) -> None:
    try:
        import win32com.client as win32
    except ImportError:
        raise SystemExit("需要 pywin32：python -m pip install -r report/requirements-report.txt")

    pdf = src.with_suffix(".pdf")
    word = win32.gencache.EnsureDispatch("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        doc = word.Documents.Open(str(src), ReadOnly=False)
        pages = doc.ComputeStatistics(2)  # 2 = wdStatisticPages
        doc.ExportAsFixedFormat(str(pdf), 17)  # 17 = wdExportFormatPDF
        doc.Close(False)
    finally:
        word.Quit()

    print(f"pages: {pages}  (cover 1 + body {pages - 2} + marking page 1)")
    print("pdf:", pdf, pdf.stat().st_size // 1024, "KB")
    if pages - 2 > 8:
        raise SystemExit("body exceeds the 8-page limit")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(Path(sys.argv[1]).resolve())
    else:
        cands = sorted(ROOT.glob("*.docx"))
        if not cands:
            raise SystemExit("no .docx in report/; run build_report.py first")
        main(cands[0])
