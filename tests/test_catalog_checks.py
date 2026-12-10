"""Tests for the catalog-sheet checks added after the independent hidden-error test (Dec 9, 2026)."""


def _edit_demo_catalog(tmp_path, fn):
    import openpyxl, shutil, sys
    sys.path.insert(0, "src")
    from parse_workbook import parse_workbook
    dst = str(tmp_path / "w.xlsx"); shutil.copy("data/demo/demo_workbook.xlsx", dst)
    wb = openpyxl.load_workbook(dst); ws = wb["catalog AY26-27"]; fn(ws); wb.save(dst)
    return parse_workbook(dst)

def _col(ws, start):
    return next(c.column_letter for c in ws[4] if c.value and str(c.value).startswith(start))

def _checks(parsed):
    from run_checks import run_checks
    F, _ = run_checks(parsed); return {f["check"]: f for f in F}

def test_catalog_sheet_checks_are_quiet_on_clean_demo(tmp_path):
    got = _checks(_edit_demo_catalog(tmp_path, lambda ws: None))
    assert not [k for k in got if k.startswith("catalog_")]

def test_catalog_zero_capacity_is_flagged(tmp_path):
    def fn(ws): ws[f"{_col(ws, 'Typical Cap')}5"].value = 0
    got = _checks(_edit_demo_catalog(tmp_path, fn))
    assert "catalog_cap_zero" in got

def test_catalog_unrecognized_frequency_is_flagged_without_echoing_the_text(tmp_path):
    def fn(ws): ws[f"{_col(ws, 'Every Year')}5"].value = "Np"
    f = _checks(_edit_demo_catalog(tmp_path, fn))["catalog_frequency_unrecognized"]
    assert "Np" not in f["message"]

def test_catalog_number_out_of_range_is_flagged(tmp_path):
    def fn(ws): ws["A5"].value = "601W"
    assert "catalog_number_out_of_range" in _checks(_edit_demo_catalog(tmp_path, fn))
