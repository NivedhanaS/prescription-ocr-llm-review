from pydantic import BaseModel, Field
from typing import List, Optional


class Medication(BaseModel):
    medication_name: Optional[str] = None
    dosage: Optional[str] = None
    unit: Optional[str] = None
    frequency: Optional[str] = None
    route: Optional[str] = None
    duration: Optional[str] = None
    special_instructions: Optional[str] = None
    uncertainty_notes: Optional[str] = None


class ExtractedPrescription(BaseModel):
    patient_name: Optional[str] = None
    prescriber_name: Optional[str] = None
    prescription_date: Optional[str] = None
    medications: List[Medication] = Field(default_factory=list)