import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
os.chdir(ROOT)                      # config.json and assumed_prereqs.json are read from the repo root
DEMO_WB = os.path.join(ROOT, "data", "demo", "demo_workbook.xlsx"); DEMO_CHUNKS = os.path.join(ROOT, "data", "demo", "demo_chunks.jsonl")
