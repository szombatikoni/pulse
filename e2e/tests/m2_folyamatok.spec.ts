// A két M2-folyamat a felületen végigvíve: a beteg mér és kérdőívet tölt ki,
// az orvos a priorizált listán és az adatlapon látja a jelzést, idegen beteg
// adatához pedig nem fér hozzá. A végén az orvos a követési tervet szerkeszti
// (M3, A2), indoklással, és a beteg a teendői közt látja a változást (M3, A3);
// végül a Szabályok fülön a küszöbszabályt módosítja új verzióként (M3, A4).
// A riasztás-életút (M3, A6): a Riasztások oldal, a megtekintés az adatlap
// megnyitásakor, a felelőshöz rendelés és a lezárás indoklással és betegüzenettel;
// a beteglistán Kezelve, a beteg a teendői fölött látja a visszajelzést.
// A mérésjavítás (M3, A7): Varga Béla az Előzményeim-ből javítja a 186/104-es
// mérését, a felülírt sor jelölve marad; az orvos a kártyán „Kiváltó adat javítva”
// címkét és az eseménysorban a javítást látja.
// Frissen seedelt adatbázist vár (backend/seed), és módosítja az adatokat
// (Tóth Mária új mérései, kitöltése, testsúly-előírása és küszöbszabálya, Szabó
// János két lezárt riasztása, Varga Béla megtekintett riasztásai és javított mérése).
import { expect, test, type Page } from '@playwright/test'

const PASSWORD = 'pulse-demo-2026'

async function login(page: Page, email: string) {
  await page.goto('/login')
  await page.getByLabel('E-mail-cím').fill(email)
  await page.getByLabel('Jelszó', { exact: false }).first().fill(PASSWORD)
  await page.getByRole('button', { name: 'Belépés' }).click()
}

// A beteglista sorai és az oldal szövege egy sorba fűzve, egyszerű szóközökkel.
const rowsText = async (page: Page) =>
  (await page.locator('.pulse-prow').allInnerTexts()).map((t) => t.replace(/\s+/g, ' ').trim())
// Az előzmények sorai (napokra bontott lista).
const history = (page: Page) => page.locator('.pulse-history li')
const mainText = async (page: Page) => (await page.locator('main').innerText()).replace(/\s+/g, ' ')

// A lépések egymásra épülnek: ha egy elbukik, a többi nem fut tovább.
test.describe.configure({ mode: 'serial' })

test('az orvosi lista minden M2-státuszt mutat, prioritás szerint, idegen beteg nélkül', async ({
  page,
}) => {
  await login(page, 'dr.kovacs@pulse.example')
  await expect(page).toHaveURL(/\/doctor$/)
  await page.locator('.pulse-prow').first().waitFor()
  const rows = await rowsText(page)

  expect(rows.map((r) => r.split(' ')[0])).toEqual(['Súlyos', 'Figyelem', 'Adathiány', 'Rendben'])
  expect(rows[0]).toContain('Varga Béla')
  // Szabó János: az időablakos riasztás legutóbbi kiváltó mérése.
  expect(rows[1]).toContain('Szisztolés 152 Hgmm (> 140)')
  // Kiss Ilona: Adathiány a kérdőív elmulasztott alkalma miatt (M3, A4), célponttal
  // és határidővel.
  expect(rows[2]).toContain('Kiss Ilona')
  expect(rows[2]).toMatch(/Elmulasztott alkalom: „Közérzet” kérdőív, határidő .+ 20:00/)
  expect(rows.some((r) => r.includes('Tóth Mária'))).toBe(false)

  // Kiss Ilonánál a vérnyomás és a kérdőív is gond (UAT-javítás): a Teendők oszlopban
  // az első látszik, mellette „+N”; rámutatva a tooltip mindet felsorolja, a felolvasó
  // rejtett szövegként kapja.
  const kissTasks = page.locator('.pulse-prow', { hasText: 'Kiss Ilona' }).locator('.c-tasks')
  const more = kissTasks.locator('.pl-more')
  await expect(more).toHaveText(/^\+\d+$/)
  const extra = Number((await more.innerText()).slice(1))
  await expect(kissTasks).toContainText('további lejárt vagy elmaradt teendők:')
  await kissTasks.hover()
  const tip = page.locator('.pulse-tip')
  await expect(tip).toBeVisible()
  await expect(tip.locator('li')).toHaveCount(extra + 1)
  await expect(tip).toContainText('Közérzet: az előző elmaradt')
})

test('az adatlapon a riasztás magyarázattal és eseménytörténettel látszik', async ({ page }) => {
  await login(page, 'dr.kovacs@pulse.example')
  await page.getByRole('link', { name: 'Szabó János' }).click()
  // Az adatlap részei (riasztások, kitöltések, mérések) külön kéréssel töltődnek
  // be, ezért az ellenőrzés addig vár, amíg a szöveg megjelenik (expect … toContainText).
  const main = page.locator('main')
  // A státusz alatt okonként egy sor (UAT-javítás): miért jelez a rendszer.
  const reasons = main.getByRole('list', { name: 'Ok', exact: true })
  await expect(reasons.getByRole('listitem')).toHaveCount(2)
  await expect(reasons).toContainText('Szisztolés 152 Hgmm (> 140), Diasztolés 95 Hgmm (> 90)')
  await expect(reasons).toContainText('„Közérzet” kérdőív: 6/13 pont (figyelmeztető sáv)')
  // A seedben (M3, A4) a tartós eltérést az időablakos szabály jelzi: legalább 3
  // határsértő mérés 7 napon belül. A magyarázat az ablak összes kiváltó mérését
  // felsorolja (a negyedik ismételt aktiválódásként kapcsolódott hozzá).
  await expect(main).toContainText('Időablakos szabály, 1. verzió · közepes')
  await expect(main).toContainText(
    'Feltétel: Szisztolés > 140 Hgmm vagy Diasztolés > 90 Hgmm, legalább 3 mérésnél 7 napon belül',
  )
  // A több kiváltó adat egymás alatti lista, soronként egy mérés: az érték, utána csak
  // az átlépett határok a komponensek sorrendjében (az érték nem ismétlődik), és az időpont.
  const triggerList = main.getByRole('list', { name: 'Kiváltó adatok (4):' })
  const triggers = triggerList.getByRole('listitem')
  await expect(triggers).toHaveCount(4)
  await expect(triggers.first()).toHaveText(/^146\/92 Hgmm · > 140 \/ > 90 · \S/)
  await expect(triggers.last()).toHaveText(/^152\/95 Hgmm · > 140 \/ > 90 · \S/)
  await expect(triggerList).not.toContainText('Szisztolés')
  await expect(main).toContainText('Keletkezett')
  await expect(main).toContainText('Ismételt aktiválódás')
  await expect(main).toContainText(/86,4 kg|85,8 kg/)
})

