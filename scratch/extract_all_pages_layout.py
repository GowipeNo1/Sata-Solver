import os
import sys
from pypdf import PdfReader

sys.stdout.reconfigure(encoding='utf-8')

pdf_path = r"Timetable_v1_Final Year_FT.pdf"
reader = PdfReader(pdf_path)

with open(r"scratch/layout_output.txt", "w", encoding="utf-8") as f:
    for page_num in range(len(reader.pages)):
        f.write(f"\n==================== PAGE {page_num + 1} ====================\n")
        page = reader.pages[page_num]
        text = page.extract_text(extraction_mode="layout")
        f.write(text)
        f.write("\n")

print("Successfully wrote layout to scratch/layout_output.txt")
