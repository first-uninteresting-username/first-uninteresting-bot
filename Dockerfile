FROM python:3.14.10-slim
WORKDIR /app
RUN pip install --no-cache-dir uv==0.13.9
COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --no-emit-project -o requirements.txt \
    && pip install --no-cache-dir --require-hashes -r requirements.txt
COPY src ./src
USER nobody
ENV PYTHONUNBUFFERED=1
CMD ["python", "src/main.py"]
