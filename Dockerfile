FROM python:3.12-slim

WORKDIR /app

# rozszerzenie SpatiaLite - kolumna geometrii i indeks przestrzenny w bazie SQLite
RUN apt-get update \
    && apt-get install -y --no-install-recommends libsqlite3-mod-spatialite \
    && rm -rf /var/lib/apt/lists/*

# najpierw zależności - Docker zapamięta tę warstwę i nie instaluje ich przy każdej zmianie kodu
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY src/ src/
COPY data/ladowarki.csv data/

ENV API_HOST=0.0.0.0 \
    API_PORT=5000 \
    API_DEBUG=0 \
    PYTHONUNBUFFERED=1

EXPOSE 5000

# przy starcie budujemy bazę z danych w data/ (prawdziwych, jeśli są w wolumenie) i uruchamiamy API
CMD ["sh", "-c", "python main.py baza && python main.py api"]
