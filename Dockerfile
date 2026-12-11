FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --system ctf \
    && useradd --system --gid ctf --home-dir /app --shell /usr/sbin/nologin ctf

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py ./
COPY handout ./handout

RUN chown -R ctf:ctf /app

USER ctf

EXPOSE 8095

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8095/health', timeout=2).status == 200 else 1)"

CMD ["gunicorn", \
     "--bind", "0.0.0.0:8095", \
     "--workers", "1", \
     "--threads", "8", \
     "--worker-class", "gthread", \
     "--worker-tmp-dir", "/tmp", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "app:app"]
