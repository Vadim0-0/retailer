FROM oven/bun:1 AS deps

WORKDIR /app

COPY package.json bun.lock ./

RUN bun install --frozen-lockfile


# --- Development ---

FROM deps AS development

COPY . .

EXPOSE 3000

CMD ["bun", "run", "dev", "--host", "0.0.0.0", "--port", "3000"]


# --- Build ---

FROM deps AS build

COPY . .

ARG NUXT_API_PROXY=http://api:8000

ENV NUXT_API_PROXY=$NUXT_API_PROXY
ENV NITRO_PRESET=node-server

RUN bun run build


# --- Production ---

FROM node:22-slim AS production

WORKDIR /app

ENV NODE_ENV=production
ENV HOST=0.0.0.0
ENV PORT=3000

COPY --from=build /app/.output ./.output

EXPOSE 3000

CMD ["node", ".output/server/index.mjs"]