FROM python:3.12-slim
WORKDIR /app

COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt

COPY pipeline ./pipeline
COPY scripts ./scripts
COPY ui ./ui
COPY data ./data
COPY assets ./assets
COPY out/video ./out/video
COPY logs/video-check ./logs/video-check

# dist/ dibangun di dalam image supaya isinya selalu sesuai sumber.
RUN python3 pipeline/build/build_site.py

EXPOSE 8080
CMD ["python3", "scripts/serve_ui.py", "--dir", "dist", "--port", "8080"]
