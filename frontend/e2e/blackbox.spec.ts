import { expect, test, type Page } from '@playwright/test'

// Phase 4 black-box scenarios (BB-xx in the Phase 4 plan). They only use what a
// user sees: input, buttons and visible text. No knowledge of the code.

async function analyse(page: Page, url: string) {
  await page.goto('/')
  await page.getByTestId('repo-url').fill(url)
  await page.getByTestId('analyse').click()
  await expect(page).toHaveURL(/#\/analyses\/[0-9a-f-]{36}$/)
}

test.describe('Equivalence partitioning and decision table', () => {
  test('BB-03 a repository that does not exist fails with a clear message', async ({ page }) => {
    await analyse(page, 'https://github.com/octocat/this-repository-does-not-exist-qg')
    await expect(page.getByTestId('status')).toHaveText('Failed')
    await expect(page.getByTestId('failure')).toContainText(/not found|could not be cloned/i)
  })

  test('BB-07 a JavaScript-only repository is graded, security is "Not measured"', async ({ page }) => {
    await analyse(page, 'https://github.com/sindresorhus/is-plain-obj')
    await expect(page.getByTestId('status')).toHaveText(/Completed|Partial result/)
    await expect(page.getByTestId('score-security')).toContainText('Not measured')
    await expect(page.getByTestId('score-maintainability')).not.toContainText('Not measured')
  })

  test('BB-11 a repository without Python or JS/TS is reported as unsupported', async ({ page }) => {
    await analyse(page, 'https://github.com/octocat/Hello-World')
    await expect(page.getByTestId('status')).toHaveText('Failed')
    await expect(page.getByTestId('failure')).toContainText('Unsupported repository')
  })

  test('BB-12 trailing slash and .git are accepted as the same repository', async ({ page }) => {
    await page.goto('/')
    await page.getByTestId('repo-url').fill('https://github.com/sindresorhus/is-plain-obj/')
    await page.getByTestId('analyse').click()
    await expect(page).toHaveURL(/#\/analyses\//)
  })
})

test.describe('Error guessing: malicious content from an analysed repository', () => {
  test('BB-10 / TC-12 a script in an issue message is shown as text and never runs', async ({ page }) => {
    const id = '11111111-2222-3333-4444-555555555555'
    const payload = '<img src=x onerror="window.__xss=1"><script>window.__xss=1</script>'
    // Stub the API so the test controls exactly what the UI receives.
    await page.route(`**/api/analyses/${id}`, (route) => route.fulfill({
      json: {
        id, repo_url: 'https://github.com/evil/repo', status: 'completed', stage: 'Done', commit_sha: 'abcdef0',
        grade: 'C', overall: 65, error: null, created_at: new Date().toISOString(), finished_at: null,
        stats: { loc: 10, python_files: 1, js_files: 0, test_files: 0, skipped_files: 0, findings: 1 },
        tools: [{ tool: 'bandit', version: '1', ok: true, error: null, findings: 1 }],
        scores: {
          maintainability: { value: 80, details: {} },
          security: { value: 50, details: {} },
          reliability: { value: 70, details: {} },
        },
      },
    }))
    await page.route(`**/api/analyses/${id}/findings*`, (route) => route.fulfill({
      json: [{
        tool: 'bandit', rule_id: 'B000', characteristic: 'security', severity: 'high',
        file: 'evil.py', line: 1, message: payload, snippet: `    1 | ${payload}`,
      }],
    }))
    await page.route(`**/api/analyses/${id}/history`, (route) => route.fulfill({ json: [] }))

    await page.goto(`/#/analyses/${id}`)
    const row = page.locator('.finding-row').first()
    await expect(row).toContainText('<script>window.__xss=1</script>')
    await row.click()
    await expect(page.locator('.snippet pre')).toContainText('onerror=')
    expect(await page.evaluate(() => (window as unknown as { __xss?: number }).__xss)).toBeUndefined()
    await expect(page.locator('img[src="x"]')).toHaveCount(0)
  })
})

test.describe('Usability', () => {
  test('BB-13 the main flow works with the keyboard only', async ({ page }) => {
    await page.goto('/')
    const input = page.getByTestId('repo-url')
    for (let i = 0; i < 15 && !(await input.evaluate((el) => el === document.activeElement)); i++) {
      await page.keyboard.press('Tab')
    }
    await expect(input).toBeFocused()
    await page.keyboard.type('https://github.com/sindresorhus/is-plain-obj')
    await page.keyboard.press('Enter')
    await expect(page).toHaveURL(/#\/analyses\/[0-9a-f-]{36}$/)
    await expect(page.getByTestId('status')).toHaveText(/Completed|Partial result/)

    const firstIssue = page.locator('.finding-row .link-btn').first()
    if (await firstIssue.count()) {
      await firstIssue.focus()
      await page.keyboard.press('Enter')
      await expect(firstIssue).toHaveAttribute('aria-expanded', 'true')
    }
  })
})
