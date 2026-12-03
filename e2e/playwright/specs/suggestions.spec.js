import { test, expect } from '@playwright/test';
import { uniqueString } from '../utils/unique';
import { createUser, loginUser, postSuggest } from '../utils/api';

test.describe('API – /api/suggest/', () => {
  test('unauthenticated request is rejected', async ({ request }) => {
    const res = await postSuggest(request, {
      data: { skills: ['Python'], interests: ['Web Development'], difficulty: 'Medium' },
      // no token
    });
    expect(res.status()).toBe(401);
  });

  test('authenticated request returns 5 projects', async ({ request }) => {
    const username = `pw-user
-${uniqueString()}`;
    const email = `${username}@example.test`;
    const password = 'Pw-Test-Password!123456';

    await createUser(request, { username, email, password });
    const loginRes = await loginUser(request, { username, password });
    const { access } = await loginRes.json();

    const res = await postSuggest(request, {
      token: access,
      data: { skills: ['Python, ReactJS'], interests: ['Web Development', 'AI Ethics'], difficulty: 'Medium' },
    });

    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(Array.isArray(body.projects).toBeTruthy();
    expect(body.projects.length).toBe(5);
  });
});
