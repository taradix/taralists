FROM maxking/mailman-core:0.5@sha256:cb8e412bb18d74480f996da68f46e92473b6103995e71bc5aeba139b255cc3d2
# Links the ghcr package to the repository.
LABEL org.opencontainers.image.source=https://github.com/taradix/taralists

RUN apk upgrade --no-cache

COPY mailman-provision.sh /usr/local/bin/
COPY postmap /usr/sbin/

RUN sed -i \
        -e 's|psql -P pager=off $DATABASE_URL -c .\\l.|pg_isready -d $DATABASE_URL|' \
        -e 's|/opt/mailman/mailman-extra.cfg|/etc/mailman/mailman-extra.cfg|g' \
        -e 's|exec \$@|/usr/local/bin/mailman-provision.sh\nexec $@|' \
        /usr/local/bin/docker-entrypoint.sh
