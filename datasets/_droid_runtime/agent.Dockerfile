ARG NODE_IMAGE=node:22.23.5-bookworm-slim
ARG PYTHON_IMAGE=python:3.12-slim
FROM ${NODE_IMAGE} AS node
FROM ${PYTHON_IMAGE}

COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && npm install --global @openai/codex@0.172.0 \
    && npm cache clean --force \
    && test -x /usr/local/bin/codex

ENV ROBOT_TRACE_REQUESTS=1
WORKDIR /app
COPY robot_api.py replay.py .
