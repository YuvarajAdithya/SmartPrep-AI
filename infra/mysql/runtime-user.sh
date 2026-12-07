# Sourced by the upstream MySQL entrypoint during empty-volume bootstrap.
(
    set -e
    [[ "$MYSQL_DATABASE" =~ ^[A-Za-z0-9_]+$ ]]
    [[ "$MYSQL_APP_PASSWORD" =~ ^[A-Za-z0-9_-]{32,}$ ]]
    docker_process_sql <<SQL
CREATE USER 'smartprep_runtime'@'%' IDENTIFIED BY '${MYSQL_APP_PASSWORD}';
GRANT SELECT, INSERT, UPDATE, DELETE ON \`${MYSQL_DATABASE}\`.* TO 'smartprep_runtime'@'%';
SQL
)
