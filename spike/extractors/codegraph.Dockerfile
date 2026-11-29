FROM node:22-bookworm-slim
ARG CODEGRAPH_VERSION=1.6.2
RUN npm install -g @colbymchenry/codegraph@${CODEGRAPH_VERSION} && npm cache clean --force
ENV CODEGRAPH_TELEMETRY=0 DO_NOT_TRACK=1
COPY entrypoint-codegraph.sh /usr/local/bin/extract
USER node
ENTRYPOINT ["/usr/local/bin/extract"]
