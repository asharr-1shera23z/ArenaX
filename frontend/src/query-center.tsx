import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Braces, Database, Download, Play, Search, Terminal } from 'lucide-react'
import { api, useApi, type CatalogEntry, type Results, type Row } from './api'
import { useSession } from './session'
import { Empty, ErrorState, Heading, Loading } from './ui'
import { Table, exportCsv } from './table'

type Request = {id:string;filters:Record<string,string|number>;offset:number}
function QueryWorkspace({entry,token}: {entry:CatalogEntry;token:string}) {
  const [inputs,setInputs] = useState<Record<string,string|number>>(entry.parameters)
  const [submitted,setSubmitted]=useState<Request|null>(null)
  const command = useMutation({
    mutationFn:(run:Request) => api<Results>(`/queries/${run.id}/run`,{method:'POST',token,body:{filters:run.filters,offset:run.offset,limit:25}}),
    onSuccess:(_,run)=>setSubmitted(run),
  })
  const result=command.data
  return <div>
    <section className="panel panel-pad"><div className="eyebrow">{entry.id} · {entry.source} · {entry.concept}</div><h2>{entry.title}</h2><p>{entry.purpose}</p>
      <pre aria-label="Approved query representation">{typeof entry.statement==='string' ? entry.statement : JSON.stringify(entry.statement,null,2)}</pre>
      <form onSubmit={e=>{e.preventDefault();command.mutate({id:entry.id,filters:inputs,offset:0})}}>
        <div className="form-grid">{Object.entries(entry.parameters).map(([key,value])=><label className="field" key={key}><span>{key}</span><input aria-label={key} required maxLength={100} min={typeof value==='number'?1:undefined}
          type={typeof value==='number'?'number':'text'} value={inputs[key]} onChange={e=>setInputs(state=>({...state,[key]:typeof value==='number'?Number(e.target.value):e.target.value}))}/></label>)}</div>
        <button className="btn primary" disabled={command.isPending}><Play size={15}/>{command.isPending?'Executing…':'Execute query'}</button>
      </form>
    </section>
    {command.error && <ErrorState error={command.error}/>}
    {command.isPending && <Loading/>}
    {result && <section className="panel panel-pad"><div className="section-title"><div><h2>Results</h2><p role="status">{result.returned_count} of {result.total} rows · {result.elapsed_ms.toFixed(1)} ms · {result.source}</p></div>
      <button className="btn secondary" disabled={!result.items.length} onClick={()=>exportCsv(entry.id,result.items,result.columns)}><Download size={16}/> Export page CSV</button></div>
      <Table rows={result.items} headers={result.columns}/>
      <div className="pagination"><button className="btn secondary" disabled={!submitted?.offset||command.isPending} onClick={()=>submitted&&command.mutate({...submitted,offset:Math.max(0,submitted.offset-25)})}>Previous</button>
        <button className="btn secondary" disabled={result.next_offset===null||command.isPending} onClick={()=>submitted&&result.next_offset!==null&&command.mutate({...submitted,offset:result.next_offset})}>Next</button></div>
    </section>}
  </div>
}
export default function QueryCenter() {
  const {session}=useSession()
  const [search,setSearch]=useState('')
  const [store,setStore]=useState('')
  const [concept,setConcept]=useState('')
  const [id,setId]=useState('Q01')
  const [demo,setDemo]=useState(false)
  const catalog=useApi<{items:CatalogEntry[]}>('/queries',session?.token)
  const runDemo=useMutation({mutationFn:()=>api<{affected:number;preview:Row[];rolled_back:boolean}>('/demonstrations/retire-unused-teams',{token:session?.token,method:'POST'})})
  const entries=catalog.data?.items||[]
  const options=entries.filter(e=>(!store||e.source===store)&&(!concept||e.concept===concept)&&`${e.id} ${e.title} ${e.concept}`.toLowerCase().includes(search.toLowerCase()))
  const entry=options.find(e=>e.id===id)||options[0]
  return <><Heading eyebrow="Academic workspace" title="Query Center" description="Inspect and execute the approved Oracle and MongoDB retrievals."/>
    <div className="tabs"><button aria-pressed={!demo} onClick={()=>setDemo(false)}><Database size={15} className="inline"/> Retrievals</button><button aria-pressed={demo} onClick={()=>setDemo(true)}><Terminal size={15} className="inline"/> Rollback demonstration</button></div>
    {demo ? <section className="panel panel-pad"><h2>Rollback-only subquery UPDATE</h2><p>Preview retirement of teams without entries. Oracle rolls back the demonstration before returning the result.</p>
      <pre>{'UPDATE teams SET status = \'RETIRED\' WHERE team_id IN (\n  SELECT team_id FROM competitors c WHERE NOT EXISTS (\n    SELECT 1 FROM registrations r WHERE r.competitor_id = c.competitor_id\n  )\n);'}</pre>
      <button className="btn primary" disabled={runDemo.isPending} onClick={()=>runDemo.mutate()}><Play size={15}/>Run demonstration</button>
      {runDemo.error && <ErrorState error={runDemo.error}/>}
      {runDemo.data && <><p role="status">{runDemo.data.affected} affected · {runDemo.data.rolled_back?'rolled back':'review required'}</p><Table rows={runDemo.data.preview}/></>}
    </section> : catalog.isLoading ? <Loading/> : catalog.error ? <ErrorState error={catalog.error}/> : <div className="query-layout">
      <aside className="panel"><div className="panel-head"><h2><Braces size={19} className="inline"/> Catalog</h2></div>
        <div className="query-catalog"><label className="search-field"><Search size={15}/><input aria-label="Filter query catalog" placeholder="ID, title or concept" value={search} onChange={e=>setSearch(e.target.value)}/></label>
          <select aria-label="Database source" value={store} onChange={e=>{setStore(e.target.value);setConcept('')}}><option value="">All sources</option><option>Oracle</option><option>MongoDB</option></select>
          <select aria-label="Database concept" value={concept} onChange={e=>setConcept(e.target.value)}><option value="">All concepts</option>{[...new Set(entries.filter(e=>!store||e.source===store).map(e=>e.concept))].sort().map(c=><option key={c}>{c}</option>)}</select>
          {options.map(item=><button type="button" key={item.id} aria-pressed={entry?.id===item.id} onClick={()=>setId(item.id)}><code>{item.id}</code>{item.title}</button>)}
          {!options.length&&<Empty title="No matching queries"/>}
        </div>
      </aside>
      {entry&&session ? <QueryWorkspace key={entry.id} entry={entry} token={session.token}/> : <Empty/>}
    </div>}
  </>
}
