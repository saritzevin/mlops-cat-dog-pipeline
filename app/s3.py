import os

BASE_DIR = "storage"
os.makedirs(BASE_DIR, exist_ok=True)


def upload_bytes(data: bytes, key: str):
    path = os.path.join(BASE_DIR, key)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, "wb") as f:
        f.write(data)


def download_bytes(key: str) -> bytes:
    path = os.path.join(BASE_DIR, key)

    with open(path, "rb") as f:
        return f.read()