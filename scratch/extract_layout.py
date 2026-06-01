import os
import sys
from pypdf import PdfReader

sys.stdout.reconfigure(encoding='utf-8')

pdf_path = r"Timetable_v1_Final Year_FT.pdf"
if not os.path.exists(pdf_path):
    print("PDF not found")
    sys.exit(1)

reader = PdfReader(pdf_path)
for page_num in range(len(reader.pages)):
    print(f"\n==================== PAGE {page_num + 1} ====================")
    page = reader.pages[page_num]
    text = page.extract_text(extraction_mode="layout")
    print(text)
