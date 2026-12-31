FROM maxking/mailman-web:rolling@sha256:51e649407244da57e62f04426254f47a7aeeca48c9e176dabd9990c6af34eaa7
# Links the ghcr package to the repository.
LABEL org.opencontainers.image.source=https://github.com/taradix/taralists

RUN apk upgrade --no-cache \
    && pip install --no-cache-dir --break-system-packages 'certifi>=2026.10.18' 'docutils>=0.23.1' \
        'filelock>=4.2.1' 'oauthlib>=4.0.1' 'pyasn1>=0.6.5' \
    && pip uninstall -y --break-system-packages pip

COPY mailman-provision.py /usr/local/bin/
COPY urls_local.py /opt/mailman-web/
COPY templates/ /opt/mailman-web/templates/

RUN sed -i \
        -e 's|psql -P pager=off $DATABASE_URL -c .\\l.|pg_isready -d $DATABASE_URL|' \
        -e 's|/opt/mailman-web-data/settings_local.py|/etc/mailman-web/settings_local.py|g' \
        -e 's|echo "Creating admin user|: "${DJANGO_SUPERUSER_PASSWORD:?}"\n\techo "Creating admin user|' \
        -e 's|exec \$@|[[ -v SERVE_FROM_DOMAIN ]] \&\& /usr/local/bin/mailman-provision.py\nexec $@|' \
        /usr/local/bin/docker-entrypoint.sh \
    && grep -q mailman-provision.py /usr/local/bin/docker-entrypoint.sh
