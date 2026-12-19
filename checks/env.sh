#!/usr/bin/env bash
# Made-up settings for the check scripts and for local work. None is a secret, and no process
# started by docs/deploy.md reads this file. It replaces whatever the shell already had, so the
# checks, which empty their database, can never reach a real one.

export APP_ENV=local

# Ports: the front end, the API and the local stand-ins. Tests use the next seven.
export WEB_PORT=${POD_PORT:-3100}
export API_PORT=$((WEB_PORT + 1))
export LOCAL_PORT=$((WEB_PORT + 2))
export LOCAL_SERVICES_URL=http://127.0.0.1:$LOCAL_PORT

export APP_HOST=localhost:$WEB_PORT
export API_HOST=localhost:$API_PORT
export API_INTERNAL_URL=http://127.0.0.1:$API_PORT
export RELEASE_COMMIT=made-up-commit
export DATABASE_URL=postgresql://lotline:lotline@127.0.0.1:54329/${POD_DATABASE:-lotline_test}

# 32 zero bytes and a repeated word: the right shape, and plainly not secret.
export SEAL_KEY=AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=
export CSRF_SECRET=made-up-made-up-made-up-made-up-made-up

export MAIL_FROM=lotline@example.com
export SUPPORT_EMAIL=support@example.com
export ADMIN_EMAIL=admin@example.com
export POSTMARK_API_TOKEN=made-up-postmark

export STRIPE_SECRET_KEY=made-up-stripe
export STRIPE_WEBHOOK_SECRET=made-up-webhook

export R2_ACCOUNT_ID=made-up-account
export R2_ACCESS_KEY_ID=made-up-access
export R2_SECRET_ACCESS_KEY=made-up-storage
export R2_BUCKET=made-up-private
export R2_PUBLIC_BUCKET=made-up-public
export R2_PUBLIC_BASE_URL=$LOCAL_SERVICES_URL/photos

export SENTRY_DSN_API=http://api@127.0.0.1:$LOCAL_PORT/sentry/1
export SENTRY_DSN_WEB=http://web@127.0.0.1:$LOCAL_PORT/sentry/2

export FINGERPRINT_REPO=example/made-up-fingerprints
export FINGERPRINT_REPO_TOKEN=made-up-github

export NEXT_TELEMETRY_DISABLED=1
# Sentry's package otherwise prints advice for coding agents among the JSON log lines.
export SENTRY_AGENT_HINTS=0
