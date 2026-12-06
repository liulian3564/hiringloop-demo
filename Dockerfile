FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=10000
WORKDIR /app
COPY requirements-live.txt requirements-deploy.txt cosens_sdk-0.11.1-py3-none-any.whl ./
RUN pip install --no-cache-dir -r requirements-deploy.txt
RUN useradd --create-home --uid 10001 hiringloop
COPY app.py server.py cosens_live.py data.py engine.py index.html ./
USER hiringloop
EXPOSE 10000
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 4 --timeout 180 --graceful-timeout 30 --error-logfile - server:application"]
