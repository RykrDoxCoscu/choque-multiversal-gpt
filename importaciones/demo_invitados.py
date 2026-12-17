"""Ejecutar desde la raíz con Python 3, Pillow y libarchive.so.13.
Requiere Jago Supers Fixed.rar, Fulgore Supers Fixed.rar y animaciones_mugen.json.
Genera demo-invitados.html y atlas locales. Usar solo con paquetes de confianza.
"""
from pathlib import Path
if "const invitados=" in Path("index.html").read_text():
 raise SystemExit("Los invitados ya están registrados")
import ctypes as c,struct,io,json,os,re
from PIL import Image
L=c.CDLL('libarchive.so.13');P=c.c_void_p
def call(n,r,*args):
 f=getattr(L,'archive_'+n);f.restype=r;f.argtypes=[P if type(x)==int else c.c_char_p if type(x)==bytes else P for x in args];return f(*args)
def read(path):
 a=call('read_new',P)
 for x in ['filter','format']:call('read_support_'+x+'_all',intc,a)
 call('read_open_filename',intc,a,path.encode(),16384); e=P();buf=c.create_string_buffer(65536)
 while call('read_next_header',intc,a,c.byref(e))==0:
  n=call('entry_pathname',c.c_char_p,e.value).lower()
  if n.endswith((b'.sff',b'.air',b'.act',b'.def')):
   b=bytearray()
   while (k:=call('read_data',c.c_ssize_t,a,buf,len(buf)))>0:b.extend(buf.raw[:k])
   assert k==0
   yield n,bytes(b)
 call('read_free',intc,a)
