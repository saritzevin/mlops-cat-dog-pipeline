import json
from transformers import pipeline

MANIFEST_PATH = "model_registry/manifest.json"


def get_active_model_info():
    with open(MANIFEST_PATH, "r") as f:
        manifest = json.load(f)

    if manifest["stage"] != "Production":
        raise RuntimeError("No Production model found")

    return manifest


def load_active_model():
    manifest = get_active_model_info()

    classifier = pipeline(
        "image-classification",
        model=manifest["path"]
    )

    return classifier, manifest