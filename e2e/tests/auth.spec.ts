import { expect, test } from '@playwright/test';
import { loginViaUi, registerViaUi, uniqueUser } from './helpers';

test('register, log out, reject a wrong password, log in again', async ({ page }) => {
  const user = uniqueUser();

  await registerViaUi(page, user);
  await expect(page.getByTestId('user-name')).toHaveText(user.name);

  await page.getByTestId('nav-logout').click();
  await expect(page.getByTestId('nav-login')).toBeVisible();
  await expect(page.getByTestId('user-name')).toHaveCount(0);

  await loginViaUi(page, { ...user, password: 'definitely-the-wrong-password' });
  await expect(page.getByTestId('auth-error')).toBeVisible();

  await loginViaUi(page, user);
  await expect(page.getByTestId('user-name')).toHaveText(user.name);
});
