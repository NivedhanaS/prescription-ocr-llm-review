import json
import re
import time
from dataclasses import dataclass

import ollama
from pydantic import ValidationError

from extraction.schema import ExtractedPrescription


PROMPT_TEMPLATE = """You are extracting structured data from OCR text of a prescription. \
The OCR text may contain errors or missing punctuation.

Return ONLY valid JSON, no explanation, no markdown formatting, matching exactly this shape:
{{
  "patient_name": "string or null",
  "prescriber_name": "string or null",
  "prescription_date": "YYYY-MM-DD or null",
  "medications": [
    {{
      "medication_name": "string or null",
      "dosage": "string or null - the NUMBER only, e.g. '500', not '500mg'",
      "unit": "string or null - the unit only, e.g. 'mg', separated from the dosage number",
      "frequency": "string or null",
      "route": "string or null",
      "duration": "string or null",
      "special_instructions": "string or null",
      "uncertainty_notes": "string or null, note anything unclear or ambiguous in the OCR text"
    }}
  ]
}}

If a field is not present in the text, use null. Do not guess or invent values.
Example: if the text says "500mg", set dosage to "500" and unit to "mg" separately - never combine them into one field.

OCR TEXT:
{ocr_text}
"""


@dataclass
class ExtractionResult:
    data: ExtractedPrescription
    raw_model_output: str
    model_name: str
    latency_ms: int


class ExtractionModelProvider:
    """Calls a local Ollama model to extract structured prescription fields."""

    def __init__(self, model_name: str = "llama3.2:3b"):
        self.model_name = model_name

    def extract(self, ocr_text: str) -> ExtractionResult:
        prompt = PROMPT_TEMPLATE.format(ocr_text=ocr_text)

        start = time.time()
        response = ollama.generate(model=self.model_name, prompt=prompt)
        latency_ms = int((time.time() - start) * 1000)

        raw_output = response["response"]
        parsed = self._parse_json(raw_output)
        validated = ExtractedPrescription(**parsed)

        return ExtractionResult(
            data=validated,
            raw_model_output=raw_output,
            model_name=self.model_name,
            latency_ms=latency_ms,
        )

    def _parse_json(self, text: str) -> dict:
        """Extract a JSON object from model output, even if wrapped in extra text."""
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise ValueError(f"No JSON object found in model output: {text}")
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError as e:
            raise ValueError(f"Model output was not valid JSON: {e}\nOutput: {text}")
        return self._clean_nulls(parsed)

    def _clean_nulls(self, obj):
        """Recursively convert the literal string 'null' (or blank strings) into real None."""
        if isinstance(obj, dict):
            return {k: self._clean_nulls(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self._clean_nulls(v) for v in obj]
        if isinstance(obj, str) and obj.strip().lower() in ("null", "none", ""):
            return None
        return obj

if __name__ == "__main__":
    sample_ocr_text = """Patient John Doe
Medication: Amoxicillin 500mg
Frequency: Twice daily"""

    provider = ExtractionModelProvider()
    result = provider.extract(sample_ocr_text)

    print("=== EXTRACTED DATA ===")
    print(result.data.model_dump_json(indent=2))
    print(f"\nModel: {result.model_name}")
    print(f"Latency: {result.latency_ms}ms")