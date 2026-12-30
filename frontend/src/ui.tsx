import { useEffect, useRef, useState, type ReactNode } from 'react'
import { ArrowRight, CircleAlert, Inbox, Moon, Sun, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { motion, useReducedMotion } from 'motion/react'
import { ApiError, pretty } from './api'

export function ThemeToggle() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || 'dark')
  useEffect(() => {
    const sync = () => setTheme(document.documentElement.dataset.theme || 'dark')
    window.addEventListener('arenax-theme',sync)
    return () => window.removeEventListener('arenax-theme',sync)
  }, [])
  function toggle() {
    const next = theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = next
    try { localStorage.setItem('arenax-theme', next) } catch { /* Theme remains active for this page. */ }
    window.dispatchEvent(new Event('arenax-theme'))
  }
  return <button className="icon-button" type="button" aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`} onClick={toggle}>{theme === 'dark' ? <Sun size={19}/> : <Moon size={19}/>}</button>
}

export function Brand({to = '/', compact = false}: {to?: string; compact?: boolean}) {
  return <Link to={to} className={`brand ${compact ? 'brand-compact' : ''}`} aria-label="ArenaX home">
    <img src="/brand/emblem.png" alt="" width="36" height="36"/><span>Arena<span>X</span></span>
  </Link>
}
export function Badge({ status }: {status: string}) {
  const tone = ['OPEN','ACTIVE','VERIFIED','CONFIRMED','APPROVED','FINALIZED','UP','SETTLED','COMPLETED'].includes(status)
    ? 'good' : ['PENDING','LOCKED','DISPUTED','STALE_OR_DRIFTED'].includes(status) ? 'warn' :
      ['CANCELLED','DISABLED','FAILED','WITHDRAWN','DOWN'].includes(status) ? 'bad' : 'info'
  return <span className={`badge ${tone}`}><i/>{pretty(status)}</span>
}
export function Empty({title = 'Nothing to show yet', children}: {title?: string; children?: ReactNode}) {
  return <div className="state"><Inbox size={25}/><strong>{title}</strong>{children && <p>{children}</p>}</div>
}
export function ErrorState({error, retry}: {error: unknown; retry?: () => void}) {
  return <div className="error" role="alert"><CircleAlert size={18}/><div>{error instanceof Error ? error.message : 'The request failed.'}{error instanceof ApiError && error.requestId && <small>Request {error.requestId}</small>}</div>{retry && <button className="btn quiet" onClick={retry}>Retry</button>}</div>
}
export function Loading() { return <div className="loading" aria-busy="true" aria-label="Loading"><i/><i/><i/></div> }
export function Reveal({ children, className }: {children: ReactNode; className?: string}) {
  const reduced = useReducedMotion()
  return <motion.div className={className} initial={reduced ? false : {opacity:0,y:18}} whileInView={{opacity:1,y:0}}
    viewport={{once:true,margin:'-25px'}} transition={{duration:.55,ease:[.22,1,.36,1]}}>{children}</motion.div>
}
export function Dialog({title, children, close}: {title: string; children: ReactNode; close: () => void}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dialog = ref.current
    dialog?.showModal()
    return () => dialog?.close()
  }, [])
  return <dialog ref={ref} onCancel={e => {e.preventDefault(); close()}} aria-label={title}>
    <div className="dialog-head"><h2>{title}</h2><button className="icon-button" aria-label="Close dialog" onClick={close}><X size={20}/></button></div>
    {children}
  </dialog>
}
export function Heading({eyebrow, title, description, children}: {eyebrow?: string; title: string; description?: string; children?: ReactNode}) {
  return <header className="page-heading"><div>{eyebrow && <div className="eyebrow">{eyebrow}</div>}<h1>{title}</h1>{description && <p>{description}</p>}</div>{children}</header>
}
export function ArrowLink({to,children}: {to:string;children:ReactNode}) {
  return <Link className="btn quiet" to={to}>{children}<ArrowRight size={16}/></Link>
}
