FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY code ./code
COPY models ./models
COPY results ./results
# The dataset is not baked into the image: mount it at /app/data/raw (the planning desk loads the demo list from it).
EXPOSE 8502
CMD ["python", "-m", "waitress", "--host=0.0.0.0", "--port=8502", "--chdir=code/postacute", "app:app"]
