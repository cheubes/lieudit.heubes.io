import { expect, test } from '@playwright/test';

test('the home page exists in both languages, linked by the language selector', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('html')).toHaveAttribute('lang', 'fr');
  await expect(page.getByText('racontées à partir des sources publiques')).toBeVisible();

  await page.getByRole('link', { name: 'English' }).click();
  await expect(page).toHaveURL('/en/');
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.getByRole('link', { name: 'English' })).toHaveAttribute('aria-current', 'true');

  await page.getByRole('link', { name: 'Français' }).click();
  await expect(page).toHaveURL('/');
});

test('the first Tab reaches a skip link that moves to the content', async ({ page }) => {
  await page.goto('/');
  await page.keyboard.press('Tab');
  const skipLink = page.getByRole('link', { name: 'Aller au contenu' });
  await expect(skipLink).toBeFocused();

  await page.keyboard.press('Enter');
  await expect(page.getByRole('main')).toBeFocused();
});

test('pages load their fonts and icons from the site only, without any error', async ({
  page,
  baseURL,
}) => {
  const foreignRequests: string[] = [];
  const problems: string[] = [];
  page.on('request', (request) => {
    if (!request.url().startsWith(`${baseURL}/`)) foreignRequests.push(request.url());
  });
  page.on('response', (response) => {
    if (!response.ok()) problems.push(`${response.status()} ${response.url()}`);
  });
  page.on('console', (message) => {
    if (message.type() === 'error') problems.push(message.text());
  });

  await page.goto('/about/');
  const families = await page.evaluate(async () => {
    await document.fonts.ready;
    return [...document.fonts].filter((font) => font.status === 'loaded').map((font) => font.family);
  });

  expect(families.join()).toContain('Fraunces');
  expect(families.join()).toContain('Public Sans');
  expect(foreignRequests).toEqual([]);
  expect(problems).toEqual([]);
});
