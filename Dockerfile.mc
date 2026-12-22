FROM alpine:3.20

RUN apk add --no-cache ca-certificates

COPY mc.linux-amd64.RELEASE.2025-08-13T08-35-41Z /usr/local/bin/mc

RUN chmod +x /usr/local/bin/mc

ENTRYPOINT ["mc"]
