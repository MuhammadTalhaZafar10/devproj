import { expect, test } from '@playwright/test';

test('catalog lists rows, search narrows them, a row opens the detail page', async ({ page }) => {
  await page.goto('/#/catalog');
  const rows = page.getByTestId('catalog-row');
  await expect(rows.first()).toBeVisible();
  const before = await rows.count();
  expect(before).toBeGreaterThan(1);

  const firstId = ((await rows.first().locator('a').first().textContent()) ?? '').trim();
  expect(firstId).not.toBe('');

  await page.getByTestId('catalog-search').fill(firstId);
  await expect.poll(async () => rows.count()).toBeLessThan(before);
  await expect(rows.first()).toContainText(firstId);

  await rows.first().locator('a').first().click();
  await expect(page.getByTestId('building-title')).toHaveText(firstId);
});
