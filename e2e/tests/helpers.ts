import { expect, type APIRequestContext, type Page } from '@playwright/test';

/** Same-origin API base. The frontend container proxies /api to the PHP service. */
export const API = '/api';

export const TOKEN_KEY = 'bdg2.token';
export const PASSWORD = 'E2e-Passw0rd!';

export interface TestUser {
  name: string;
  email: string;
  password: string;
}

export function uniqueUser(): TestUser {
  const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  return { name: `E2E User ${id}`, email: `e2e-${id}@example.com`, password: PASSWORD };
}

export async function registerViaUi(page: Page, user: TestUser): Promise<void> {
  await page.goto('/#/register');
  await page.getByTestId('register-name').fill(user.name);
  await page.getByTestId('register-email').fill(user.email);
  await page.getByTestId('register-password').fill(user.password);
  await page.getByTestId('register-submit').click();
  await expect(page.getByTestId('user-name')).toHaveText(user.name);
}

export async function loginViaUi(page: Page, user: TestUser): Promise<void> {
  await page.goto('/#/login');
  await page.getByTestId('login-email').fill(user.email);
  await page.getByTestId('login-password').fill(user.password);
  await page.getByTestId('login-submit').click();
}

export async function registerViaApi(
  request: APIRequestContext,
  user: TestUser = uniqueUser(),
): Promise<{ user: TestUser; token: string }> {
  const res = await request.post(`${API}/auth/register`, {
    data: { name: user.name, email: user.email, password: user.password },
  });
  expect(res.status()).toBe(201);
  const body = await res.json();
  expect(typeof body.token).toBe('string');
  return { user, token: body.token as string };
}
