const { test, expect } = require('@playwright/test');

const PASSWORDS = { admin: process.env.ADMIN_PASSWORD, user: process.env.STAFF_PASSWORD };

async function login(page, username) {
  await page.goto('/login');
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Password').fill(PASSWORDS[username]);
  await page.getByRole('button', { name: 'Login' }).click();
  await expect(page.getByRole('button', { name: 'Logout' })).toBeVisible();
}

const openOrders = async (page) => {
  await page.getByRole('link', { name: 'Order' }).click();
  await expect(page.getByRole('row').nth(1)).toContainText('107020-1');
};
const search = (page) => page.getByPlaceholder('Search by Order ID');

test('wrong password shows an error', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Username').fill('nobody');
  await page.getByLabel('Password').fill('wrong');
  await page.getByRole('button', { name: 'Login' }).click();
  await expect(page.getByText('Invalid credentials')).toBeVisible();
});

test('scripts cannot read the session token', async ({ page }) => {
  await login(page, 'user');
  const readable = await page.evaluate(() => JSON.stringify({ ...localStorage, ...sessionStorage }) + document.cookie);
  expect(readable).not.toMatch(/eyJ/); // every JWT starts with eyJ
});

test('reloading keeps the user on the same page', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await page.reload();
  await expect(page.getByRole('row').nth(1)).toContainText('107020-1');
  expect(new URL(page.url()).pathname).toBe('/orders');
});

test('an expired session leads back to the login page', async ({ page, context }) => {
  await login(page, 'user');
  await openOrders(page);
  await context.clearCookies();
  await page.evaluate(() => localStorage.clear());
  await search(page).fill('107020');
  await expect(page).toHaveURL(/\/login$/);
});

test('logout ends the session', async ({ page }) => {
  await login(page, 'user');
  await page.getByRole('button', { name: 'Logout' }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto('/orders');
  await expect(page).toHaveURL(/\/login$/);
});

test('sale dates do not shift in time zones behind UTC', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await expect(page.getByRole('row').nth(1)).toContainText('1/2/2023');
});

test('searching from a later page starts at page 1 again', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await page.getByRole('button', { name: '5', exact: true }).click();
  await expect(page.getByText('Showing 41 to 50')).toBeVisible();
  await search(page).fill('107020-12');
  await expect(page.getByRole('cell', { name: '107020-12', exact: true })).toBeVisible();
});

test('a slow old response does not replace newer results', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await page.route(/search=107020(&|$)/, async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 1000));
    await route.continue().catch(() => {});
  });
  const slow = page.waitForRequest(/search=107020(&|$)/);
  await search(page).fill('107020');
  await slow;
  await search(page).fill('107020-12');
  await expect(page.getByText('Showing 1 to 1 of 1 results')).toBeVisible();
  await page.waitForTimeout(1500);
  await expect(page.getByText('Showing 1 to 1 of 1 results')).toBeVisible();
});

test('the error message goes away once a request succeeds', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await page.route(/search=fail/, (route) => route.fulfill({ status: 500, json: { message: 'Internal server error' } }));
  await search(page).fill('fail');
  await expect(page.getByText(/Failed to fetch orders/)).toBeVisible();
  await search(page).fill('107020');
  await expect(page.getByRole('row').nth(1)).toContainText('107020-1');
  await expect(page.getByText(/Failed to fetch orders/)).toBeHidden();
});

test('search by author, by date, and clear the filters', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await page.getByRole('button', { name: 'Order ID', exact: true }).first().click();
  await page.getByRole('button', { name: 'Author Name' }).click();
  await page.getByPlaceholder('Search by Author Name').fill('wolff');
  await expect(page.getByText('Author Name: wolff')).toBeVisible();
  await expect(page.getByText(/of 6825 results/)).toBeHidden();
  await page.getByRole('button', { name: 'All Dates' }).click();
  await page.locator('input[type=date]').fill('2023-01-31');
  await page.getByRole('button', { name: 'Apply Filter' }).click();
  await expect(page.getByText('Date: 1/31/2023')).toBeVisible();
  await expect(page.getByRole('row').nth(1)).toContainText('1/31/2023');
  await page.getByRole('button', { name: 'Clear All' }).click();
  await expect(page.getByText(/of 6825 results/)).toBeVisible();
});

test('staff can view an order but not edit it', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await page.getByRole('link', { name: 'View' }).first().click();
  await expect(page.getByText('Total Order Price:')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Save Changes' })).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Remove' })).toHaveCount(0);
});

test('admin can change a quantity and it is saved', async ({ page }) => {
  const total = page.getByText('Total Order Price:').locator('..');
  await login(page, 'admin');
  for (const [button, before, after] of [['+', '$5.99', '$11.98'], ['-', '$11.98', '$5.99']]) {
    await openOrders(page);
    await page.getByRole('link', { name: 'View' }).first().click();
    await expect(total).toContainText(before);
    await page.getByRole('button', { name: button, exact: true }).click();
    await page.getByRole('button', { name: 'Save Changes' }).click();
    await expect(page).toHaveURL(/\/orders$/);
    await expect(page.getByRole('row').nth(1)).toContainText(after);
  }
});

test('an order that fails to load cannot be saved (that used to delete it)', async ({ page }) => {
  await login(page, 'admin');
  await openOrders(page);
  await page.route(/orders\/107020-1$/, (route) => route.abort());
  await page.getByRole('link', { name: 'View' }).first().click();
  await expect(page.getByText('Failed to fetch order details')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Save Changes' })).toHaveCount(0);
});
