from app.db import engine
from app.models import Base
from app.ingestion import run_ingestion
from app.inference import run_inference

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("Running ingestion...")
    run_ingestion()

    print("Running inference...")
    run_inference()

    print("Done.")


