import os, json, urllib.request, datetime, html
from pathlib import Path
from collections import Counter

user=os.environ['GITHUB_USER']; token=os.environ['STATS_TOKEN']
def graphql(query, variables):
    req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':query,'variables':variables}).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','User-Agent':'profile-stats'})
    with urllib.request.urlopen(req,timeout=60) as r: data=json.load(r)
    if data.get('errors'): raise RuntimeError(data['errors'])
    return data['data']['user']
q='''query($login:String!, $cursor:String){user(login:$login){createdAt pullRequests{totalCount} repositories(first:100,after:$cursor,ownerAffiliations:[OWNER],isFork:false,privacy:PUBLIC){totalCount pageInfo{hasNextPage endCursor} nodes{stargazerCount languages(first:100){edges{size node{name color}}}}}}}'''
langs=Counter(); colors={}; stars=0; cursor=None
while True:
    u=graphql(q,{'login':user,'cursor':cursor}); repos=u['repositories']; count=repos['totalCount']; prs=u['pullRequests']['totalCount']
    for repo in repos['nodes']:
        stars+=repo['stargazerCount']
        for edge in repo['languages']['edges']:
            name=edge['node']['name']; langs[name]+=edge['size']; colors[name]=edge['node']['color'] or '#a9b1d6'
    if not repos['pageInfo']['hasNextPage']: break
    cursor=repos['pageInfo']['endCursor']
now=datetime.datetime.now(datetime.timezone.utc); start=now-datetime.timedelta(days=365)
c=graphql('''query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){contributionsCollection(from:$from,to:$to){totalCommitContributions}}}''',{'login':user,'from':start.isoformat(),'to':now.isoformat()})['contributionsCollection']['totalCommitContributions']
items=langs.most_common(6); total=sum(langs.values()); other=total-sum(v for _,v in items)
if other: items.append(('Other',other))
height=315+len(items)*32
s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" viewBox="0 0 760 {height}">',f'<rect x="1" y="1" width="758" height="{height-2}" rx="12" fill="#1a1b26" stroke="#414868"/>','<path d="M13 1 H747 Q759 1 759 13 V42 H1 V13 Q1 1 13 1" fill="#24283b"/>']
for i,col in enumerate(['#ff5f57','#febc2e','#28c840']): s.append(f'<circle cx="{23+i*20}" cy="22" r="6" fill="{col}"/>')
def text(x,y,value,color='#a9b1d6',size=16,anchor='start'):
    s.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="monospace" font-size="{size}" text-anchor="{anchor}">{html.escape(str(value))}</text>')
text(380,27,user+'@github — statistics',size=13,anchor='middle'); text(25,76,'❯ gh profile --stats','#7aa2f7')
for i,(label,val,col) in enumerate([('Commits (last 365 days)',c,'#7aa2f7'),('Pull requests',prs,'#bb9af7'),('Public non-fork repositories',count,'#9ece6a'),('Stars on those repositories',stars,'#e0af68')]):
    text(30,110+i*29,label); text(730,110+i*29,f'{val:,}',col,anchor='end')
s.append('<path d="M25 220 H735" stroke="#414868"/>'); text(25,250,'❯ gh languages --usage','#7aa2f7')
for i,(name,value) in enumerate(items):
    y=280+i*32; p=value/total*100; col=colors.get(name,'#8085c4'); text(30,y,name,size=14); s.append(f'<rect x="180" y="{y-11}" width="470" height="9" rx="4" fill="#292e42"/><rect x="180" y="{y-11}" width="{470*p/100:.2f}" height="9" rx="4" fill="{col}"/>'); text(730,y,f'{p:.1f}%',anchor='end',size=14)
if not items: text(30,280,'No public repository language data',size=14)
text(25,height-12,'[OK] Updated '+now.strftime('%Y-%m-%d')+' UTC · languages by code bytes','#9ece6a',12); s.append('</svg>')
Path('assets').mkdir(exist_ok=True); Path('assets/github-stats.svg').write_text('\n'.join(s),encoding='utf-8')
