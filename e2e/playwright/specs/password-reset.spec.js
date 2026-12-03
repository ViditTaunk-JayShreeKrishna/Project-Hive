import { test, expect } from '@playwright/test';
import { uniqueString } from '../utils/unique';
import { createUser, postResetPassword } from '../utils/api';

test.describe('API – /api/reset_password/ (placeholder flow on main)', () => {
  test('returns 200 for known email', async ({ request }) => {
    const username = `pw-user-${uniqueString()}`;
    const email = `${username}@example.test`;
    const password = 'Pw-Test-Password!123456';
    await createUser(request, { username, email, password });

    const res = await postResetPassword(request, { email });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(JSON.stringify(body).toLowerCase()).toContain('reset');
  });

  test('returns 404 for unknown email', async ({ request }) => {
    const res = await postResetPassword(request, { email: `who-knows-${uniqueString()}@example.test` });
    expect(res.status()).toBe(404);
  });

  test('returns 400 when email is missing', async ({ request }) => {
    const res = await postResetPassword(request, {});
    expect(res.status()).toBe(400);
  });
});
