ARG PYTHON_IMAGE=python:3.12-slim
FROM ${PYTHON_IMAGE} AS runtime

RUN apt-get update \
    && apt-get install --no-install-recommends -y libosmesa6 libgl1 libglfw3 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

FROM ${PYTHON_IMAGE} AS dependencies
RUN apt-get update \
    && apt-get install --no-install-recommends -y gcc libc6-dev linux-libc-dev \
    && rm -rf /var/lib/apt/lists/*
RUN python -m venv /opt/venv
RUN --mount=type=cache,target=/root/.cache/pip /opt/venv/bin/pip install --prefer-binary \
    fastapi==0.115.12 uvicorn==0.34.2 robosuite==1.5.2 mujoco==3.3.7 \
    numpy==1.26.4 scipy==1.17.1 Pillow==13.0.0

FROM runtime
COPY --from=dependencies /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" MUJOCO_GL=osmesa NUMBA_DISABLE_JIT=1 OPENBLAS_NUM_THREADS=1 \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /server
COPY --from=project_simulation /droid_*.py ./simulation/
COPY --from=project_simulation /trajectory.py ./simulation/
COPY --from=project_evaluation /droid_*.py ./evaluation/
COPY --from=project_models / ./model/droid/
COPY server.py .
RUN install -d -m 0700 -o 10001 -g 10001 /state
USER 10001:10001
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
