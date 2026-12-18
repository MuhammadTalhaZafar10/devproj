import { expect, test } from '@playwright/test';
import { API, registerViaApi } from './helpers';

test.describe('PHP API through the frontend proxy', () => {
  test('health reports the ML service reachable', async ({ request }) => {
    const res = await request.get(`${API}/health`);
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.status).toBe('ok');
    expect(body.ml.reachable).toBe(true);
  });

  test('unauthenticated POST /predictions is 401', async ({ request }) => {
    const res = await request.post(`${API}/predictions`, { data: { building_id: 'x' } });
    expect(res.status()).toBe(401);
  });

  test('buildings list is paginated', async ({ request }) => {
    const res = await request.get(`${API}/buildings?per_page=5`);
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.items).toHaveLength(5);
    expect(body.total).toBeGreaterThan(0);
  });

  test('register then predict by building_id returns 201 with probabilities', async ({ request }) => {
    const { token } = await registerViaApi(request);
    const list = await (await request.get(`${API}/buildings?per_page=1`)).json();
    const buildingId = list.items[0].building_id as string;

    const res = await request.post(`${API}/predictions`, {
      headers: { Authorization: `Bearer ${token}` },
      data: { building_id: buildingId },
    });
    expect(res.status()).toBe(201);
    const p = await res.json();
    expect(['Low', 'Medium', 'High']).toContain(p.predicted_class);
    const sum = p.probabilities.Low + p.probabilities.Medium + p.probabilities.High;
    expect(Math.abs(sum - 1)).toBeLessThan(0.02);
  });

  test('CORS preflight allows the configured origin', async ({ request }) => {
    const origin = process.env.E2E_CORS_ORIGIN;
    test.skip(!origin, 'E2E_CORS_ORIGIN is not set');
    const res = await request.fetch(`${API}/buildings`, {
      method: 'OPTIONS',
      headers: {
        Origin: origin as string,
        'Access-Control-Request-Method': 'GET',
      },
    });
    expect(res.status()).toBeLessThan(300);
    expect(res.headers()['access-control-allow-origin']).toBe(origin);
  });
});
