import { test, expect } from '@playwright/test';
import { uniqueString } from '../utils/unique';
import { createUser, loginUser } from '../utils/api';

test.describe('API – /api/signup/ and /api/login/', () => {
  test('signup succeeds for a new username', async ({ request }) => {
    const username = `pw-user
-${uniqueString()}`;
    const email = `${username}@example.test`;
    const password = 'Pw-Test-Password!123456';

    const res = await createUser(request, { username, email, password });
    expect(res.status()).toBe(201);
    const body = await res.json();
    expect(JSON.stringify(body).toLowerCase()).toContain('signup');
  });

  test('login succeeds and returns JWT tokens', async ({ request }) => {
    const username = `pw-user-${uniqueString()}`;
    const email = `${username}@example.test`;
    const password = 'Pw-Test-Password!123456';

    await createUser(request, { username, email, password });
    const loginRes = await loginUser(request, { username, password });
    expect(loginRes.status()).toBe(200);
    const body = await loginRes.json();
    expect(body.access).toBeTruthy();
    expect(body.refresh).toBeTruthy();
  });

  test('login is rejected for invalid credentials', async ({ request }) => {
    const username = `pw-user-${uniqueString()}`;
    const email = `${username}@example.test`;
    const password = 'Pw-Test-Password!123456';
    await createUser(request, { username, email, password });

    const res = await loginUser(request, { username, password: 'not-the-right-password' });
    expect(res.status()).toBe(401);
    const body = await res.json().catch(() => ({}));
    expect(body.access).toBeUndefined();
  });
});
