FROM python:3.12-slim
WORKDIR /app
COPY src/shardpilot.py /app/shardpilot.py
USER 65534:65534
ENTRYPOINT ["python", "/app/shardpilot.py"]
