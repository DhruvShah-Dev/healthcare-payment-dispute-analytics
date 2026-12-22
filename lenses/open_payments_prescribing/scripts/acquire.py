"""Download Open Payments 2024 physician payments (selected columns) via the official datastore API, plus Part D prescribers by provider."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
from download import fetch  # noqa: E402

MANIFEST = ROOT / "data" / "manifests" / "source_manifest.json"
OP_ID = "e6b17c6a-2534-4207-a4a1-6746a14911ff"   # "2024 General Payment Data"
COLUMNS = [
    "covered_recipient_type", "covered_recipient_npi", "covered_recipient_primary_type_1", "covered_recipient_specialty_1", "recipient_state",
    "applicable_manufacturer_or_applicable_gpo_making_payment_id", "applicable_manufacturer_or_applicable_gpo_making_payment_name",
    "total_amount_of_payment_usdollars", "number_of_payments_included_in_total_amount", "form_of_payment_or_transfer_of_value",
    "nature_of_payment_or_transfer_of_value", "date_of_payment", "indicate_drug_or_biological_or_device_or_medical_supply_1",
    "name_of_drug_or_biological_or_device_or_medical_supply_1", "product_category_or_therapeutic_area_1",
    "dispute_status_for_publication", "change_type", "record_id",
]
def body(recipient_type: str) -> dict:
    return {"properties": COLUMNS, "format": "csv",
            "conditions": [{"property": "covered_recipient_type", "value": recipient_type, "operator": "="}]}


if __name__ == "__main__":
    # The Part D prescriber and drug files come from the sibling lens; fetch them there if missing.
    sibling = ROOT.parent / "part_d_spending"
    if not (sibling / "data/raw/mup_dpr_ry26_p04_v20_dy24_npi.csv").exists():
        import subprocess
        subprocess.run([sys.executable, "-B", str(sibling / "scripts/acquire.py")], check=True)
    url = f"https://openpaymentsdata.cms.gov/api/1/datastore/query/{OP_ID}/0/download"
    for sid, rtype, fname in [("open_payments_general_2024_physicians", "Covered Recipient Physician", "open_payments_2024_physician_payments.csv"),
                              ("open_payments_general_2024_nonphysician_practitioners", "Covered Recipient Non-Physician Practitioner", "open_payments_2024_nonphysician_practitioner_payments.csv")]:
        rec = fetch(sid, url, ROOT / "data/raw" / fname, MANIFEST, publisher="Centers for Medicare & Medicaid Services (Open Payments)",
                    landing_url="https://openpaymentsdata.cms.gov/dataset/" + OP_ID, period="Program year 2024 (published 2026-06-30)",
                    body=body(rtype), notes=f"{rtype} recipients only; 18 selected columns; general payments.")
        print(sid, rec["bytes"], rec["sha256"][:12])
