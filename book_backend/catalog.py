"""Build and validate the ordered catalog used by recommendation requests."""
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

DATA = Path(__file__).resolve().parent / "data"
MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "c9745ed1d9f207416be6d2e6f8de32d1f16199bf"


def load_encoder():
    return SentenceTransformer(
        os.environ.get("BOOKREC_MODEL_DIR") or MODEL,
        revision=REVISION,
        device="cpu",
    )


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metadata(frame, matrix):
    if matrix.shape != (len(frame), 384) or not frame.book_id.is_unique:
        raise ValueError("Invalid catalog dimensions or duplicate book IDs")
    return {
        "model": MODEL,
        "revision": REVISION,
        "shape": list(matrix.shape),
        "ordered_book_ids": frame.book_id.tolist(),
        "catalog_sha256": digest(DATA / "books.csv"),
        "embeddings_sha256": digest(DATA / "desc_embeddings.npy"),
    }


def validate(frame, matrix):
    expected = json.loads((DATA / "manifest.json").read_text())
    if metadata(frame, matrix) != expected:
        raise ValueError("Catalog or embeddings differ from the release manifest")


if __name__ == "__main__":
    frame = pd.read_csv(DATA / "books.csv")
    descriptions = frame.description.fillna("").tolist()
    embeddings = load_encoder().encode(descriptions, batch_size=32, show_progress_bar=True)
    np.save(DATA / "desc_embeddings.npy", embeddings)
    (DATA / "manifest.json").write_text(json.dumps(metadata(frame, embeddings)) + "\n")
