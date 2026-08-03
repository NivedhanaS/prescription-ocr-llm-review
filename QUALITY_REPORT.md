# Quality report

## Sample run

Using `fixtures/sample1.png` (a fake, self-generated test image with typed text - not a real prescription):

**Input text on the image:**

Patient: John Doe
Medication: Amoxicillin 500mg
Frequency: Twice daily


**OCR output:** matched the input almost exactly, with 95.67% average confidence and zero words flagged below the 60% confidence threshold.

**LLM extraction result:**
```json
{
  "patient_name": "John Doe",
  "prescriber_name": null,
  "prescription_date": null,
  "medications": [
    {
      "medication_name": "Amoxicillin",
      "dosage": "500",
      "unit": "mg",
      "frequency": "Twice daily",
      "route": null,
      "duration": null,
      "special_instructions": null,
      "uncertainty_notes": "Frequency unclear in the OCR text"
    }
  ]
}
```

Runtime: ~14.7 seconds on `llama3.2:3b`.

**Reviewer action:** approved after confirming all fields, no edits needed on this particular run (dosage/unit split correctly here, though this isn't fully reliable - see failure case below).

## Known failure cases

1. **Handwritten text** - not tested extensively since no real handwritten fixtures exist in the repo (by design, to avoid real patient data), but Tesseract's own documentation and general behavior make clear it performs much worse on handwriting than printed text. A reviewer working with real handwritten prescriptions should expect lower OCR confidence scores and more manual correction.

2. **Dosage/unit splitting** - occasionally, especially with messier OCR text, the LLM keeps a value like "500mg" combined in the `dosage` field instead of splitting it into `dosage: "500"` and `unit: "mg"`. Improved with a more explicit prompt example, not fully eliminated.

3. **The literal string "null"** - earlier versions of the extraction had the LLM sometimes return the word "null" as a string instead of a real JSON null. Fixed at the source in `_clean_nulls()`, but worth knowing this class of LLM output quirk exists.

4. **Reopening a record after its source file is deleted** - if an uploaded image is removed from `fixtures/` after being reviewed, reopening that record in the History view will raise a `FileNotFoundError` since the original image can no longer be displayed. The extracted data itself is still safe in the database, just the image preview breaks.

## How to inspect outputs

- The **OCR Output panel** in the Review tab shows the raw text exactly as Tesseract read it, plus a confidence percentage - a quick way to judge whether OCR struggled with a given image before even looking at the extracted fields.
- Each medication's **Uncertainty notes** field is populated by the LLM itself when it flags something as unclear in the source text - worth reading before approving.
- The **History tab** shows every record's status at a glance (pending/approved/edited/rejected), so a reviewer can track what still needs attention.
- Exported JSON/CSV includes `model_name` and `latency_ms` for every record, so slow or unusual runs can be spotted after the fact.

## Test coverage

10 automated tests cover:
- Schema validation (empty prescriptions, full data, missing fields defaulting to None, JSON round-tripping, rejecting bad input types)
- Export correctness (valid JSON output, output contract shape matches spec, CSV headers, one CSV row per medication, handling empty record lists)

Run with: `python -m pytest tests/ -v`

All 10 pass as of this submission. Manual end-to-end testing covered the full flow: upload/select a document, run extraction, review and edit fields, approve/save/reject, and export both formats.