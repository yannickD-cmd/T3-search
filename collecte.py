"""Découverte de liens sur la première page. Python 3.10+."""
import concurrent.futures, datetime, json, re, sqlite3, sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
from urllib.request import Request,urlopen

class Links(HTMLParser):
    def __init__(self,url,pattern):
        super().__init__()
        self.base=url
        self.pattern=re.compile(pattern)
        self.links=set()

    def handle_starttag(self,tag,attrs):
        href=dict(attrs).get('href')
        if tag!='a' or not href:
            return
        u=urlsplit(urljoin(self.base,href))
        if u.hostname==urlsplit(self.base).hostname and self.pattern.search(u.path):
            self.links.add(u._replace(query='',fragment='').geturl().rstrip('/'))

def fetch(entry):
    site,(url,pattern)=entry
    try:
        with urlopen(Request(url,headers={'User-Agent':'T3-link-monitor/0.1'}),timeout=20) as page:
            parser=Links(page.url,pattern)
            parser.feed(page.read().decode('utf-8','replace'))
            parser.close()
            return site,sorted(parser.links),('ok' if parser.links else 'à vérifier (JS, page vide ou filtre)')
    except Exception as e:
        return site,[],str(e)

def record(db,results):
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    db.execute('CREATE TABLE IF NOT EXISTS liens(site TEXT,url TEXT,premiere_vue TEXT,derniere_vue TEXT,PRIMARY KEY(site,url))')
    new=[]
    with db:
        for site,links,status in results:
            before=len(new)
            for url in links:
                if db.execute('INSERT OR IGNORE INTO liens VALUES(?,?,?,?)',(site,url,now,now)).rowcount:
                    new.append(dict(site=site,url=url))
                else:
                    db.execute('UPDATE liens SET derniere_vue=? WHERE site=? AND url=?',(now,site,url))
            print(site,len(links),'liens,',len(new)-before,'nouveaux,',status)
    return new

if __name__=='__main__':
    config=json.loads(Path(__file__).with_name('pilote.json').read_text(encoding='utf8'))
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results=list(pool.map(fetch,config.items()))
    db=sqlite3.connect('t3.sqlite')
    new=record(db,results)
    Path('nouveaux.json').write_text(json.dumps(new,ensure_ascii=False,indent=2),encoding='utf8')
    if '--test' in sys.argv:
        replay=record(db,results)
        assert not replay and any(r[1] for r in results)
        print('Relecture identique sans doublon')
    if any(r[2]!='ok' for r in results):
        sys.exit(2)
