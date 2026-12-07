FROM mysql:8.4@sha256:8c233bad33d520a7aae1c1e619c3a9775f4a1ba2d463d692fada04ec7f40be00
# The application uses SQL clients, not MySQL Shell's bundled Python runtime.
# Run as the database account from startup, so gosu is unnecessary as well.
RUN rpm -e mysql-shell \
    && rm /usr/local/bin/gosu \
    && rm -rf /usr/lib/mysqlsh \
    && microdnf update -y sqlite-libs \
    && microdnf clean all
COPY --chmod=644 runtime-user.sh /docker-entrypoint-initdb.d/20-runtime-user.sh
USER 999:999
