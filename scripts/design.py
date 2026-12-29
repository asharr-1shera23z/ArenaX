"""Generate the physical catalog and offline diagram sheets from the canonical DDL."""
import re,json,itertools,math
from pathlib import Path
from html import escape
from oracle_run import base,params
out=Path('docs/design')
def write(name,data): (out/name).write_text(data.strip()+'\n',encoding='utf8')
ddl=(base/'01_schema.sql').read_text()
tables=dict(re.findall(r'CREATE TABLE (\w+) \(\n(.*?)\n\);',ddl,re.S))
columns={}; pk={}; keys={}; edges={}; unique={}
for name,body in tables.items():
    body=re.sub(r'CONSTRAINT \w+ (?=UNIQUE|FOREIGN KEY)', '', body)
    cols=columns[name]={}
    uniq=unique[name]=[]
    for row in body.splitlines():
        row=row.strip().rstrip(',')
        field,definition=row.split(' ',1) if ' ' in row else (row,'')
        if row.startswith('UNIQUE('): uniq.append(row[7:-1])
        elif field=='PRIMARY': pk[name]=row[12:-1]
        elif field not in ('FOREIGN',) and not field.startswith('CHECK('):
            cols[field]=definition
            if 'PRIMARY KEY' in row: pk[name]=field
            if 'UNIQUE' in row: uniq.append(field)
    def mandatory(c):
        return c in pk[name].split(',') or 'NOT NULL' in cols[c].split(' GENERATED ALWAYS')[0]
    keys[name]=[pk[name]]
    for key in uniq:
        parts=key.split(',')
        if all(map(mandatory,parts)) and not any(set(k.split(','))<=set(parts) for k in keys[name]): keys[name].append(key)
    edges[name]=[]
    if name=='matches': body+='\n'+re.search('ALTER TABLE matches ADD (.*);',ddl)[1]
    for row in body.splitlines():
        match=re.search(r'REFERENCES (\w+)(?:\((.*?)\))?',row)
        if not match: continue
        parent,remote=match.groups()
        local=re.search(r'FOREIGN KEY\((.*?)\)',row)[1] if 'FOREIGN KEY' in row else row.split()[0]
        child='1,1' if all(map(mandatory,local.split(','))) else '0,1'
        many='0,1' if any(set(k.split(','))<=set(local.split(',')) for k in keys[name]+uniq) else '0,N'
        if name=='match_participants' and parent=='matches': many='0,2'
        if name=='match_results' and parent=='match_participants': many='0,N'
        if name=='prize_payouts': many='0,1'
        edges[name].append((local,parent,remote,child,many))

verbs=iter('has account|grants|inherits|inherits|inherits|created by|joins team|enlists|restricts|represents|represents|owned by|plays title|hosted at|enters event|admits|freezes player|snapshots|pays for|divides|scheduled in|selects final|fills match|seats|advances from|feeds slot|covers|assigns|identifies|revises|declares win|submitted by|verified by|archives|raised by|contests|settles|reviewed by|involves|reported by|authorizes|links login|funded by|backs entry|rebates|admits to|bought by|budgets|executes|rewards|acted by'.split('|'))
purposes="""Login identity independent of profiles
Permission vocabulary reused across accounts
Grants many roles per account
Competitive identity with optional birth date
Ownership profile for multiple events
Certified match official
Reusable squad with an independent lifecycle
Historical tenure, including rejoining
Time-bounded eligibility exception
Stable solo or team entrant identity
Reusable discipline shared by events
Physical site with its own capacity
Configured competition and entry policy
Application, confirmation and official finish
Immutable lineup for one confirmed entry
Individual receipt or pending attempt
Ordered phase grouping rounds
Scheduled series and selected result
Numbered slot reserved before advancement
Winner routing between rounds
Many officials per series with assignment time
Dependent game with a local ordinal
Append-only verdict with two assigned officials
Historical game evidence for one verdict
Appeal against a specific revision
Single terminal review per appeal
Occurrence linking official, match and player
Funding organisation independent of users
Delegated sponsor access
Funding of one event entry
Separately dated reversal of a payment
Individually referenced LAN admission
Configured award for a place
Recorded transfer against an award
Actor and correlation trail across workflows""".splitlines()
def md(headers):
    return '| '+' | '.join(headers.split('/'))+' |\n|'+'---|'*len(headers.split('/'))+'\n'
