# ---- Build stage: compile TypeScript + Vite static bundle ----
FROM node:22-alpine AS builder

WORKDIR /app

# Default to relative /api path so one immutable image works across dev/staging/prod
ARG VITE_API_URL=/api
ENV VITE_API_URL=$VITE_API_URL

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# ---- Runtime stage: unprivileged Nginx serving static SPA + /api reverse proxy ----
FROM nginxinc/nginx-unprivileged:1.27-alpine AS runtime

ENV BACKEND_URL=http://backend:8000 \
    NGINX_ENVSUBST_FILTER=^BACKEND_URL$

COPY --chown=101:101 nginx.conf /etc/nginx/templates/default.conf.template
COPY --from=builder --chown=101:101 /app/dist /usr/share/nginx/html

USER 101:101

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -qO- http://127.0.0.1:8080/nginx-health || exit 1

CMD ["nginx", "-g", "daemon off;"]
