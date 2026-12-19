import { defineConfig, globalIgnores } from 'eslint/config'
import nextVitals from 'eslint-config-next/core-web-vitals'
import nextTypeScript from 'eslint-config-next/typescript'

export default defineConfig([
  ...nextVitals,
  ...nextTypeScript,
  // Photos are the resized copies the API names, so next/image is not used (rules/nextjs.md, 15).
  { rules: { '@next/next/no-img-element': 'off' } },
  globalIgnores(['**/.next/**', '**/next-env.d.ts', 'lib/api/generated/**', 'playwright-report/**', 'test-results/**']),
])