test('idegen beteg adatlapja: a szerver 403-at ad, a felület jogosultsági hibát mutat', async ({
  browser,
  page,
}) => {
  // Tóth Mária azonosítója a saját orvosa (Nagy doktor) listájából.
  const nagy = await browser.newContext()
  const nagyPage = await nagy.newPage()
  await login(nagyPage, 'dr.nagy@pulse.example')
  await expect(nagyPage).toHaveURL(/\/doctor$/)
  const href = await nagyPage.getByRole('link', { name: 'Tóth Mária' }).getAttribute('href')
  await nagy.close()
  const tothId = href!.split('/').pop()

  await login(page, 'dr.kovacs@pulse.example')
  await expect(page).toHaveURL(/\/doctor$/)
  const response = page.waitForResponse((r) => r.url().includes(`/api/patients/${tothId}`))
  await page.goto(`/doctor/patients/${tothId}`)
  expect((await response).status()).toBe(403)
  await expect(page.getByText('Ehhez a beteghez nincs hozzáférésed.')).toBeVisible()
})

test('mérés-folyamat, beteg: vérnyomás és pulzus rögzítése', async ({ page }) => {
  await login(page, 'toth.maria@pulse.example')
  await expect(page).toHaveURL(/\/patient$/)
  await page.locator('.pulse-task').first().waitFor()

  // Előírás nélküli mérés: a teendők alatti gomb nyitja a típusválasztós űrlapot.
  await page.getByRole('button', { name: 'Előírás nélküli mérés' }).click()
  await page
    .locator('label')
    .filter({ hasText: /^Vérnyomás$/ })
    .click()

  // Laikusnak is érthető címkék, köztük „/” (UAT-javítás). A „152/94” egyben
  // beillesztve a két mezőre bomlik; beírva a „/” a második mezőre lép.
  const systolic = page.getByLabel('Szisztolés (felső érték)')
  const diastolic = page.getByLabel('Diasztolés (alsó érték)')
  await expect(page.locator('.pulse-bp-sep')).toHaveText('/')
  const paste = (field: typeof systolic, text: string) =>
    field.evaluate((input, value) => {
      const data = new DataTransfer()
      data.setData('text/plain', value)
      input.dispatchEvent(
        new ClipboardEvent('paste', { clipboardData: data, bubbles: true, cancelable: true }),
      )
    }, text)
  await paste(systolic, '152/94')
  await expect(systolic).toHaveValue('152')
  await expect(diastolic).toHaveValue('94')
  // A második mezőbe, mértékegységgel beillesztve is a két mezőre bomlik.
  await paste(diastolic, ' 148/91 Hgmm ')
  await expect(systolic).toHaveValue('148')
  await expect(diastolic).toHaveValue('91')
  // Nem értelmezhető pár („/” van benne, de nem két egész): a mezők nem változnak,
  // és a számjegyek sem fűződnek össze egy mezőbe.
  await paste(systolic, '152/94/1')
  await paste(diastolic, '152,5/94')
  await expect(systolic).toHaveValue('148')
  await expect(diastolic).toHaveValue('91')
  await systolic.fill('')
  await diastolic.fill('')
  await systolic.pressSequentially('151/93')
  await expect(diastolic).toBeFocused()
  await expect(systolic).toHaveValue('151')
  await expect(diastolic).toHaveValue('93')

  // Elgépelt érték (400 Hgmm): a felület nem írja át csendben 300-ra, hanem a
  // szerver elutasítja, és a beteg látja, miért; a mező tartalma megmarad.
  await page.getByLabel('Szisztolés (felső érték)').fill('400')
  await page.getByLabel('Diasztolés (alsó érték)').fill('98')
  await page.getByRole('button', { name: 'Mentés' }).click()
  await expect(
    page.getByText('A(z) Szisztolés értéke kívül esik a rögzíthető tartományon.'),
  ).toBeVisible()
  await expect(page.getByLabel('Szisztolés (felső érték)')).toHaveValue('400')

  // Többértékű mérés: a vérnyomás két értéke egy mérésben. Mentés után az űrlap
  // bezárul, a nyugta a teendők alatt marad.
  await page.getByLabel('Szisztolés (felső érték)').fill('165')
  await page.getByLabel('Diasztolés (alsó érték)').fill('98')
  await page.getByRole('button', { name: 'Mentés' }).click()
  await expect(page.getByText('A mérés elmentve.')).toBeVisible()
  await expect(page.getByText(/165\/98 Hgmm/)).toBeVisible()

  // Egyértékű mérés a teendő kártyájáról: a „Rögzítés” a kártyán belül nyitja az
  // űrlapot, típusválasztó nélkül.
  const pulseTask = page.locator('.pulse-task').filter({ hasText: 'Pulzus' })
  await pulseTask.getByRole('button', { name: 'Rögzítés' }).click()
  await pulseTask.getByLabel('Pulzus (/perc)').fill('72')
  await pulseTask.getByRole('button', { name: 'Mentés' }).click()
  await expect(page.getByText(/72 \/perc/)).toBeVisible()

  // A mai pulzus kész, a tegnapi elmaradt, de pótolható. A „Pótlás” a tegnapi
  // időponttal nyitja ki az űrlapot a kártyán.
  await expect(pulseTask).toContainText('Kész.')
  await pulseTask.getByRole('button', { name: 'Pótlás' }).click()
  // Az űrlap kiírja, hogy pótlás történik, és melyik mérés hiányzik.
  await expect(page.getByText(/Pótlás: az elmaradt pulzusmérés/)).toBeVisible()
  await expect(page.getByLabel('A mérés ideje')).toBeVisible()
  await page.getByLabel('Pulzus (/perc)').fill('70')
  await page.getByRole('button', { name: 'Mentés' }).click()
  await expect(page.getByText('A mérés elmentve.')).toBeVisible()
  await expect(page.getByText(/70 \/perc, .*Az elmaradt mérés pótolva\./)).toBeVisible()
  await expect(pulseTask.getByRole('button', { name: 'Pótlás' })).toHaveCount(0)

  // Az Előzményeim oldal mérési naplójában mindhárom mérés ott van, a hibás nincs.
  await page.getByRole('link', { name: 'Előzményeim', exact: true }).click()
  await expect(page).toHaveURL(/\/patient\/history$/)
  await expect(history(page).filter({ hasText: '165/98 Hgmm' }).first()).toBeVisible()
  await expect(history(page).filter({ hasText: '72 /perc' }).first()).toBeVisible()
  await expect(history(page).filter({ hasText: '70 /perc' }).first()).toBeVisible()
  await expect(history(page).filter({ hasText: /(300|400)\/98 Hgmm/ })).toHaveCount(0)
})

