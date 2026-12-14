FROM python:3.12-slim

WORKDIR /app

# Install runtime dependencies only (tanpa marimo/ipykernel agar build cepat)
RUN pip install --no-cache-dir \
    fastapi \
    "uvicorn[standard]" \
    httpx \
    joblib \
    pandas \
    scikit-learn

# Salin source code, model terlatih, dan data menu bersih
COPY src ./src
COPY models ./models
COPY data/processed/menu_clean.csv ./data/processed/menu_clean.csv

# Hugging Face Spaces menjalankan container pada port 7860
EXPOSE 7860

CMD ["uvicorn", "src.server.main:app", "--host", "0.0.0.0", "--port", "7860"]
