# The front end, built with `next build` and run with `next start`, from web/. For the proof setup
# only, not a deploy setting.
FROM node:26-slim
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /lotline/web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
ARG RELEASE_COMMIT=unknown
ENV RELEASE_COMMIT=$RELEASE_COMMIT
RUN node_modules/.bin/next build
CMD ["node_modules/.bin/next", "start", "--hostname", "0.0.0.0", "--port", "3000"]
