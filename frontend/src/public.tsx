import { useState, type FormEvent } from 'react'
import { ArrowDown, ArrowRight, ArrowUpRight, CalendarDays, ChevronRight, Crosshair, Gamepad2, Grid2X2, List, MapPin, Radar, Search, ShieldCheck, Swords, Trophy, Users } from 'lucide-react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { motion } from 'motion/react'
import { api, date, money, pretty, resource, useApi, type Bracket as BracketData, type Featured, type Page, type Platform, type Row, type Title, type Tournament } from './api'
import { ArrowLink, Badge, Empty, ErrorState, Heading, Loading, Reveal } from './ui'
import { useSession } from './session'
import { Table } from './table'
import { Action } from './forms'

const heroMotion = {initial:{opacity:0,y:22}, animate:{opacity:1,y:0}}

function EventCard({event, subtitle, index = 0}: {event: Featured & {capacity?:number;confirmed_count?:number}; subtitle?: string; index?: number}) {
  return <Link className="event-card" to={`/tournaments/${event.tournament_id}`}>
    <div className={`event-art tint-${index % 3}`}><Badge status={event.status}/><Swords size={86} strokeWidth={.95}/><span className="event-corner"><ArrowUpRight size={21}/></span></div>
    <div className="event-body"><span className="event-meta">{subtitle || 'Upcoming competition'}</span><h3>{event.name}</h3>
      {event.capacity !== undefined && event.confirmed_count !== undefined && <p className="event-capacity">{event.confirmed_count} of {event.capacity} entries confirmed</p>}
      <div className="event-foot"><span><CalendarDays size={15}/>{date(event.start_at)}</span><strong>{event.fee_paisa ? money(event.fee_paisa) : 'Free entry'}</strong></div></div>
  </Link>
}

export function Landing() {
  const totals = useApi<Platform>('/platform')
  const featured = useApi<{items:Featured[]}>('/featured')
  const recent = useApi<Page<Tournament>>('/tournaments?sort=desc&limit=3')
  const games = useApi<Page<Title>>('/game-titles?limit=6')
  const measures = [
    {label:'Tournaments', key:'tournaments', Icon:Trophy, color:'purple'},
    {label:'Registered players',key:'players', Icon:Users, color:'blue'},
    {label:'Active teams',key:'teams', Icon:ShieldCheck, color:'mint'},
    {label:'Finalized matches',key:'finalized_matches', Icon:Crosshair, color:'amber'},
  ] as const
  return <>
    <section className="hero">
      <div className="hero-image"/><div className="hero-film"/><div className="hero-grid"/>
      <div className="container hero-frame">
        <motion.div {...heroMotion} transition={{duration:.6}} className="hero-kicker"><span/><span>Competitive esports platform</span></motion.div>
        <h1><motion.span {...heroMotion} transition={{duration:.68,delay:.08}}>ENTER THE</motion.span><motion.em {...heroMotion} transition={{duration:.72,delay:.17}}>ARENA.</motion.em></h1>
        <motion.div {...heroMotion} transition={{duration:.7,delay:.26}}>
          <p>Find your next tournament, assemble a roster, and follow every round to the final result.</p>
          <div className="hero-actions"><Link className="btn primary" to="/tournaments">Explore tournaments <ArrowUpRight size={20}/></Link>
            <Link className="btn hero-secondary" to="/signup">Create account <ChevronRight size={17}/></Link></div>
        </motion.div>
        <a className="hero-scroll" href="#competitions" aria-label="Scroll to featured competitions"><ArrowDown size={17}/></a>
      </div>
    </section>
    <div className="container stat-wrap">
      {totals.error ? <ErrorState error={totals.error} retry={() => void totals.refetch()}/> :
        <div className="stats">{measures.map(({label,key,Icon,color}) => <div className="stat" key={key}>
          <span className={`stat-icon ${color}`}><Icon size={22}/></span><div><strong>{totals.data ? totals.data[key].toLocaleString() : '—'}</strong><span>{label}</span></div></div>)}</div>}
    </div>
    <section id="competitions" className="container landing-section">
      <Reveal className="section-title"><div><div className="eyebrow"><span/> The competition floor</div><h2>Featured tournaments</h2></div><ArrowLink to="/tournaments">Browse all tournaments</ArrowLink></Reveal>
      {featured.isLoading ? <Loading/> : featured.error ? <ErrorState error={featured.error}/> : <>
        {featured.data?.items.length ? <div className="events-grid">{featured.data.items.slice(0,3).map((event,i) => <Reveal key={event.tournament_id}><EventCard event={event} index={i}/></Reveal>)}</div> : <Empty title="No upcoming open tournaments">Browse published events to see schedules and results.</Empty>}
      </>}
      {recent.data?.items.filter(event => !featured.data?.items.some(f => f.tournament_id === event.tournament_id)).length ? <>
        <h3 className="recent-title">Recently listed</h3><div className="recent-list">
          {recent.data.items.filter(event => !featured.data?.items.some(f => f.tournament_id === event.tournament_id)).map(event => <Link key={event.tournament_id} to={`/tournaments/${event.tournament_id}`}><span><Trophy size={17}/>{event.name}</span><Badge status={event.status}/><span>{date(event.start_at)}</span><ArrowRight size={17}/></Link>)}</div>
      </> : null}
    </section>
    <section className="band"><div className="container landing-section"><Reveal className="section-title"><div><div className="eyebrow"><span/> Find your discipline</div><h2>Pick your game</h2></div></Reveal>
      {games.isLoading ? <Loading/> : games.error ? <ErrorState error={games.error}/> : <div className="games-grid">{games.data?.items.map(game => <Link key={game.title_id} to={`/tournaments?game=${game.title_id}`}><Gamepad2 size={23}/><div><strong>{game.name}</strong>{game.publisher && <small>{game.publisher}</small>}</div><ArrowUpRight size={17}/></Link>)}</div>}
    </div></section>
    <section className="container landing-section"><Reveal className="section-title"><div><div className="eyebrow"><span/> From entry to final</div><h2>How ArenaX works</h2></div></Reveal>
      <div className="steps">{[
        [Radar,'Find a competition','Browse online and LAN events by game and registration status.'],
        [Users,'Enter with your roster','Register solo or as a team, and follow the status of your entry.'],
        [Trophy,'Follow the bracket','Check schedules, follow advancement, and see officially finalized results.'],
      ].map(([Icon,label,description]) => {const Symbol = Icon as typeof Radar; return <article key={String(label)}><Symbol size={25}/><h3>{String(label)}</h3><p>{String(description)}</p></article>})}</div>
      <div className="join-band"><div><h2>Ready to compete?</h2><p>Set up a player profile and find a competition that fits your game.</p></div><Link className="btn primary" to="/signup">Create account <ArrowUpRight size={17}/></Link></div>
    </section>
  </>
}

