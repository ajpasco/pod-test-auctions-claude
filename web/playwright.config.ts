import { defineConfig, devices } from '@playwright/test'

// The engine is set here and nowhere else. Local QA and CI both use it.
const browserName = (process.env.PLAYWRIGHT_BROWSER ?? 'chromium') as
  | 'chromium'
  | 'firefox'
  | 'webkit'
const { WEB_PORT, API_PORT, LOCAL_PORT } = process.env
if (!WEB_PORT) throw new Error('Run checks/test, or load checks/env.sh first.')

const inApi = { cwd: '../api', reuseExistingServer: false }

export default defineConfig({
  testDir: 'e2e',
  // The tests share one database and one set of ports. checks/test gives each group of tests
  // (`--shard`) its own of both, and here its own folder, as each run empties its folder first.
  workers: 1,
  outputDir: process.env.PLAYWRIGHT_GROUP
    ? `test-results/group-${process.env.PLAYWRIGHT_GROUP}`
    : 'test-results',
  forbidOnly: process.env.GITHUB_ACTIONS === 'true',
  reporter: 'list',
  use: {
    ...devices['Desktop Chrome'],
    browserName,
    baseURL: `http://localhost:${WEB_PORT}`,
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      ...inApi,
      command: 'uv run python -m local',
      url: `http://127.0.0.1:${LOCAL_PORT}/healthz`,
    },
    {
      ...inApi,
      command: `uv run uvicorn app.main:app --port ${API_PORT}`,
      url: `http://127.0.0.1:${API_PORT}/healthz`,
    },
    {
      command: `npm run start -- --port ${WEB_PORT}`,
      url: `http://localhost:${WEB_PORT}/healthz`,
      reuseExistingServer: false,
    },
  ],
})
