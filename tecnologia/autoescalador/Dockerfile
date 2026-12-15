# Autoescalador de la API (incremento 006, DV-12): CLI de Docker con el plugin compose + Python.
# Versión de la CLI fijada (A2 de tasks.md): la imagen no cambia entre despliegues.
FROM docker:27.5.1-cli

RUN apk add --no-cache python3 tzdata \
    && addgroup -S autoescalador && adduser -S -G autoescalador autoescalador \
    && mkdir -p /var/log/autoescalador && chmod 1777 /var/log/autoescalador

WORKDIR /app
COPY autoescalador ./autoescalador

USER autoescalador
ENV PYTHONUNBUFFERED=1 HOME=/tmp
ENTRYPOINT ["python3", "-m", "autoescalador"]
