FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common common
COPY ws_server ws_server
EXPOSE 9000
CMD ["python", "-m", "ws_server.run_server"]