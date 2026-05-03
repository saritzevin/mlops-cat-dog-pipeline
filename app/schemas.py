from pydantic import BaseModel
from typing import Optional


class PredictRequest(BaseModel):
    image_ids: Optional[list[int]] = None
    limit: int = 10