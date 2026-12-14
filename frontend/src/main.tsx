import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import './HackMateApp.css'
import HackMateApp from './HackMateApp.jsx'
import './HackMateTheme.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <HackMateApp />
  </StrictMode>,
)
