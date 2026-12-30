import { useState, type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, type Row } from './api'
import { Dialog, ErrorState } from './ui'
import { useSession } from './session'

export type Field = {
  name:string; label:string; type?:'number'|'datetime-local'|'text'|'textarea';
  options?:{value:string|number;label:string}[]; required?:boolean; min?:number; max?:number; maxLength?:number;
  step?:number; initial?:string|number; when?: (values:Row)=>boolean
}
export function amount(pkr:unknown) { return Math.round(Number(pkr)*100) }
export function localTime(value:string) {
  const stamp = new Date(value)
  return new Date(stamp.getTime()-stamp.getTimezoneOffset()*60000).toISOString().slice(0,16)
}
function defaults(fields:Field[], initial:Row) {
  return Object.fromEntries(fields.map(f => {
    const value = initial[f.name] ?? f.initial ?? ''
    return [f.name, f.type === 'datetime-local' && value ? localTime(String(value)) : String(value)]
  }))
}
export function Fields({fields,initial={},onSubmit,busy,button}: {fields:Field[];initial?:Row;onSubmit:(data:Row)=>void;busy:boolean;button:string}) {
  const [values,setValues] = useState<Row>(() => defaults(fields,initial))
  const visible = fields.filter(f => !f.when || f.when(values))
  function submit(event:FormEvent) {
    event.preventDefault()
    const result = Object.fromEntries(visible.map(f => {
      const value=String(values[f.name] ?? f.initial ?? '')
      return [f.name,value === '' ? null : f.type === 'number' ? Number(value) : f.type === 'datetime-local' ? new Date(value).toISOString() : value.trim()]
    }))
    onSubmit(result)
  }
  return <form onSubmit={submit}><div className="form-grid">{visible.map(f => {
    const value = String(values[f.name] ?? f.initial ?? '')
    const change = (next:string) => setValues(v => ({...v,[f.name]:next}))
    return <label className="field" key={f.name}><span>{f.label}</span>{f.options ?
      <select aria-label={f.label} value={value} required={f.required !== false} onChange={e => change(e.target.value)}>
        <option value="">Choose…</option>{f.options.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}</select> :
      f.type === 'textarea' ? <textarea aria-label={f.label} value={value} required={f.required !== false} maxLength={f.maxLength} onChange={e => change(e.target.value)}/> :
      <input aria-label={f.label} type={f.type || 'text'} required={f.required !== false} min={f.min} max={f.max} maxLength={f.maxLength} step={f.step} value={value} onChange={e => change(e.target.value)}/>}</label>
  })}</div><button className="btn primary" disabled={busy}>{busy ? 'Saving…' : button}</button></form>
}
type ActionSpec = {title:string; path:string|((row:Row)=>string); method?:string; fields?:Field[]; body?:(row:Row)=>unknown; note?:string}
export function Action({spec,className='btn secondary',complete}: {spec:ActionSpec;className?:string;complete?:()=>void}) {
  const [open,setOpen] = useState(false)
  const [done,setDone] = useState(false)
  const {session} = useSession()
  const cache = useQueryClient()
  const write = useMutation({
    mutationFn:(row:Row) => api(typeof spec.path === 'function' ? spec.path(row) : spec.path,
      {token:session?.token,method:spec.method ?? 'POST',body:spec.body ? spec.body(row) : row}),
    onSuccess:() => {
      setOpen(false); setDone(true)
      void cache.invalidateQueries()
      complete?.()
    },
  })
  function show() {write.reset(); setDone(false); setOpen(true)}
  return <><button className={className} onClick={show}>{spec.title}</button>{done && <span className="success" role="status">Saved</span>}
    {open && <Dialog title={spec.title} close={() => {if (!write.isPending) setOpen(false)}}>
      {spec.note && <p className="dialog-body">{spec.note}</p>}
      {write.error && <ErrorState error={write.error}/>}
      <Fields fields={spec.fields || []} busy={write.isPending} button={spec.title} onSubmit={row => write.mutate(row)}/>
    </Dialog>}
  </>
}