export function Discover() {
  const [params,setParams] = useSearchParams()
  const [text,setText] = useState(params.get('search') || '')
  const [list,setList] = useState(false)
  const [cursors,setCursors] = useState<(number | undefined)[]>([undefined])
  const titles = useApi<Page<Title>>('/game-titles?limit=100')
  const search = params.get('search') || ''
  const game = params.get('game') || ''
  const status = params.get('status') || ''
  const format = params.get('format') || ''
  const sort = params.get('sort') || 'desc'
  const events = useApi<Page<Tournament>>(resource('/tournaments',{search,title_id:game,status,sort,format,cursor:cursors.at(-1),limit:9}))
  function change(key:string,value:string) {
    const next = new URLSearchParams(params)
    if (value) next.set(key,value); else next.delete(key)
    setCursors([undefined]); setParams(next)
  }
  return <main className="container public-page"><Heading eyebrow="Competition directory" title="Find your arena" description="Discover online and LAN tournaments, check entry requirements, and follow the results."/>
    <form className="filters" onSubmit={e => {e.preventDefault(); change('search',text)}}>
      <label className="search-field"><Search size={18}/><input aria-label="Search tournaments" placeholder="Search tournaments" value={text} onChange={e => setText(e.target.value)}/></label>
      <button className="btn secondary">Search</button>
      <select aria-label="Filter game" value={game} onChange={e => change('game',e.target.value)}><option value="">All games</option>{titles.data?.items.map(t => <option key={t.title_id} value={t.title_id}>{t.name}</option>)}</select>
      <select aria-label="Filter status" value={status} onChange={e => change('status',e.target.value)}><option value="">All statuses</option>{['OPEN','LOCKED','IN_PROGRESS','COMPLETED','SETTLED','CANCELLED'].map(s => <option key={s} value={s}>{pretty(s)}</option>)}</select>
      <select aria-label="Filter format" value={format} onChange={e => change('format',e.target.value)}><option value="">All formats</option><option value="SINGLE_ELIM">Single elimination</option><option value="LEAGUE">League</option></select>
      <select aria-label="Sort tournaments" value={sort} onChange={e => change('sort',e.target.value)}><option value="desc">Newest listed</option><option value="asc">Oldest listed</option></select>
      <button type="button" className="icon-button" aria-label={list ? 'Show cards' : 'Show list'} onClick={() => setList(!list)}>{list ? <Grid2X2 size={18}/> : <List size={18}/>}</button>
    </form>
    {events.isLoading ? <Loading/> : events.error ? <ErrorState error={events.error} retry={() => void events.refetch()}/> : events.data?.items.length ?
      <div className={list ? 'events-list' : 'events-grid'}>{events.data.items.map((event,i) => <EventCard key={event.tournament_id} event={event} index={i} subtitle={[titles.data?.items.find(t => t.title_id === event.title_id)?.name,pretty(event.format),event.modality].filter(Boolean).join(' · ')}/>)}</div> :
      <Empty title="No tournaments match these filters">Try another game, format, or search term.</Empty>}
    <div className="pagination"><button className="btn secondary" disabled={cursors.length < 2} onClick={() => setCursors(c => c.slice(0,-1))}>Previous</button><span>Page {cursors.length}</span><button className="btn secondary" disabled={events.data?.nextCursor == null} onClick={() => setCursors(c => [...c,events.data!.nextCursor!])}>Next</button></div>
  </main>
}

