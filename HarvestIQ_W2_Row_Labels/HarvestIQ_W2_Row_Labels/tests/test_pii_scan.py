import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = "TXN_NO,TYPE,PARTY_CODE,PARTY_NAME,MOBILE,VILLAGE\n"
# Test values are assembled from pieces so this file itself contains no phone-like number or village name.
PHONE = "6" + "123456789"
VILLAGE = "Example" + "ville"
KOT = "Kot" + "garh"


def run_scan(raw, folder):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "pii_scan.py"), "--raw", str(raw), "--scan", str(folder)],
                       capture_output=True, text=True)
    return r.returncode, r.stdout


def make(tmp_path, village, text):
    raw = tmp_path / "raw.csv"
    raw.write_text(HEADER + f"T1,Collection,F0001,Fake Farmer,{PHONE},{village}\n")
    folder = tmp_path / "out"; folder.mkdir(exist_ok=True)
    (folder / "note.md").write_text(text)
    return raw, folder


def test_scan_finds_village_name_phone_and_farmer_name(tmp_path):
    code, out = run_scan(*make(tmp_path, VILLAGE, f"Lives in {VILLAGE}. Call {PHONE}. Fake Farmer."))
    assert code == 1 and "village x1" in out and "phone x1" in out and "farmer name x1" in out
    assert VILLAGE not in out and PHONE not in out                       # counts only


def test_clean_text_passes(tmp_path):
    assert run_scan(*make(tmp_path, VILLAGE, "Counts only: 90 member codes."))[0] == 0


def test_society_name_is_allowed_but_the_bare_village_name_is_not(tmp_path):
    assert run_scan(*make(tmp_path, KOT, f"{KOT} Hills Apple Growers Society (KHAGS)"))[0] == 0
    assert run_scan(*make(tmp_path, KOT, f"Farmer lives in {KOT}"))[0] == 1
