FROM python:3.13-alpine@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apk upgrade --no-cache
WORKDIR /app
COPY requirements.lock pyproject.toml ./
RUN pip install -r requirements.lock
COPY smartprep ./smartprep
COPY migrations ./migrations
COPY alembic.ini ./
RUN pip install --no-deps . && addgroup -g 10001 appuser && adduser -D -u 10001 -G appuser appuser
USER 10001:10001
EXPOSE 5000
CMD ["waitress-serve", "--listen=0.0.0.0:5000", "--threads=4", "--call", "smartprep:create_app"]

FROM base AS checks
USER root
COPY requirements-dev.lock ./
RUN pip install -r requirements-dev.lock
COPY tests ./tests
USER 10001:10001
ENV PYTEST_ADDOPTS="-p no:cacheprovider --basetemp=/tmp/pytest"
CMD ["python", "-m", "pytest", "-m", "integration", "-v"]

FROM base AS runtime
# Installer vendored libraries are unnecessary in the immutable runtime image.
# Keep pip only in the separate checks target used to install test tools.
USER root
RUN python -m pip uninstall -y pip
USER 10001:10001
