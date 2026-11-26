FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home jarvis
COPY jarvis ./jarvis
COPY web ./web
USER 10001
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python","-m","uvicorn","jarvis.app:app","--host","0.0.0.0","--port","8080","--ws-max-size","16384"]
