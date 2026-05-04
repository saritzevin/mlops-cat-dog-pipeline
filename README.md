# MLOps Cat vs Dog Inference Pipeline

## Overview

This project implements a production-style MLOps inference pipeline for a pre-trained Vision Transformer (ViT) model that classifies images as **Cat** or **Dog**.

The system simulates a real-world workflow, including:
- External data ingestion
- Data validation and persistence
- Object storage (S3-compatible)
- Model versioning and registry
- Inference pipeline
- API exposure
- Logging and pipeline tracking
- Fully containerized deployment

---

## Architecture

```
External Image Source
        |
        v
Ingestion Pipeline
        |
        |-- Raw metadata → PostgreSQL (raw_images)
        |-- Image storage → MinIO (S3-compatible)
        |
        v
Validation
        |
        v
PostgreSQL (processed_images)
        |
        v
Inference API (FastAPI)
        |
        |-- Load active model from registry
        |-- Fetch image from MinIO
        |-- Run ViT inference
        |
        v
PostgreSQL (predictions + pipeline_runs)
```

---

## Tech Stack

- FastAPI – API layer  
- PostgreSQL – metadata database  
- MinIO – S3-compatible object storage  
- Hugging Face Transformers – model inference  
- Docker Compose – system orchestration  

---

## Features

### Data Ingestion
- Uses deterministic seeded Unsplash pages to simulate a paginated external source
- Handles idempotency via `external_id`
- Downloads images with retry and exponential backoff
- Handles partial failures per image without stopping the entire ingestion run
- Stores raw metadata and image references

### Data Modeling
- `raw_images` – original metadata and source references  
- `processed_images` – validated images ready for inference  
- `predictions` – model outputs  
- `pipeline_runs` – tracks ingestion and inference runs  

### Model Management
- Pre-trained ViT model from Hugging Face  
- Stored locally with versioning  
- Production stage defined via manifest  

### Inference Pipeline
- Processes only unprocessed images  
- Dynamically loads the active model  
- Stores predictions with metadata  
- Tracks execution using pipeline runs  

### API
- `POST /predict` – triggers inference  
- `GET /health` – health check  

Swagger UI:  
http://localhost:8000/docs

---

## Running the Project

> Note: The inference pipeline processes only images that have not yet been processed.  
> Re-running the `/predict` endpoint without new data will return zero predictions.

### Start all services

```bash
docker compose up --build
```

### Initialize the model

```bash
docker compose exec api python -m app.init_model
```

### Run ingestion

```bash
docker compose exec api python -m app.ingestion
```

### Trigger inference

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"limit": 10}'
```

---

## Services

| Service   | URL                         |
|----------|-----------------------------|
| API Docs | http://localhost:8000/docs  |
| Health   | http://localhost:8000/health|
| MinIO    | http://localhost:9001       |
| MLflow   | http://localhost:5000       |

### MinIO Credentials

```
username: minio
password: minio123
```

---

## Proof of Work

### Raw Images
External images ingested with metadata and storage references.

### Processed Images
Validated images ready for inference.

### Predictions
Includes:
- label (cat/dog)
- confidence score
- model version
- pipeline run ID  
- Demonstrates successful inference with non-zero predictions

### Pipeline Runs
Tracks ingestion and inference executions with timestamps.

### API
Fully functional `/predict` endpoint via Swagger UI.

### Object Storage
Images stored in MinIO (S3-compatible).

### Model Registry
Versioned model stored locally with Production stage.

### Docker Deployment
All services running via Docker Compose.

---

## Design Decisions

### Separation of Raw and Processed Data
Improves traceability, debugging, and reproducibility.

### Idempotent Ingestion
Prevents duplicate records on re-runs.

### MinIO as Object Storage
Provides a reproducible local S3-compatible environment.

### Local Model Registry
Simulates a CI/CD model promotion process.

### Pipeline Tracking
Each ingestion and inference run is logged for observability.

---

## Future Improvements

- Integrate MLflow as a full model registry  
- Add monitoring and alerting  
- Improve retry and failure handling  
- Batch inference optimization  
- CI/CD pipeline integration  

---

## Conclusion

This project demonstrates a complete, reproducible, and production-oriented MLOps pipeline, covering the full lifecycle from data ingestion to model inference and observability.
