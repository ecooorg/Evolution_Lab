FROM node:22-bookworm-slim AS node_runtime
FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_BREAK_SYSTEM_PACKAGES=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY --from=node_runtime /usr/local/ /usr/local/

WORKDIR /opt/aether
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts
COPY aether/requirements.lock /tmp/aether-requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/aether-requirements.txt pytest==9.0.2

ENV PATH="/opt/aether/node_modules/.bin:${PATH}" \
    NODE_PATH="/opt/aether/node_modules" \
    HOME="/tmp/aether-home"
