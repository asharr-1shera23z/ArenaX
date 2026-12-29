"""Build a repeatable SQL fixture. Run from repository root."""
from datetime import datetime, timedelta
from pathlib import Path
from collections import Counter
counts = Counter()
lines = []
def add(table, *values):
    def sql(x):
        if x is None: return 'NULL'
        if isinstance(x, datetime): return f"TIMESTAMP '{x:%Y-%m-%d %H:%M:%S} +00:00'"
        if isinstance(x, str): return "'" + x.replace("'","''") + "'"
        return str(x)
    lines.append(f"INSERT INTO {table} VALUES ({','.join(map(sql,values))});")
    counts[table]+=1

epoch=datetime(2023,1,1)
minute=timedelta(minutes=1)
roles='PLAYER ORGANISER REFEREE SPONSOR ADMIN'.split()
for i,r in enumerate(roles,1): add('roles',i,r)
cities='Lahore Karachi Islamabad Multan Quetta Peshawar Sialkot Rawalpindi Hyderabad Gujrat Sukkur Abbottabad Faisalabad Bahawalpur Skardu'.split()
names='Falcons Vipers Lynx Kings Aces Riders Ravens Blades Titans Panthers Wolves Giants Hawks Knights Stars Foxes Storm Lions Bears Comets'.split()
for i in range(1,151):
    label=names[(i-1)%20]+str(i)
    add('users',i,f'u{i}@example.test',None,label,'ACTIVE',epoch)
    role=1 if i<=105 else 2 if i<=120 else 3 if i<=135 else 4
    add('user_roles',i,role)
    if role==1:
        add('players',i,label.lower(),None if i%7==0 else datetime(1995+i%10,1,1))
        add('competitors',100+i,i,None)
    elif role==2: add('organisers',i,cities[i-106]+' Gaming')
    elif role==3: add('referees',i,'Circuit-'+str(i))
    else:
        add('sponsors',i-135,cities[i-136]+' Fiber')
        add('sponsor_users',i-135,i)
add('user_roles',106,5)
for i,name in enumerate(names,1):
    add('teams',i,cities[(i-1)%15]+' '+name,i*5-4,'ACTIVE')
    add('competitors',i,None,i)
    for p in range(i*5-4,i*5+1):
        add('roster_memberships',p,i,p,'CAPTAIN' if p%5==1 else 'MEMBER',epoch,None)
for i,city in enumerate(cities,1):
    add('venues',i,city+' Expo Hall',city,200+i*10)
    add('game_titles',i,'Valorant|Tekken 8|Dota 2|Rocket League|CS2|Street Fighter 6|StarCraft II|League of Legends|PUBG|Apex Legends|Overwatch 2|Fortnite|Brawlhalla|EA FC|Rainbow Six Siege'.split('|')[i-1],None)
for i in range(50):
    start=datetime(2023,2,1)+timedelta(days=i*3)
    add('player_bans',i+1,1+i,start,start+timedelta(days=1),'Missed mandatory check-in')

