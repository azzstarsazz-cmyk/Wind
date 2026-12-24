import os, json, html, pathlib, requests, random
from datetime import datetime, timezone
TOKEN=os.environ['9299456572:AAH_6U64bSQcLFsfGUUrjUek6eoL0uY-DVM']; CHANNEL=os.environ['CHANNEL_ID']
STATE=pathlib.Path('state.json'); seen=json.loads(STATE.read_text()) if STATE.exists() else []
headers={'User-Agent':'WindRoom/1.0 (Telegram content curator)'}
def get(path,params=None):
 r=requests.get('https://api.modrinth.com/v2/'+path,params=params,headers=headers,timeout=30); r.raise_for_status(); return r.json()
def send(method,data):
 r=requests.post(f'https://api.telegram.org/bot{TOKEN}/{method}',json=data,timeout=40); r.raise_for_status(); result=r.json(); assert result['ok']; return result
kind=random.choice(['mod','resourcepack','shader']); labels={'mod':'Мод','resourcepack':'Ресурспак','shader':'Шейдер'}
hits=get('search',{'facets':json.dumps([[f'project_type:{kind}']]),'index':'updated','limit':100})['hits']
for hit in hits:
 if hit['project_id'] in seen or hit['downloads']<500: continue
 p=get('project/'+hit['project_id']); gallery=p.get('gallery') or []; photo=next((x['url'] for x in gallery if x.get('featured')),None) or (gallery[0]['url'] if gallery else None)
 e=html.escape; url=f'https://modrinth.com/{kind}/{p["slug"]}'
 versions=', '.join(p.get('game_versions',[])[-5:]); desc=p.get('description','')
 # Optional local translation via Argos Translate, if installed with EN-RU model.
 try:
  import argostranslate.translate
  desc=argostranslate.translate.translate(desc,'en','ru')
 except Exception: pass
 caption=f'<b>{e(p["title"])}</b> · {labels[kind]}\n\n{e(desc[:350])}\n\nВерсии: {e(versions or "см. источник")}\nСкачиваний: {p.get("downloads",0):,}\nАвтор: {e(hit.get("author","см. источник"))}\n\n<a href="{e(url)}">Скачать на Modrinth</a>\n\n#WindRoom #{labels[kind].lower()}'
 data={'chat_id':CHANNEL,'parse_mode':'HTML'}
 if photo: send('sendPhoto',dict(data,photo=photo,caption=caption))
 else: send('sendMessage',dict(data,text=caption))
 seen.append(hit['project_id']); STATE.write_text(json.dumps(seen,ensure_ascii=False)); print('Published',p['title']); break
else: print('No suitable new project')
