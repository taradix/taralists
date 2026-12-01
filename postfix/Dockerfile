FROM alpine:3.24
# Links the ghcr package to the repository.
LABEL org.opencontainers.image.source=https://github.com/taradix/taralists

RUN apk add --no-cache postfix && newaliases

COPY main.cf /etc/postfix/

COPY docker-entrypoint.sh /
ENTRYPOINT ["/docker-entrypoint.sh"]
