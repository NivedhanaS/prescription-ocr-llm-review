import json
import csv
import io
from typing import List, Dict


class ExportWriter:
    """Formats reviewed records for export as JSON or CSV."""

    def to_json(self, records: List[Dict]) -> str:
            export_data = []
            for r in records:
                export_data.append({
                    "record_id": r["record_id"],
                    "source_file": r["source_file"],
                    "method": "ocr_open_source_llm",
                    "extracted": json.loads(r["extracted_json"]),
                    "review": {
                        "status": r["status"],
                        "reviewer_notes": r.get("reviewer_notes"),
                        "reviewed_at": r.get("reviewed_at"),
                    },
                    "run_metadata": {
                        "model_name": r.get("model_name"),
                        "model_version": None,
                        "runtime": "local",
                        "latency_ms": r.get("latency_ms"),
                        "prompt_template": "prescription_extraction_v1",
                    }
                })
            return json.dumps(export_data, indent=2)

    def to_csv(self, records: List[Dict]) -> str:
        output = io.StringIO()
        fieldnames = [
            "record_id", "source_file", "status", "patient_name",
            "prescriber_name", "prescription_date", "medication_name",
            "dosage", "unit", "frequency", "route", "duration",
            "special_instructions", "uncertainty_notes", "reviewer_notes",
        ]
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for r in records:
            extracted = json.loads(r["extracted_json"])
            meds = extracted.get("medications") or [{}]
            for med in meds:
                writer.writerow({
                    "record_id": r["record_id"],
                    "source_file": r["source_file"],
                    "status": r["status"],
                    "patient_name": extracted.get("patient_name"),
                    "prescriber_name": extracted.get("prescriber_name"),
                    "prescription_date": extracted.get("prescription_date"),
                    "medication_name": med.get("medication_name"),
                    "dosage": med.get("dosage"),
                    "unit": med.get("unit"),
                    "frequency": med.get("frequency"),
                    "route": med.get("route"),
                    "duration": med.get("duration"),
                    "special_instructions": med.get("special_instructions"),
                    "uncertainty_notes": med.get("uncertainty_notes"),
                    "reviewer_notes": r.get("reviewer_notes"),
                })
        return output.getvalue()