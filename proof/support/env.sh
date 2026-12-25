#!/usr/bin/env bash
# Settings for the proof setup in proof/compose.yaml, and for the proof scripts that reach it from
# this computer. Every value is made up, as in checks/env.sh; none is a secret. The setup runs the
# app in local mode, so the outside services are api/local/'s stand-ins and nothing real is called.
#
# Ports: PROOF_PORT and the next five, or this worktree's POD_PORT+3 to +8, which the app's own
# checks leave free.

proof_port=${PROOF_PORT:-$((${POD_PORT:-3100} + 3))}
export PROOF_WEB_PORT=$proof_port
export PROOF_API_PORT=$((proof_port + 1))
export PROOF_LOCAL_PORT=$((proof_port + 2))
export PROOF_DB_PORT=$((proof_port + 3))
export PROOF_API1_PORT=$((proof_port + 4))
export PROOF_API2_PORT=$((proof_port + 5))
export PROOF_PROJECT=lotline-proof-$proof_port
PROOF_COMMIT=$(git rev-parse --short=12 HEAD 2>/dev/null || printf unknown)
export PROOF_COMMIT

export APP_ENV=local
export APP_HOST=localhost:$PROOF_WEB_PORT
export API_HOST=localhost:$PROOF_API_PORT
export API_INTERNAL_URL=http://127.0.0.1:$PROOF_API_PORT
export LOCAL_SERVICES_URL=http://127.0.0.1:$PROOF_LOCAL_PORT
export DATABASE_URL=postgresql://lotline:lotline@127.0.0.1:$PROOF_DB_PORT/lotline_proof
export RELEASE_COMMIT=$PROOF_COMMIT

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
export R2_PUBLIC_BASE_URL=http://localhost:$PROOF_LOCAL_PORT/photos
export SENTRY_DSN_API=http://api@127.0.0.1:$PROOF_LOCAL_PORT/sentry/1
export SENTRY_DSN_WEB=http://web@localhost:$PROOF_LOCAL_PORT/sentry/2
export FINGERPRINT_REPO=example/made-up-fingerprints
export FINGERPRINT_REPO_TOKEN=made-up-github

export NEXT_TELEMETRY_DISABLED=1
export SENTRY_AGENT_HINTS=0
