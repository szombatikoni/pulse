import { ActionIcon, useComputedColorScheme, useMantineColorScheme } from '@mantine/core'
import { Moon, Sun } from '@phosphor-icons/react'
import { useTranslation } from 'react-i18next'

/** Témaváltó: sötét témában nap (a világosra vált), világosban hold (a sötétre).
 * A hozzáférhető név azt mondja, mire vált. A választást a Mantine színséma-kezelője
 * menti a localStorage-ba (main.tsx); a <html> data-mantine-color-scheme attribútuma
 * azonnal átvált, a színeket a tokenek (index.css) követik. Másodlagos, szürke gomb,
 * a kijelentkezés mellett és a belépőoldalon. */
export function ThemeToggle({ className, size = 30 }: { className?: string; size?: number }) {
  const { t } = useTranslation()
  const { setColorScheme } = useMantineColorScheme()
  const scheme = useComputedColorScheme('dark')
  const light = scheme === 'light'
  const label = t(light ? 'layout.toDark' : 'layout.toLight')
  return (
    <ActionIcon
      variant="default"
      size={size}
      className={className ? `pulse-theme-toggle ${className}` : 'pulse-theme-toggle'}
      aria-label={label}
      title={label}
      onClick={() => setColorScheme(light ? 'dark' : 'light')}
    >
      {light ? <Moon size={17} aria-hidden="true" /> : <Sun size={17} aria-hidden="true" />}
    </ActionIcon>
  )
}