def line(*values): return '| '+' | '.join(values)+' |\n'
catalog='# Entity decisions · 1.0\n\n'+md('Relation/Purpose and identity boundary/PK/Class')
relations='# Relationship catalog · 1.0\n\nRead the pair at the named end as its number of links. Each child has at most one parent per FK. Nullability permits an unfilled role. Parents can exist before any child, with narrower lifecycle rules in the mapping.\n\n'+md('Child/Participation/Relationship and columns/Parent/Participation/Ratio')
placement_note = ('UQ_REGISTRATION_PLACEMENT makes assigned placements unique within each tournament. '
                  'Unplaced registrations have no index entry. The separate registration ID, tournament ID '
                  'and placement constraint supports the prize payout foreign key.')
schema='# Oracle contract · 1.0\n\nA superkey contains a candidate key. Each chosen ID identifies an independent record without mutable descriptive data. Association and weak keys use the smallest combination that distinguishes repeated occurrences. Remove either part and several rows can share the remainder. Alternate keys are mandatory minimal unique groups.\n\n'+placement_note+'\n\n'+md('Relation/Attributes with types/Superkeys (examples)/Candidate keys/Primary/Alternate/Foreign keys')
dictionary='# Data dictionary · 1.0\n\nColumns are stored unless marked virtual. PK implies required. Numbers without scale are integers. All monetary amounts are PKR. Times use UTC. Registration placement is an official rank, null until awarded. Null password hash disables login. A player collection is represented by roster rows, a composite score by score_a and score_b, and derived metrics by the views.\n\n'
labels={}
for i,(name,cols) in enumerate(columns.items()):
    kind='Fixed' if name=='roles' else 'Bridge' if name in ('sponsor_users','user_roles') else 'Master' if i<7 or name in ('competitors','game_titles','venues','sponsors','tournaments') else 'Transaction / detail'
    catalog+=line(name,purposes[i],pk[name],kind)
    dictionary+='## '+name+' — '+purposes[i]+'\n\n'+md('Attribute/Type, domain and constraint/Required')
    fields=[]; refs=[]
    for c,d in cols.items():
        fields.append(c+' '+re.split(' PRIMARY| DEFAULT| NOT| REFERENCES| UNIQUE| CHECK| INVISIBLE',d)[0])
        dictionary+=line(c,d,'Yes' if mandatory(c) else 'No')
    dictionary+='\n'
    if name == 'match_participants':
        dictionary+=('OCCUPIED_MATCH_ID is an invisible virtual column. It derives the match ID for '
                     'an assigned registration and is NULL for each empty slot. UQ_OCCUPIED_SLOT '
                     'enforces unique participants and supplies the parent key for FK_WINNER_SLOT.\n\n')
    if name == 'registrations':
        dictionary+=placement_note+'\n\n'
    for local,parent,remote,a,b in edges[name]:
        remote=remote or pk[parent]
        assert all(c in columns[parent] for c in remote.split(','))
        assert remote in unique[parent]+[pk[parent]]
        verb=labels[name,local]=next(verbs)
        relations+=line(name,a,verb+' ('+local+')',parent,b,'1:1' if b=='0,1' else 'N:1')
        refs.append(local+' → '+parent+'('+remote+')')
    supers=keys[name].copy()
    for key in keys[name]:
        for c in cols:
            if c not in key.split(',') and len(supers)<3: supers.append(key+','+c)
    schema+=line(name,'<br>'.join(fields),'<br>'.join(supers),'<br>'.join(keys[name]),pk[name],'<br>'.join(keys[name][1:]) or '—','<br>'.join(refs) or '—')
write('entity_catalog.md',catalog)
write('relationship_catalog.md',relations)
write('relational_schema.md',schema)
write('data_dictionary.md',dictionary+'\n## Integrity predicates and cross-column checks\n\n~~~sql\n'+ddl+'~~~')
modules={'Accounts':list(tables)[:6],'Teams':list(tables)[6:10],'Events':list(tables)[10:16],'Competition':list(tables)[16:24],'Review':list(tables)[24:27],'Finance':list(tables)[27:]}
def text(x,y,s,size=15,color='#142949',weight=500):
    return f'<text x="{x}" y="{y}" text-anchor="middle" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(s)}</text>'
def rect(x,y,w,h,fill='white',stroke='#296282'):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>'
def path(d,color='#496e87'):
    return f'<path d="{d}" stroke="{color}" fill="none" stroke-width="1.7"/>'
