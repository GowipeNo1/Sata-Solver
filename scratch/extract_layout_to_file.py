import os
import sys
from pypdf import PdfReader

def extract():
    pdf_path = "Timetable_v1_Final Year_FT.pdf"
    output_path = "scratch/extracted_timetable.txt"
    if not os.path.exists(pdf_path):
        print("PDF not found")
        return
        
    reader = PdfReader(pdf_path)
    with open(output_path, "w", encoding="utf-8") as out:
        for page_num in range(len(reader.pages)):
            out.write(f"\n==================== PAGE {page_num + 1} ====================\n")
            page = reader.pages[page_num]
            text = page.extract_text(extraction_mode="layout")
            out.write(text)
            out.write("\n")
            
    print(f"Extracted layout saved to: {output_path}")

if __name__ == "__main__":
    extract()