def event(e,start,solo=False,league=False,opened=False):
    org=106+(e-1)%15
    lan=e%2==1
    fmt='LEAGUE' if league else 'SINGLE_ELIM'
    fee=0 if league else 1000 if opened else 500+100*(e%5)
    state='OPEN' if opened else 'IN_PROGRESS' if league else 'SETTLED' if e<=50 else 'COMPLETED'
    size=8 if e==53 else 4
    add('tournaments',e,org,2 if solo else 1,cities[org-106]+' Cup '+str(e),fmt,'SOLO' if solo else 'TEAM','LAN' if lan else 'ONLINE',None if lan else 'Private lobby',org-105 if lan else None,100 if lan else None,size,1 if solo else 5,fee,start-timedelta(days=1),start,state)
    if not league: add('prize_allocations',e,1,fee*3)
    if opened:
        for j in range(1,6): add('registrations',e*10+j,e,j,fee,'PENDING',datetime(2026,1,1),None)
        add('payments',565,565,fee,'BANK','PENDING-565','PENDING',datetime(2026,1,2))
        return
    add('stages',e,e,'Pool A' if league else 'Playoffs',1,fmt)
    def player(j): return (e-1+j-1)%18+1 if solo else ((e-1+j-1)%18)*5+1
    for j in range(1,size+1):
        r=e*10+j
        t=start-timedelta(days=3)
        p=player(j)
        add('registrations',r,e,100+p if solo else (p+4)//5,fee,'CONFIRMED',t,None if league else 1 if j==1 else 2 if j==size//2+1 else None)
        for k in range(1 if solo else 5): add('registered_roster',r,e,p+k,'SOLO' if solo else 'CAPTAIN' if k==0 else 'MEMBER')
        if fee:
            add('payments',r,r,fee,'BANK','BANK-'+str(r),'CONFIRMED',t+minute)
            if j==1:
                add('refunds',r,r,50,'Early bird rebate','REB-'+str(r),'RECORDED',t+2*minute)
                add('sponsorships',r,org-105,r,250,t,'APPROVED')
        if lan: add('tickets',r,e,100+j,150,'SOLD','TIC-'+str(r))
    pairs=[(1,2),(3,4),(1,3)] if not league else [(1,2),(3,4),(1,3),(2,4),(1,4),(2,3)]
    if size==8: pairs=[(1,2),(3,4),(5,6),(7,8),(1,3),(5,7),(1,5)]
    for j,(a,b) in enumerate(pairs,1):
        m=e*10+j
        t=start+timedelta(hours=3*(j-1))
        ref=121+e%13
        done=not league or j<=5
        add('matches',m,e,((1 if j<=4 else 2 if j<=6 else 3) if size==8 else (j+1)//2),t,1,'SCHEDULED',None,None,None)
        for slot,num in enumerate([a,b],1):
            add('match_participants',m,slot,e*10+num,t if done else None)
        for f in (ref,ref+1): add('referee_assignments',m,f,t-minute)
        if not done: continue
        score=(3,1) if solo else (13,7+j%4)
        add('match_games',m,1,*score)
        add('match_results',m,m,1,e*10+a,ref,ref+1,'Score sheet',t+40*minute)
        add('game_history',m,1,*score)
        result=f"status='FINALIZED',final_result_id={m}" if m!=554 else "status='VERIFIED_PENDING_WINDOW'"
        lines.append(f"UPDATE matches SET {result},verified_at=scheduled_at+INTERVAL '40' MINUTE,dispute_deadline=scheduled_at+INTERVAL '70' MINUTE WHERE match_id={m};")
        if j==1:
            add('incident_reports',e,ref,m,player(b),'PAUSE','Latency review',t+10*minute)
            add('disputes',e,m,m,player(b),'Pause affected play','RESOLVED',t+45*minute)
            add('dispute_decisions',e,e,135,'UPHOLD','Replay checked',t+55*minute)
        if m!=554: add('audit_events',m,org,'MATCH',m,'FINALIZE',t+71*minute,'FINAL-'+str(m))
    if not league:
        for n in range(1,size-1): add('bracket_links',e*10+n,e*10+size//2+(n+1)//2,2-n%2)
        if e<=50: add('prize_payouts',e,e,1,e*10+1,fee*3,'PAY-'+str(e),'RECORDED')

for i in range(1,55): event(i,datetime(2024,1,10)+timedelta(days=i*7),i%2==0)
event(55,datetime(2025,3,1),league=True)
event(56,datetime(2099,1,1),opened=True)
base=Path('database/oracle')
chunks=[lines[i:i+150] for i in range(0,len(lines),150)]
body="DECLARE\n"
for i,chunk in enumerate(chunks):
    body+=f" PROCEDURE batch_{i} IS BEGIN\n  "+"\n  ".join(chunk)+"\n END;\n"
body+="BEGIN\n"+''.join(f" batch_{i};\n" for i in range(len(chunks)))
(base/'02_seed.sql').write_text(body+" COMMIT;\nEXCEPTION WHEN OTHERS THEN ROLLBACK; RAISE;\nEND;\n/\n")
(base/'06_counts.sql').write_text('\nUNION ALL\n'.join(f"SELECT '{k}' relation_name, COUNT(*) actual_rows, {v} seed_rows FROM {k}" for k,v in counts.items())+';\n')
print(counts)
