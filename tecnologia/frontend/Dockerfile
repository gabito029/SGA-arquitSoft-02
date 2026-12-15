# Interfaz web del SGA: build con Vite y servida por Nginx (ADR-012, C4 nivel 2).
# El contexto de build es tecnologia/ (ver docker-compose.yml), para incluir nginx/.
# Desde 003: HTTPS en 443 (DT-02) y cabeceras de caché listas para una CDN.

FROM node:20-alpine AS build
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Versión fijada (006): 1.28 trae "resolve" en upstream (desde 1.27.3), que usa nginx/.
FROM nginx:1.28-alpine
# openssl genera el certificado autofirmado si no se monta uno (40-certificado-sga.sh).
RUN apk add --no-cache openssl && rm -f /etc/nginx/conf.d/default.conf
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY nginx/rutas.conf nginx/seguridad.conf /etc/nginx/sga/
COPY nginx/40-certificado-sga.sh /docker-entrypoint.d/40-certificado-sga.sh
RUN sed -i 's/\r$//' /docker-entrypoint.d/40-certificado-sga.sh /etc/nginx/sga/*.conf \
        /etc/nginx/templates/default.conf.template \
    && chmod +x /docker-entrypoint.d/40-certificado-sga.sh
COPY --from=build /app/dist /usr/share/nginx/html
# no: el puerto 80 sirve la aplicación (solo en el entorno local, DT-02); si: redirige a HTTPS.
ENV REDIRIGIR_HTTPS=no
EXPOSE 80 443
