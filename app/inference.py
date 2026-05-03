import io
import time
from datetime import datetime
from PIL import Image as PILImage

from app.db import get_session
from app.models import ProcessedImage, Prediction, PipelineRun
from app.storage import download_bytes
from app.model_registry import load_active_model
from app.logging_config import logger


def run_inference(image_ids: list[int] | None = None, limit: int = 10):
    session = get_session()

    run = PipelineRun(
        run_type="inference",
        status="running",
        started_at=datetime.utcnow()
    )
    session.add(run)
    session.commit()

    try:
        classifier, model_info = load_active_model()

        query = session.query(ProcessedImage).filter_by(status="ready")

        if image_ids:
            query = query.filter(ProcessedImage.id.in_(image_ids))

        images = query.limit(limit).all()

        logger.info({
            "event": "inference_started",
            "pipeline_run_id": run.id,
            "num_images": len(images),
            "model_version": model_info["version"]
        })

        results = []

        for img in images:
            try:
                start = time.time()

                image_bytes = download_bytes(img.storage_key)
                pil_image = PILImage.open(io.BytesIO(image_bytes)).convert("RGB")

                preds = classifier(pil_image)
                top_pred = preds[0]

                inference_time_ms = int((time.time() - start) * 1000)

                pred = Prediction(
                    processed_image_id=img.id,
                    model_name=model_info["model_name"],
                    model_version=model_info["version"],
                    label=top_pred["label"],
                    score=float(top_pred["score"]),
                    inference_time_ms=inference_time_ms,
                    pipeline_run_id=run.id
                )

                session.add(pred)
                img.status = "processed"
                session.commit()

                result = {
                    "image_id": img.id,
                    "label": top_pred["label"],
                    "score": float(top_pred["score"]),
                    "inference_time_ms": inference_time_ms
                }
                results.append(result)

                logger.info({
                    "event": "inference_completed",
                    **result
                })

            except Exception as e:
                session.rollback()
                logger.error({
                    "event": "single_image_inference_failed",
                    "image_id": img.id,
                    "error": str(e)
                })

        run.status = "completed"
        run.ended_at = datetime.utcnow()
        session.commit()

        return results

    except Exception as e:
        run.status = "failed"
        run.error_message = str(e)
        run.ended_at = datetime.utcnow()
        session.commit()
        raise

    finally:
        session.close()

if __name__ == "__main__":
    run_inference()