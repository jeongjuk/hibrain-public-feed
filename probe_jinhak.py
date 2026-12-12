"""Check documented public Jinhak URLs once each; no credentials or bypass."""
import json
import time
import re
from pathlib import Path
import xml.etree.ElementTree as ET
import requests
from bs4 import BeautifulSoup

urls = [
 'https://www.jinhakpro.com/recruit/list?recruitTypeCode=L',
 'https://www.jinhakpro.com/recruit/list?recruitTypeCode=T',
 'https://www.jinhakpro.com/sitemap.xml',
 'https://www.jinhakpro.com/recruit/51627',
]
results=[]
for url in urls:
    row={'url':url}
    try:
        r=requests.get(url,timeout=(10,30))
        row.update(http=r.status_code,content_type=r.headers.get('content-type',''))
        if r.status_code==200:
            if url.endswith('.xml'):
                root=ET.fromstring(r.content)
                locs=[n.text for n in root.iter() if n.tag.endswith('loc') and n.text]
                row['recruit_urls']=sum(bool(re.fullmatch(r'https://www\.jinhakpro\.com/recruit/\d+',s)) for s in locs)
                row['child_sitemaps']=sum('.xml' in s for s in locs)
                row['valid']=bool(locs)
            else:
                soup=BeautifulSoup(r.text,'html.parser')
                row['title']=soup.title.get_text() if soup.title else ''
                if '/list?' in url:
                    node=soup.select_one('#__NUXT_DATA__')
                    data=json.loads(node.get_text()) if node else []
                    row['recruit_records']=sum(isinstance(x,dict) and 'recruitIdx' in x for x in data)
                    row['valid']=bool(row['recruit_records'])
                else:
                    node=soup.select_one('.TRU_detail_cont > .TRU_box2')
                    row['body_chars']=len(node.get_text(strip=True)) if node else 0
                    row['valid']=row['body_chars']>30
        else:
            soup=BeautifulSoup(r.text,'html.parser')
            row['title']=soup.title.get_text() if soup.title else ''
            row['valid']=False
    except Exception as e:
        row.update(error=type(e).__name__,valid=False)
    results.append(row)
    print(json.dumps(row,ensure_ascii=False),flush=True)
    time.sleep(5)
Path('jinhak-probe.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
raise SystemExit(0 if all(x.get('valid') for x in results) else 1)
