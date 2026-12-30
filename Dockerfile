FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir -r requirements.txt && useradd -m analyst && chown analyst /app
COPY modeling.py settings.py parameters.py provider.py app.py agent.py analytics_engine.py ./
COPY data/hillstrom.csv.gz data/hillstrom.csv.gz
COPY benchmark.json ./
COPY web/ web/
USER analyst
EXPOSE 8767
CMD ["python","-m","uvicorn","app:api","--host","0.0.0.0","--port","8767"]
