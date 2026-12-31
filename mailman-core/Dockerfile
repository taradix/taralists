FROM maxking/mailman-core:rolling@sha256:5928461297a75ea07a280d8a34d0bb4f32d35b275a6b9cec7896734c7a549ec1
# Links the ghcr package to the repository.
LABEL org.opencontainers.image.source=https://github.com/taradix/taralists

RUN apk upgrade --no-cache \
    && pip install --no-cache-dir --break-system-packages 'certifi>=2026.10.18' 'dnspython>=2.9.2' \
    && pip uninstall -y --break-system-packages pip

COPY mailman-provision.sh /usr/local/bin/
COPY postmap /usr/sbin/

RUN sed -i \
        -e 's|psql -P pager=off $DATABASE_URL -c .\\l.|pg_isready -d $DATABASE_URL|' \
        -e 's|/opt/mailman/mailman-extra.cfg|/etc/mailman/mailman-extra.cfg|g' \
        -e 's|exec \$@|/usr/local/bin/mailman-provision.sh\nexec $@|' \
        /usr/local/bin/docker-entrypoint.sh
