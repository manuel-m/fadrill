FROM mcr.microsoft.com/playwright:v1.58.2-noble

WORKDIR /e2e

# Install uv + Python for MongoDB seeding
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Install pnpm
RUN corepack enable && corepack prepare pnpm@latest --activate

# Copy package files and install deps (browsers already in base image)
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

# Copy test code
COPY . .

CMD ["pnpm", "test"]
