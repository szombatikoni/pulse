import { createTheme, type CSSVariablesResolver, type MantineColorsTuple } from '@mantine/core'

// Felületterv, 2026-10-30 (docs/design/felulet_2026-10-30): sötét téma, meleg
// szürke rétegek; a fő gomb teli fehér, sötét felirattal. 2026-12: kapcsolható
// világos téma (a jóváhagyott világos paletta): ott a fő gomb sötét, világos felirattal.
// A Mantine színsémája (data-mantine-color-scheme a <html>-en) dönti el, melyik
// paletta él; a saját tokenek az index.css-ben ugyanehhez az attribútumhoz kötöttek.

// Az akciószín: sötét témában a 6. árnyalat (#f2ede6, törtfehér), világosban a 9.
// (#221f1c, majdnem fekete); a 8. a világos téma rámutatási színe. A felirat színét
// az index.css adja (--pulse-on-accent), mert a Mantine alapból fehér szöveget tenne rá.
const paper: MantineColorsTuple = [
  '#ffffff',
  '#fdfcfa',
  '#faf8f5',
  '#f7f4ef',
  '#f5f1eb',
  '#f3efe8',
  '#f2ede6',
  '#ddd6cc',
  '#3d3833',
  '#221f1c',
]

// A Mantine sötét skálája a terv tokenjeiből: 0 = szöveg, 2 = halvány szöveg,
// 4 = keret, 5 = semleges gomb, 6 = kiemelt felület és mezők, 7 = oldalháttér,
// 8 = oldalsáv.
const dark: MantineColorsTuple = [
  '#f4efe9',
  '#d6cec5',
  '#aaa198',
  '#7b736a',
  '#413b36',
  '#3a3531',
  '#2a2724',
  '#1a1816',
  '#141210',
  '#100e0d',
]

// Világos témában a Mantine a szürke (gray) skálát használja a dark helyett. Ezt a
// világos paletta meleg árnyalataira cseréljük (0 = legvilágosabb, 9 = szöveg), így a
// Mantine-elemek (mezők, választók, „subtle” gombok) nem hidegszürkék.
const warmGray = [
  '#f7f4ef',
  '#f0ebe4',
  '#e3ddd4',
  '#e0dad1',
  '#c9c1b6',
  '#8a8279',
  '#655e56',
  '#3d3833',
  '#2a2724',
  '#1a1816',
]

/** A téma választásának kulcsa a localStorage-ban (értéke „light” vagy „dark”). Az
 * index.html első kirajzolás előtti szkriptje ugyanezt a kulcsot olvassa. */
export const THEME_STORAGE_KEY = 'pulse-color-scheme'

const fontFamily = "'Instrument Sans Variable', system-ui, -apple-system, 'Segoe UI', sans-serif"
const serif = "'Source Serif 4 Variable', Georgia, 'Times New Roman', serif"

export const theme = createTheme({
  primaryColor: 'paper',
  primaryShade: { light: 9, dark: 6 },
  colors: { paper, dark },
  defaultRadius: 'md',
  radius: { xs: '4px', sm: '6px', md: '8px', lg: '12px', xl: '16px' },
  fontFamily,
  headings: { fontFamily: serif, fontWeight: '500' },
})

/** A Mantine saját szemantikus változói világos témában a világos paletta szerint
 * (háttér, szöveg, halvány szöveg, alapgomb, mezőkeret); a sötét téma változatlan. A
 * hibaszöveg (c="red", Alert) világosban sötétebb pirosat kap, hogy a kontraszt
 * legalább 4,5:1 legyen; a sárga figyelmeztetés a Figyelem színét. */
export const cssVariablesResolver: CSSVariablesResolver = () => ({
  variables: {},
  dark: {},
  light: {
    ...Object.fromEntries(warmGray.map((c, i) => [`--mantine-color-gray-${i}`, c])),
    '--mantine-color-body': '#f4f1ec',
    '--mantine-color-text': '#1a1816',
    '--mantine-color-bright': '#1a1816',
    '--mantine-color-dimmed': '#655e56',
    '--mantine-color-placeholder': '#766f66',
    '--mantine-color-default': '#e3ddd4',
    '--mantine-color-default-hover': '#d8d1c7',
    '--mantine-color-default-color': '#1a1816',
    '--mantine-color-default-border': '#8a8279',
    '--mantine-color-disabled': '#ebe6df',
    '--mantine-color-disabled-color': '#766f66',
    '--mantine-color-disabled-border': '#e0dad1',
    '--mantine-primary-color-contrast': '#f7f3ed',
    '--mantine-color-error': '#b3204a',
    '--mantine-color-red-text': '#b3204a',
    '--mantine-color-red-light-color': '#b3204a',
    '--mantine-color-yellow-light-color': '#7a5600',
  },
})
