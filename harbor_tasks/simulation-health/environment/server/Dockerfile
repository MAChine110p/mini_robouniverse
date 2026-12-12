ARG PYTHON_IMAGE=python:3.12-slim
FROM ${PYTHON_IMAGE}

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /server
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY simulation_health.py .

USER 10001:10001
CMD ["uvicorn", "simulation_health:app", "--host", "0.0.0.0", "--port", "8000"]
