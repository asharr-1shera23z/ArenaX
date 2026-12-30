import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { money, pretty, useApi, type Bracket as BracketData, type Page, type Row, type Tournament } from './api'
import { Action, amount, type Field } from './forms'
import { ArrowLink, Badge, Empty, ErrorState, Heading, Loading } from './ui'
import { Table } from './table'
import { useSession } from './session'
import { Bracket } from './public'
import { displayMoney } from './crud'
import { Bars } from './dashboards'

const number = (name:string,label:string,min=1):Field => ({name,label,type:'number',min})
const textField = (name:string,label:string,maxLength=80):Field => ({name,label,maxLength})
const cost:Field = {...number('pkr','Amount (PKR)',0),step:.01}
const ref = textField('reference','Receipt reference')
const reason = {...textField('reason','Reason',300),type:'textarea'} as const
const list = (...values:string[]) => values.map(value=>({value,label:pretty(value)}))
const amountBody = ({pkr,...data}:Row) => ({...data,amount_paisa:amount(pkr)})
type FinanceData = {summary:Row;payments:Row[];refunds:Row[];allocations:Row[];payouts:Row[];sponsorships:Row[]}

export function Entries() {
  const {id}=useParams()
  const {session}=useSession()
  const event = useApi<Tournament & {confirmed_count:number}>(`/me/tournaments/${id}`,session?.token)
  const base=`/tournaments/${id}`
  const entries=useApi<{items:Row[]}>(base+'/registrations',session?.token,!!event.data)
  const bracket=useApi<BracketData>(base+'/bracket',undefined,!!event.data&&event.data.status!=='DRAFT')
  if (event.isLoading) return <Loading/>
  if (event.error||!event.data) return <ErrorState error={event.error}/>
  const t=event.data
  return <><Heading eyebrow="Event studio" title={t.name} description="Manage applications, receipts and competition progression."><Badge status={t.status}/></Heading>
    <div className="metric-grid">{[['Capacity',t.capacity],['Confirmed',t.confirmed_count],['Entry fee',money(t.fee_paisa)],['Format',pretty(t.format)]].map(([label,value])=><div className="metric" key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>
    <section className="panel panel-pad"><h2>Tournament controls</h2><div className="actions">
      {t.status==='DRAFT'&&<Action className="btn primary" spec={{title:'Publish tournament',path:base+'/publish',note:'Open registration for this tournament.'}}/>}
      {t.status==='OPEN'&&<Action spec={{title:t.format==='LEAGUE'?'Generate league fixtures':'Seed bracket',path:base+'/seed',note:'The registration deadline must have passed and at least two entries must be confirmed.'}}/>}
      {t.status==='IN_PROGRESS'&&t.format==='LEAGUE'&&!!bracket.data?.matches.length&&bracket.data.matches.every(m=>m.status==='FINALIZED')&&
        <Action spec={{title:'Settle league standings',path:base+'/settle',note:'Publish final placements after every fixture and dispute has been resolved.'}}/>}
      {['DRAFT','OPEN'].includes(t.status)&&<Action className="btn danger" spec={{title:'Cancel tournament',path:base+'/cancel',note:'Cancellation is available before competition begins when the ledger has no outstanding receipts.'}}/>}
      <ArrowLink to={`/app/finance/${id}`}>Finance</ArrowLink>{t.status!=='DRAFT'&&<ArrowLink to={base}>Published event</ArrowLink>}
    </div></section>
    <section className="panel panel-pad"><h2>Registration desk</h2>
      {entries.isLoading ? <Loading/> : entries.error ? <ErrorState error={entries.error}/> : <Table rows={displayMoney(entries.data?.items||[])} action={row=>row.status==='PENDING'&&t.status==='OPEN' ?
        <Action spec={{title:'Confirm receipt',path:base+`/registrations/${row.registration_id}/confirm`,fields:[{...cost,initial:t.fee_paisa/100},ref],body:amountBody,note:'Record an existing receipt against this entry.'}}/> : null}/>}
    </section>
    {bracket.data&&<><Bracket data={bracket.data}/><section className="panel panel-pad"><h2>Match operations</h2><Table rows={bracket.data.matches} headers={['match_id','round_no','scheduled_at','status']} action={row=><Link className="btn quiet" to={`/app/matches/${row.match_id}`}>Manage match</Link>}/></section></>}
  </>
}

export function Finance() {
  const {id}=useParams()
  const {session}=useSession()
  const [tab,setTab]=useState<keyof Omit<FinanceData,'summary'>>('payments')
  const [term,setTerm]=useState('')
  const [from,setFrom]=useState('')
  const [to,setTo]=useState('')
  const events=useApi<Page<Tournament>>('/me/tournaments?limit=100&sort=desc',session?.token)
  const base=`/tournaments/${id}`
  const funds=useApi<FinanceData>(base+'/finance',session?.token,!!id)
  const event=useApi<Tournament>(`/me/tournaments/${id}`,session?.token,!!id)
  const summary=funds.data?.summary
  const items=(funds.data?.[tab]||[]).filter(r=>{
    const day=String(r.recorded_at||'').slice(0,10)
    return (!term||JSON.stringify(r).toLowerCase().includes(term.toLowerCase())) &&
      (tab!=='payments'||((!from||day>=from)&&(!to||day<=to)))
  })
  return <><Heading eyebrow="Oracle ledger" title="Finance center" description="Track recorded receipts, refunds, tickets, sponsorships and payouts in Pakistani rupees."/>
    {!id ? events.isLoading ? <Loading/> : events.error ? <ErrorState error={events.error}/> :
      <section className="panel panel-pad"><h2>Select a tournament</h2><Table rows={events.data?.items||[]} headers={['name','status','capacity']} action={r=><Link className="btn quiet" to={`/app/finance/${r.tournament_id}`}>Open finance</Link>}/></section> :
      funds.isLoading ? <Loading/> : funds.error ? <ErrorState error={funds.error}/> : <>
      <div className="section-title"><h2>{event.data?.name||`Tournament ${id}`}</h2><ArrowLink to="/app/finance">Switch tournament</ArrowLink></div>
      {summary&&<><div className="metric-grid">{['gross_paisa','refunded_paisa','ticket_sales_paisa','paid_out_paisa'].map(k=><div className="metric" key={k}><span>{pretty(k.replace('_paisa',''))}</span><strong>{money(Number(summary[k]))}</strong></div>)}</div>
        <Bars rows={['gross_paisa','refunded_paisa','ticket_sales_paisa','paid_out_paisa'].map(k=>({category:pretty(k.replace('_paisa','')),pkr:Number(summary[k])/100}))} label="Ledger totals (PKR)" keyName="category" value="pkr"/></>}
      <div className="actions">
        {event.data?.status==='DRAFT'&&<Action spec={{title:'Add prize allocation',path:base+'/allocations',fields:[number('placement','Placement'),cost],body:amountBody}}/>}
        {event.data?.status==='COMPLETED'&&<Action spec={{title:'Record prize payout',path:base+'/payouts',fields:[number('placement','Placement'),number('registration_id','Winning registration ID'),ref]}}/>}
        {event.data?.modality==='LAN'&&['OPEN','LOCKED','IN_PROGRESS'].includes(event.data.status)&&<Action spec={{title:'Record ticket sale',path:base+'/tickets',fields:[number('buyer_id','Buyer user ID'),cost,ref],body:amountBody}}/>}
      </div>
      <div className="tabs">{(['payments','refunds','allocations','payouts','sponsorships'] as const).map(key=><button key={key} aria-pressed={tab===key} onClick={()=>setTab(key)}>{pretty(key)}</button>)}</div>
      <div className="filters"><input aria-label="Search financial records" placeholder="Search transactions" value={term} onChange={e=>setTerm(e.target.value)}/>{tab==='payments'&&<>
        <label className="field"><span>Recorded from</span><input type="date" value={from} onChange={e=>setFrom(e.target.value)}/></label><label className="field"><span>Recorded through</span><input type="date" value={to} onChange={e=>setTo(e.target.value)}/></label></>}</div>
      <Table rows={displayMoney(items)} action={row=>tab==='payments'&&row.status==='CONFIRMED' ? <Action spec={{title:'Record refund',path:base+`/payments/${row.payment_id}/refunds`,fields:[cost,ref,textField('reason','Reason',120)],body:amountBody}}/> :
        tab==='sponsorships'&&row.status==='PENDING' ? <Action spec={{title:'Approve funding',path:base+`/sponsorships/${row.sponsorship_id}/approve`}}/> : null}/>
    </>}
  </>
}

export function MatchDesk() {
  const {id}=useParams()
  const {session}=useSession()
  const base=`/matches/${id}`
  const desk=useApi<Row & {officials:Row[];slots:Row[];games:Row[];incidents:Row[]}>(base+'/desk',session?.token)
  const history=useApi<{revisions:Row[];games:Row[]}>(base+'/history',session?.token,!!desk.data)
  const info=desk.data
  const organiser=info?.organiser_id===session?.user.user_id && !!session?.user.roles.includes('ORGANISER')
  const official=!!info?.officials.some(r=>r.referee_id===session?.user.user_id) && !!session?.user.roles.includes('REFEREE')
  const referees=useApi<{items:Row[]}>('/referees',session?.token,organiser)
  const refField:Field={...number('referee','Referee'),options:referees.data?.items.map(u=>({value:Number(u.user_id),label:String(u.display_name)}))}
  return <><Heading eyebrow="Competition desk" title={`Match ${id}`}><ArrowLink to={base}>Public match</ArrowLink></Heading>
    {desk.isLoading ? <Loading/> : desk.error ? <ErrorState error={desk.error}/> : info && <>
      <section className="panel panel-pad"><h2>Match operations</h2><Badge status={String(info.status)}/><div className="actions">
        {organiser&&info.status==='SCHEDULED'&&<Action spec={{title:'Set schedule',path:base+'/schedule',method:'PUT',fields:[{name:'scheduled_at',label:'Scheduled time',type:'datetime-local'},{...number('best_of','Series length'),options:[1,3,5,7].map(n=>({value:n,label:`Best of ${n}`}))}]}}/>}
        {organiser&&['SCHEDULED','CHECKED_IN'].includes(String(info.status))&&<Action spec={{title:'Assign referee',path:r=>base+`/referees/${r.referee}`,method:'PUT',fields:[refField],body:()=>({})}}/>}
        {official&&info.status==='CHECKED_IN'&&<><Action spec={{title:'Record game score',path:r=>base+`/games/${r.game_no}`,method:'PUT',fields:[number('game_no','Game number'),number('score_a','Slot 1 score',0),number('score_b','Slot 2 score',0)],body:r=>({score_a:r.score_a,score_b:r.score_b})}}/>
          <Action spec={{title:'Submit result',path:base+'/submit',note:'Submit the completed series for review by another referee.'}}/></>}
        {official&&info.status==='RESULT_SUBMITTED'&&<Action spec={{title:'Verify result',path:base+'/verify',fields:[reason],note:'The submitting referee cannot verify the same result.'}}/>}
        {official&&<Action spec={{title:'Report incident',path:base+'/incidents',fields:[number('player_id','Participant ID'),textField('incident_type','Incident type',50),reason]}}/>}
        {organiser&&info.status==='VERIFIED_PENDING_WINDOW'&&<Action spec={{title:'Finalize match',path:base+'/finalize',note:'The independent review window must have closed before finalization.'}}/>}
      </div></section>
      {(['slots','games','officials','incidents'] as const).map(k=><section className="panel panel-pad" key={k}><h2>{pretty(k)}</h2><Table rows={info[k]}/></section>)}
      {history.data&&<section className="panel panel-pad"><h2>Result revisions</h2><Table rows={history.data.revisions}/><h3>Revision scores</h3><Table rows={history.data.games}/></section>}
    </>}
  </>
}

export function Cases() {
  const {session}=useSession()
  const data=useApi<{items:Row[]}>('/me/disputes',session?.token)
  return <><Heading eyebrow="Independent review" title="Integrity desk" description="Track cases that your account is authorized to review or follow."/>
    {data.isLoading ? <Loading/> : data.error ? <ErrorState error={data.error}/> : <Table rows={data.data?.items||[]} action={r=><Link className="btn quiet" to={`/app/cases/${r.dispute_id}`}>Open case</Link>}/>}</>
}
export function CaseDetail() {
  const {id}=useParams()
  const {session}=useSession()
  const token=session?.token
  const base=`/disputes/${id}`
  const dispute=useApi<Row>(base,token)
  const evidence=useApi<{items:Row[]}>(base+'/evidence',token,!!dispute.data)
  const row=dispute.data
  const open=row?.status==='OPEN'||row?.status==='UNDER_REVIEW'
  const isOwner=row?.organiser_id===session?.user.user_id&&session?.user.roles.includes('ORGANISER')
  return <><Heading eyebrow="Integrity desk" title={`Dispute ${id}`}>{row && <Badge status={String(row.status)}/>}</Heading>
    {dispute.isLoading ? <Loading/> : dispute.error ? <ErrorState error={dispute.error}/> : row&&<>
      <section className="panel panel-pad"><h2>Case details</h2><p>{String(row.reason)}</p><ArrowLink to={`/matches/${row.match_id}`}>Related match</ArrowLink><div className="actions">
        {open&&isOwner&&<Action spec={{title:'Assign independent reviewer',path:r=>base+`/reviewer/${r.referee}`,method:'PUT',fields:[number('referee','Referee user ID')],body:()=>({})}}/>}
        {open&&!isOwner&&session?.user.roles.includes('REFEREE')&&<Action spec={{title:'Submit decision',path:base+'/decision',fields:[{name:'outcome',label:'Outcome',options:list('UPHOLD','CORRECT','REPLAY')},reason]}}/>}
        {open&&row.raised_by===session?.user.user_id&&<Action spec={{title:'Attach evidence metadata',path:base+'/evidence',fields:[{name:'evidence_type',label:'Type',options:list('SCREENSHOT','REPLAY','LOG')},textField('file_key','Private file key'),textField('checksum','SHA-256 checksum',64)],note:'Reference an existing private file. Binary uploads are currently unavailable.'}}/>}
      </div></section><section className="panel panel-pad"><h2>Evidence metadata</h2>{evidence.isLoading ? <Loading/> : evidence.error ? <ErrorState error={evidence.error}/> : <Table rows={evidence.data?.items||[]}/>}</section>
    </>}
  </>
}

export function TeamDesk() {
  const {id}=useParams()
  const {session}=useSession()
  const team=useApi<Row>(`/me/teams/${id}`,session?.token)
  const roster=useApi<{items:Row[]}>(`/teams/${id}/roster`,undefined,team.data?.status==='ACTIVE')
  return <><Heading eyebrow="Team desk" title={String(team.data?.name||'Team roster')}/>
    {team.isLoading ? <Loading/> : team.error ? <ErrorState error={team.error}/> : team.data&&<section className="panel panel-pad"><h2>Membership</h2>
      <div className="actions">{team.data.status==='DRAFT'&&<Action className="btn primary" spec={{title:'Activate team',path:`/teams/${id}/activate`,note:'Activate the team and name its creator as captain.'}}/>}
      {team.data.status==='ACTIVE'&&<Action spec={{title:'Invite player',path:r=>`/teams/${id}/invites/${r.player}`,fields:[number('player','Player ID')],body:()=>({})}}/>}</div>
      {roster.data&&<Table rows={roster.data.items} action={r=>r.member_role==='MEMBER'&&!r.left_at ? <Action className="btn danger" spec={{title:'End membership',path:`/teams/${id}/roster/${r.player_id}`,method:'DELETE'}}/> : null}/>}
    </section>}
  </>
}

export function Admin() {
  const {session}=useSession()
  const [audit,setAudit]=useState(false)
  const feed=useApi<{items:Row[]}>(audit?'/audit':'/admin/users',session?.token)
  return <><Heading eyebrow="Administrator" title="Administration" description="Manage account access, competitive restrictions and audit records."/>
    <div className="tabs"><button aria-pressed={!audit} onClick={()=>setAudit(false)}>Accounts</button><button aria-pressed={audit} onClick={()=>setAudit(true)}>Audit</button></div>
    {!audit&&<div className="actions"><Action spec={{title:'Delegate organiser or referee',path:r=>`/admin/users/${r.user}/roles`,fields:[number('user','User ID'),{name:'role_name',label:'Role',options:list('ORGANISER','REFEREE')},textField('qualification','Organization or certification')],body:({role_name,qualification})=>({role_name,qualification})}}/>
      <Action spec={{title:'Record player ban',path:r=>`/players/${r.player}/bans`,fields:[number('player','Player ID'),textField('reason','Reason',200),{name:'until',label:'Expiry',required:false,type:'datetime-local'}],body:({reason,until})=>({reason,until})}}/></div>}
    {feed.isLoading ? <Loading/> : feed.error ? <ErrorState error={feed.error}/> : feed.data ? <Table rows={feed.data.items} action={r=>!audit&&r.user_id!==session?.user.user_id?<Action spec={{
      title:r.status==='ACTIVE'?'Disable account':'Enable account',path:`/admin/users/${r.user_id}/status/${r.status==='ACTIVE'?'DISABLED':'ACTIVE'}`,method:'PUT'}}/>:null}/> : <Empty/>}
  </>
}
