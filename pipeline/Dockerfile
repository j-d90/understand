FROM python:3.12-slim-bookworm
RUN pip install --no-cache-dir graphifyy==0.9.109 pytest==8.3.3
# relate-db is a young project (D14): check the wheel against its published PyPI sha256 before installing.
ARG RELATE_WHEEL=relate_db-1.4.0-cp39-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl
ARG RELATE_SHA256=04e937c7e335286b1c3740c4c4021cf85ec3aa63c156722334b5bd3e9e80e4fe
RUN pip download --no-cache-dir --no-deps --only-binary=:all: -d /tmp/whl relate-db==1.4.0 \
 && echo "$RELATE_SHA256  /tmp/whl/$RELATE_WHEEL" | sha256sum -c - \
 && pip install --no-cache-dir /tmp/whl/$RELATE_WHEEL && rm -rf /tmp/whl
ENV GRAPHIFY_QUERY_LOG_DISABLE=1 RELATE_TELEMETRY=0 DO_NOT_TRACK=1 \
    PYTHONPATH=/app PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1 HOME=/tmp
WORKDIR /app
