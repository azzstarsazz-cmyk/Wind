import os,json,html,pathlib,requests,random,re,hashlib,tempfile
TOKEN=os.environ['BOT_TOKEN']; CHANNEL=os.environ['CHANNEL_ID']; STATE=pathlib.Path('state.json')
raw=json.loads(STATE.read_text()) if STATE.exists() else {}
s={'seen':raw,'posts':[],'index':{}} if isinstance(raw,list) else raw
for k,v in [('seen',[]),('posts',[]),('index',{})]: s.setdefault(k,v)
E=lambda x:html.escape(str(x),quote=True)
C={'client':'Клиентские моды','fps':'Оптимизация','packs':'Ресурспаки','shaders':'Шейдеры','pvp':'PvP-ресурспаки','vanilla':'Vanilla+','global':'Глобальные моды','modpacks':'Сборки'}
T={'client':'клиентские','fps':'оптимизация','packs':'ресурспаки','shaders':'шейдеры','pvp':'pvp','vanilla':'vanilla','global':'глобальные','modpacks':'сборки'}
# Conservative allowlist; custom and unclear licenses require manual review.
LICENSES={'MIT','Apache-2.0','BSD-2-Clause','BSD-3-Clause','ISC','CC0-1.0','CC-BY-4.0','CC-BY-SA-4.0','Unlicense','0BSD'}
headers={'User-Agent':'WindRoom/0.2 (Telegram curator)'}
def save():
 tmp=STATE.with_suffix('.tmp');tmp.write_text(json.dumps(s,ensure_ascii=False,indent=2));tmp.replace(STATE)
def api(path,params=None):
 r=requests.get('https://api.modrinth.com/v2/'+path,params=params,headers=headers,timeout=30);r.raise_for_status();return r.json()
def tg(method,data,files=None):
 url=f'https://api.telegram.org/bot{TOKEN}/{method}'
 if files:
  r=requests.post(url,data={k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in data.items()},files=files,timeout=120)
 else:r=requests.post(url,json=data,timeout=45)
 if not r.ok: raise RuntimeError(f'Telegram {method}: HTTP {r.status_code}: {r.json().get("description", "error")}')
 return r.json()['result']
chat=tg('getChat',{'chat_id':CHANNEL}); base='https://t.me/'+chat['username'] if chat.get('username') else 'https://t.me/c/'+str(chat['id']).removeprefix('-100')
def link(mid):return f'{base}/{mid}'
def message(text,keyboard=None):
 d={'chat_id':CHANNEL,'text':text,'parse_mode':'HTML','link_preview_options':{'is_disabled':True}}
 if keyboard:d['reply_markup']={'inline_keyboard':keyboard}
 return tg('sendMessage',d)['message_id']
def upsert(key,text,keyboard=None):
 d={'chat_id':CHANNEL,'text':text,'parse_mode':'HTML','link_preview_options':{'is_disabled':True},'reply_markup':{'inline_keyboard':keyboard or []}}
 if key in s['index']:
  try:tg('editMessageText',dict(d,message_id=s['index'][key]));return
  except RuntimeError as ex:
   if 'message is not modified' in str(ex):return
   if 'message to edit not found' not in str(ex):raise
 s['index'][key]=message(text,keyboard);save()
def index():
 for k,label in C.items():
  posts=[p for p in s['posts'] if p['category']==k]; chunks=[posts[i:i+20] for i in range(0,len(posts),20)] or [[]]
  for i,chunk in enumerate(chunks):
   key=f'{k}:{i}'; body=f'<b>WindRoom / {label}</b>\n\n#{T[k]} · {len(posts)} ресурсов\nСтраница {i+1}/{len(chunks)}\n\n'+('\n'.join(f'• <a href="{link(p["message_id"])}">{E(p["title"][:100])}</a> · {E(p["version"])}' for p in chunk) or 'Пока нет публикаций.')
   upsert(key,body)
  for i,chunk in enumerate(chunks):
   key=f'{k}:{i}'; body=f'<b>WindRoom / {label}</b>\n\n#{T[k]} · {len(posts)} ресурсов\nСтраница {i+1}/{len(chunks)}\n\n'+('\n'.join(f'• <a href="{link(p["message_id"])}">{E(p["title"][:100])}</a> · {E(p["version"])}' for p in chunk) or 'Пока нет публикаций.')
   nav=[]
   if i:nav.append({'text':'‹ Назад','url':link(s['index'][f'{k}:{i-1}'])})
   if i+1<len(chunks):nav.append({'text':'Далее ›','url':link(s['index'][f'{k}:{i+1}'])})
   kb=[nav] if nav else []
   if 'home' in s['index']:kb.append([{'text':'Все категории','url':link(s['index']['home'])}])
   upsert(key,body,kb)
 rows=[[{'text':C[k],'url':link(s['index'][f'{k}:0'])} for k in list(C)[i:i+2]] for i in range(0,len(C),2)]
 upsert('home','<b>WindRoom / Каталог</b>\n\nМоды, ресурспаки и всё, что делает Minecraft лучше.\n\nВыбери категорию. Для поиска по названию или хештегу используй лупу в канале.\n\nРесурсов в каталоге: '+str(len(s['posts'])),rows)
 if not s.get('pinned'):
  tg('pinChatMessage',{'chat_id':CHANNEL,'message_id':s['index']['home'],'disable_notification':True});s['pinned']=True;save()
