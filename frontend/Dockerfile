FROM node:22.24.0-alpine3.25 AS base

RUN npm install --global pnpm@12.29.0

WORKDIR /app

COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile

COPY LICENSE NOTICE /usr/share/licenses/labvirtual/
COPY --chown=node:node LICENSE NOTICE ./
COPY --chown=node:node frontend/ .
RUN chown -R node:node /app

USER node

FROM base AS dev
CMD ["pnpm", "dev", "--host", "0.0.0.0", "--port", "5173"]

FROM base AS build
RUN pnpm build
CMD ["sh", "-c", "echo 'Build del frontend completado'; ls -la dist"]

FROM mcr.microsoft.com/playwright:v1.49.0 AS e2e

RUN npm install --global pnpm@12.29.0

WORKDIR /app

COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile

COPY LICENSE NOTICE /usr/share/licenses/labvirtual/
COPY LICENSE NOTICE ./
COPY frontend/ .

ENV LABVIRTUAL_E2E_BASE_URL=http://frontend:5173

CMD ["pnpm", "exec", "playwright", "test"]
