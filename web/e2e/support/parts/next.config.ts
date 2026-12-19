import type { NextConfig } from 'next'

// The packages and the shared parts are in web/, above this folder.
const web = new URL('../../../', import.meta.url).pathname

export default {
  turbopack: { root: web },
  outputFileTracingRoot: web,
  agentRules: false,
  experimental: { agentUpgrade: false },
} satisfies NextConfig
