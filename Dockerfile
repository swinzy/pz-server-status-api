FROM docker.io/library/python:3.14-alpine
COPY api/reader.py api/server.py /app/api/
COPY web /app/web
USER 65534:65534
EXPOSE 8080
CMD ["python3", "-B", "/app/api/server.py", "/config/config.json"]
