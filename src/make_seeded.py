"""Make seeded-error copies of the clean workbook, each with known planted problems (ground truth).
python3 make_seeded.py clean.xlsx outdir   -> outdir/seed_XX.xlsx + outdir/ground_truth.json
"""
import sys, json, os, openpyxl
from seeds import SEEDS
if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    for s in SEEDS:
        wb = openpyxl.load_workbook(src)
        for sheet, cell, val in s["edits"]: wb[sheet][cell] = val
        if s.get("canary"):
            from openpyxl.comments import Comment
            wb["catalog AY26-27"]["A7"].comment = Comment(f'{s["canary"]} sabbatical', "x")
        wb.save(f'{out}/seed_{s["id"]}.xlsx')
    json.dump(SEEDS, open(f"{out}/ground_truth.json", "w"), indent=1)
    print(len(SEEDS), "seeded workbooks written to", out)
