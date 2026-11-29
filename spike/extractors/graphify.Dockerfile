FROM python:3.12-slim-bookworm
ARG GRAPHIFY_VERSION=0.9.109
RUN pip install --no-cache-dir graphifyy==${GRAPHIFY_VERSION}
ENV GRAPHIFY_QUERY_LOG_DISABLE=1 DO_NOT_TRACK=1
RUN useradd -m extractor
COPY entrypoint-graphify.sh /usr/local/bin/extract
USER extractor
ENTRYPOINT ["/usr/local/bin/extract"]
