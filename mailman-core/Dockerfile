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
        -e 's|^if \[\[ ! -v MAILMAN_REST_PASSWORD \]\]; then$|if [[ -z ${MAILMAN_REST_PASSWORD-} ]]; then|' \
        -e "s|export MAILMAN_REST_PASSWORD='restpass'|: \"\${MAILMAN_REST_PASSWORD:?}\"|" \
        -e 's|^exec su-exec mailman "\$@"$|/usr/local/bin/mailman-provision.sh\n&|' \
        /usr/local/bin/docker-entrypoint.sh \
    && grep -qx 'if \[\[ -z ${MAILMAN_REST_PASSWORD-} \]\]; then' /usr/local/bin/docker-entrypoint.sh \
    && grep -q 'MAILMAN_REST_PASSWORD:?' /usr/local/bin/docker-entrypoint.sh \
    && grep -qx /usr/local/bin/mailman-provision.sh /usr/local/bin/docker-entrypoint.sh
