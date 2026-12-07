# Starter Dockerfile (intentionally unoptimized — fix for Boss Stage 5!)
FROM python:latest
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
