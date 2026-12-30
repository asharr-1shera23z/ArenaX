import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import { MotionConfig } from 'motion/react'
import '@fontsource-variable/inter'
import '@fontsource-variable/space-grotesk'
import './styles.css'
import { SessionProvider } from './session'
import { App } from './routes'

const client = new QueryClient({defaultOptions:{queries:{staleTime:30_000},mutations:{retry:false}}})
createRoot(document.getElementById('root')!).render(
  <StrictMode><QueryClientProvider client={client}><MotionConfig reducedMotion="user"><BrowserRouter>
    <SessionProvider><App/></SessionProvider>
  </BrowserRouter></MotionConfig></QueryClientProvider></StrictMode>,
)
