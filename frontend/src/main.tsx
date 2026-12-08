import '@fontsource-variable/instrument-sans'
import '@fontsource-variable/source-serif-4/opsz.css'
import '@mantine/core/styles.css'
import './index.css'
import './i18n'

import { localStorageColorSchemeManager, MantineProvider } from '@mantine/core'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { ApiError } from './api/client'
import App from './App.tsx'
import { cssVariablesResolver, theme, THEME_STORAGE_KEY } from './theme'

// A választott téma (light/dark) a böngésző localStorage-ában; a Mantine kezelője
// try/catch-csel olvas és ír, így tiltott tárolónál is a sötét alapértelmezés marad.
// Az első kirajzolás előtt az index.html szkriptje állítja be ugyanebből a kulcsból.
const colorSchemeManager = localStorageColorSchemeManager({ key: THEME_STORAGE_KEY })

// Újrapróbálkozás csak szerver- vagy hálózati hibánál: a 4xx (pl. 403 idegen
// betegnél) ismételve is ugyanaz lenne.
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (failureCount, error) =>
        !(error instanceof ApiError && error.status < 500) && failureCount < 2,
    },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <MantineProvider
      theme={theme}
      defaultColorScheme="dark"
      colorSchemeManager={colorSchemeManager}
      cssVariablesResolver={cssVariablesResolver}
    >
      <QueryClientProvider client={queryClient}>
        <App />
      </QueryClientProvider>
    </MantineProvider>
  </StrictMode>,
)
