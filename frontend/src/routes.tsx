import { lazy, Suspense, useEffect, useState } from 'react'
import { ArrowUpRight, BarChart3, BellRing, Database, Gamepad2, Gavel, LayoutDashboard, LogOut, MapPin, Menu, PanelLeft, ShieldCheck, Swords, Trophy, User, Users, Wallet, X } from 'lucide-react'
import { Link, Navigate, NavLink, Outlet, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { motion } from 'motion/react'
import { Brand, Empty, Loading, ThemeToggle } from './ui'
import { useSession } from './session'
import { useApi } from './api'

const Landing = lazy(() => import('./public').then(m => ({default:m.Landing})))
const Discover = lazy(() => import('./public').then(m => ({default:m.Discover})))
const TournamentDetail = lazy(() => import('./public').then(m => ({default:m.TournamentDetail})))
const MatchPublic = lazy(() => import('./public').then(m => ({default:m.MatchPublic})))
const AuthPage = lazy(() => import('./auth-page').then(m => ({default:m.AuthPage})))
const Dashboard = lazy(() => import('./dashboards').then(m => ({default:m.Dashboard})))
const Analytics = lazy(() => import('./dashboards').then(m => ({default:m.Analytics})))
const Profile = lazy(() => import('./dashboards').then(m => ({default:m.Profile})))
const Crud = lazy(() => import('./crud').then(m => ({default:m.Crud})))
const Directory = lazy(() => import('./crud').then(m => ({default:m.Directory})))
const QueryCenter = lazy(() => import('./query-center'))
const Integration = lazy(() => import('./integration'))
const Finance = lazy(() => import('./operations').then(m => ({default:m.Finance})))
const Entries = lazy(() => import('./operations').then(m => ({default:m.Entries})))
const MatchDesk = lazy(() => import('./operations').then(m => ({default:m.MatchDesk})))
const Cases = lazy(() => import('./operations').then(m => ({default:m.Cases})))
const CaseDetail = lazy(() => import('./operations').then(m => ({default:m.CaseDetail})))
const Admin = lazy(() => import('./operations').then(m => ({default:m.Admin})))
const TeamDesk = lazy(() => import('./operations').then(m => ({default:m.TeamDesk})))

function PublicLayout() {
  const [menu,setMenu] = useState(false)
  const {session} = useSession()
  const signup = useApi<{signup_open:boolean}>('/config').data?.signup_open
  const location = useLocation()
  const auth = ['/login','/signup'].includes(location.pathname)
  const links = [['/','Home'],['/tournaments','Tournaments'],['/teams','Teams'],['/players','Players']]
  return <>
    <a href="#page" className="skip">Skip to content</a>
    <header className="navbar"><div className="container nav-inner"><Brand/>
      <nav className="nav-links" aria-label="Public navigation">{links.map(([to,label]) => <NavLink end={to === '/'} key={to} to={to}>{label}</NavLink>)}</nav>
      <div className="nav-actions"><ThemeToggle/>{session ? <Link className="btn primary nav-cta" to="/app">Workspace <ArrowUpRight size={16}/></Link> : <>
        {signup && <Link className="plain" to="/login">Sign in</Link>}<Link className="btn primary nav-cta" to={signup ? '/signup' : '/login'}>{signup ? 'Join ArenaX' : 'Sign in'} <ArrowUpRight size={16}/></Link></>}
        <button className="icon-button menu-trigger" onClick={() => setMenu(m => !m)} aria-label={menu ? 'Close navigation' : 'Open navigation'} aria-expanded={menu}>{menu ? <X size={20}/> : <Menu size={20}/>}</button>
      </div></div>
      {menu && <motion.nav className="mobile-nav" aria-label="Mobile navigation" initial={{opacity:0,y:-8}} animate={{opacity:1,y:0}}>
        {[...links,...(session ? [['/app','Workspace']] : [['/login','Sign in'],...(signup ? [['/signup','Join ArenaX']] : [])])].map(([to,label]) => <Link key={to} to={to} onClick={() => setMenu(false)}>{label}</Link>)}
      </motion.nav>}
    </header>
    <div id="page"><Outlet/></div>
    {!auth && <footer className="footer"><div className="container footer-inner"><Brand compact/><p>Competitive esports. Tournament operations and official results.</p><div className="actions"><Link to="/tournaments">Tournaments</Link><Link to={session ? '/app' : '/login'}>{session ? 'Workspace' : 'Sign in'}</Link></div></div></footer>}
  </>
}

const workspaceLinks = [
  {to:'/app',label:'Overview',Icon:LayoutDashboard},
  {to:'/app/teams',label:'My teams',Icon:Users,role:'PLAYER'},
  {to:'/app/events',label:'Event studio',Icon:Trophy,role:'ORGANISER'},
  {to:'/app/finance',label:'Finance',Icon:Wallet,role:'ORGANISER'},
  {to:'/app/cases',label:'Integrity desk',Icon:Gavel},
  {to:'/app/analytics',label:'Performance',Icon:BarChart3},
  {to:'/app/games',label:'Game titles',Icon:Gamepad2,role:'ADMIN'},
  {to:'/app/venues',label:'Venues',Icon:MapPin,role:'ADMIN'},
  {to:'/app/query',label:'Query Center',Icon:Database,role:'ADMIN'},
  {to:'/app/integration',label:'Integration',Icon:BellRing,role:'ADMIN'},
  {to:'/app/admin',label:'Administration',Icon:ShieldCheck,role:'ADMIN'},
  {to:'/app/profile',label:'Profile',Icon:User},
]
function Workspace() {
  const {session,logout} = useSession()
  const location = useLocation()
  const navigate = useNavigate()
  const [collapsed,setCollapsed] = useState(false)
  const [mobile,setMobile] = useState(false)
  if (!session) return <Navigate to={`/login?next=${encodeURIComponent(location.pathname)}`} replace/>
  const links = workspaceLinks.filter(l => !l.role || session.user.roles.includes(l.role))
  const label = links.find(l => l.to === location.pathname)?.label || 'Competition desk'
  async function signout() { try { await logout() } finally {navigate('/login',{replace:true})} }
  return <div className={`workspace ${collapsed ? 'collapsed' : ''} ${mobile ? 'mobile-open' : ''}`}>
    {mobile && <button className="sidebar-backdrop" aria-label="Close workspace menu" onClick={() => setMobile(false)}/>}
    <aside className="sidebar" aria-label="Workspace"><Brand compact to="/app"/>
      <nav className="side-links">{links.map(({to,label,Icon}) => <NavLink end={to === '/app'} key={to} to={to} onClick={() => setMobile(false)} title={label} className="side-link"><Icon size={17}/><span>{label}</span></NavLink>)}</nav>
      <div className="sidebar-foot"><NavLink className="side-link" to="/tournaments"><Swords size={17}/><span>Public tournaments</span></NavLink></div>
    </aside>
    <div className="workspace-main"><header className="appbar"><div className="actions">
      <button className="icon-button workspace-desktop" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} onClick={() => setCollapsed(c => !c)}><PanelLeft size={18}/></button>
      <button className="icon-button workspace-mobile" aria-expanded={mobile} aria-label="Open workspace menu" onClick={() => setMobile(true)}><Menu size={18}/></button>
      <span className="muted">Workspace / {label}</span></div>
      <div className="actions"><ThemeToggle/><Link to="/app/profile" title="Profile"><strong>{session.user.display_name}</strong></Link><button className="icon-button" aria-label="Sign out" onClick={() => void signout()}><LogOut size={17}/></button></div>
    </header><motion.main className="app-content" key={location.pathname} initial={{opacity:.72,y:5}} animate={{opacity:1,y:0}} transition={{duration:.24}}><Outlet/></motion.main></div>
  </div>
}

