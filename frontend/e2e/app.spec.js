const { AxeBuilder } = require('@axe-core/playwright');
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
  await page.getByRole('link', { name: 'Orders', exact: true }).click();
  await expect(page.getByRole('row').nth(1)).toContainText('107020-1');
};
const search = (page) => page.getByRole('searchbox');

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
  await page.getByRole('button', { name: 'Page 5', exact: true }).click();
  await expect(page.getByText('Showing 41 to 50')).toBeVisible();
  await search(page).fill('107020-12');
  await expect(page.getByRole('link', { name: '107020-12', exact: true })).toBeVisible();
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
  await expect(page.getByText('Showing 1 to 1 of 1 orders')).toBeVisible();
  await page.waitForTimeout(1500);
  await expect(page.getByText('Showing 1 to 1 of 1 orders')).toBeVisible();
});

test('the error message goes away once a request succeeds', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await page.route(/search=fail/, (route) => route.fulfill({ status: 500, json: { message: 'Internal server error' } }));
  await search(page).fill('fail');
  await expect(page.getByText(/Failed to load orders/)).toBeVisible();
  await search(page).fill('107020');
  await expect(page.getByRole('row').nth(1)).toContainText('107020-1');
  await expect(page.getByText(/Failed to load orders/)).toBeHidden();
});

test('search by author and by date, then clear the filters', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await page.getByLabel('Search by').selectOption('Author last name');
  await search(page).fill('wolff');
  await expect(page.getByText(/of 6,825 orders/)).toBeHidden();
  await page.getByLabel('From').fill('2023-01-31');
  await page.getByLabel('To', { exact: true }).fill('2023-01-31');
  await expect(page.getByRole('row').nth(1)).toContainText('1/31/2023');
  await page.getByRole('button', { name: 'Clear' }).click();
  await expect(page.getByText(/of 6,825 orders/)).toBeVisible();
});

test('empty result, reversed dates and failed request each say what to do', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await search(page).fill('nothing');
  await expect(page.getByText('No orders found')).toBeVisible();
  await page.getByRole('button', { name: 'Clear filters' }).click();
  await expect(page.getByText(/of 6,825 orders/)).toBeVisible();

  await page.getByLabel('From').fill('2023-02-02');
  await page.getByLabel('To', { exact: true }).fill('2023-02-01');
  await expect(page.getByRole('alert')).toContainText('after');
  await page.getByRole('button', { name: 'Clear' }).click();
  await expect(page.getByText(/of 6,825 orders/)).toBeVisible();

  await page.route(/orders\/search/, (route) => route.abort());
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page.getByRole('alert')).toContainText('Network error');
  await page.unroute(/orders\/search/);
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(page.getByText('Showing 11 to 20')).toBeVisible();
});

test('staff can view an order but not edit it', async ({ page }) => {
  await login(page, 'user');
  await openOrders(page);
  await page.getByRole('link', { name: '107020-1', exact: true }).click();
  await expect(page.getByText('Total', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Save changes' })).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Remove' })).toHaveCount(0);
});

test('admin can change a quantity and it is saved', async ({ page }) => {
  const total = page.getByText('Total', { exact: true }).locator('..');
  await login(page, 'admin');
  for (const [button, before, after] of [['One more of', '$5.99', '$11.98'], ['One less of', '$11.98', '$5.99']]) {
    await openOrders(page);
    await page.getByRole('link', { name: '107020-1', exact: true }).click();
    await expect(total).toContainText(before);
    await page.getByRole('button', { name: button }).click();
    await page.getByRole('button', { name: 'Save changes' }).click();
    await expect(page.getByText('Order 107020-1 was saved.')).toBeVisible();
    await expect(page.getByRole('row').nth(1)).toContainText(after);
  }
});

test('an order that fails to load cannot be saved (that used to delete it)', async ({ page }) => {
  await login(page, 'admin');
  await openOrders(page);
  await page.route(/orders\/107020-1$/, (route) => route.abort());
  await page.getByRole('link', { name: '107020-1', exact: true }).click();
  await expect(page.getByText('Failed to load the order.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Save changes' })).toHaveCount(0);
});

test('an item can be removed with the keyboard, and undone', async ({ page }) => {
  await login(page, 'admin');
  await openOrders(page);
  await page.getByRole('link', { name: '107020-1', exact: true }).press('Enter');
  const remove = page.getByRole('button', { name: 'Remove Heliotrope Pajamas' });
  await remove.press('Enter');
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toBeHidden();
  await expect(remove).toBeFocused();

  await remove.press('Enter');
  await page.getByRole('button', { name: 'Remove item' }).press('Enter');
  await expect(page.getByRole('button', { name: 'Delete order' })).toBeEnabled();
  await page.getByRole('button', { name: 'Undo changes' }).press('Enter');
  await expect(remove).toBeVisible();
});

for (const [device, viewport] of [['desktop', { width: 1280, height: 800 }], ['phone', { width: 360, height: 740 }]]) {
  test(`every page passes the accessibility checks and fits on a ${device}`, async ({ page }) => {
    await page.setViewportSize(viewport);
    const check = async () => {
      const { violations } = await new AxeBuilder({ page }).analyze();
      expect(violations.map(({ id, nodes }) => [id, nodes.map((node) => node.html)])).toEqual([]);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(viewport.width);
    };
    await page.goto('/login');
    await expect(page.getByLabel('Username')).toBeFocused();
    await check();
    await login(page, 'admin');
    await openOrders(page);
    await check();
    await search(page).fill('nothing');
    await expect(page.getByText('No orders found')).toBeVisible();
    await check();
    await page.getByRole('button', { name: 'Clear filters' }).click();
    await page.getByRole('link', { name: '107020-1', exact: true }).click();
    await expect(page.getByText('Total', { exact: true })).toBeVisible();
    await check();
    await page.getByRole('button', { name: /^Remove/ }).click();
    await check();
  });
}