export function Bracket({data}: {data: BracketData}) {
  const [zoom,setZoom] = useState(1)
  const [stage,setStage] = useState<number|null>(null)
  const selected = stage ?? data.stages[0]?.stage_id
  const live = data.matches.filter(m => m.stage_id === selected)
  if (!live.length) return <Empty title="Fixtures have not been published"/>
  const rounds = [...new Set(live.map(m => m.round_no))].sort((a,b) => a-b)
  const width = rounds.length * 265, height = Math.max(154,...rounds.map(r => live.filter(m => m.round_no === r).length * 128))
  const coords = new Map(live.map(m => {
    const group = live.filter(other => other.round_no === m.round_no)
    return [m.match_id,{x: rounds.indexOf(m.round_no)*265+12,y:54+group.findIndex(other => other.match_id === m.match_id)*(height/group.length)}]
  }))
  return <section className="panel bracket-panel">
    <div className="panel-head"><h2>{data.stages.find(s => s.stage_id === selected)?.format === 'LEAGUE' ? 'League rounds' : 'Competition bracket'}</h2><div className="actions">
      <select aria-label="Stage" value={selected} onChange={e => setStage(Number(e.target.value))}>{data.stages.map(s => <option key={s.stage_id} value={s.stage_id}>{s.name}</option>)}</select>
      <button className="icon-button" aria-label="Zoom out" onClick={() => setZoom(z => Math.max(.6,z-.1))}>−</button>
      <button className="icon-button" aria-label="Zoom in" onClick={() => setZoom(z => Math.min(1.5,z+.1))}>+</button></div></div>
    <div className="bracket-scroll" tabIndex={0} aria-label="Scrollable competition bracket">
      <div style={{width:width*zoom,height:(height+60)*zoom}}>
        <div className="bracket-canvas" style={{width,height:height+60,transform:`scale(${zoom})`}}>
          <svg aria-hidden="true" width={width} height={height+60}>{data.links.map(link => {
            const a = coords.get(link.source_match_id), b = coords.get(link.target_match_id)
            if (!a || !b) return null
            const end = b.y+(link.target_slot === 1 ? 48 : 74)
            return <path key={link.source_match_id} d={`M${a.x+222} ${a.y+59} H${a.x+242} V${end} H${b.x}`} fill="none" stroke="var(--accent-strong)" strokeWidth="1.3"/>
          })}</svg>
          {rounds.map((r,i) => <span className="round-label" key={r} style={{left:i*265+12}}>Round {r}</span>)}
          {live.map(m => <Link to={`/matches/${m.match_id}`} className="bracket-match" key={m.match_id} style={{left:coords.get(m.match_id)?.x,top:coords.get(m.match_id)?.y}}>
            <span>Match {m.match_id}<small>{pretty(m.status)}</small></span>
            {[1,2].map(slot => { const id = data.slots.find(s => s.match_id === m.match_id && s.slot_no === slot)?.registration_id
              return <div key={slot} className={id && id === m.winner_registration_id ? 'winner' : ''}>{id ? `Entry #${id}` : 'Awaiting entrant'}{id && id === m.winner_registration_id ? <Trophy size={13}/> : null}</div> })}
          </Link>)}
        </div>
      </div>
    </div>
  </section>
}

