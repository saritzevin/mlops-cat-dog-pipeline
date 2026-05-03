import json
import os
from datetime import datetime
from transformers import pipeline

MODEL_NAME = "nateraw/vit-base-cats-vs-dogs"
MODEL_VERSION = "1"
MODEL_STAGE = "Production"

BASE_DIR = "model_registry"
MODEL_DIR = f"{BASE_DIR}/vit-cats-vs-dogs/{MODEL_VERSION}"


def init_model():
    os.makedirs(MODEL_DIR, exist_ok=True)

    classifier = pipeline(
        "image-classification",
        model=MODEL_NAME
    )

    classifier.save_pretrained(MODEL_DIR)

    manifest = {
        "model_name": "vit-cats-vs-dogs",
        "hf_model": MODEL_NAME,
        "version": MODEL_VERSION,
        "stage": MODEL_STAGE,
        "path": MODEL_DIR,
        "created_at": datetime.utcnow().isoformat()
    }

    with open(f"{BASE_DIR}/manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    print("Model initialized:", manifest)


if __name__ == "__main__":
    init_model()