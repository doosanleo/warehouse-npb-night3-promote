FROM postgres:18.6@sha256:e3d24f6906d0760bf4da0dae872415391ededefad23fd471c47dc53b0ddf3c42
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY promote_night3.py /app/promote_night3.py
COPY plan_night3.json /app/plan_night3.json
COPY run_night3_promote.sh /app/run_night3_promote.sh
COPY run_night3_promote_gated.sh /app/run_night3_promote_gated.sh
CMD ["sleep", "infinity"]