export function TournamentDetail() {
  const { id } = useParams()
  const {session} = useSession()
  const [tab,setTab] = useState('Bracket')
  const [entry,setEntry] = useState('')
  const [message,setMessage] = useState('')
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState<unknown>(null)
  const path = `/tournaments/${id}`
  const event = useApi<Tournament & {confirmed_count?:number}>(path)
  const bracket = useApi<BracketData>(path+'/bracket',undefined,!!event.data)
  const standing = useApi<{items:Row[];complete?:boolean;official?:boolean}>(path+'/leaderboard',undefined,!!event.data && tab === 'Standings')
  const prizes = useApi<{items:Row[]}>(path+'/prizes',undefined,!!event.data && tab === 'Prizes')
  const mine = useApi<{items:{competitor_id:number;team_id:number|null}[]}>('/me/competitors',session?.token,!!session?.user.roles.includes('PLAYER'))
  const entries = useApi<{items:Row[]}>(path+'/registrations',session?.token,!!session && !!event.data)
  async function apply(e:FormEvent) {
    e.preventDefault(); setBusy(true); setError(null); setMessage('')
    try {
      await api(path+'/registrations',{token:session?.token,method:'POST',body:{competitor_id:Number(entry)}})
      setMessage('Registration submitted. Track it below.'); await entries.refetch(); await event.refetch()
    } catch (err) {setError(err)} finally {setBusy(false)}
  }
  if (event.isLoading) return <main className="container public-page"><Loading/></main>
  if (!event.data) return <main className="container public-page"><ErrorState error={event.error}/></main>
  const t = event.data
  return <main className="container public-page">
    <Link to="/tournaments" className="back-link">← Tournament directory</Link>
    <div className="detail-hero"><div className="detail-decoration"><Swords size={155} strokeWidth={.65}/></div>
      <Badge status={t.status}/><h1>{t.name}</h1><p>{pretty(t.format)} · {t.entry_type === 'TEAM' ? 'Team competition' : 'Solo competition'}</p>
      <div className="actions"><span><CalendarDays size={16}/> {date(t.start_at)}</span><span><MapPin size={16}/> {t.modality}{t.platform ? ' · '+t.platform : ''}</span></div>
    </div>
    <div className="event-summary">
      <div><span>Capacity</span><strong>{t.confirmed_count !== undefined ? `${t.confirmed_count} / ${t.capacity}` : t.capacity}</strong></div>
      <div><span>Entry fee</span><strong>{money(t.fee_paisa)}</strong></div>
      <div><span>Roster size</span><strong>{t.roster_size}</strong></div>
      <div><span>Registration deadline</span><strong>{date(t.deadline)}</strong></div>
    </div>
    {t.status === 'OPEN' && <section className="panel panel-pad"><h2>Enter this tournament</h2>
      {!session ? <Link className="btn primary" to={`/login?next=${path}`}>Sign in to register <ArrowRight size={16}/></Link> : mine.data ? <form className="actions" onSubmit={apply}>
        <select required aria-label="Competitor" value={entry} onChange={e => setEntry(e.target.value)}><option value="">Select competitor</option>
          {mine.data.items.filter(c => !!c.team_id === (t.entry_type === 'TEAM')).map(c => <option key={c.competitor_id} value={c.competitor_id}>{c.team_id ? `Team #${c.team_id}` : 'My solo entry'}</option>)}</select>
        <button className="btn primary" disabled={busy || !entry}>Submit registration</button></form> : <p className="muted">Registration requires a player profile or team captain.</p>}
      {error != null && <ErrorState error={error}/>}<p role="status">{message}</p></section>}
    {!!entries.data?.items.length && <section className="panel panel-pad"><h2>Your accessible entries</h2><Table rows={entries.data.items} action={row=>t.status==='OPEN'&&session?.user.roles.includes('PLAYER')&&['PENDING','CONFIRMED'].includes(String(row.status)) ?
      <Action className="btn danger" spec={{title:'Withdraw entry',path:path+`/registrations/${row.registration_id}/withdraw`,note:'Withdraw the selected entry. Refunds are handled separately by the organiser.'}}/>:null}/></section>}
    <div className="tabs" aria-label="Event views">{['Bracket','Schedule','Standings','Prizes','Rules'].map(name => <button key={name} aria-pressed={tab === name} onClick={() => setTab(name)}>{name === 'Bracket' && t.format === 'LEAGUE' ? 'Rounds' : name}</button>)}</div>
    {tab === 'Bracket' && (bracket.isLoading ? <Loading/> : bracket.data ? <Bracket data={bracket.data}/> : <ErrorState error={bracket.error}/>)}
    {tab === 'Schedule' && (bracket.isLoading ? <Loading/> : bracket.data?.matches.length ? <div className="recent-list">{bracket.data.matches.map(m =>
      <Link key={m.match_id} to={`/matches/${m.match_id}`}><span>Match {m.match_id} · Round {m.round_no}</span><Badge status={m.status}/><span>{date(m.scheduled_at)}</span><ArrowRight size={17}/></Link>)}</div> : <Empty title="No scheduled matches"/>)}
    {tab === 'Standings' && (standing.isLoading ? <Loading/> : standing.error ? <ErrorState error={standing.error}/> :
      <section className="panel panel-pad">
        {standing.data?.complete != null && <><h2>{standing.data.official ? 'Official league standings' : 'Provisional league standings'}</h2>
          <p>Three points per series win. Ties use game difference, games won, then lowest registration ID.</p></>}
        <Table rows={standing.data?.items || []} headers={standing.data?.complete != null ?
          ['rank','registration_id','played','wins','losses','points','games_for','games_against','game_difference','placement'] : undefined}/>
      </section>)}
    {tab === 'Prizes' && (prizes.isLoading ? <Loading/> : prizes.error ? <ErrorState error={prizes.error}/> :
      <Table rows={(prizes.data?.items || []).map(r => ({placement:r.placement,prize:money(Number(r.amount_paisa))}))}/>)}
    {tab === 'Rules' && <section className="panel panel-pad"><h2>Entry and competition rules</h2>
      <ul className="rules-list"><li>{t.entry_type==='SOLO' ? 'One competitor per solo entry.' : `Exactly ${t.roster_size} eligible players per team entry.`}</li>
        <li>Registration closes {new Date(t.deadline).toLocaleString()}. The organiser confirms eligible entries up to capacity.</li>
        <li>{t.format==='SINGLE_ELIM' ? 'Matches use single elimination. Official winners advance to the next linked match.' : 'Each entrant plays each other entrant once. Only finalized series count toward standings.'}</li>
        <li>Official results require independent verification and clearance of the dispute window.</li></ul></section>}
  </main>
}

