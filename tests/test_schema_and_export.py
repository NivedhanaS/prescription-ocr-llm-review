import sys
sys.path.append(".")

import json
import csv
import io
import pytest

from extraction.schema import ExtractedPrescription, Medication
from storage.export_writer import ExportWriter


# --- Schema validation tests ---

def test_empty_prescription_is_valid():
    """An empty prescription should still validate - all fields are optional."""
    p = ExtractedPrescription()
    assert p.patient_name is None
    assert p.medications == []


def test_prescription_with_full_data():
    p = ExtractedPrescription(
        patient_name="John Doe",
        prescriber_name="Dr. Smith",
        prescription_date="2026-07-30",
        medications=[
            Medication(medication_name="Amoxicillin", dosage="500", unit="mg", frequency="Twice daily")
        ],
    )
    assert p.patient_name == "John Doe"
    assert len(p.medications) == 1
    assert p.medications[0].medication_name == "Amoxicillin"


def test_medication_missing_fields_default_to_none():
    med = Medication(medication_name="Amoxicillin")
    assert med.dosage is None
    assert med.unit is None
    assert med.frequency is None


def test_prescription_round_trips_through_json():
    """Data should survive being converted to JSON and back without changes."""
    original = ExtractedPrescription(
        patient_name="Jane Doe",
        medications=[Medication(medication_name="Ibuprofen", dosage="200", unit="mg")],
    )
    as_json = original.model_dump_json()
    restored = ExtractedPrescription.model_validate_json(as_json)
    assert restored.patient_name == original.patient_name
    assert restored.medications[0].medication_name == "Ibuprofen"


def test_invalid_type_is_rejected():
    """Passing the wrong type for medications should raise a validation error."""
    with pytest.raises(Exception):
        ExtractedPrescription(medications="not a list")


# --- Export tests ---

def make_fake_record(record_id="test001", status="approved"):
    extracted = ExtractedPrescription(
        patient_name="John Doe",
        prescriber_name="Dr. Smith",
        prescription_date="2026-07-30",
        medications=[
            Medication(medication_name="Amoxicillin", dosage="500", unit="mg",
                       frequency="Twice daily", route="Oral", duration="7 days",
                       special_instructions=None, uncertainty_notes=None)
        ],
    )
    return {
        "record_id": record_id,
        "source_file": "sample1.png",
        "extracted_json": extracted.model_dump_json(),
        "status": status,
        "reviewer_notes": "looks good",
        "reviewed_at": "2026-07-31T10:00:00",
        "model_name": "llama3.2:3b",
        "latency_ms": 14729,
    }


def test_json_export_is_valid_json():
    writer = ExportWriter()
    records = [make_fake_record()]
    result = writer.to_json(records)
    parsed = json.loads(result)  # will raise if invalid
    assert len(parsed) == 1


def test_json_export_matches_output_contract():
    writer = ExportWriter()
    records = [make_fake_record()]
    parsed = json.loads(writer.to_json(records))[0]

    assert parsed["record_id"] == "test001"
    assert parsed["method"] == "ocr_open_source_llm"
    assert parsed["extracted"]["patient_name"] == "John Doe"
    assert parsed["review"]["status"] == "approved"
    assert parsed["run_metadata"]["model_name"] == "llama3.2:3b"

    # confirm every field from the spec's shared output contract is present
    expected_top_level = {"record_id", "source_file", "method", "extracted", "review", "run_metadata"}
    assert expected_top_level.issubset(parsed.keys())

    expected_run_metadata = {"model_name", "model_version", "runtime", "latency_ms", "prompt_template"}
    assert expected_run_metadata.issubset(parsed["run_metadata"].keys())


def test_csv_export_has_correct_headers():
    writer = ExportWriter()
    records = [make_fake_record()]
    result = writer.to_csv(records)
    reader = csv.reader(io.StringIO(result))
    headers = next(reader)
    assert "record_id" in headers
    assert "medication_name" in headers
    assert "patient_name" in headers


def test_csv_export_one_row_per_medication():
    """A prescription with 2 medications should produce 2 CSV rows."""
    extracted = ExtractedPrescription(
        patient_name="Jane Doe",
        medications=[
            Medication(medication_name="DrugA", dosage="100"),
            Medication(medication_name="DrugB", dosage="200"),
        ],
    )
    record = {
        "record_id": "test002", "source_file": "x.png",
        "extracted_json": extracted.model_dump_json(), "status": "approved",
        "reviewer_notes": None, "reviewed_at": None,
        "model_name": "llama3.2:3b", "latency_ms": 1000,
    }
    writer = ExportWriter()
    result = writer.to_csv([record])
    reader = list(csv.DictReader(io.StringIO(result)))
    assert len(reader) == 2
    assert reader[0]["medication_name"] == "DrugA"
    assert reader[1]["medication_name"] == "DrugB"


def test_export_handles_empty_record_list():
    writer = ExportWriter()
    json_result = writer.to_json([])
    csv_result = writer.to_csv([])
    assert json.loads(json_result) == []
    assert "record_id" in csv_result  # headers still present