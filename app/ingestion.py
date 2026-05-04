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


SEED_PAGES = [
    [
        {
            "id": "dog_1",
            "url": "https://images.unsplash.com/photo-1518717758536-85ae29035b6d",
            "metadata": {"source": "unsplash_seed", "query": "dog", "page": 1},
        }
    ],
    [
        {
            "id": "cat_1",
            "url": "https://images.unsplash.com/photo-1518791841217-8f162f1e1131",
            "metadata": {"source": "unsplash_seed", "query": "cat", "page": 2},
        }
    ],
]


def iter_paginated_seed_source():
    """
    Simulates a paginated external source.

    In production, this function can be replaced with a real Unsplash/Flickr
    API client that requests page=1, page=2, etc.
    """
    for page_number, items in enumerate(SEED_PAGES, start=1):
        logger.info({
            "event": "fetch_page",
            "page_number": page_number,
            "num_items": len(items),
        })
        yield page_number, items


def download_with_retries(url: str, max_retries: int = 3, base_delay_seconds: float = 1.0) -> bytes:
    """
    Downloads image bytes with exponential backoff.

    Retry delays:
    attempt 1 fail -> wait 1s
    attempt 2 fail -> wait 2s
    attempt 3 fail -> raise
    """
    last_error = None

    for attempt in range(1, max_retries + 1):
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
                "max_retries": max_retries,
                "error": str(e),
            })

            if attempt == max_retries:
                break

            sleep_seconds = base_delay_seconds * (2 ** (attempt - 1))
            time.sleep(sleep_seconds)

    raise last_error


def validate_image(image_bytes: bytes):
    img = PILImage.open(io.BytesIO(image_bytes)).convert("RGB")
    return img.width, img.height, img.format or "JPEG"


def mark_raw_failure(session, source: str, external_id: str, image_url: str, metadata: dict, error: Exception):
    existing = session.query(RawImage).filter_by(external_id=external_id).first()

    if existing:
        existing.status = "failed"
        existing.error_message = str(error)
    else:
        failed_raw = RawImage(
            source=source,
            external_id=external_id,
            image_url=image_url,
            raw_metadata=metadata,
            storage_key=None,
            status="failed",
            error_message=str(error),
        )
        session.add(failed_raw)

    session.commit()


def ingest_single_item(session, item: dict):
    external_id = item["id"]
    url = item["url"]
    metadata = item.get("metadata", {})
    source = metadata.get("source", "unsplash_seed")

    existing = session.query(RawImage).filter_by(external_id=external_id).first()

    if existing and existing.status in {"stored", "failed"}:
        logger.info({
            "event": "ingestion_skip_existing",
            "external_id": external_id,
            "status": existing.status,
        })
        return

    image_bytes = download_with_retries(url)

    storage_key = f"raw/{external_id}-{uuid.uuid4()}.jpg"

    upload_bytes(
        data=image_bytes,
        key=storage_key,
        metadata={
            "source": source,
            "external_id": external_id,
            "ingested_at": datetime.utcnow().isoformat(),
        },
    )

    raw = RawImage(
        source=source,
        external_id=external_id,
        image_url=url,
        raw_metadata=metadata,
        storage_key=storage_key,
        status="stored",
    )
    session.add(raw)
    session.commit()

    width, height, image_format = validate_image(image_bytes)

    processed = ProcessedImage(
        raw_image_id=raw.id,
        storage_key=storage_key,
        width=width,
        height=height,
        image_format=image_format,
        status="ready",
    )
    session.add(processed)
    session.commit()

    logger.info({
        "event": "image_ingested",
        "external_id": external_id,
        "storage_key": storage_key,
        "width": width,
        "height": height,
    })


def run_ingestion():
    session = get_session()

    run = PipelineRun(
        run_type="ingestion",
        status="running",
        started_at=datetime.utcnow(),
    )
    session.add(run)
    session.commit()

    try:
        for page_number, items in iter_paginated_seed_source():
            logger.info({
                "event": "page_processing_started",
                "page_number": page_number,
            })

            for item in items:
                try:
                    ingest_single_item(session, item)

                except Exception as e:
                    session.rollback()

                    logger.error({
                        "event": "single_image_ingestion_failed",
                        "external_id": item.get("id"),
                        "page_number": page_number,
                        "error": str(e),
                    })

                    mark_raw_failure(
                        session=session,
                        source=item.get("metadata", {}).get("source", "unsplash_seed"),
                        external_id=item["id"],
                        image_url=item["url"],
                        metadata=item.get("metadata", {}),
                        error=e,
                    )

                    continue

        run.status = "completed"
        run.ended_at = datetime.utcnow()
        session.commit()

    except Exception as e:
        session.rollback()
        run.status = "failed"
        run.error_message = str(e)
        run.ended_at = datetime.utcnow()
        session.commit()
        raise

    finally:
        session.close()


if __name__ == "__main__":
    run_ingestion()