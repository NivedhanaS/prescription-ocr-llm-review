import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict

from extraction.schema import ExtractedPrescription


class ReviewStore:
    """Stores prescription review records locally using SQLite."""

    def __init__(self, db_path: str = "storage/reviews.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                record_id TEXT PRIMARY KEY,
                source_file TEXT,
                extracted_json TEXT,
                status TEXT DEFAULT 'pending',
                reviewer_notes TEXT,
                reviewed_at TEXT,
                model_name TEXT,
                latency_ms INTEGER,
                ocr_text TEXT,
                ocr_confidence REAL,
                created_at TEXT
            )
        """)
        conn.commit()
        conn.close()
    def save_draft(self, record_id: str, source_file: str,
                        extracted: ExtractedPrescription,
                        model_name: str, latency_ms: int,
                        ocr_text: str = "", ocr_confidence: float = 0.0):
            """Save a new extraction draft, pending review."""
            conn = sqlite3.connect(self.db_path)
            conn.execute("""
                INSERT OR REPLACE INTO reviews
                (record_id, source_file, extracted_json, status, model_name, latency_ms, ocr_text, ocr_confidence, created_at)
                VALUES (?, ?, ?, 'pending', ?, ?, ?, ?, ?)
            """, (
                record_id, source_file, extracted.model_dump_json(),
                model_name, latency_ms, ocr_text, ocr_confidence, datetime.now().isoformat()
            ))
            conn.commit()
            conn.close()

    def update_review(self, record_id: str, status: str,
                       extracted: ExtractedPrescription,
                       reviewer_notes: Optional[str] = None):
        """Update a record after human review (approve/edit/reject)."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            UPDATE reviews
            SET status = ?, extracted_json = ?, reviewer_notes = ?, reviewed_at = ?
            WHERE record_id = ?
        """, (
            status, extracted.model_dump_json(), reviewer_notes,
            datetime.now().isoformat(), record_id
        ))
        conn.commit()
        conn.close()

    def get_all(self) -> List[Dict]:
        """Return all records, most recent first."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM reviews ORDER BY created_at DESC").fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_by_id(self, record_id: str) -> Optional[Dict]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM reviews WHERE record_id = ?", (record_id,)).fetchone()
        conn.close()
        return dict(row) if row else None


if __name__ == "__main__":
    store = ReviewStore()
    from extraction.schema import ExtractedPrescription, Medication

    test_data = ExtractedPrescription(
        patient_name="John Doe",
        medications=[Medication(medication_name="Amoxicillin", dosage="500mg")]
    )
    store.save_draft("test_001", "sample1.png", test_data, "llama3.2:3b", 14729)

    all_records = store.get_all()
    print(f"Total records: {len(all_records)}")
    for r in all_records:
        print(f"  {r['record_id']} - {r['source_file']} - status: {r['status']}")