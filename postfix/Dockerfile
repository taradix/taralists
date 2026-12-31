FROM alpine:3.25@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e
# Links the ghcr package to the repository.
LABEL org.opencontainers.image.source=https://github.com/taradix/taralists

RUN apk upgrade --no-cache && apk add --no-cache postfix && newaliases

COPY main.cf /etc/postfix/

COPY docker-entrypoint.sh /
ENTRYPOINT ["/docker-entrypoint.sh"]
