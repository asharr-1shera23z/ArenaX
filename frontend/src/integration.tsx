import { Database, RefreshCw, Server } from 'lucide-react'
import { useApi, type Row } from './api'
import { useSession } from './session'
import { Badge, Empty, ErrorState, Heading, Loading } from './ui'
import { Action } from './forms'
import { Table } from './table'

type IntegrationStatus = { state:string; version:string|null; last_verified?:string; comparisons?:Row[] }
export default function Integration() {
  const {session}=useSession()
  const health=useApi<{oracle:string;mongodb:string}>('/health')
  const status=useApi<IntegrationStatus>('/reports/integration-status',session?.token)
  return <><Heading eyebrow="Data operations" title="Database integration" description="Oracle owns the operational ledger. MongoDB stores analytics and verified versioned projections.">
    <button className="btn secondary" onClick={()=>{void health.refetch();void status.refetch()}}><RefreshCw size={16}/>Refresh checks</button>
  </Heading>
    <div className="two-col">
      <section className="panel panel-pad"><h2><Server size={19} className="inline"/> Connectivity</h2>
        {health.isLoading ? <Loading/> : health.error ? <ErrorState error={health.error}/> : <div className="actions"><span>Oracle</span><Badge status={health.data?.oracle.toUpperCase()||'UNKNOWN'}/><span>MongoDB</span><Badge status={health.data?.mongodb.toUpperCase()||'UNKNOWN'}/></div>}</section>
      <section className="panel panel-pad"><h2><Database size={19} className="inline"/> Snapshot synchronization</h2>
        <Action className="btn primary" spec={{title:'Synchronize snapshots',path:'/reports/synchronize',note:'Run the pinned migration and comparison phases against the current Oracle source.'}}/></section>
    </div>
    <section className="panel panel-pad"><h2>Verified snapshot</h2>{status.isLoading ? <Loading/> : status.error ? <ErrorState error={status.error}/> : status.data && <>
      <Badge status={status.data.state}/>{status.data.version && <pre>{status.data.version}</pre>}
      {status.data.last_verified&&<p>Last verified {new Date(status.data.last_verified).toLocaleString()}</p>}
      {status.data.state!=='VERIFIED' ? <Empty title="Current parity is unavailable">Use live Oracle data while synchronization is pending.</Empty> : <Table rows={status.data.comparisons||[]}/>}</>}</section>
  </>
}
