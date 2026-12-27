FROM python:3.12-slim
WORKDIR /app
COPY infra/requirements.txt .
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt
COPY src src
COPY reports reports
ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER nobody
ENTRYPOINT ["python"]
CMD ["-m", "disruption_replay.web"]
