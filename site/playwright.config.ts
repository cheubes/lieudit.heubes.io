import { defineConfig, devices } from '@playwright/test';

const BASE_URL = 'http://localhost:4321';

export default defineConfig({
  testDir: 'e2e',
  testMatch: '*.e2e.ts',
  forbidOnly: Boolean(process.env.CI),
  use: { baseURL: BASE_URL },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: {
    // Without --ignore-lock, Astro moves the server to the background when an AI agent runs it.
    command: 'npm run preview -- --ignore-lock',
    url: BASE_URL,
    reuseExistingServer: false,
  },
});