function Gate({role}: {role:string}) {
  const {session} = useSession()
  return session?.user.roles.includes(role) ? <Outlet/> : <Empty title="Access restricted">Your account does not have permission to open this workspace.</Empty>
}
function ScrollTop() {
  const {pathname} = useLocation()
  useEffect(() => { window.scrollTo({top:0,behavior:'instant'}) },[pathname])
  return null
}
export function App() {
  return <><ScrollTop/><Suspense fallback={<div className="container public-page"><Loading/></div>}><Routes>
    <Route element={<PublicLayout/>}>
      <Route index element={<Landing/>}/><Route path="tournaments" element={<Discover/>}/><Route path="tournaments/:id" element={<TournamentDetail/>}/>
      <Route path="matches/:id" element={<MatchPublic/>}/><Route path="login" element={<AuthPage/>}/><Route path="signup" element={<AuthPage signup/>}/>
      <Route path="teams/:id?" element={<Directory kind="teams"/>}/><Route path="players/:id?" element={<Directory kind="players"/>}/>
      <Route path="*" element={<main className="container public-page"><Empty title="Page not found"><Link to="/">Return to ArenaX</Link></Empty></main>}/>
    </Route>
    <Route path="app" element={<Workspace/>}>
      <Route index element={<Dashboard/>}/><Route path="analytics" element={<Analytics/>}/><Route path="profile" element={<Profile/>}/>
      <Route path="matches/:id" element={<MatchDesk/>}/><Route path="cases" element={<Cases/>}/><Route path="cases/:id" element={<CaseDetail/>}/>
      <Route element={<Gate role="PLAYER"/>}><Route path="teams" element={<Crud key="teams" kind="teams"/>}/><Route path="teams/:id" element={<TeamDesk/>}/></Route>
      <Route element={<Gate role="ORGANISER"/>}>
        <Route path="events" element={<Crud key="tournaments" kind="tournaments"/>}/><Route path="events/:id" element={<Entries/>}/>
        <Route path="finance/:id?" element={<Finance/>}/>
      </Route>
      <Route element={<Gate role="ADMIN"/>}>
        <Route path="games" element={<Crud key="game-titles" kind="game-titles"/>}/><Route path="venues" element={<Crud key="venues" kind="venues"/>}/>
        <Route path="query" element={<QueryCenter/>}/><Route path="integration" element={<Integration/>}/><Route path="admin" element={<Admin/>}/>
      </Route>
      <Route path="*" element={<Empty title="Workspace page not found"/>}/>
    </Route>
  </Routes></Suspense></>
}
