// Kapcsolható világos téma (2026-12): az alap a sötét; a választás a belépőoldalon és
// belépés után az oldalsávban (a kijelentkezés mellett) is átváltható, újratöltés után
// megmarad (localStorage), és az első kirajzolás előtt érvényesül (az index.html
// szkriptje, a React nélkül is). Az adatbázist nem módosítja.
import { expect, test, type Page } from '@playwright/test'

const PASSWORD = 'pulse-demo-2026'
const KEY = 'pulse-color-scheme'
// A két téma oldalháttere (index.css: --pulse-bg).
const DARK_BG = 'rgb(26, 24, 22)'
const LIGHT_BG = 'rgb(244, 241, 236)'

const scheme = (page: Page) =>
  page.evaluate(() => document.documentElement.getAttribute('data-mantine-color-scheme'))
const bodyBg = (page: Page) => page.evaluate(() => getComputedStyle(document.body).backgroundColor)
const stored = (page: Page) => page.evaluate((key) => localStorage.getItem(key), KEY)

test('témaváltó: alapból sötét, a belépőoldalon világosra vált, újratöltés után is az marad', async ({
  page,
}) => {
  await page.goto('/login')
  expect(await scheme(page)).toBe('dark')
  expect(await bodyBg(page)).toBe(DARK_BG)

  // A gomb hozzáférhető neve azt mondja, mire vált.
  await page.getByRole('button', { name: 'Váltás világos témára' }).click()
  await expect.poll(() => scheme(page)).toBe('light')
  expect(await bodyBg(page)).toBe(LIGHT_BG)
  expect(await stored(page)).toBe('light')
  await expect(page.getByRole('button', { name: 'Váltás sötét témára' })).toBeVisible()

  await page.reload()
  expect(await scheme(page)).toBe('light')
  expect(await bodyBg(page)).toBe(LIGHT_BG)
  await expect(page.getByRole('button', { name: 'Váltás sötét témára' })).toBeVisible()
})

test('témaváltó: a választás az első kirajzolás előtt érvényesül, az alkalmazás kódja nélkül is', async ({
  page,
}) => {
  await page.addInitScript((key) => localStorage.setItem(key, 'light'), KEY)
  // Az alkalmazás JavaScript-csomagja nem töltődik be: csak az index.html saját
  // szkriptje futhat, így ha a téma világos, azt nem a React állította be.
  await page.route('**/assets/*.js', (route) => route.abort())
  await page.goto('/login')
  expect(await scheme(page)).toBe('light')
  expect(await bodyBg(page)).toBe(LIGHT_BG)
})

test('témaváltó: belépés után az oldalsávban, a kijelentkezés mellett is működik, és megmarad', async ({
  page,
}) => {
  await page.goto('/login')
  await page.getByLabel('E-mail-cím').fill('toth.maria@pulse.example')
  await page.getByLabel('Jelszó', { exact: false }).first().fill(PASSWORD)
  await page.getByRole('button', { name: 'Belépés' }).click()
  await expect(page).toHaveURL(/\/patient$/)
  expect(await scheme(page)).toBe('dark')

  const nav = page.getByRole('navigation', { name: 'Menü' })
  await expect(nav).toBeVisible()
  // Egy látható témaváltó van (a felső sávi csak telefonon látszik), a kijelentkezés mellett.
  const toLight = page.getByRole('button', { name: 'Váltás világos témára' })
  await expect(toLight).toHaveCount(1)
  const logout = page.getByRole('button', { name: 'Kijelentkezés' })
  const [a, b] = [await toLight.boundingBox(), await logout.boundingBox()]
  expect(Math.abs(a!.y + a!.height / 2 - (b!.y + b!.height / 2))).toBeLessThan(2)

  await toLight.click()
  await expect.poll(() => scheme(page)).toBe('light')
  expect(await bodyBg(page)).toBe(LIGHT_BG)

  await page.reload()
  await expect(page.getByRole('button', { name: 'Váltás sötét témára' })).toBeVisible()
  expect(await scheme(page)).toBe('light')

  // Vissza sötétre; a kijelentkezés után a belépőoldal is sötét marad.
  await page.getByRole('button', { name: 'Váltás sötét témára' }).click()
  await expect.poll(() => scheme(page)).toBe('dark')
  expect(await stored(page)).toBe('dark')
  await logout.click()
  await expect(page).toHaveURL(/\/login$/)
  expect(await scheme(page)).toBe('dark')
  expect(await bodyBg(page)).toBe(DARK_BG)
})
