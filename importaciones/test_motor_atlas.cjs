/* Ejecuta el JavaScript REAL del juego en Node. DOM/Canvas/Image simulados;
   comprueba lógica, no decodificación gráfica ni aspecto de navegador. */
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const ruta=process.argv[2], base=process.argv[3];
if(!ruta||!base)throw Error('Uso: node test_motor_atlas.cjs demo.html index.html');
const noop=()=>{};
function entorno(file,movil=false,original=false){
 let html=fs.readFileSync(file,'utf8');
 let script=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
 if(original)script=script.replace("window.__cm={",`window.__base={
 iniciar:(modo,a,b)=>{S.mode=modo;S.picks=[a,b];S.sound=false;down.clear();start();S.paused=true;G.intro=0},
 posicion:(a,b)=>{act(G.T[0]).x=a;act(G.T[1]).x=b;act(G.T[0]).face=a<b?1:-1;act(G.T[1]).face=a<b?-1:1},
 paso:(n,keys=[])=>{down.clear();keys.forEach(k=>down.add(k));for(let i=0;i<n;i++)update();render();return hashG()}
 };window.__cm={`);
 const gradient={addColorStop:(n,c)=>{assert(Number.isFinite(n));assert(typeof c==='string'&&!c.includes('undefined'))}};
 const cx=new Proxy({createLinearGradient:()=>gradient,createRadialGradient:(...q)=>{assert(q.every(Number.isFinite));return gradient},
   measureText:()=>({width:10}),getImageData:()=>({data:new Uint8ClampedArray(4)}),createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
   getTransform:()=>({a:1,b:0,c:0,d:1,e:0,f:0})},{get:(t,k)=>k in t?t[k]:noop});
 const el=()=>{const children=new Map();
  return {style:{setProperty:noop,removeProperty:noop},classList:{add:noop,remove:noop,toggle:noop,contains:()=>false},
   dataset:{},width:960,height:540,clientWidth:960,clientHeight:540,offsetWidth:960,offsetHeight:540,
   getContext:()=>cx,toDataURL:()=>'',getBoundingClientRect:()=>({width:960,height:540,x:0,y:0,left:0,top:0,right:960,bottom:540}),
   querySelector:s=>{if(!children.has(s))children.set(s,el());return children.get(s)},querySelectorAll:()=>[],
   appendChild:noop,remove:noop,addEventListener:noop,removeEventListener:noop,focus:noop};
 };
 const els=new Map(),doc={getElementById:s=>{if(!els.has(s))els.set(s,el());return els.get(s)},createElement:el,
  querySelector:el,querySelectorAll:()=>[],addEventListener:noop,documentElement:el(),body:el(),fullscreenElement:null};
 const queue=[],cargadas=[];
 class Img {set src(u){this._src=u;const existe=fs.existsSync(path.join(path.dirname(file),u));if(existe)cargadas.push(u);
   this.width=this.naturalWidth=existe?1024:0;this.height=this.naturalHeight=existe?1024:0;
   queue.push(()=>existe?this.onload?.():this.onerror?.())}get src(){return this._src}}
 const ctx={console,document:doc,Image:Img,performance:{now:()=>0},requestAnimationFrame:noop,
  setTimeout:noop,clearTimeout:noop,setInterval:noop,clearInterval:noop,addEventListener:noop,removeEventListener:noop,
  matchMedia:()=>({matches:movil,addEventListener:noop}),navigator:{userAgent:movil?'Android':'Test',deviceMemory:8,getGamepads:()=>[]},
  localStorage:{getItem:()=>null,setItem:noop},innerWidth:960,innerHeight:540,devicePixelRatio:1,screen:{orientation:{}},
  URLSearchParams,location:{search:'',hash:'',href:'http://local/'},window:null};
 ctx.window=ctx;ctx.globalThis=ctx;vm.createContext(ctx);vm.runInContext(script,ctx,{timeout:5000});
 for(const f of queue)f();
 return {a:original?ctx.__base:ctx.__atlasDemo,cargadas};
}
const hd=entorno(ruta),mobile=entorno(ruta,true),a=hd.a,b=mobile.a;
const original=entorno(base,false,true).a;
const roster=['eclipse','coraza','kaen','jeff','huaso','cryon'];
const id=a.id,idx=a.roster().indexOf(id);assert.equal(idx,6);
assert.deepEqual(Array.from(a.roster()).slice(0,6),roster);
assert(a.listo()&&b.listo());assert(hd.cargadas.some(x=>x.includes('/atlas/')));assert(mobile.cargadas.some(x=>x.includes('/atlas_h/')));
let pruebas=0;
function test(nombre,fn){fn();pruebas++;console.log('OK',nombre)}
function iniciar(obj,x=600,y=690){obj.iniciar('2p',[idx],[idx]);obj.posicion(x,y)}
function especial(obj,dir,boton){
 obj.paso(1,['KeyS']);obj.paso(1,['KeyS',dir]);obj.paso(1,[dir,boton]);obj.paso(4,[]);
}
test('registro HD y móvil, roster original intacto',()=>{
 iniciar(a);iniciar(b);assert.equal(a.estado().hq,1);assert.equal(b.estado().hq,.5);
 assert.equal(a.estado().f[0].frame.k,'idle');
});
test('golpe L, dos cajas activas y daño',()=>{
 iniciar(a);a.paso(1,['KeyF']);a.paso(5,[]);let s=a.estado();assert.equal(s.f[0].hit.length,2);
 assert(s.f[1].hp<1000);a.paso(50,[]);assert.equal(a.estado().f[0].st,'idle');
});
test('hueco entre cajas no golpea',()=>{
 iniciar(a,600,657);especial(a,'KeyD','KeyC');assert.equal(a.estado().f[0].arte,'Prueba 236');
 assert.equal(a.estado().f[0].hit.length,2);a.paso(100,[]);assert.equal(a.estado().f[1].hp,1000);
});
test('ataque fuera de alcance no golpea',()=>{
 iniciar(a,600,850);especial(a,'KeyD','KeyC');a.paso(100,[]);assert.equal(a.estado().f[1].hp,1000);
});
test('orientación izquierda refleja las cajas',()=>{
 iniciar(a,690,600);especial(a,'KeyA','KeyC');const s=a.estado();assert.equal(s.f[0].arte,'Prueba 236');
 assert(s.f[0].hit.every(x=>x.x2<s.f[0].x));a.paso(100,[]);assert(a.estado().f[1].hp<1000);
});
for(const [dir,arco] of [['KeyD','236'],['KeyA','214']])for(const [key,btn] of [['KeyF','L'],['KeyC','M'],['KeyG','HP']]){
 test(`${arco} ${btn}: comando, cuadro y regreso a reposo`,()=>{
  iniciar(a);especial(a,dir,key);const s=a.estado();assert.equal(s.f[0].arte,'Prueba '+arco);
  assert.equal(s.f[0].btn,btn);assert.equal(s.f[0].frame.k,'special_'+arco);a.paso(100,[]);
  assert.equal(a.estado().f[0].st,'idle');assert(a.estado().f[1].hp<1000);
 });
}
test('mismo hash lógico con HD y móvil',()=>{
 iniciar(a);iniciar(b);
 for(const [n,keys] of [[1,['KeyS']],[1,['KeyS','KeyD']],[1,['KeyD','KeyC']],[4,[]],[30,[]],[70,[]]]){
  assert.equal(a.paso(n,keys),b.paso(n,keys));
 }
});
test('repetición determinista local con entradas iguales',()=>{
 const jugar=()=>{iniciar(a);especial(a,'KeyD','KeyC');return a.paso(40,[])};
 assert.equal(jugar(),jugar());
});
for(let i=0;i<6;i++)for(const [boton,btn] of [['KeyF','L'],['KeyC','M'],['KeyG','HP']])test('regresión original '+roster[i]+' 214 '+btn,()=>{
 const j=(i+1)%6;
 a.iniciar('2p',[i],[j]);original.iniciar('2p',[i],[j]);a.posicion(600,690);original.posicion(600,690);
 for(const [n,k] of [[1,['KeyS']],[1,['KeyS','KeyA']],[1,['KeyA',boton]],[4,[]]]){
  assert.equal(a.paso(n,k),original.paso(n,k));
 }
 assert.equal(a.estado().f[0].ataque,'Q');assert.equal(a.estado().f[0].btn,btn);
 assert.equal(a.paso(100,[]),original.paso(100,[]));
});
test('entrenamiento y CPU no lanzan excepciones',()=>{
 for(const modo of ['train','1p']){
  a.iniciar(modo,[idx],[idx]);a.posicion(600,690);a.paso(1,['KeyF']);a.paso(60,[]);
  assert(a.estado().f.every(f=>Number.isFinite(f.hp)&&Number.isFinite(f.x)));
 }
});
console.log(JSON.stringify({pruebas,modo:'Node VM, DOM/Canvas simulados',online_real:false,navegador_real:false}));
