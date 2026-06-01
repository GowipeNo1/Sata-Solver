import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

# Try importing pdfplumber or pypdf
try:
    import pdfplumber
    print("pdfplumber is installed!")
except ImportError:
    print("pdfplumber is NOT installed")

try:
    import pypdf
    print("pypdf is installed!")
except ImportError:
    print("pypdf is NOT installed")
