import { expect, test } from '@playwright/test';
import { API, TOKEN_KEY, registerViaUi, uniqueUser } from './helpers';

test('classify a catalog building, see it in history and through the API', async ({ page }) => {
  await registerViaUi(page, uniqueUser());

  await page.goto('/#/catalog');
  const link = page.getByTestId('catalog-row').first().locator('a').first();
  await expect(link).toBeVisible();
  const buildingId = ((await link.textContent()) ?? '').trim();
  await link.click();
  await expect(page.getByTestId('building-title')).toHaveText(buildingId);

  await page.getByTestId('classify-button').click();
  await expect(page.getByTestId('prediction-class')).toHaveText(/^\s*(Low|Medium|High)\s*$/, {
    timeout: 30_000,
  });
  const shownClass = ((await page.getByTestId('prediction-class').textContent()) ?? '').trim();

  await page.getByTestId('nav-history').click();
  const row = page.getByTestId('history-row').first();
  await expect(row).toBeVisible();
  await expect(row).toContainText(buildingId);

  const token = await page.evaluate((k) => localStorage.getItem(k), TOKEN_KEY);
  expect(token).toBeTruthy();
  const res = await page.request.get(`${API}/predictions`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(res.status()).toBe(200);
  const body = await res.json();
  expect(body.items.length).toBeGreaterThan(0);
  expect(body.items[0].building_id).toBe(buildingId);
  expect(body.items[0].predicted_class).toBe(shownClass);
});
