import os

# ==========================================
# 0. GLOBAL SETUP & DIRECTORIES
# ==========================================
BASE_DIR = r"C:\Users\steve\GEMINI"
OUTPUT_DIR = os.path.join(BASE_DIR, "visualizations")

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)