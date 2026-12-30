import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowUpRight, Plus, Search } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { api, money, pretty, resource, useApi, type Page, type Row, type Title } from './api'
import { useSession } from './session'
import { Badge, Dialog, Empty, ErrorState, Heading, Loading } from './ui'
import { Table } from './table'
import { Action, Fields, amount, type Field } from './forms'

type Kind = 'game-titles'|'venues'|'teams'|'tournaments'
const definitions = {
  'game-titles':{name:'Game titles',singular:'game title',key:'title_id',columns:['name','publisher']},
  venues:{name:'Venues',singular:'venue',key:'venue_id',columns:['name','city','capacity']},
  teams:{name:'My teams',singular:'team',key:'team_id',columns:['name','status']},
  tournaments:{name:'Event studio',singular:'tournament',key:'tournament_id',columns:['name','status','format','capacity','confirmed_count']},
}
const nameField:Field = {name:'name',label:'Name',maxLength:90}

function EditForm({kind,initial,onSave,busy}: {kind:Kind;initial:Row;onSave:(row:Row)=>void;busy:boolean}) {
  const titles = useApi<Page<Title>>('/game-titles?limit=100',undefined,kind==='tournaments')
  const venues = useApi<Page<Row>>('/venues?limit=100',undefined,kind==='tournaments')
  const tournament = kind==='tournaments'
  const options = (items:string[]) => items.map(value => ({value,label:pretty(value)}))
  const fields:Field[] = [nameField]
  if (kind==='game-titles') fields.push({name:'publisher',label:'Publisher',required:false,maxLength:80})
  if (kind==='venues') fields.push({name:'city',label:'City',maxLength:60},{name:'capacity',label:'Venue capacity',type:'number',min:1,max:999999})
  if (tournament) fields.push(
    {name:'title_id',label:'Game',type:'number',options:(titles.data?.items||[]).map(t=>({value:t.title_id,label:t.name}))},
    {name:'format',label:'Format',initial:'SINGLE_ELIM',options:options(['SINGLE_ELIM','LEAGUE'])},
    {name:'entry_type',label:'Competitor type',initial:'SOLO',options:options(['SOLO','TEAM'])},
    {name:'modality',label:'Modality',initial:'ONLINE',options:options(['ONLINE','LAN'])},
    {name:'platform',label:'Platform',maxLength:80,when:v=>v.modality==='ONLINE'},
    {name:'venue_id',label:'Venue',type:'number',options:(venues.data?.items||[]).map(v=>({value:Number(v.venue_id),label:String(v.name)})),when:v=>v.modality==='LAN'},
    {name:'ticket_capacity',label:'Ticket capacity',type:'number',min:0,max:999999,when:v=>v.modality==='LAN'},
    {name:'capacity',label:'Registration capacity',type:'number',initial:4,options:[2,4,8,16,32,64,128,256].map(n=>({value:n,label:String(n)}))},
    {name:'roster_size',label:'Team roster size',type:'number',min:2,max:99,when:v=>v.entry_type==='TEAM'},
    {name:'fee_pkr',label:'Entry fee (PKR)',type:'number',min:0,step:.01,initial:0},
    {name:'deadline',label:'Registration deadline',type:'datetime-local'},
    {name:'start_at',label:'Start time',type:'datetime-local'},
  )
  if (tournament && (titles.isLoading||venues.isLoading)) return <Loading/>
  if (tournament && (titles.error||venues.error)) return <ErrorState error={titles.error||venues.error}/>
  return <Fields fields={fields} busy={busy} button={Object.keys(initial).length ? 'Save changes' : 'Create record'}
    initial={tournament && initial.fee_paisa !== undefined ? {...initial,fee_pkr:Number(initial.fee_paisa)/100} : initial} onSubmit={values => {
      if (!tournament) {onSave(values);return}
      const {fee_pkr,...rest}=values
      onSave({platform:null,venue_id:null,ticket_capacity:null,roster_size:1,...rest,fee_paisa:amount(fee_pkr)})
    }}/>
}

