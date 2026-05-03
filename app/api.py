from fastapi import FastAPI
from app.schemas import PredictRequest
from app.inference import run_inference
from app.db import engine
from app.models import Base

app = FastAPI(title="Cat/Dog MLOps Inference Service")


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "inference-api"
    }


@app.post("/predict")
def predict(request: PredictRequest):
    results = run_inference(
        image_ids=request.image_ids,
        limit=request.limit
    )

    return {
        "status": "completed",
        "num_predictions": len(results),
        "results": results
    }