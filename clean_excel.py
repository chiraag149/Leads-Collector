# ============================================================
# clean_excel.py
# ------------------------------------------------------------
# Run this ONCE to fix your existing Excel file that has
# blank rows from deleted entries.
#
# Run with:   python clean_excel.py
# ============================================================

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.excel_handler import clean_blank_rows, OUTPUT_FILE

print(f"Cleaning blank rows from: {OUTPUT_FILE}")
removed = clean_blank_rows()
print(f"Done — removed {removed} blank row(s). Your data now starts at row 2.")
