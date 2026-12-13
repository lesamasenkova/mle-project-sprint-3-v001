from contextlib import asynccontextmanager
from pathlib import Path
import math
import os

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from prometheus_client import Counter, Histogram
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, ConfigDict, Field, model_validator

EXAMPLE = {"user_id": "student-1", "floor": 4, "rooms": 2, "total_area": 54,
           "kitchen_area": 9, "living_area": 31, "build_year": 2005,
           "latitude": 55.75, "longitude": 37.62, "ceiling_height": 2.7,
           "flats_count": 100, "floors_total": 12, "building_type_int": 2,
           "studio": False, "is_apartment": False, "has_elevator": True}

class FlatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False,
                              json_schema_extra={"example": EXAMPLE})
    user_id: str = Field(min_length=1)
    floor: int
    rooms: int = Field(ge=0)
    total_area: float = Field(gt=0)
    kitchen_area: float = Field(ge=0)
    living_area: float = Field(ge=0)
    build_year: int = Field(gt=0)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    ceiling_height: float = Field(gt=0)
    flats_count: int = Field(ge=0)
    floors_total: int = Field(gt=0)
    building_type_int: int
    studio: bool
    is_apartment: bool
    has_elevator: bool

    @model_validator(mode="after")
    def validate_flat(self):
        if self.floor > self.floors_total:
            raise ValueError("Этаж квартиры выше этажности дома")
        if max(self.kitchen_area, self.living_area) > self.total_area:
            raise ValueError("Площадь комнаты или кухни больше общей площади")
        return self

class PredictionHandler:
    def __init__(self, model_path):
        self.model = joblib.load(model_path)
        self.columns = list(self.model.feature_names_in_)
        missing = set(self.columns) - (set(FlatRequest.model_fields) - {"user_id"})
        if missing:
            raise ValueError(f"Модели нужны дополнительные входные поля: {sorted(missing)}")

    def predict(self, request: FlatRequest):
        frame = pd.DataFrame([request.model_dump()], columns=self.columns)
        price = float(self.model.predict(frame)[0])
        if not math.isfinite(price):
            raise HTTPException(500, "Модель вернула неконечное значение")
        return price

@asynccontextmanager
async def lifespan(app):
    app.state.handler = PredictionHandler(os.getenv("MODEL_PATH", "models/final.joblib"))
    yield

app = FastAPI(title="Оценка стоимости квартиры", lifespan=lifespan)
requests_ok = Counter("housing_predictions", "Успешные прогнозы")
prices = Histogram("housing_price_rubles", "Распределение прогнозов, руб.",
                   buckets=(1e6, 3e6, 5e6, 8e6, 12e6, 20e6, 40e6, 80e6))
Instrumentator(excluded_handlers=["/metrics"]).instrument(app).expose(app)

@app.post("/predict")
def predict(request: FlatRequest):
    price = app.state.handler.predict(request)
    prices.observe(price)
    requests_ok.inc()
    return {"user_id": request.user_id, "prediction": price}
