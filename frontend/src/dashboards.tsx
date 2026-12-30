import { useState } from 'react'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Link } from 'react-router-dom'
import { api, date, money, pretty, resource, useApi, type Identity, type Row } from './api'
import { useSession } from './session'
import { displayMoney } from './crud'
import { Empty, ErrorState, Heading, Loading } from './ui'
import { Table } from './table'
import { Action, Fields, amount } from './forms'

type Data = Record<string, Row[]|string|number>
const palette=['var(--accent-strong)','var(--blue)','var(--mint)','var(--amber)','var(--pink)','var(--cyan)']
const tooltip={background:'var(--surface)',border:'1px solid var(--line)',color:'var(--text)',borderRadius:8}
export function Bars({rows,label,keyName,value}: {rows:Row[];label:string;keyName:string;value:string}) {
  return <section className="panel panel-pad"><h2>{label}</h2>{rows.length ? <div className="chart" role="img" aria-label={label}>
    <ResponsiveContainer width="100%" height="100%"><BarChart data={rows} margin={{top:12,bottom:5,left:0,right:12}}>
      <CartesianGrid stroke="var(--line)" vertical={false}/><XAxis dataKey={keyName} stroke="var(--muted)" tick={{fontSize:11}}/><YAxis stroke="var(--muted)" tick={{fontSize:11}} width={45}/>
      <Tooltip contentStyle={tooltip} labelStyle={{color:'var(--text)'}} itemStyle={{color:'var(--text)'}} cursor={{fill:'var(--elevated)'}}/><Bar dataKey={value} radius={[6,6,0,0]}>{rows.map((_,i)=><Cell key={i} fill={palette[i%palette.length]}/>)}</Bar>
    </BarChart></ResponsiveContainer></div> : <Empty/>}</section>
}
const asRows = (data:Data|undefined,key:string) => Array.isArray(data?.[key]) ? data[key] as Row[] : []
export function Dashboard() {
  const {session}=useSession()
  const [start,setStart]=useState('')
  const [end,setEnd]=useState('')
  const dashboard=useApi<Data>(resource('/dashboard',{start:start ? new Date(start+'T00:00:00').toISOString():undefined,end:end ? new Date(end+'T00:00:00').toISOString():undefined}),session?.token)
  const q=dashboard.data
  const status=asRows(q,'statuses')
  const ledger=asRows(q,'capacity_finance')
  const cases=asRows(q,'dispute_trend')
  const matches=asRows(q,'match_statuses')
  const upcoming=asRows(q,'upcoming')
  const assignments=asRows(q,'assignments')
  return <><Heading eyebrow="ArenaX workspace" title={`Welcome, ${session?.user.display_name}`} description={session?.user.roles.map(pretty).join(' · ')}/>
    <div className="filters"><label className="field"><span>Events from</span><input type="date" value={start} onChange={e=>setStart(e.target.value)}/></label>
      <label className="field"><span>Events before</span><input type="date" value={end} onChange={e=>setEnd(e.target.value)}/></label></div>
    {dashboard.isLoading ? <Loading/> : dashboard.error ? <ErrorState error={dashboard.error}/> : <>
      {q?.statuses && <div className="metric-grid">{[
        ['Tournaments',status.reduce((n,r)=>n+Number(r.events),0)],
        ['Confirmed entries',ledger.reduce((n,r)=>n+Number(r.confirmed_count),0)],
        ['Gross receipts',money(ledger.reduce((n,r)=>n+Number(r.gross_paisa),0))],
        ['Refunds',money(ledger.reduce((n,r)=>n+Number(r.refunded_paisa),0))],
      ].map(([label,value])=><div className="metric" key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>}
      {q?.statuses && <div className="two-col"><section className="panel panel-pad"><h2>Event mix</h2>{status.length ? <div className="chart" role="img" aria-label="Tournament counts by status"><ResponsiveContainer>
        <PieChart><Pie data={status.map(r=>({...r,status:pretty(String(r.status))}))} dataKey="events" nameKey="status" innerRadius="43%" outerRadius="76%">{status.map((_,i)=><Cell key={i} fill={palette[i%palette.length]}/>)}</Pie><Tooltip contentStyle={tooltip} itemStyle={{color:'var(--text)'}}/><Legend wrapperStyle={{fontSize:11}}/></PieChart>
      </ResponsiveContainer></div> : <Empty/>}</section><Bars rows={matches} label="Match status" keyName="status" value="matches"/></div>}
      {q?.dispute_trend && <section className="panel panel-pad"><h2>Disputes by UTC month</h2>{cases.length ? <div className="chart" role="img" aria-label="Disputes by UTC month"><ResponsiveContainer>
        <AreaChart data={cases} margin={{left:4,right:15,top:10,bottom:5}}><defs><linearGradient id="case-fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="var(--accent-strong)" stopOpacity={.7}/><stop offset="100%" stopColor="var(--accent-strong)" stopOpacity={.08}/></linearGradient></defs><XAxis dataKey="month_key" stroke="var(--muted)"/><YAxis stroke="var(--muted)" width={38}/><Tooltip contentStyle={tooltip}/><Area type="monotone" dataKey="cases" stroke="var(--accent-strong)" fill="url(#case-fill)"/></AreaChart>
      </ResponsiveContainer></div> : <Empty/>}</section>}
      <section className="panel panel-pad"><h2>Upcoming competitions</h2>{upcoming.length ? <div className="recent-list">{upcoming.map(e=><Link key={String(e.tournament_id)} to={`/tournaments/${e.tournament_id}`}><span>{String(e.name)}</span><span>{date(String(e.start_at))}</span></Link>)}</div> : <Empty/>}</section>
      {q?.entries && <section className="panel panel-pad"><h2>My confirmed roster and results</h2><Table rows={asRows(q,'entries')} action={r=><Link className="btn quiet" to={`/tournaments/${r.tournament_id}`}>Tournament</Link>}/></section>}
      {q?.assignments && <section className="panel panel-pad"><h2>Assigned matches</h2><Table rows={assignments} action={r=><Link className="btn quiet" to={`/app/matches/${r.match_id}`}>Match desk</Link>}/></section>}
      {q?.funding && <section className="panel panel-pad"><h2>Sponsor funding</h2>
        <Action spec={{title:'Submit sponsorship',path:'/sponsorships',fields:[
          {name:'sponsor_id',label:'Sponsor ID',type:'number',min:1},
          {name:'registration_id',label:'Registration ID',type:'number',min:1},
          {name:'pkr',label:'Amount (PKR)',type:'number',min:.01,step:.01},
        ],body:({pkr,...row})=>({...row,amount_paisa:amount(pkr)})}}/>
        <Table rows={displayMoney(asRows(q,'funding'))}/></section>}
    </>}
  </>
}
export function Analytics() {
  const {session}=useSession()
  const [tab,setTab]=useState('maps')
  const data=useApi<Data>('/analytics/performance',session?.token)
  const activity=useApi<{items:Row[]}>('/me/activity',session?.token,!!session?.user.roles.includes('PLAYER'))
  const maps=asRows(data.data,'maps').map(r=>({games:Number(r.games),map:String((r._id as Row)?.map||''),title:String((r._id as Row)?.title||'')}))
  const rows=tab==='maps'?maps.map(({title,map,games})=>({title,map,games})):asRows(data.data,tab)
  return <><Heading eyebrow="MongoDB telemetry" title="Performance center" description="Aggregations include synthetic fixture telemetry from the demonstration database."/>
    <div className="tabs">{['maps','kills','kd','assists','rounds'].map(n=><button key={n} aria-pressed={tab===n} onClick={()=>setTab(n)}>{n==='kd'?'Kill / death':pretty(n)}</button>)}</div>
    {data.isLoading ? <Loading/> : data.error ? <ErrorState error={data.error}/> : <>{tab==='maps' && <Bars rows={maps} label="Games by map" keyName="map" value="games"/>}
      {tab==='kills' && <Bars rows={rows.slice(0,10)} label="Top ten Valorant kill totals" keyName="_id" value="kills"/>}
      <section className="panel panel-pad"><h2>{pretty(tab)} results</h2><Table rows={rows}/></section></>}
    {activity.data && <section className="panel panel-pad"><h2>My player activity</h2><Table rows={activity.data.items}/></section>}
  </>
}
export function Profile() {
  const {session,update}=useSession()
  const [error,setError]=useState<unknown>(null)
  const [notice,setNotice]=useState('')
  const [busy,setBusy]=useState(false)
  const eligible=useApi<{eligible:boolean;active_bans:Row[]}>('/me/eligibility',session?.token,!!session?.user.roles.includes('PLAYER'))
  async function save(row:Row) {
    setBusy(true);setError(null);setNotice('')
    try {update(await api<Identity>('/me',{token:session?.token,method:'PATCH',body:row}));setNotice('Profile updated.')}
    catch(cause){setError(cause)}finally{setBusy(false)}
  }
  return <><Heading title="My profile" description={session?.user.roles.map(pretty).join(' · ')}/>
    <section className="panel panel-pad"><h2>Display information</h2><Fields fields={[{label:'Display name',name:'display_name',maxLength:80}]} initial={{display_name:session?.user.display_name}} onSubmit={r=>void save(r)} busy={busy} button="Update profile"/>
      {error!=null&&<ErrorState error={error}/>}<p className="success" role="status">{notice}</p></section>
    {eligible.data && <section className="panel panel-pad"><h2>Eligibility</h2><p>{eligible.data.eligible?'Eligible to register':'Active restrictions apply'}</p>{!eligible.data.eligible&&<Table rows={eligible.data.active_bans}/>}</section>}
  </>
}
