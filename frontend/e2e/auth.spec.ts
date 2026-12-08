import { expect, test } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import { PASSWORD, signUp, uniqueUsername } from './fixtures'

const SAMPLE_REPO = process.env.E2E_SAMPLE_REPO ?? 'https://github.com/pallets/itsdangerous'

test.describe('User accounts', () => {
  test('a visitor must sign in before analysing', async ({ page }) => {
    await page.goto('/')
    await expect(page.getByTestId('auth-submit')).toBeVisible()
    await expect(page.getByTestId('repo-url')).toHaveCount(0)
  })

  test('create an account, sign out and sign in again', async ({ page }) => {
    const username = uniqueUsername('ui')
    await page.goto('/')
    await page.getByTestId('tab-register').click()
    await page.getByTestId('username').fill(username)
    await page.getByTestId('password').fill(PASSWORD)
    await page.getByTestId('confirm').fill('something-else')
    await page.getByTestId('auth-submit').click()
    await expect(page.getByTestId('auth-error')).toContainText('do not match')

    await page.getByTestId('confirm').fill(PASSWORD)
    await page.getByTestId('auth-submit').click()
    await expect(page.getByTestId('current-user')).toHaveText(username)
    await expect(page.getByTestId('repo-url')).toBeVisible()

    await page.getByTestId('sign-out').click()
    await expect(page.getByTestId('auth-submit')).toBeVisible()

    await page.getByTestId('username').fill(username)
    await page.getByTestId('password').fill('wrong-password')
    await page.getByTestId('auth-submit').click()
    await expect(page.getByTestId('auth-error')).toHaveText('Wrong username or password.')

    await page.getByTestId('password').fill(PASSWORD)
    await page.getByTestId('auth-submit').click()
    await expect(page.getByTestId('current-user')).toHaveText(username)
  })

  test('TC-11 another user cannot open or list my analysis', async ({ browser }) => {
    const owner = await browser.newPage()
    await signUp(owner)
    const created = await owner.request.post('/api/analyses', { data: { repo_url: SAMPLE_REPO } })
    expect(created.status()).toBe(202)
    const { id } = await created.json()

    const stranger = await browser.newPage()   // separate context: separate cookies
    await signUp(stranger)
    await stranger.goto(`/#/analyses/${id}`)
    await expect(stranger.getByRole('alert')).toHaveText('Analysis not found.')
    await stranger.goto('/')
    await expect(stranger.getByText('You have no analyses yet.')).toBeVisible()

    await owner.goto('/')
    await expect(owner.getByTestId('recent-list')).toContainText('itsdangerous')
  })

  test('sign-in page has no serious accessibility violations (NFR-13)', async ({ page }) => {
    await page.goto('/')
    await page.getByTestId('tab-register').click()
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa']).analyze()
    const serious = results.violations.filter((v) => ['serious', 'critical'].includes(v.impact ?? ''))
    expect(serious.map((v) => `${v.id}: ${v.nodes[0]?.target}`)).toEqual([])
  })
})
