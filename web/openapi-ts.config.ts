import { defineConfig } from '@hey-api/openapi-ts'

// bin/generate-client sets both, and checks/types uses it to compare.
export default defineConfig({
  input: process.env.OPENAPI_SCHEMA!,
  output: { path: process.env.OPENAPI_CLIENT!, module: { extension: '.ts' } },
  plugins: ['@hey-api/typescript', '@hey-api/sdk', '@hey-api/client-fetch'],
})
