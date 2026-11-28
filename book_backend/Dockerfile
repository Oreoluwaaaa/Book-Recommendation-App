FROM python:3.12-slim
ARG SOURCE_SHA=local
LABEL org.opencontainers.image.revision=$SOURCE_SHA
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080 OMP_NUM_THREADS=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.5.1 && \
    pip install --no-cache-dir -r requirements.txt
COPY catalog.py .
RUN python -c "from catalog import load_encoder; load_encoder().save('/opt/bookrec-model')"
ENV BOOKREC_MODEL_DIR=/opt/bookrec-model HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
COPY . .
RUN python smoke_test.py
EXPOSE 8080
CMD ["sh", "-c", "exec gunicorn --workers 1 --threads 1 --timeout 120 --bind 0.0.0.0:${PORT:-8080} app:app"]