export function Crud({kind}: {kind:Kind}) {
  const {session} = useSession()
  const cache=useQueryClient()
  const config=definitions[kind]
  const [search,setSearch]=useState('')
  const [cursor,setCursor]=useState<(number|undefined)[]>([undefined])
  const [modal,setModal]=useState<{type:'create'|'view'|'edit'|'delete';id?:number}|null>(null)
  const [notice,setNotice]=useState('')
  const base='/'+kind
  const owned=kind==='teams'||kind==='tournaments'
  const source=owned ? '/me'+base : base
  const list=useApi<Page<Row>>(resource(source,{search,sort:'desc',cursor:cursor.at(-1),limit:12}),session?.token)
  const record=useApi<Row>(source+'/'+modal?.id,session?.token,!!modal?.id && ['view','edit'].includes(modal.type))
  const mutation=useMutation({mutationFn:(values:Row)=>api(modal?.id ? base+'/'+modal.id : base,{
    token:session?.token,method:modal?.type==='delete' ? 'DELETE' : modal?.id ? 'PUT' : 'POST',
    body: modal?.type==='delete' ? undefined : values}),
    onSuccess:()=>{setNotice(modal?.type==='delete' ? 'Record deleted.' : 'Record saved.');setModal(null);void cache.invalidateQueries()},
  })
  function show(next:NonNullable<typeof modal>) { mutation.reset();setModal(next) }
  return <><Heading eyebrow={owned ? 'Competition operations' : 'Administration'} title={config.name}
    description={owned ? 'Manage records you own and open their operational workspace.' : 'Manage tournament reference data.'}>
    <button className="btn primary" onClick={()=>show({type:'create'})}><Plus size={17}/>New {config.singular}</button></Heading>
    <div className="filters"><label className="search-field"><Search size={17}/><input aria-label="Search records" placeholder={`Search ${config.name.toLowerCase()}`} value={search} onChange={e=>{setSearch(e.target.value);setCursor([undefined])}}/></label></div>
    <p role="status" className="success">{notice}</p>
    {list.isLoading ? <Loading/> : list.error ? <ErrorState error={list.error}/> : <Table rows={list.data?.items||[]} headers={config.columns} action={row=>{
      const id=Number(row[config.key]);const editable=!owned||row.status==='DRAFT'
      return <div className="actions"><button className="btn quiet" onClick={()=>show({id,type:'view'})}>View</button>
        {editable && <><button className="btn secondary" onClick={()=>show({id,type:'edit'})}>Edit</button><button className="btn danger" onClick={()=>show({id,type:'delete'})}>Delete</button></>}
        {owned && <Link className="btn quiet" to={kind==='teams' ? `/app/teams/${id}` : `/app/events/${id}`}>Manage <ArrowUpRight size={14}/></Link>}</div>
    }}/>}
    <div className="pagination"><button className="btn secondary" disabled={cursor.length<2} onClick={()=>setCursor(c=>c.slice(0,-1))}>Previous</button><span>Page {cursor.length}</span><button className="btn secondary" disabled={list.data?.nextCursor==null} onClick={()=>setCursor(c=>[...c,list.data!.nextCursor!])}>Next</button></div>
    {modal && <Dialog title={`${pretty(modal.type)} ${config.singular}`} close={()=>{if (!mutation.isPending)setModal(null)}}>
      {mutation.error && <ErrorState error={mutation.error}/>}
      {modal.type==='view' && <div className="dialog-body">{record.isLoading ? <Loading/> : record.error ? <ErrorState error={record.error}/> : <Table rows={record.data?[record.data]:[]}/>}</div>}
      {modal.type==='delete' && <div className="dialog-body"><p>Delete this {config.singular}? Records referenced by other tournament data cannot be removed.</p><button className="btn danger" disabled={mutation.isPending} onClick={()=>mutation.mutate({})}>{mutation.isPending ? 'Deleting…' : 'Confirm deletion'}</button></div>}
      {modal.type==='create' && <EditForm kind={kind} initial={{}} onSave={r=>mutation.mutate(r)} busy={mutation.isPending}/>}
      {modal.type==='edit' && (record.isLoading ? <Loading/> : record.error ? <ErrorState error={record.error}/> : record.data && <EditForm kind={kind} initial={record.data} onSave={r=>mutation.mutate(r)} busy={mutation.isPending}/>)}
    </Dialog>}
  </>
}

export function Directory({kind}: {kind:'teams'|'players'}) {
  const {id}=useParams()
  const {session}=useSession()
  const [search,setSearch]=useState('')
  const [cursor,setCursor]=useState<(number|undefined)[]>([undefined])
  const key=kind==='teams'?'team_id':'player_id'
  const list=useApi<Page<Row>>(resource('/'+kind,{search,limit:15,cursor:cursor.at(-1)}),undefined,!id)
  const detail=useApi<Row>(`/${kind}/${id}`,undefined,!!id)
  const roster=useApi<{items:Row[]}>(`/teams/${id}/roster`,undefined,!!id&&kind==='teams')
  return <main className="container public-page"><Heading eyebrow="Community" title={id ? String(detail.data?.name||detail.data?.gamer_tag||kind) : pretty(kind)}/>
    {id ? <>
      <Link className="back-link" to={'/'+kind}>← Back to directory</Link>
      {detail.isLoading ? <Loading/> : detail.error ? <ErrorState error={detail.error}/> : detail.data?.status ? <Badge status={String(detail.data.status)}/> : <p>Player #{id}</p>}
      {kind==='teams' && <section className="panel panel-pad"><h2>Team roster</h2>
        {detail.data?.status==='ACTIVE'&&session?.user.roles.includes('PLAYER')&&<Action spec={{title:'Accept team invitation',path:`/teams/${id}/join`,note:'Join after the team captain has sent an invitation to your account.'}}/>}
        {roster.isLoading ? <Loading/> : roster.error ? <ErrorState error={roster.error}/> : <Table rows={roster.data?.items||[]}/>}</section>}
    </> : <>
      <div className="filters"><label className="search-field"><Search size={18}/><input aria-label={`Search ${kind}`} placeholder={`Search ${kind}`} value={search} onChange={e=>{setSearch(e.target.value);setCursor([undefined])}}/></label></div>
      {list.isLoading ? <Loading/> : list.error ? <ErrorState error={list.error}/> : list.data?.items.length ? <div className="games-grid">{list.data.items.map(r=><Link key={String(r[key])} to={`/${kind}/${r[key]}`}><strong>{String(r.name||r.gamer_tag)}</strong>{r.status ? <Badge status={String(r.status)}/> : null}<ArrowUpRight size={15}/></Link>)}</div> : <Empty/>}
      <div className="pagination"><button className="btn secondary" disabled={cursor.length<2} onClick={()=>setCursor(c=>c.slice(0,-1))}>Previous</button><span>Page {cursor.length}</span><button className="btn secondary" disabled={list.data?.nextCursor==null} onClick={()=>setCursor(c=>[...c,list.data!.nextCursor!])}>Next</button></div>
    </>}
  </main>
}
export const displayMoney = (rows:Row[]) => rows.map(row=>Object.fromEntries(Object.entries(row).map(([key,value])=>[key.endsWith('_paisa')?key.slice(0,-6)+'_pkr':key,key.endsWith('_paisa') ? money(Number(value)) : value])))
