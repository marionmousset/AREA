FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
COPY web/package.json ./web/package.json
COPY mobile/package.json ./mobile/package.json
COPY packages/api-client/package.json ./packages/api-client/package.json
RUN npm ci --workspace=web --include-workspace-root=false
COPY web ./web
COPY packages/api-client ./packages/api-client
WORKDIR /app/web
ARG VITE_API_URL
RUN npm run build            # Vite writes to dist/

# --- Runtime stage: nginx serves the static files ---
FROM nginx:1.28-alpine
COPY web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/web/dist /usr/share/nginx/html
EXPOSE 80