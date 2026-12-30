FROM node:24-bookworm-slim AS web
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src ./src
COPY frontend/public ./public
RUN npm run build

FROM python:3.14-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ARENAX_ENV=production ARENAX_STATIC_DIR=/app/web
WORKDIR /app
COPY requirements.txt ./
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt \
    && groupadd --gid 10001 arenax \
    && useradd --uid 10001 --gid arenax --no-create-home arenax \
    && mkdir /app/evidence && chown arenax:arenax /app/evidence
COPY backend/*.py backend/mongo_queries.json ./backend/
COPY database/oracle/queries ./database/oracle/queries
COPY database/migration/migrate.py ./database/migration/migrate.py
COPY scripts/connections.py ./scripts/connections.py
COPY docs/query_catalog.md ./docs/query_catalog.md
COPY --from=web /build/dist /app/web
USER arenax
EXPOSE 10000
CMD ["python", "-m", "backend.cloud_start"]