test('kérdőív-folyamat, beteg: kitöltés és beküldés, a pontszám nem látszik', async ({ page }) => {
  await login(page, 'toth.maria@pulse.example')
  await expect(page).toHaveURL(/\/patient$/)
  const wellbeingTask = page.locator('.pulse-task').filter({ hasText: 'Közérzet' })
  await expect(wellbeingTask).toContainText('Esedékes.')

  // Az esedékes teendő egész kártyája kattintható (UAT-javítás): a szövegére kattintva
  // is a kérdőív oldalára visz. Vissza, és utána a gombbal is.
  await wellbeingTask.locator('.ts').click()
  await expect(page).toHaveURL(/\/patient\/questionnaires\/[^/]+$/)
  await page.goBack()
  await expect(page).toHaveURL(/\/patient$/)

  // A „Kitöltés” a kérdőív saját oldalára visz.
  await wellbeingTask.getByRole('button', { name: 'Kitöltés' }).click()
  await expect(page).toHaveURL(/\/patient\/questionnaires\/[^/]+$/)
  const fillUrl = page.url()

  // Alvás 1, fáradtság 5, szédülés naponta: 4 + 4 + 5 = 13 pont (kritikus sáv).
  // A mai alkalom már a „Közérzet” 2. verzióját kapja (M3, A5 seed): a kérdések az
  // elmúlt hétre kérdeznek, a pontozás és a sávok változatlanok.
  await page
    .getByRole('radiogroup', { name: 'Hogyan aludt az elmúlt héten?' })
    .getByText('1', { exact: true })
    .click()
  await page
    .getByRole('radiogroup', { name: 'Mennyire érezte magát fáradtnak az elmúlt héten?' })
    .getByText('5', { exact: true })
    .click()
  await page.getByRole('radio', { name: 'Naponta' }).click()
  await page.getByRole('button', { name: 'Beküldés' }).click()

  // Beküldés után vissza a teendőkhöz, a nyugtával; a teendő kész.
  await expect(page).toHaveURL(/\/patient$/)
  await expect(page.getByText('Köszönjük, a kitöltés beérkezett.')).toBeVisible()
  await expect(wellbeingTask).toContainText('Kész.')

  // A fejléc összegzése (UAT-javítás): ha minden mai teendő kész, nem számol („1
  // teendőd van, ebből 1 kész”), hanem kimondja. Hogy minden kész-e, a napszaktól
  // függ (a seed mai mérései reggeliek), ezért a kártyák állapotához mérjük.
  const total = await page.locator('.pulse-task').count()
  const done = await page.locator('.pulse-task[data-state="done"]').count()
  const summary = page.locator('.pulse-progress .pulse-meta')
  await expect(summary).toHaveText(
    done === total ? 'Mára nincs több teendőd.' : `Mára ${total} teendőd van, ebből ${done} kész.`,
  )

  const text = await mainText(page)
  expect(text).not.toMatch(/\d+\s*(\/\s*\d+\s*)?pont/)
  expect(text).not.toContain('sáv')

  // A kérdőív oldala ezután nem kínálja fel úgy, mintha még kitöltendő lenne, de
  // újra kitölthető.
  await page.goto(fillUrl)
  await expect(page.getByText(/Erre a hétre már kitöltötted/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Mégis kitöltöm újra' })).toBeVisible()

  // Kijelentkezés jellel és szóval (UAT-javítás): egyetlen látható gomb, a belépésre visz.
  await page.getByRole('button', { name: 'Kijelentkezés' }).click()
  await expect(page).toHaveURL(/\/login$/)
})

test('az orvos látja: Tóth Mária Súlyos, az ok a kritikus kérdőív', async ({ page }) => {
  await login(page, 'dr.nagy@pulse.example')
  await expect(page).toHaveURL(/\/doctor$/)
  await page.locator('.pulse-prow').first().waitFor()
  const [first] = await rowsText(page)

  expect(first.startsWith('Súlyos')).toBe(true)
  // A kérdőív két szabálya (figyelmeztető és kritikus) ugyanazt az okot egyszer írja ki.
  expect(first.split('13/13 pont (kritikus sáv)')).toHaveLength(2)
  // A 165/98-as mérés már nem nyit riasztást (M3, A4 seed): a küszöbszabály csak
  // 180 fölött jelez, az időablakos pedig legalább 3 határsértő mérést kér 7 napon belül.
  expect(first).not.toContain('Szisztolés 165')

  await page.getByRole('link', { name: 'Tóth Mária' }).click()
  const main = page.locator('main')
  await expect(main).toContainText('Kérdőívszabály, 1. verzió')
  await expect(main).toContainText('Feltétel: a pontszám a(z) figyelmeztető vagy kritikus sávban')
  await expect(main).toContainText('13/13')
  await expect(main).toContainText('kritikus')
})

// A követési terv a beteg adatlapján, a testsúly-előírás aktuális és korábbi kártyái.
async function openPlan(page: Page) {
  await login(page, 'dr.nagy@pulse.example')
  await expect(page).toHaveURL(/\/doctor$/)
  await page.getByRole('link', { name: 'Tóth Mária' }).click()
  const plan = page.getByRole('region', { name: 'Követési terv' })
  return {
    plan,
    current: plan.locator('.pd-plan-item:not(.past)').filter({ hasText: 'Testsúly' }),
    past: plan.locator('.pd-plan-item.past').filter({ hasText: 'Testsúly' }),
  }
}

// A beteg teendői fölötti jelzés a testsúly-előírás változásáról.
async function weightNotice(page: Page) {
  await login(page, 'toth.maria@pulse.example')
  await expect(page).toHaveURL(/\/patient$/)
  const notices = page.getByRole('region', {
    name: 'Változások az előírásaidban',
  })
  return notices.locator('.pulse-notice').filter({ hasText: 'Testsúly' })
}

test('követési terv, orvos: új előírás és módosítás indoklással, a lista mutatja a váltást', async ({
  page,
}) => {
  const { plan, current, past } = await openPlan(page)

  // Új előírás: testsúly hetente, 9:00-ig (a seedben Tóth Máriának nincs ilyen).
  await plan.getByRole('button', { name: 'Új előírás' }).click()
  await plan.getByLabel('Mit ír elő?').selectOption({ label: 'Testsúly' })
  await plan.getByRole('button', { name: 'Hetente' }).click()
  await plan.getByLabel('Határidő').fill('09:00')
  await plan.getByRole('button', { name: 'Mentés', exact: true }).click()
  await expect(plan).toContainText('Az előírás elmentve.')
  await expect(current).toContainText('Hetente · határidő 09:00')
  await expect(current).toContainText('előírta: Dr. Nagy Péter')

  // Módosítás: az űrlap a régi értékekkel nyílik; mentéskor a régi lezárul, és
  // ugyanarra a célra új előírás indul.
  await current.getByRole('button', { name: 'Módosítás' }).click()
  await expect(current.getByLabel('Határidő')).toHaveValue('09:00')
  await expect(current.getByRole('button', { name: 'Hetente' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  // A kezdet módosításnál nem választható: az új ma indul (review K3).
  await expect(current.getByLabel('Kezdete')).toHaveCount(0)
  await expect(current).toContainText('új indul (kezdete:')
  await current.getByRole('button', { name: 'N naponta' }).click()
  await current.getByLabel('Hány naponta').fill('3')
  // Az indoklás nem kötelező; a felület jelzi, hogy a beteg is látja.
  await expect(current).toContainText('A beteg is látja a teendői között.')
  await current
    .getByLabel('Indoklás a betegnek (nem kötelező)')
    .fill('Elég háromnaponta mérni, stabil a testsúlya.')
  await current.getByRole('button', { name: 'Mentés módosításként' }).click()
  await expect(plan).toContainText('Az előírás módosítva.')

  // A váltás az új előírásnál látszik, a régi halványan a korábbiak között.
  await expect(current).toHaveCount(1)
  await expect(current).toContainText('3 naponta · határidő 09:00')
  await expect(current).toContainText(/Módosítva .+: hetente → 3 naponta/)
  await expect(past).toHaveCount(1)
  await expect(past).toContainText('Módosítva')
  // Az indoklás a lezárt (régi) előírásnál halványan látszik.
  await expect(past).toContainText('Indoklás: „Elég háromnaponta mérni, stabil a testsúlya.”')
})

test('a beteg a teendői közt látja a módosítást és az indoklást', async ({ page }) => {
  const notice = await weightNotice(page)
  await expect(notice).toHaveCount(1)
  await expect(notice).toContainText(
    /Az előírás módosult \(.+\): mostantól 3 naponta, határidő 09:00\./,
  )
  await expect(notice).toContainText(
    'Az orvos indoklása: „Elég háromnaponta mérni, stabil a testsúlya.”',
  )
  // Az új előírás teendője is ott van (ma még nincs testsúlymérés).
  await expect(page.locator('.pulse-task').filter({ hasText: 'Testsúly' })).toContainText(
    'Esedékes.',
  )
})

test('követési terv, orvos: visszavonás megerősítéssel és indoklással', async ({ page }) => {
  const { plan, current, past } = await openPlan(page)
  await current.getByRole('button', { name: 'Visszavonás' }).click()
  await expect(current).toContainText('Biztosan visszavonod?')
  await current.getByLabel('Indoklás a betegnek (nem kötelező)').fill('Egyelőre nem kell mérni.')
  await current.getByRole('button', { name: 'Visszavonás' }).click()
  await expect(plan).toContainText('Az előírás visszavonva.')
  await expect(current).toHaveCount(0)
  await expect(past).toHaveCount(2)
  await expect(past.last()).toContainText('Visszavonva')
  await expect(past.last()).toContainText('Indoklás: „Egyelőre nem kell mérni.”')
})

test('a beteg a visszavonást látja, a teendő eltűnik', async ({ page }) => {
  const notice = await weightNotice(page)
  // A módosítás és a visszavonás egy láncban: egyetlen jelzés, a végállapottal.
  await expect(notice).toHaveCount(1)
  await expect(notice).toContainText(/Az orvos visszavonta ezt az előírást \(.+\)\./)
  await expect(notice).toContainText('Az orvos indoklása: „Egyelőre nem kell mérni.”')
  await page.locator('.pulse-task').first().waitFor()
  await expect(page.locator('.pulse-task').filter({ hasText: 'Testsúly' })).toHaveCount(0)
})

// A beteg szabályai az adatlap Szabályok fülén (M3, A4).
async function openRules(page: Page) {
  await login(page, 'dr.nagy@pulse.example')
  await expect(page).toHaveURL(/\/doctor$/)
  await page.getByRole('link', { name: 'Tóth Mária' }).click()
  await page.getByRole('tab', { name: 'Szabályok' }).click()
  await expect(page).toHaveURL(/\?tab=rules$/)
  return page.getByRole('region', { name: 'Tóth Mária szabályai' })
}

test('szabályok, orvos: a küszöbszabály módosítása új verziót hoz létre', async ({ page }) => {
  const rules = await openRules(page)
  // A négy típus csoportban, mindegyik a leírásával; a seed szabályai a helyükön.
  for (const type of ['Küszöbszabály', 'Időablakos szabály', 'Kérdőívszabály', 'Elmaradt adat']) {
    await expect(rules.getByRole('group', { name: type })).toBeVisible()
  }
  const threshold = rules.getByRole('article', {
    name: 'Vérnyomás: Szisztolés > 180 Hgmm',
  })
  await expect(threshold).toContainText('súlyos')
  await expect(threshold).toContainText(/1\. verzió, .+ óta/)
  await expect(
    rules.getByRole('article', {
      name: 'Vérnyomás: Szisztolés > 140 Hgmm vagy Diasztolés > 90 Hgmm, legalább 3 mérésnél 7 napon belül',
    }),
  ).toBeVisible()
  await expect(
    rules.getByRole('article', {
      name: 'Vérnyomás: 2 egymást követő alkalom elmulasztva',
    }),
  ).toBeVisible()
  // Egy típuson belül a létrehozás sorrendje (a seed szabálylistája), minden
  // újraseedelés után ugyanaz.
  await expect(
    rules.getByRole('group', { name: 'Kérdőívszabály' }).getByRole('article'),
  ).toHaveText([/figyelmeztető vagy kritikus sávban/, /a\(z\) kritikus sávban/, /romlik 3/])

  // Szerkesztés: a szerkesztő az aktuális verzióval nyílik; változás nélkül nem menthető.
  await threshold.getByRole('button', { name: 'Szerkesztés' }).click()
  const editor = page.getByRole('complementary', {
    name: 'Szabály szerkesztése',
  })
  await expect(editor).toContainText('Küszöbszabály · Vérnyomás')
  await expect(editor).toContainText('1. verzió érvényes')
  // A határ segédszövege példaként mutatja a szigorú összehasonlítást.
  await expect(editor).toContainText(
    'Maga a határérték még nem riaszt, csak ami túllépi (például 140-es felső határnál',
  )
  const save = editor.getByRole('button', { name: 'Mentés 2. verzióként' })
  await expect(save).toBeDisabled()

  // Érvénytelen érték: az előnézet a hibát mutatja, a mentés tiltva marad.
  const upper = editor.getByLabel('Szisztolés felső határ')
  await upper.fill('20')
  await expect(editor).toContainText('Szisztolés: a határ 50 és 300 Hgmm közötti szám lehet.')
  await expect(save).toBeDisabled()

  // 180 → 175: az élő előnézet kiemeli a változott értéket.
  await upper.fill('175')
  await expect(editor.locator('.pd-preview')).toContainText(
    'Vérnyomás: Szisztolés > 175 Hgmm esetén súlyos riasztás.',
  )
  await expect(editor.locator('.pd-preview .chg')).toHaveText('175')
  await expect(save).toBeEnabled()
  await save.click()

  // A lista az új verziót mutatja, a szerkesztő a 2. verzióval nyílik újra, és a
  // verziólistában a régi is megmarad.
  await expect(rules).toContainText('A szabály módosítva, mostantól a(z) 2. verzió érvényes.')
  const changed = rules.getByRole('article', {
    name: 'Vérnyomás: Szisztolés > 175 Hgmm',
  })
  await expect(changed).toContainText(/2\. verzió, .+ óta/)
  await expect(
    rules.getByRole('article', { name: 'Vérnyomás: Szisztolés > 180 Hgmm' }),
  ).toHaveCount(0)
  await expect(editor).toContainText('2. verzió érvényes')
  await expect(editor.getByRole('button', { name: 'Mentés 3. verzióként' })).toBeDisabled()
  const versions = editor.locator('.pd-versions li')
  await expect(versions).toHaveCount(2)
  await expect(versions.first()).toContainText('2. verzió')
  await expect(versions.first()).toContainText('Szisztolés > 175 Hgmm, súlyos')
  await expect(versions.first()).toContainText('érvényes')
  await expect(versions.last()).toContainText('Szisztolés > 180 Hgmm, súlyos')
})

test('szabályok, orvos: új szabálynál előbb a típus választható, utána az űrlapja', async ({
  page,
}) => {
  const rules = await openRules(page)
  await rules.getByRole('button', { name: 'Új szabály' }).click()
  const picker = page.getByRole('complementary', {
    name: 'Milyen típusú szabály legyen?',
  })
  for (const type of ['Küszöbszabály', 'Időablakos szabály', 'Kérdőívszabály', 'Elmaradt adat']) {
    await expect(picker.getByRole('button', { name: new RegExp(`^${type}`) })).toBeVisible()
  }
  await picker.getByRole('button', { name: /^Elmaradt adat/ }).click()

  // Az elmaradt adat űrlapja: célpont (mérés vagy kérdőív) és az elmulasztások száma.
  const editor = page.getByRole('complementary', { name: 'Új szabály' })
  await expect(editor).toContainText('Elmaradt adat · Vérnyomás')
  await editor.getByLabel('Mit figyeljen?').selectOption({ label: 'Közérzet' })
  await expect(editor.locator('.pd-preview')).toContainText(
    'Közérzet: 2 egymást követő alkalom elmulasztva esetén közepes riasztás.',
  )
  await expect(editor.getByRole('button', { name: 'Mentés 1. verzióként' })).toBeEnabled()
  // Mentés nélkül vissza: a lista nem változik.
  await editor.getByRole('button', { name: 'Mégse' }).click()
  await expect(page.getByRole('complementary', { name: 'Új szabály' })).toHaveCount(0)
  await expect(
    rules.getByRole('group', { name: 'Elmaradt adat' }).getByRole('article'),
  ).toHaveCount(1)
})

// --- Riasztás-életút (M3, A6) ---------------------------------------------------------

// A Riasztások oldal szűrője: a gomb neve a darabszámmal együtt, pl. „Új (2)".
const alertFilter = (page: Page, name: string) =>
  page.getByRole('group', { name: 'Szűrés állapot szerint' }).getByRole('button', { name })
const alertRows = (page: Page) =>
  page.getByRole('region', { name: 'Nyitott riasztások' }).locator('.al-row')

// A Riasztások oldal tördelése (csak megnézi, adatot nem módosít): a régi hibás
// szélességeken (950: oldalsáv nélkül, keskeny oszlop; 1000: oldalsávval, ahol a
// „mi történt" oszlop összecsukódott és vízszintes görgetés volt; 1265: oldalsávval,
// a szabály sora törik) nincs vízszintes görgetés, a „mi történt" szövege nem lóg rá
// az értékre, és a szabálysor „·" elválasztója nem áll egyedül a sor elején vagy végén.
test('Riasztások oldal: a sorok tördelése keskenyebb ablakban sem hibás', async ({ page }) => {
  await login(page, 'dr.kovacs@pulse.example')
  await expect(page).toHaveURL(/\/doctor$/)
  await page.goto('/doctor/alerts')
  await expect(alertRows(page).first()).toBeVisible()
  await page.evaluate(() => document.fonts.ready)

  for (const width of [950, 1000, 1265]) {
    await page.setViewportSize({ width, height: 900 })
    const layout = await page.evaluate(() => {
      const ink = (el: Element) => {
        const range = document.createRange()
        range.selectNodeContents(el)
        return [...range.getClientRects()].filter((r) => r.width > 0 && r.height > 0)
      }
      const overlaps = (a: DOMRect, b: DOMRect) =>
        Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 &&
        Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1
      const problems: string[] = []
      let dots = 0
      for (const row of document.querySelectorAll('.al-row')) {
        const what = row.querySelector('.al-what')!
        const value = row.querySelector('.al-val')!
        if (ink(what).some((a) => ink(value).some((b) => overlaps(a, b))))
          problems.push(`átfedés: ${what.textContent}`)
        // A szabálysor karakterei soronként (a szóközök nélkül): a „·" ne legyen
        // egy sor első vagy utolsó karaktere.
        const meta = what.querySelector('.pd-meta')!
        const lines: { top: number; chars: { left: number; ch: string }[] }[] = []
        const walker = document.createTreeWalker(meta, NodeFilter.SHOW_TEXT)
        for (let node = walker.nextNode(); node; node = walker.nextNode()) {
          const text = node.textContent ?? ''
          for (let i = 0; i < text.length; i++) {
            if (/\s/.test(text[i])) continue
            const range = document.createRange()
            range.setStart(node, i)
            range.setEnd(node, i + 1)
            const r = range.getClientRects()[0]
            if (!r) continue
            const line = lines.find((l) => Math.abs(l.top - r.top) < 4)
            if (line) line.chars.push({ left: r.left, ch: text[i] })
            else lines.push({ top: r.top, chars: [{ left: r.left, ch: text[i] }] })
          }
        }
        for (const { chars } of lines) {
          chars.sort((a, b) => a.left - b.left)
          if (chars.some((c) => c.ch === '·')) dots++
          if (chars[0].ch === '·' || chars[chars.length - 1].ch === '·')
            problems.push(`árva „·": ${meta.textContent}`)
        }
      }
      return {
        scroll: document.documentElement.scrollWidth - window.innerWidth,
        dots,
        problems,
      }
    })
    expect(layout.scroll, `vízszintes görgetés ${width} px-en`).toBeLessThanOrEqual(0)
    expect(layout.problems, `${width} px`).toEqual([])
    // A mérés tényleg a „·"-ot tartalmazó szabálysorokat nézte.
    expect(layout.dots, `${width} px`).toBeGreaterThan(0)
  }
})

test('Riasztások oldal: szűrés állapot szerint, a sorból az adatlapra, ott megtekintett lesz', async ({
  page,
}) => {
  await login(page, 'dr.kovacs@pulse.example')
  await expect(page).toHaveURL(/\/doctor$/)
  const nav = page.getByRole('navigation', { name: 'Menü' })
  const alertsLink = nav.getByRole('link', { name: /Riasztások/ })
  // A jelvény a felelős nélküli nyitott riasztások száma (Varga Béla 2, Szabó János 2).
  await expect(alertsLink).toContainText('4')
  await alertsLink.click()
  await expect(page).toHaveURL(/\/doctor\/alerts$/)
  await expect(page.getByRole('heading', { name: 'Riasztások' })).toBeVisible()

  // Szabó János riasztásai a korábbi adatlap-megnyitáskor megtekintettek lettek,
  // Varga Béláé még újak; felelős még egyiknek sincs.
  await expect(alertFilter(page, 'Mind (4)')).toHaveAttribute('aria-pressed', 'true')
  await expect(alertFilter(page, 'Felelősnél (0)')).toBeVisible()
  await alertFilter(page, 'Megtekintve (2)').click()
  await expect(alertRows(page)).toHaveCount(2)
  for (const row of await alertRows(page).all()) {
    await expect(row).toContainText('Szabó János')
    await expect(row).toContainText('Megtekintve')
    await expect(row).toContainText('Nincs felelős')
  }
  await alertFilter(page, 'Új (2)').click()
  await expect(alertRows(page)).toHaveCount(2)
  // Elöl a súlyosabb: Varga Béla küszöbriasztása.
  const first = alertRows(page).first()
  await expect(first).toContainText('Varga Béla')
  await expect(first).toContainText('Vérnyomás a határ fölött')
  // A szabály sora a cím alatt, elválasztó nélkül (nem marad „·" a cím végén).
  await expect(first.locator('.al-what .pd-meta')).toHaveText('Küszöbszabály, 1. verzió · súlyos')

  // A sorból az adatlapra: a felület a két új riasztást megtekintettnek jelöli.
  const seen = page.waitForResponse(
    (r) => r.url().includes('/seen') && r.request().method() === 'POST',
  )
  await first.click()
  await expect(page).toHaveURL(/\/doctor\/patients\//)
  expect((await seen).status()).toBe(200)
  const card = page.getByRole('article', { name: 'Vérnyomás a határ fölött' }).first()
  await expect(card.locator('.pd-step.done')).toHaveCount(2)
  // Mindkét kártyáról eltűnt az „Új” jelölés (mindkét megtekintés beérkezett).
  await expect(page.locator('main article.pd-alert')).toHaveCount(2)
  await expect(page.locator('main .pd-chip')).toHaveCount(0)

  await alertsLink.click()
  await expect(alertFilter(page, 'Új (0)')).toBeVisible()
  await expect(alertFilter(page, 'Megtekintve (4)')).toBeVisible()
})

test('riasztás-életút, orvos: felelőshöz rendelés, lezárás indoklással és betegüzenettel', async ({
  page,
}) => {
  await login(page, 'dr.kovacs@pulse.example')
  await expect(page).toHaveURL(/\/doctor$/)
  await page.getByRole('link', { name: 'Szabó János' }).click()
  const main = page.locator('main')
  const card = main.getByRole('article', { name: 'Vérnyomás a határ fölött' })
  // A megtekintés az első megnyitáskor megtörtént: az életút második lépése kész.
  await expect(card.locator('.pd-step.done')).toHaveCount(2)
  await expect(card.locator('.pd-step.now')).toContainText('Felelőshöz rendelve')

  // Felelőshöz rendelés: a beteg orvosai közül, alapból a belépett orvos.
  await card.getByRole('button', { name: 'Felelőshöz rendelés' }).click()
  const owner = card.getByLabel('Felelős')
  await expect(owner.locator('option:checked')).toHaveText('Dr. Kovács Éva (én)')
  await card.getByRole('button', { name: 'Hozzárendelés' }).click()
  await expect(card).toContainText('Felelős: Dr. Kovács Éva')
  await expect(card.getByRole('button', { name: 'Felelőshöz rendelés' })).toHaveCount(0)
  await expect(card.locator('.pd-step.done')).toHaveCount(3)
  await expect(main.locator('.pd-status')).toContainText('ebből 1 felelősnél')

  // Lezárás: indoklás nélkül hibaüzenet; gyorsválasztó + szöveg, és üzenet a betegnek.
  await card.getByRole('button', { name: 'Lezárás…' }).click()
  const dialog = page.getByRole('dialog', { name: 'Riasztás lezárása' })
  await expect(dialog).toContainText('Vérnyomás a határ fölött · Szabó János')
  await dialog.getByRole('button', { name: 'Lezárás', exact: true }).click()
  await expect(dialog).toContainText('Az indoklás kötelező.')
  const quick = dialog.getByRole('button', { name: 'Telefonon egyeztetve' })
  await quick.click()
  const reason = dialog.getByRole('textbox', { name: /^Indoklás/ })
  await expect(reason).toHaveValue('Telefonon egyeztetve.')
  await expect(quick).toHaveAttribute('aria-pressed', 'true')
  await reason.fill('Telefonon egyeztetve. A gyógyszerelés marad, kontroll két hét múlva.')
  await expect(dialog).toContainText('A beteg a Teendőim oldalon olvassa. Válaszolni nem tud rá.')
  await dialog
    .getByRole('textbox', { name: /^Visszajelzés a betegnek/ })
    .fill('Átnéztem a méréseit, a gyógyszerelés marad. Két hét múlva újra beszélünk.')
  await dialog.getByRole('button', { name: 'Lezárás', exact: true }).click()
  await expect(dialog).toHaveCount(0)

  // A kártya lezárt alakra vált: ki és mikor zárta le, az indoklás, kinyitható történet.
  const closed = main.getByRole('article', { name: 'Vérnyomás a határ fölött, lezárva' })
  await expect(closed).toContainText(/Lezárva .+ · Dr\. Kovács Éva/)
  await expect(closed).toContainText('A gyógyszerelés marad, kontroll két hét múlva.')
  await closed.getByText(/Eseménytörténet/).click()
  const timeline = closed.locator('.pd-timeline')
  await expect(timeline.locator('li').first()).toContainText('Lezárva · Dr. Kovács Éva')
  await expect(timeline.locator('li').first()).toContainText('Indoklás: „Telefonon egyeztetve.')
  await expect(timeline).toContainText('Felelőshöz rendelve · felelős: Dr. Kovács Éva')
  await expect(timeline).toContainText('Megtekintve · Dr. Kovács Éva')

  // A kérdőív-riasztás lezárása közvetlenül a megtekintettből (a lépés kihagyható).
  const other = main.locator('article.pd-alert:not(.closed)')
  await expect(other).toHaveCount(1)
  await other.getByRole('button', { name: 'Lezárás…' }).click()
  await dialog.getByRole('button', { name: 'Nem igényel beavatkozást' }).click()
  await dialog.getByRole('button', { name: 'Lezárás', exact: true }).click()
  await expect(dialog).toHaveCount(0)
  await expect(main.locator('article.pd-alert:not(.closed)')).toHaveCount(0)

  // Lezárás után a státusz Kezelve, amíg megerősítő adat nem érkezik (07-es dokumentum).
  await expect(main.locator('.pd-status')).toContainText('Kezelve')
  const nav = page.getByRole('navigation', { name: 'Menü' })
  await nav.getByRole('link', { name: /Betegeim/ }).click()
  await expect(page).toHaveURL(/\/doctor$/)
  // A lista előbb a gyorsítótárból mutatja a lezárás előtti állapotot, és csak utána frissül.
  await expect
    .poll(async () => (await rowsText(page)).map((r) => r.split(' ')[0]))
    .toEqual(['Súlyos', 'Adathiány', 'Kezelve', 'Rendben'])
  const rows = await rowsText(page)
  expect(rows[2]).toContain('Szabó János')
  expect(rows[2]).toContain('Dr. Kovács Éva lezárta, megerősítő adat még nem érkezett')
  // Két lezárás ugyanattól az orvostól: az ok egyszer szerepel.
  expect(rows[2].split('lezárta')).toHaveLength(2)
})

test('a beteg a Teendőim oldalon látja az orvos visszajelzését', async ({ page }) => {
  await login(page, 'szabo.janos@pulse.example')
  await expect(page).toHaveURL(/\/patient$/)
  const feedback = page.getByRole('region', { name: 'Visszajelzések az orvosodtól' })
  await expect(feedback.locator('.pulse-msg')).toHaveCount(1)
  await expect(feedback).toContainText(
    /Dr\. Kovács Éva\s*visszajelzése a\(z\) vérnyomás-riasztás lezárásakor · \S+/,
  )
  await expect(feedback).toContainText(
    'Átnéztem a méréseit, a gyógyszerelés marad. Két hét múlva újra beszélünk.',
  )
  // A belső indoklás nem a betegnek szól.
  await expect(page.locator('main')).not.toContainText('kontroll két hét múlva')
})

// --- Mérésjavítás (M3, A7) ------------------------------------------------------------

test('mérésjavítás, beteg: javítás az Előzményeim-ből, a felülírt sor jelölve marad', async ({
  page,
}) => {
  await login(page, 'varga.bela@pulse.example')
  await expect(page).toHaveURL(/\/patient$/)
  await page.getByRole('link', { name: 'Előzményeim', exact: true }).click()
  await expect(page).toHaveURL(/\/patient\/history$/)

  // A 180 fölötti mérés (a küszöbriasztás kiváltója) sorában a „Javítás”.
  const original = history(page).filter({ hasText: '186/104 Hgmm' })
  await expect(original).toHaveCount(1)
  await original.getByRole('button', { name: /^186\/104 Hgmm \(.+\) javítása$/ }).click()

  // A rögzítő-űrlap a mostani értékekkel nyílik, a pótlás sávjának mintájára jelölve;
  // a mérés ideje nem módosítható (nincs időmező).
  const form = page.getByRole('region', { name: 'Javítás' })
  await expect(form).toContainText(/Javítás: a\(z\) .+-i vérnyomásmérés értékeit módosítod/)
  await expect(form.getByLabel('Szisztolés (felső érték)')).toHaveValue('186')
  await expect(form.getByLabel('Diasztolés (alsó érték)')).toHaveValue('104')
  await expect(form.getByLabel('A mérés ideje')).toHaveCount(0)
  await form.getByLabel('Szisztolés (felső érték)').fill('168')
  await form.getByLabel('Diasztolés (alsó érték)').fill('99')
  await form.getByRole('button', { name: 'Javítás mentése' }).click()

  // Megerősítés; az űrlap bezárul.
  await expect(page.getByText('A javítás elmentve.')).toBeVisible()
  await expect(page.getByText(/186\/104 → 168\/99 Hgmm/)).toBeVisible()
  await expect(form).toHaveCount(0)

  // A felülírt sor szürkén, áthúzva, „javítva” címkével marad, és nem javítható újra;
  // a javított érték új sorként, javíthatóan áll fölötte.
  const superseded = page.locator('.pulse-history li.superseded')
  await expect(superseded).toHaveCount(1)
  await expect(superseded).toContainText('javítva')
  await expect(superseded.locator('s')).toHaveText('186/104')
  await expect(superseded.getByRole('button')).toHaveCount(0)
  const fixed = history(page).filter({ hasText: '168/99 Hgmm' })
  await expect(fixed).toHaveCount(1)
  await expect(fixed.getByRole('button', { name: /javítása$/ })).toBeVisible()
})

test('mérésjavítás, orvos: „Kiváltó adat javítva” a kártyán, a javítás az eseménysorban', async ({
  page,
}) => {
  await login(page, 'dr.kovacs@pulse.example')
  await expect(page).toHaveURL(/\/doctor$/)
  // A jelölés nem állapot: Varga Béla továbbra is Súlyos, elöl.
  await page.locator('.pulse-prow').first().waitFor()
  const [first] = await rowsText(page)
  expect(first.startsWith('Súlyos')).toBe(true)
  expect(first).toContain('Varga Béla')

  await page.getByRole('link', { name: 'Varga Béla' }).click()
  const main = page.locator('main')
  const threshold = main.locator('article.pd-alert').filter({ hasText: 'Küszöbszabály' })
  const window = main.locator('article.pd-alert').filter({ hasText: 'Időablakos szabály' })
  await expect(threshold).toHaveCount(1)
  // Mindkét riasztás kiváltói közt ott volt a javított mérés; automatikus lezárás nincs.
  await expect(threshold.locator('.pd-chip-warn')).toHaveText('Kiváltó adat javítva')
  await expect(window.locator('.pd-chip-warn')).toHaveText('Kiváltó adat javítva')
  await expect(threshold.getByRole('button', { name: 'Lezárás…' })).toBeVisible()

  // Az eseménysorban: melyik értékből melyik lett, és a feltétel az aktuális verzió
  // szerint. A 168 a 180-as küszöb alatt van, a 7 napos ablakban viszont 140 fölött.
  await threshold.getByText(/Eseménytörténet/).click()
  const timeline = threshold.locator('.pd-timeline')
  await expect(timeline.locator('li').first()).toContainText(
    'Kiváltó adat javítva · 186/104 → 168/99 Hgmm · a feltétel már nem teljesül · Varga Béla',
  )
  await window.getByText(/Eseménytörténet/).click()
  await expect(window.locator('.pd-timeline')).toContainText(
    'Kiváltó adat javítva · 186/104 → 168/99 Hgmm · a feltétel továbbra is teljesül',
  )
  await expect(window.locator('.pd-timeline li').first()).toContainText('Ismételt aktiválódás')

  // Az adatlap mérés-táblázata a betegoldalival azonos módon jelöli a felülírt sort.
  await main.getByRole('group', { name: 'Nézet' }).getByRole('button', { name: 'Táblázat' }).click()
  const row = main.locator('.pd-tbl tr.superseded')
  await expect(row).toHaveCount(1)
  await expect(row).toContainText('javítva')
  await expect(row.locator('s')).toHaveText(['186', '104'])
})
