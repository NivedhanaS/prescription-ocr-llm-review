# Prescription Extraction Reviewer

A local tool that reads prescription images, pulls out the useful info (patient, medicine, dosage, etc.) using OCR + a local LLM, and lets a person check and fix it before it's saved.

Not a real medical product — just a working prototype to show the pipeline end to end.

## How it works

1. You give it a prescription image (upload or from the fixtures folder)
2. It cleans up the image a bit (resize, denoise, straighten)
3. Tesseract reads the text out of it
4. A local LLM turns that messy text into structured fields
5. You review it in the app — fix anything wrong, then approve or reject
6. It gets saved locally, and you can export everything as JSON or CSV

Nothing gets treated as correct until someone actually checks it.

## What you need first

- Python 3.10+
- Tesseract OCR installed (https://github.com/UB-Mannheim/tesseract/wiki)
- Ollama installed, with `llama3.2:3b` pulled

Quick check both are working:
tesseract --version
ollama list


## Setup

```bash
python -m venv venv
venv\Scripts\Activate.ps1

pip install opencv-python pillow pytesseract pydantic streamlit ollama
```

## Run it

```bash
streamlit run ui/app.py
```

Opens at localhost:8501. Pick a sample file or upload your own, hit Run extraction.


## Deployment notes

Even though this only runs locally right now, here's what a reviewer needs to know to actually get it running:

- **Runtime**: Python 3.10+, tested on Python 3.14. No cloud runtime needed - everything runs on your own machine.
- **Environment variables**: none required. No API keys, no secrets. Ollama and Tesseract are both local installs, not remote services.
- **Model/runtime setup**: Ollama needs to be running in the background (it starts automatically after install on most systems) with at least one model pulled - defaults to `llama3.2:3b`. Tesseract needs to be installed and either on PATH or referenced directly in `ocr/ocr_provider.py` if pytesseract can't find it automatically.
- **Storage paths**: `storage/reviews.db` (SQLite, created automatically on first run), `fixtures/` (where sample and uploaded images live). Both are local folders relative to the project root - nothing needs to be created manually first.
- **Optional services**: none currently wired in. The adapter structure means Azure Document Intelligence or a hosted LLM endpoint could be added later as optional alternatives to the local Tesseract/Ollama path, configured through the provider classes rather than environment variables.
- **Ports**: Streamlit defaults to `localhost:8501`. No other ports are used.

## Folders

- `ingestion/` – loads documents from a folder
- `preprocessing/` – cleans up the image before OCR
- `ocr/` – runs Tesseract, gives back text + confidence
- `extraction/` – sends text to the LLM, checks the output makes sense
- `storage/` – saves reviewed records (SQLite), handles export
- `ui/` – the Streamlit app
- `fixtures/` – fake test images, no real data

Each folder is kept separate on purpose, so any one piece (like swapping Tesseract for Azure later) can change without breaking the rest.

## Privacy

No real prescriptions or patient data anywhere in this repo — just made-up test images.