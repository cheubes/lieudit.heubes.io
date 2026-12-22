import { defineConfig, devices } from '@playwright/test';

// Away from 4321 and the ports Astro moves to when it is taken, so a dev server can keep running.
const BASE_URL = 'http://localhost:4421';

/** The coverage scenarios (AC-SITE-29) run on their own builds, from `e2e/coverage-variants.ts`. */
export const COVERAGE_VARIANTS = {
  'one-district': 'http://localhost:4422',
  'all-districts': 'http://localhost:4423',
};

export default defineConfig({
  testDir: 'e2e',
  testMatch: '*.e2e.ts',
  forbidOnly: Boolean(process.env.CI),
  use: {
    baseURL: BASE_URL,
    // No test reaches the network beyond the site: other hosts are answered by page.route or fail.
    launchOptions: { args: ['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost'] },
    // page.route does not see the requests of a service worker: only the scenarios about it allow one.
    serviceWorkers: 'block',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] }, grepInvert: /@mobile/ },
    // Touch screen and phone screen, for the scenarios where a phone differs (ADR-0066).
    { name: 'mobile', use: { ...devices['Pixel 7'] }, grep: /@mobile/ },
  ],
  webServer: [
    {
      // Without --ignore-lock, Astro moves the server to the background when an AI agent runs it.
      command: `npm run preview -- --port ${new URL(BASE_URL).port} --ignore-lock`,
      url: BASE_URL,
      reuseExistingServer: false,
    },
    ...Object.entries(COVERAGE_VARIANTS).map(([variant, url]) => ({
      command: `node e2e/coverage-variants.ts ${variant} && npx astro build && npx astro preview --port ${new URL(url).port} --ignore-lock`,
      env: {
        LIEUDIT_DATA_DIR: `e2e/.variants/${variant}/published`,
        LIEUDIT_OUT_DIR: `e2e/.variants/${variant}/dist`,
      },
      url,
      timeout: 120_000,
      reuseExistingServer: false,
    })),
  ],
});
