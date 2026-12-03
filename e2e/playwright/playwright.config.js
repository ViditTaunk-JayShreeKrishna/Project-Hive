// e2e/playwright/playwright.config.js
//
// This config does not run tests by itself. It is intended to be used by human-run CI pipelines.

// Env variables: 
// - PW_BASE_URL: backend base URL (e.g. http://127.0.0.1:8000)
// - PW_FRONTEND_URL: if you extend to UI
// - PW_TEST_USERNAME, PW_TEST_PASSWORD, PW_TEST_EMAIL: non-sensitive test creds (created by tests where possible)

const { defineConfig } = require('@playwright/test');

module.exports = defineConfig({
  testDir: './specs',
  timeout: 30000,
  expect: { timeout: 10000 },
  use: {
    baseURL: process.env.PW_BASE_URL,
    extraHTTPHeaders: {
      Accept: 'application/json',
    },
  },
  reporter: [['list']],
});
