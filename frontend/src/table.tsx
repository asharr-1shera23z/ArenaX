import { useMemo, useState, type ReactNode } from 'react'
import { ArrowDownUp } from 'lucide-react'
import { getCoreRowModel, getSortedRowModel, useReactTable, type ColumnDef, type SortingState } from '@tanstack/react-table'
import { pretty, type Row } from './api'
import { Empty } from './ui'

export function cell(value: unknown): string {
  if (value === null || value === undefined) return '—'
  return typeof value === 'object' ? JSON.stringify(value) : String(value)
}
export function Table({rows, headers, action}: {rows: Row[];headers?: string[];action?: (row:Row) => ReactNode}) {
  const [sorting,setSorting] = useState<SortingState>([])
  const columns = useMemo<ColumnDef<Row>[]>(() => (headers || Object.keys(rows[0] || {})).map(k => ({
    id:k, accessorFn: row => row[k], header:pretty(k),
  })),[rows,headers])
  const table = useReactTable({data:rows,columns,state:{sorting},onSortingChange:setSorting,getCoreRowModel:getCoreRowModel(),getSortedRowModel:getSortedRowModel()})
  if (!rows.length) return <Empty title="No records to display"/>
  return <div className="table-scroll" tabIndex={0} role="region" aria-label="Data table"><table>
    <thead><tr>{table.getFlatHeaders().map(h => <th key={h.id} aria-sort={h.column.getIsSorted() === 'asc' ? 'ascending' : h.column.getIsSorted() === 'desc' ? 'descending' : 'none'}>
      <button onClick={h.column.getToggleSortingHandler()}>{String(h.column.columnDef.header)}<ArrowDownUp size={12}/></button></th>)}{action && <th>Actions</th>}</tr></thead>
    <tbody>{table.getRowModel().rows.map(r => <tr key={r.id}>{r.getVisibleCells().map(c => <td key={c.id}>{cell(c.getValue())}</td>)}{action && <td>{action(r.original)}</td>}</tr>)}</tbody>
  </table></div>
}
export function exportCsv(name:string,rows:Row[],headers:string[]) {
  const quote = (value: unknown) => {
    const raw = value == null ? '' : cell(value)
    const safe = typeof value === 'string' && /^[\t\r\n ]*[=+\-@]/.test(raw) ? "'"+raw : raw
    return '"'+safe.replaceAll('"','""')+'"'
  }
  const csv = [headers.map(quote).join(','),...rows.map(row => headers.map(h => quote(row[h])).join(','))].join('\r\n')
  const url = URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}))
  const anchor = document.createElement('a'); anchor.href = url; anchor.download = name+'.csv'; anchor.click()
  setTimeout(() => URL.revokeObjectURL(url),1000)
}
