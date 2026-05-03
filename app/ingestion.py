import time
import uuid
import requests
from PIL import Image as PILImage
import io
from datetime import datetime

from app.db import get_session
from app.models import RawImage, ProcessedImage, PipelineRun
from app.storage import upload_bytes
from app.logging_config import logger


UNSPLASH_URLS = [
    {
        "id": "dog_1",
        "url": "https://images.unsplash.com/photo-1518717758536-85ae29035b6d",
        "metadata": {"source": "seed", "query": "dog"}
    },
    {
        "id": "cat_1",
        "url": "https://images.unsplash.com/photo-1518791841217-8f162f1e1131",
        "metadata": {"source": "seed", "query": "cat"}
    }
]


def download_with_retries(url: str, retries: int = 3, backoff: float = 1.5) -> bytes:
    last_error = None

    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, timeout=15)
            response.raise_for_status()
            return response.content
        except Exception as e:
            last_error = e
            logger.warning({
                "event": "download_retry",
                "url": url,
                "attempt": attempt,
                "error": str(e)
            })
            time.sleep(backoff ** attempt)

    raise last_error


def validate_image(image_bytes: bytes):
    img = PILImage.open(io.BytesIO(image_bytes)).convert("RGB")
    return img.width, img.height, img.format or "JPEG"


def run_ingestion():
    session = get_session()

    run = PipelineRun(
        run_type="ingestion",
        status="running",
        started_at=datetime.utcnow()
    )
    session.add(run)
    session.commit()

    try:
        for item in UNSPLASH_URLS:
            external_id = item["id"]
            url = item["url"]

            existing = (
                session.query(RawImage)
                .filter_by(external_id=external_id)
                .first()
            )

            if existing:
                logger.info({
                    "event": "ingestion_skip_existing",
                    "external_id": external_id
                })
                continue

            try:
                image_bytes = download_with_retries(url)

                raw_key = f"raw/{external_id}-{uuid.uuid4()}.jpg"

                upload_bytes(
                    data=image_bytes,
                    key=raw_key,
                    metadata={
                        "source": "unsplash_seed",
                        "external_id": external_id,
                        "ingested_at": datetime.utcnow().isoformat()
                    }
                )

                raw = RawImage(
                    source="unsplash_seed",
                    external_id=external_id,
                    image_url=url,
                    raw_metadata=item["metadata"],
                    storage_key=raw_key,
                    status="stored"
                )
                session.add(raw)
                session.commit()

                width, height, image_format = validate_image(image_bytes)

                processed = ProcessedImage(
                    raw_image_id=raw.id,
                    storage_key=raw_key,
                    width=width,
                    height=height,
                    image_format=image_format,
                    status="ready"
                )
                session.add(processed)
                session.commit()

                logger.info({
                    "event": "image_ingested",
                    "external_id": external_id,
                    "storage_key": raw_key
                })

            except Exception as e:
                logger.error({
                    "event": "image_ingestion_failed",
                    "external_id": external_id,
                    "error": str(e)
                })
                session.rollback()

        run.status = "completed"
        run.ended_at = datetime.utcnow()
        session.commit()

    except Exception as e:
        run.status = "failed"
        run.error_message = str(e)
        run.ended_at = datetime.utcnow()
        session.commit()
        raise

    finally:
        session.close()

if __name__ == "__main__":
    run_ingestion()