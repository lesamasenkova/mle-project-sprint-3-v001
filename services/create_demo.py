"""Создаёт учебную модель для проверки сервиса на искусственных данных."""
from pathlib import Path
import joblib
import pandas as pd
from sklearn.linear_model import LinearRegression

area = pd.DataFrame({"total_area": [30., 50., 75., 90.]})
model = LinearRegression().fit(area, area.total_area * 150_000)
path = Path(__file__).resolve().parent / "models" / "demo.joblib"
joblib.dump(model, path)
print(path)
