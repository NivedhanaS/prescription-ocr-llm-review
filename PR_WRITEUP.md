# Solution approach

Built this as a straightforward pipeline: image in, structured data out, with a human checking everything before it's treated as final. Split into separate folders (ingestion, preprocessing, ocr, extraction, storage, ui) so each piece only knows about its own job — the OCR code doesn't know or care where the LLM code sends its output.

## OCR choice

Went with Tesseract since it's free, runs fully offline, and was the first option listed in the suggested stack. Works well on the printed test fixtures. Struggles more with handwriting, which is expected and mentioned in limitations below.

## Model choice

Used Ollama with `llama3.2:3b` for extraction. Tried a couple of the models already pulled locally — `llama3.2:3b` gave a good balance of speed (~10-15 sec per document) and output quality for structured JSON. The bigger `llama3.1:8b` model is available and could be swapped in via config if accuracy matters more than speed for a given use case.

## Extraction strategy

The OCR text gets sent to the LLM with a prompt that asks for a specific JSON shape and explicitly says not to guess or invent values. The model's response is regex-matched to pull out the JSON object (since local models sometimes wrap the JSON in extra text), then validated against a Pydantic schema so bad or malformed output fails loudly instead of silently passing bad data downstream.

## Review workflow

Every extraction is saved as "pending" before a person even sees it. The reviewer sees the original image, the raw OCR text, and the extracted fields side by side, and can edit any field before approving, saving as edited, or rejecting. Nothing gets exported or treated as final without going through this step.

## Design tradeoffs

- Chose SQLite over JSONL for storage since it made querying by status and updating individual records simpler, at the cost of needing a slightly heavier setup than plain files.
- Kept the UI in Streamlit rather than building a custom FastAPI + frontend, since it let me iterate on the whole pipeline faster. Trade-off is less UI flexibility than a custom frontend would give.
- Didn't build a queue/background job system for processing multiple documents at once — single-document review was the priority given the timeline, and the adapter structure makes adding that later straightforward.

## Known limitations

- Handwriting is a weak point for Tesseract specifically — it does much better with printed text.
- The LLM occasionally mixes dosage and unit into a single field (e.g. keeps "500mg" together instead of splitting it). Improved the prompt to reduce this, not eliminated it — this is exactly the kind of thing the human review step is meant to catch.
- Processing one document takes 10-15 seconds. Not an issue for reviewing one at a time, but would need real batching/async work for larger volumes.
- If an uploaded file is deleted from the fixtures folder after being reviewed, its saved record will fail to reopen since the original image is gone. Worth handling more gracefully in a real version (e.g. storing a copy separately from the working folder).

## Architecture
Image/PDF
-> DocumentIngestionProvider (finds the file)
-> ImagePreprocessor (resize, denoise, contrast, deskew)
-> OcrProvider (Tesseract -> text + confidence)
-> ExtractionModelProvider (Ollama -> structured JSON, validated against schema)
-> ReviewStore (SQLite - saves as pending)
-> Reviewer UI (Streamlit - edit, approve/reject)
-> ExportWriter (JSON/CSV export of reviewed records)


Each arrow is a clean handoff — nothing downstream depends on the internal details of the step before it, just its output shape.

## Where a managed service could plug in

- `OcrProvider` could be swapped for an Azure Document Intelligence client without touching preprocessing, extraction, or the UI.
- `ExtractionModelProvider` could call a hosted model endpoint instead of Ollama, same idea — the rest of the pipeline wouldn't need to change.

## Testing

Basic tests cover schema validation (empty/full prescriptions, missing fields defaulting correctly, JSON round-tripping, rejecting bad types) and export correctness (JSON matches the output contract, CSV has the right headers, one CSV row per medication, handles empty record lists). All 10 tests pass. Manual testing covered the full flow end to end: upload, extract, review, edit, approve/reject, export.