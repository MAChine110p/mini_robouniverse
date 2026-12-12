ARG PYTHON_IMAGE=python:3.12-slim
FROM ${PYTHON_IMAGE} AS runtime

RUN apt-get update \
    && apt-get install --no-install-recommends -y libosmesa6 libgl1 libglfw3 \
    && rm -rf /var/lib/apt/lists/*

FROM runtime AS dependencies
RUN apt-get -o Acquire::http::Timeout=25 -o Acquire::Retries=3 update \
    && apt-get -o Acquire::http::Timeout=25 -o Acquire::Retries=3 \
        install --no-install-recommends -y gcc libc6-dev linux-libc-dev \
    && rm -rf /var/lib/apt/lists/*
RUN python -m venv /opt/venv
COPY requirements.txt /tmp/requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    /opt/venv/bin/pip install --prefer-binary -r /tmp/requirements.txt

FROM runtime
RUN apt-get update \
    && apt-get install --no-install-recommends -y libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=dependencies /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    MUJOCO_GL=osmesa \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NUMBA_DISABLE_JIT=1 \
    OPENBLAS_NUM_THREADS=1
WORKDIR /server
COPY --from=project_simulation /environment.py ./simulation/environment.py
COPY --from=project_simulation /panda_server.py ./simulation/panda_server.py
COPY --from=project_simulation /trajectory.py ./simulation/
COPY --from=project_evaluation /panda_placement.py ./evaluation/panda_placement.py
COPY app.py ./
RUN install -d -m 0700 -o 10001 -g 10001 /state

USER 10001:10001
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
