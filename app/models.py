from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()


class RawImage(Base):
    __tablename__ = "raw_images"

    id = Column(Integer, primary_key=True)
    source = Column(String, nullable=False)
    external_id = Column(String, nullable=False, unique=True)
    image_url = Column(Text, nullable=False)
    raw_metadata = Column(JSON, nullable=True)
    storage_key = Column(String, nullable=True)
    status = Column(String, default="ingested")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ProcessedImage(Base):
    __tablename__ = "processed_images"

    id = Column(Integer, primary_key=True)
    raw_image_id = Column(Integer, ForeignKey("raw_images.id"), nullable=False)
    storage_key = Column(String, nullable=False)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    image_format = Column(String, nullable=True)
    status = Column(String, default="ready")
    created_at = Column(DateTime, default=datetime.utcnow)


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True)
    processed_image_id = Column(Integer, ForeignKey("processed_images.id"), nullable=False)
    model_name = Column(String, nullable=False)
    model_version = Column(String, nullable=False)
    label = Column(String, nullable=False)
    score = Column(Float, nullable=False)
    inference_time_ms = Column(Integer, nullable=False)
    pipeline_run_id = Column(Integer, ForeignKey("pipeline_runs.id"))
    created_at = Column(DateTime, default=datetime.utcnow)


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id = Column(Integer, primary_key=True)
    run_type = Column(String, nullable=False)  # ingestion / inference / model_init
    status = Column(String, nullable=False)    # running / completed / failed
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True)
    model_name = Column(String, nullable=False)
    version = Column(String, nullable=False)
    stage = Column(String, nullable=False)  # Staging / Production
    model_path = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)