def panel(name,crow):
    cols=columns[name]; links=edges[name]; weak=name=='match_games'
    h=max(90+len(cols)*(25 if crow else 48),100+len(links)*102)
    s=rect(8,8,1064,h-16,'#f5f9fc','#d7e4ef')
    s+=text(536,40,purposes[list(tables).index(name)],19,'#176e68',700)
    if crow:
        s+=rect(30,60,425,40,'#142949')+text(242,86,name,19,'white',700)
        for i,c in enumerate(cols):
            tag='PK ' if c in pk[name].split(',') else ''
            if any(c in x[0].split(',') for x in links): tag+='FK'
            y=100+i*25
            s+=rect(30,y,425,25,'#fff','#dae4ef')+text(65,y+18,tag,12,'#14716b',700)+text(199,y+18,c,14)+text(373,y+18,cols[c].split()[0],12)
    else:
        s+=rect(255,62,200,h-87,'#d7f4ee')
        if weak: s+=rect(260,67,190,h-97,'none')
        s+=text(355,h//2+24,name,16,'#14425b',700)
        for i,c in enumerate(cols):
            y=85+48*i
            s+=path(f'M234 {y}H255')+f'<ellipse cx="128" cy="{y}" rx="106" ry="21" fill="white" stroke="#296282"/>'+text(128,y+5,c,14)
            if c in pk[name].split(',') and not (weak and c=='match_id'):
                s+=f'<path d="M{128-len(c)*4} {y+10}h{len(c)*8}" stroke="#142949" stroke-dasharray="{("4 3" if weak else "none")}"/>'
    for j,(local,parent,remote,a,b) in enumerate(links):
        y=113+102*j
        s+=rect(834,y-23,213,46)+text(940,y+5,parent,16)
        s+=path(f'M455 {y}H834')
        if crow:
            s+=path(f'M455 {y-11}L477 {y}L455 {y+11}' if b!='0,1' else f'M470 {y-11}v22')
            s+=f'<circle cx="485" cy="{y}" r="6" fill="white" stroke="#142949"/>'
            s+=path(f'M820 {y-11}v22')+(path(f'M806 {y-11}v22') if a=='1,1' else f'<circle cx="806" cy="{y}" r="6" fill="white" stroke="#142949"/>')
            s+=text(645,y-10,labels[name,local],14)
        else:
            if a=='1,1': s+=path(f'M455 {y+5}H555')
            s+=f'<polygon points="545,{y} 645,{y-34} 745,{y} 645,{y+34}" fill="#ffefd3" stroke="#94631d"/>'
            if weak: s+=path(f'M555 {y}l90 -30 90 30 -90 30Z')
            s+=text(645,y+4,labels[name,local],13)
        s+=text(499,y-15,'('+ (b if crow else a)+')',14)+text(784,y-15,'('+(a if crow else b)+')',14)
        s+=text(645,y+48,local,12,'#365872')
    return s,h
def svg(names,crow=False):
    n=3 if len(names)>8 else 2
    heights=[0]*n; s=''
    for name in names:
        i=heights.index(min(heights)); block,h=panel(name,crow)
        s+=f'<g transform="translate({i*1080} {heights[i]})">{block}</g>'
        heights[i]+=h
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {1080*n} {max(heights)}" font-family="Arial,sans-serif">'+s+'</svg>'
ref=re.search('<main>(<svg.*?</svg>)',Path('docs/references/ArenaX_Chen_EERD_Final.html').read_text(encoding='utf8'),re.S)[1]
style="""*{box-sizing:border-box}body{margin:0;background:#edf3f7;color:#122941;font:16px system-ui}header{background:#142949;color:white;padding:14px 3%;display:flex;align-items:center;gap:12px;flex-wrap:wrap}strong{margin-right:auto}button,select,a{font:inherit;color:inherit;border:0;background:#284965;border-radius:6px;padding:8px 12px;cursor:pointer}button:hover,a:hover{background:#126865}main{height:74vh;overflow:hidden;touch-action:none;cursor:grab;background:white}svg{width:100%;height:100%;transform-origin:0 0}footer{padding:12px 3%;line-height:1.6}@page{size:A3 landscape;margin:10mm}@media print{header{display:none}main{height:242mm}svg{transform:none!important}}"""
js="""const area=document.querySelector('main'),menu=document.querySelector('select');
let x=0,y=0,z=1,start;
function draw(){area.firstChild.style.transform='translate('+x+'px,'+y+'px) scale('+z+')'}
function fit(){x=y=0;z=1;draw()}
function show(){area.innerHTML=pages[menu.value];fit()}
function zoom(q,a=area.clientWidth/2,b=area.clientHeight/2){let k=Math.max(1,Math.min(40,z*q));x=a-(a-x)*k/z;y=b-(b-y)*k/z;z=k;draw()}
area.onwheel=e=>{e.preventDefault();let r=area.getBoundingClientRect();zoom(Math.exp(-e.deltaY*.002),e.clientX-r.left,e.clientY-r.top)};
area.onpointerdown=e=>{area.setPointerCapture(e.pointerId);start=[e.clientX-x,e.clientY-y]};
area.onpointermove=e=>{if(start){x=e.clientX-start[0];y=e.clientY-start[1];draw()}};
area.onpointerup=area.onpointercancel=()=>start=null;
function save(){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([pages[menu.value]],{type:'image/svg+xml'}));a.download=document.title+'-'+menu.value+'.svg';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)}
menu.onchange=show;window.onresize=fit;show();"""
for title in ('ERD','EERD','relational_schema'):
    crow=title=='relational_schema'
    pages={'All relations':svg(tables,crow)}
    if title=='EERD':
        full=pages['All relations']
        height=int(re.search('3240 (\\d+)',full)[1])
        pages={'Chen overview':ref,'Combined':f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 3690 {height+1720}">'+ref+full.replace('<svg ','<svg x="225" y="1720" width="3240" height="'+str(height)+'" ',1)+'</svg>'}
        ext=(out/'extensions.svg').read_text().strip()
        pages['More EER concepts']=ext
        pages['Combined']=pages['Combined'].replace(str(height+1720),str(height+2620),1)[:-6]+ext.replace('<svg ','<svg x="945" y="'+str(height+1720)+'" ',1)+'</svg>'
    pages.update({k:svg(v,crow) for k,v in modules.items()})
    write(title+'.svg',pages.get('Combined',pages.get('All relations')))
    options=''.join('<option>'+k+'</option>' for k in pages)
    legend='Circle = zero · bar = one · fork = many. Read each endpoint as the number of rows there per opposite record.' if crow else 'Rectangle = entity · oval = attribute · underline = key · diamond = relationship · doubles = weak entity / identifying relationship or mandatory line · dashed underline = partial key. Read (min,max) as links per nearby entity. o = overlap · d = disjoint · ∪ = union.'
    write(title+'.html',f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>ArenaX {title}</title><style>{style}</style>
<header><strong>ArenaX  /  {title.replace('_',' ').title() if crow else title}</strong><select aria-label="Module">{options}</select>
<button onclick="zoom(.8)">−</button><button onclick="zoom(1.25)">+</button><button onclick="fit()">Fit</button><button onclick="save()">SVG</button><button onclick="print()">Print / PDF</button></header><main></main><footer>{legend} Repeated boxes refer to the same entity. Drag to pan. Use the wheel to zoom.</footer>
<script>const pages={json.dumps(pages)};{js}</script></html>''')

qdoc='# Query center · proposed POST /api/queries/{id}/run\n\nExpected semantics only. Capture rows, duration and interpretation after execution. Each heading gives purpose. Each route uses the indicated ID. Parameters below are example binds. Mongo snippets use this shared preamble.\n\n'
mongo=Path('database/mongodb/04_queries.js').read_text()
qdoc+='~~~js\n'+mongo.split('const queries')[0]+'~~~\n'
spec=Path('ArenaX_Project_Specification.md').read_text(encoding='utf8')
for q,purpose,topic,screen in re.findall(r'\| (Q\d+) \| (.*?) \| (.*?) / (.*?) \|',spec):
    engine='sql' if int(q[1:])<=48 else 'js'
    code=(base/f'queries/{q}.sql').read_text().strip() if engine=='sql' else re.search(' '+q+':\\(\\)=>(.*)',mongo)[1].rstrip(',')
    inputs=', '.join(k+'='+str(v) for k,v in params.items() if ':'+k in code) if engine=='sql' else ', '.join(sorted(set(re.findall(r'p\.\w+',code))))
    qdoc+=f'\n## {q} · {purpose}\n\n{topic} · {screen} · `/api/queries/{q}/run` · Inputs {inputs or "none"}\n\nExpected rows — {purpose.lower()}. Empty sets are valid when filters exclude all records.\n\n~~~{engine}\n{code}\n~~~\n'
assert qdoc.count('## Q')==60
write('../query_catalog.md',qdoc)
