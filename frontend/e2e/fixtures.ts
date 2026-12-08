import { test as base, expect, type Page } from '@playwright/test'

// Every analysis belongs to a user, so each test signs up a fresh account first.
// page.request shares the browser context's cookies, so the page is signed in too.
export const PASSWORD = 'e2e-password-123'

export function uniqueUsername(prefix = 'e2e'): string {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
}

export async function signUp(page: Page, username = uniqueUsername()): Promise<string> {
  const response = await page.request.post('/api/auth/register', { data: { username, password: PASSWORD } })
  expect(response.status(), await response.text()).toBe(201)
  return username
}

export const test = base.extend<{ signedIn: string }>({
  signedIn: [async ({ page }, use) => use(await signUp(page)), { auto: true }],
})

export { expect }
export type { Page }