def modern(v):return bool(re.fullmatch(r'1\.(?:2[1-9]|[3-9]\d)(?:\.\d+)?',v))
def classify(kind,cats):
 if kind=='shader':return 'shaders'
 if kind=='modpack':return 'modpacks'
 if kind=='resourcepack':return 'pvp' if 'combat' in cats else 'packs'
 if 'optimization' in cats:return 'fps'
 if 'worldgen' in cats or 'adventure' in cats:return 'global'
 if 'utility' in cats or 'equipment' in cats:return 'vanilla'
 return 'client'
def translate(text):
 if re.search('[а-яА-ЯёЁ]',text) and not re.search('[a-zA-Z]{4,}',text):return text
 import argostranslate.translate
 out=argostranslate.translate.translate(text,'en','ru')
 if not re.search('[а-яА-ЯёЁ]',out):raise ValueError('No Russian translation')
 return out

def publish():
 kind=random.choice(['mod','mod','resourcepack','shader','modpack']); order=random.choice(['newest','updated','downloads','follows'])
 hits=api('search',{'facets':json.dumps([[f'project_type:{kind}']]),'index':order,'limit':100})['hits']
 for h in hits:
  if h['project_id'] in s['seen']:continue
  p=api('project/'+h['project_id']); lic=(p.get('license') or {}).get('id','')
  if lic not in LICENSES:continue
  versions=api('project/'+h['project_id']+'/version'); v=next((v for v in versions if v['version_type']=='release' and any(modern(x) for x in v['game_versions'])),None)
  if not v:continue
  f=next((f for f in v['files'] if f.get('primary')),None) or next(iter(v['files']),None)
  if not f or f['size']>49_000_000 or not f['filename'].lower().endswith(('.jar','.zip','.mrpack')):continue
  if kind=='mod' and p.get('client_side')=='unsupported' and not set(p.get('categories',[]))&{'worldgen','adventure'}:continue
  desc=p.get('description','').strip()
  if not desc:continue
  try:desc=translate(desc[:400])[:330]
  except Exception as ex:print('Translation unavailable:',type(ex).__name__);continue
  cat=classify(kind,p.get('categories',[])); ver=', '.join(x for x in v['game_versions'] if modern(x)); loaders=', '.join(v.get('loaders',[])); url=f'https://modrinth.com/{kind}/{p["slug"]}'
  ads=random.choice(['Твой Minecraft может больше.','Больше находок в WindRoom.','Меняй игру вместе с WindRoom.'])
  deps=[d for d in v.get('dependencies',[]) if d.get('dependency_type')=='required']; deptext='\nЗависимости: <a href="'+E(url)+'">проверь на странице автора</a>' if deps else ''
  caption=f'<b>{E(p["title"][:100])}</b>\n\n{E(desc)}\n\nMinecraft: {E(ver[:100])}\n'+(f'Загрузчик: {E(loaders[:80])}\n' if loaders else '')+f'Автор: {E(h.get("author",""))} · {E(lic)}{deptext}\n<a href="{E(url)}">Источник и лицензия</a>\n\n<a href="{base}">{E(ads)}</a>\n#{T[cat]} #WindRoom'
  # License of software does not automatically cover gallery images. Opt in only after checking rights.
  with tempfile.TemporaryFile() as fp:
   sha=hashlib.sha512(); size=0
   with requests.get(f['url'],stream=True,timeout=60) as r:
    r.raise_for_status()
    for block in r.iter_content(65536):
     size+=len(block)
     if size>49_000_000:break
     sha.update(block);fp.write(block)
   if size!=f['size'] or sha.hexdigest()!=f.get('hashes',{}).get('sha512'):continue
   fp.seek(0)
   result=tg('sendDocument',{'chat_id':CHANNEL,'caption':caption,'parse_mode':'HTML'}, {'document':(pathlib.Path(f['filename']).name,fp,'application/octet-stream')})
  s['seen'].append(h['project_id']);s['posts'].append({'title':p['title'],'category':cat,'version':ver[:100],'message_id':result['message_id']});save()
  if os.getenv('ALLOW_GALLERY')=='1':
   photos=[x['url'] for x in p.get('gallery',[]) if x.get('url')][:4]
   try:
    if len(photos)>1:tg('sendMediaGroup',{'chat_id':CHANNEL,'media':[{'type':'photo','media':x} for x in photos]})
    elif photos:tg('sendPhoto',{'chat_id':CHANNEL,'photo':photos[0]})
   except RuntimeError as ex:print('Gallery failed:',str(ex))
  return
 print('No eligible project')
if os.getenv('INDEX_ONLY')!='1':publish()
index();index() # second pass adds home links on first run
