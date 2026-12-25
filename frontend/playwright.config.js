const { defineConfig } = require('@playwright/test');

// Needs a database prepared with init_db.py, import_data.py and seed_users.py,
// and ADMIN_PASSWORD / STAFF_PASSWORD in the environment.
module.exports = defineConfig({
  testDir: './e2e',
  workers: 1, // the tests share one database
  forbidOnly: !!process.env.CI,
  use: { baseURL: process.env.BASE_URL || 'http://localhost:3000', timezoneId: 'America/New_York', locale: 'en-US' },
  webServer: process.env.BASE_URL ? undefined : [
    {
      command: `${process.env.PYTHON || 'python'} app.py`,
      cwd: '../backend',
      url: 'http://127.0.0.1:5000/api/v1/test',
      reuseExistingServer: !process.env.CI,
    },
    { command: 'npx webpack serve --no-open', url: 'http://localhost:3000', reuseExistingServer: !process.env.CI },
  ],
});
