FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Pick up OS security fixes published since the base image was built.
RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
# pip is not needed at runtime, and the setuptools copy it bundles is flagged by
# image scanners, so remove it once the dependencies are installed.
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y pip

COPY manage.py .
COPY statusboard statusboard
COPY checks checks

RUN useradd --create-home --uid 10001 app \
    && mkdir /data \
    && chown app:app /data
USER app

ENV DB_NAME=/data/db.sqlite3
EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn statusboard.wsgi --bind 0.0.0.0:8000"]