export function MatchPublic() {
  const {id} = useParams()
  const {session} = useSession()
  const info = useApi<Row & {scores:Row[]}>(`/matches/${id}`)
  const tournament = info.data?.tournament_id
  const player = !!session?.user.roles.includes('PLAYER')
  const bracket = useApi<BracketData>(`/tournaments/${tournament}/bracket`,undefined,!!tournament&&player)
  const entries = useApi<{items:Row[]}>(`/tournaments/${tournament}/registrations`,session?.token,!!tournament&&player)
  const slots = bracket.data?.slots.filter(s=>s.match_id===Number(id)&&entries.data?.items.some(e=>e.registration_id===s.registration_id))||[]
  const telemetry = useApi<{items:Row[]}>(`/matches/${id}/telemetry`,undefined,info.data?.status === 'FINALIZED')
  return <main className="container public-page"><Heading eyebrow="Competition" title={`Match ${id}`} description={info.data ? pretty(String(info.data.status)) : undefined}>
    {session?.user.roles.some(r=>['REFEREE','ORGANISER'].includes(r)) && <ArrowLink to={`/app/matches/${id}`}>Open match desk</ArrowLink>}</Heading>
    {slots.length>0 && <section className="panel panel-pad"><h2>Participant actions</h2><div className="actions">
      {['SCHEDULED','CHECKED_IN'].includes(String(info.data?.status))&&slots.map(s=><Action key={s.slot_no} spec={{title:`Check in slot ${s.slot_no}`,path:`/matches/${id}/slots/${s.slot_no}/check-in`,method:'PUT'}}/>)}
      {info.data?.status==='VERIFIED_PENDING_WINDOW'&&<Action spec={{title:'File dispute',path:`/matches/${id}/disputes`,fields:[{name:'reason',label:'Reason',type:'textarea',maxLength:300}]}}/>}
    </div></section>}
    {info.isLoading ? <Loading/> : info.error ? <ErrorState error={info.error}/> : <section className="panel panel-pad"><h2>Official scores</h2><Table rows={info.data?.scores || []}/></section>}
    {telemetry.data && <section className="panel panel-pad"><h2>Published game telemetry</h2><Table rows={telemetry.data.items}/></section>}
  </main>
}
