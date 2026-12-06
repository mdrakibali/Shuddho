FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
COPY apps/web/package.json apps/web/package.json
COPY apps/api/package.json apps/api/package.json
COPY apps/web-editor/package.json apps/web-editor/package.json
COPY apps/coworker/package.json apps/coworker/package.json
COPY apps/editor/package.json apps/editor/package.json
COPY apps/chrome-extension/package.json apps/chrome-extension/package.json
COPY packages packages
RUN npm ci

FROM deps AS build
COPY apps/web apps/web
COPY tsconfig.base.json ./
ARG NEXT_PUBLIC_API_BASE_URL=http://localhost:4000
ARG NEXT_PUBLIC_WS_URL=ws://localhost:4000/ws/docs
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build --workspace @shuddho/shared && npm run build --workspace @shuddho/web

FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
COPY --from=build /app /app
EXPOSE 3000
CMD ["npm", "run", "start", "--workspace", "@shuddho/web"]
