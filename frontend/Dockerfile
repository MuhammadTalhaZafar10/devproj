# Frontend image: build the Angular app, then serve the static files with nginx on port 80.
# Build context is ./frontend (see compose.yaml).
FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npx ng build --configuration production

FROM nginx:1.27-alpine
LABEL org.opencontainers.image.title="bdg2-frontend" \
      org.opencontainers.image.description="Angular single-page app served by nginx, proxying /api to the PHP API"
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html
EXPOSE 80
# busybox wget ships with the Alpine nginx image; 127.0.0.1 because nginx listens on IPv4 only.
HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1
