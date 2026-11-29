FROM alpine:3.20
RUN apk add --no-cache git
COPY fetch.sh /usr/local/bin/fetch
ENTRYPOINT ["/usr/local/bin/fetch"]
