FROM python:3.11-alpine

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5001

WORKDIR /app

RUN apk add --no-cache ca-certificates libstdc++ libltdl krb5-libs

COPY services/budget/requirements.txt .

RUN pip install --no-cache-dir --only-binary=pymssql -r requirements.txt

RUN addgroup -S appgroup && adduser -S appuser -G appgroup

COPY services/budget/app.py services/budget/budget_domain.py services/budget/database.py services/budget/llm_analyzer.py services/budget/openapi.yaml services/budget/validation.py ./
COPY services/budget/migrations/ ./migrations/
COPY db/start_service.py db/migrate.py db/sql_connection.py db/azure_driver.py db/freetds.conf ./db/

USER appuser

EXPOSE 5001

CMD ["sh", "-c", "exec python db/start_service.py gunicorn --bind 0.0.0.0:${PORT} --workers 2 --threads 2 --timeout 30 --access-logfile - --error-logfile - app:app"]