intc=c.c_int
tables={}
for name in ['Jago','Fulgore']:
 path=name+' Supers Fixed.rar';d=dict(read(path));get=lambda ext:next(v for n,v in d.items() if n.endswith(ext))
 print(name,[n for n in d if n.endswith(b'act')],re.findall(rb'(?im)^pal1\s*=.*',get(b'.def')))
 air=get(b'.air').decode('latin1')
 for l in re.finditer(r'(?im)^\[begin action (1\d{3}|30\d\d)\]',air):print(air[l.start()-43:l.end()].strip().replace('\r','').replace('\n',' ')[:68])
 b=get(b'.sff');pos=512;imgs=[];lookup={};pal=None
 while 0<pos<len(b):
  nxt,size,x,y,g,n,link,shared=struct.unpack_from('<IIhhHHHB',b,pos)
  if size:
   raw=b[pos+32:pos+32+size]
   if shared and pal:raw+=b'\x0c'+pal
   im=Image.open(io.BytesIO(raw));im.load()
   if not shared:pal=bytes(im.getpalette())
   im.info['transparency']=0;im=im.convert('RGBA')
  else:im=imgs[link]
  imgs.append(im);lookup[g,n]=im;pos=nxt
 print(imgs[0].size,lookup[0,0].getbbox())
 id=name.lower();base='sprites/'+id+'/'
 for folder in ['atlas','atlas_h']:os.makedirs(base+folder,exist_ok=True)
 data=json.load(open('animaciones_mugen.json'))[path]
 atlas=Image.new('RGBA',(2048,2048));cache={};X=Y=row=0;t={};tables[id]=t
 for a in map(str,[0,11,20,21,41,100,105,110,111,170,181,190,195,200,210,220,230,240,250,400,410,420,430,450,600,610,640,800,1000,1010,1020,1030,1035,1040,1050,1060,1070,1080,3000,3070,5000,5010,5030,5100,5110,5120]):
  if a not in data:continue
  fs=[];dur=[];hits=[]
  for v in data[a]['frames']:
   k=tuple(v['sprite'])
   if k not in lookup:continue
   im=lookup[k];w,h=im.size
   if k not in cache:
    if X+w>=2048:X=0;Y+=row+2;row=0
    assert Y+h<2048
    atlas.paste(im,(X,Y));cache[k]=(X,Y);X+=w+2;row=max(row,h)
   ax,ay=[i-j for i,j in zip(v['anchor'],v['offset'])]
   fs.append(['atlas/poses.webp',*cache[k],ax,ay,w,h]);dur.append(max(1,v['ticks']))
   if v['clsn1']:hits.append(len(fs)-1)
  if fs:t['idle' if a=='0' else a]=dict(f=fs,s=3.22 if id=='jago' else 3.04,dur=dur,hits=hits)
 print(id,list(t),Y+row)
 atlas=atlas.crop((0,0,2048,(Y+row+1)//2*2))
 atlas.save(base+'atlas/poses.webp',lossless=True)
 atlas.resize((1024,atlas.height//2)).save(base+'atlas_h/poses.webp',lossless=True)
 im=lookup[0,0];im=im.crop(im.getbbox());pic=Image.new('RGBA',(240,320));im=im.resize((min(232,round(im.width*305/im.height)),min(305,round(im.height*232/im.width))),0);pic.paste(im,((240-im.width)//2,320-im.height));pic.save(base+'select.webp',lossless=True)
json.dump(tables,open('tablas.json','w'),separators=(',',':'))
s=open('index.html').read()
s=s.replace('const GCOL={',"""R.push(
 {...R[2],id:'jago',n:'Jago',sn:'Jago',g:'Killer Instinct',ds:'Presiona con patadas y castiga saltos con Tiger Fury.',spd:4.1,hp:975,tc:'Filo del tigre',spn:'Endokuken',mv:{S:{t:'proj',k:'fire',n:'Endokuken'},'6S':{t:'tackle',v:11,n:'Wind Kick',wb:1},'2S':{t:'cut',n:'Tiger Fury'}},sun:'Shadow Endokuken',sun3:'Endokuken máximo',suc:'#70ffbc'},
 {...R[1],id:'fulgore',n:'Fulgore',sn:'Fulgore',g:'Killer Instinct',ds:'Combina disparos de energía con cambios de lado.',float:0,hp:1075,spd:3.25,tc:'Doble filo',spn:'Energy Bolt',mv:{S:{t:'proj',k:'laser',n:'Energy Bolt'},'6S':{t:'tackle',v:15,n:'Blade Dash',wb:1},'2S':{t:'tele',n:'Teleport'}},asB:{t:'rush'},asBn:'Carga',sun:'Shadow Energy Bolt',sun3:'Shadow Machine Gun',suc:'#50ebff'}
);
const GCOL={'Killer Instinct':['#224970','#0b112d'],""")
s=s.replace('function medio(T',"""ARTES.jago=[{...ARTES.kaen[0],n:'Wind Kick EX',step:98,power:93},{...ARTES.kaen[1],n:'Tiger Fury EX',power:92}];
ARTES.fulgore=[{...ARTES.coraza[0],n:'Blade Dash EX',step:104,power:98},{...ARTES.coraza[1],n:'Eye Laser',power:56}];
VAR214.jago=VAR214.kaen;
VAR214.fulgore=VAR214.coraza;
ESTILO.jago={...ESTILO.kaen,n:'Laser Sword'};
ESTILO.fulgore={...ESTILO.coraza,n:'Plasma Slice'};
function medio(T""")
s=s.replace('for(const id in HDSPEC){const sp=',"""const invitados="""+open('tablas.json').read()+""";
for(const id of Object.keys(invitados))HDSPEC[id]={base:'sprites/'+id+'/',pox:69,poy:114,t:invitados[id]};
function cuadroInvitado(f){
 const id=f.d.id,j=id==='jago',a=f.atk,H=HD[id],st=f.st,t=G?.fc||f.tm||0;
 let key='idle',p=null;
 if(st==='ko')key=5110;
 else if(st==='down')key=f.t>16?5110:5120,p=(16-f.t)/16;
 else if(st==='hit')key=f.ground?5000:5030;
 else if(st==='cast')key=!j&&(G.beam?.lv===3||G.cine?.lv===3)?3070:3000;
 else if(st==='grab')key=800;
 else if(a){
  key=a.arte?(a.arte===undefined?200:a.arte.intensidad?(j?1010:1060):(j?1020:1050)):
   a.k==='S'?(a.proj?1000:a.cut?1010:a.tele?1070:j?1020:1050):
   ({L:200,'6L':230,'4L':210,M:210,MM:j?1030:1040,H:220,'2L':430,'2M':410,'6M':240,'2H':450,'6H':250,jL:600,jM:610,jH:640,j2H:640,T:800,TA:195,TC:j?1035:1050,SD:100,V:250})[a.k]||220;
  const m=invitados[id][key],n=m.f.length,i=m.hits[0]??Math.floor(n*.45),end=(m.hits.at(-1)??i)+1;
  p=(a.t<a.su?i*a.t/a.su:a.t<a.su+a.ac?i+(end-i)*(a.t-a.su)/a.ac:end+(n-end)*(a.t-a.su-a.ac)/Math.max(1,a.re))/n;
 }else if(f.blocking||f.bst>0)key=f.crouch?111:110;
 else if(!f.ground)key=41,p=.5+f.vy/30;
 else if(st==='dash')key=100;
 else if(f.crouch)key=11;
 else if(Math.abs(f.vx)>.3)key=f.vx*f.face>0?20:21;
 else if(G?.over&&G.over.w>=0&&act(G.T[G.over.w])===f)key=181;
 else if(G?.intro>0)key=190,p=(100-G.intro)/90;
 const fs=ga(H,key);if(!fs)return ga(H,'idle')?.[0];
 if(p!==null)return at(fs,p);
 const dur=invitados[id][key].dur;
 let tick=t%dur.reduce((x,y)=>x+y,0);
 return fs[dur.findIndex(d=>(tick-=d)<0)]
}
for(const id in HDSPEC){const sp=""",1)
s=s.replace("function hdFrame(f){","function hdFrame(f){if(invitados[f.d.id])return cuadroInvitado(f);").replace("function hdAssist(a){","function hdAssist(a){if(invitados[a.f.d.id])return at(ga(HD[a.f.d.id],a.t<12?100:1000)||[null],a.t<12?a.t/12:(a.t-12)/24);")
s=s.replace("const PORTIMG={","const PORTIMG={jago:'sprites/jago/select.webp',fulgore:'sprites/fulgore/select.webp',").replace('6 de 10 luchadores','8 luchadores · Jago y Fulgore').replace("NETV='cm-net-12'","NETV='cm-net-ki8-v1'").replace('a.arte===undefined?200:','')
s=s.replace("const tintas={kaen:","const tintas={jago:'#70ffbc',fulgore:'#50ebff',kaen:").replace("c=tintas[id],r=","c=tintas[id]??'#ffcf3a',r=")
open('demo-invitados.html','w').write(s)
