import type { NextConfig } from 'next'

export default {
  // A browser holding an older release's page reloads instead of failing.
  deploymentId: process.env.RELEASE_COMMIT,
  poweredByHeader: false,
  // `next dev` would otherwise write its own AGENTS.md. Those files belong to the kit.
  agentRules: false,
  experimental: { agentUpgrade: false },
} satisfies NextConfig
