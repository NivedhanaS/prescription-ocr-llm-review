import os
from pathlib import Path
from typing import List


SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".pdf"}


class DocumentIngestionProvider:
    #Reads prescription document files from a local folder.
    def __init__(self, source_folder: str):
        self.source_folder = Path(source_folder)
        if not self.source_folder.exists():
            raise FileNotFoundError(f"Source folder not found: {source_folder}")

    def list_documents(self) -> List[Path]:
        #Return all supported document files in the source folder.
        files = []
        for f in self.source_folder.iterdir():
            if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS:
                files.append(f)
        return sorted(files)

    def get_document_path(self, filename: str) -> Path:
        #Return the full path to a specific document by filename.
        path = self.source_folder / filename
        if not path.exists():
            raise FileNotFoundError(f"Document not found: {filename}")
        return path


if __name__ == "__main__":
    # quick manual test
    provider = DocumentIngestionProvider("fixtures")
    docs = provider.list_documents()
    print(f"Found {len(docs)} document(s):")
    for d in docs:
        print(f"  - {d.name}")