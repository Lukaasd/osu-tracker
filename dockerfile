FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY database.py osu_client.py load_scores.py run_tracked.py ./

CMD ["python", "run_tracked.py"]