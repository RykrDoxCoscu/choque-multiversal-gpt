const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const src=fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0];
const handlers={},stub=new Proxy(function(){},{get:(o,k)=>k===Symbol.iterator?function*(){}:k===Symbol.toPrimitive?()=>0:k in o?o[k]:stub,apply:()=>stub,construct:()=>stub});
let ctx={window:null,document:stub,Image:stub,performance,console,navigator:stub,location:stub,matchMedia:stub,requestAnimationFrame:stub,setInterval:stub,setTimeout:stub,addEventListener:(n,f)=>handlers[n]=f};ctx.window=ctx;
vm.runInNewContext(src.replace('window.__cm={','window.__cm={decIn,sampleLocal,ARTES,ESTILO,cuadroArte,cuadroMedio,HD,vista2D,impactFX,update,R,applyHit,comboScale,upRush,meleeBox,hurtBox,melee,startSp,drawTrainingBoxes,'),ctx);
const c=ctx.__cm;
// node test.cjs --balance 128 0  (semillas por cruce y desplazamiento inicial)
// La semilla se fija exclusivamente en el entorno de pruebas.
if(process.argv[2]==='--balance'){
// Muestra orientativa. Repetir cada cruce con los lados invertidos.
const rounds=Number(process.argv[3]||128),wins=c.R.map(()=>0),matrix=c.R.map(()=>c.R.map(()=>0));
let seed=1,draws=0;
ctx.Math=Object.create(Math);ctx.Math.random=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
for(let i=0;i<c.R.length;i++)for(let j=i+1;j<c.R.length;j++)for(let n=0;n<rounds;n++)for(const [a,b] of [[i,j],[j,i]]){
 seed=2026+(n+Number(process.argv[4]||0))*113+i*71+j*31;
 c.down.clear();Object.assign(c.S,{mode:'2p',diff:1,sound:false,classic:true,picks:[[a],[b]],ast:[{},{}]});c.start();
 const g=c.G;g.intro=0;g.T.forEach(t=>t.ai=true);
 for(let fc=0;!g.over&&fc<16000;fc++)c.update();
 assert.ok(g.over);const w=g.over.w;
 if(w===0||w===1){wins[w?b:a]++;matrix[w?b:a][w?a:b]++}else draws++;
}
console.table(c.R.map((d,i)=>({luchador:d.n,victorias:wins[i],porcentaje:(100*wins[i]/(2*rounds*(c.R.length-1))).toFixed(2)})));
console.log({rounds,draws,wins,matrix});
return;
}
for(let mode of ['1p','2p','train']){
 Object.assign(c.S,{mode,picks:[[0,1,2],[3,4,5]],sound:false,classic:true});c.start();
 for(let i=0;i<300;i++)c.update();
 assert.equal(c.G.fc,300);
 for(let code of ['KeyP','Escape']){
 for(let repeat of [false,true,true,true])handlers.keydown({code,repeat});
 assert.equal(c.S.paused,true);handlers.keyup({code});handlers.keydown({code,repeat:false});assert.equal(c.S.paused,false);handlers.keyup({code})}
 console.log(mode,'OK')
}
const tabla=fs.readFileSync('index.html','utf8').split('<h2>Especiales</h2>')[1].split('</tbody>')[0];
for(const d of c.R) assert.ok(tabla.includes('<td>'+d.n+'</td>')&&tabla.includes('<td>'+d.sun3+'</td>'),d.n);
console.log('Tabla de especiales OK')

// Pruebas de entradas por cuadro, sin depender del reloj ni de los sprites.
function pelea(mode='2p',id=0){
 c.down.clear();Object.assign(c.S,{mode,picks:[[id],[id]]});c.start();
 c.G.intro=0;c.NET.cur=[{},{}];
 return c.G.T.map(t=>t.m[0]);
}
function paso(...teclas){c.down.clear();for(const k of teclas)c.down.add(k);c.update()}
function avanzar(n){for(let i=0;i<n;i++)paso()}
for(const [teclas,lado,k] of [
 [['KeyS','KeyF'],0,'2L'],[['KeyS','KeyG'],0,'2H'],[['KeyD','KeyF'],0,'6L'],
 [['KeyA','KeyF'],0,'4L'],[['ArrowLeft','KeyJ'],1,'6L'],[['ArrowDown','KeyK'],1,'2H']
]){
 const f=pelea()[lado];paso(...teclas);avanzar(2);assert.equal(f.atk?.k,k);
}
for(let id=0;id<c.R.length;id++){
 for(const [dir,tipo] of [['KeyS','2S'],['KeyD','6S'],[null,'S']]){
  const [f]=pelea('2p',id);paso('KeyH',...(dir?[dir]:[]));avanzar(2);
  assert.equal(f.atk?.k,'S');assert.ok(c.G.T[0].hist[0].endsWith(f.d.mv[tipo].n));
 }
}
for(const [tecla,k] of [['KeyG','T'],['KeyH','SD']]){
 const [f]=pelea();paso('KeyF');paso();paso(tecla);assert.equal(f.atk?.k,k);
}
{
 const [f]=pelea();c.G.T[0].meter=100;paso('KeyG','KeyH');assert.equal(f.atk.k,'V');
}
for(const espera of [4,5]){
 const [f]=pelea();f.bst=espera;paso('KeyA','KeyV');avanzar(espera-1);
 assert.notEqual(f.st,'dash');paso();assert.equal(f.st==='dash',espera===4);
 if(espera===4)assert.ok(f.vx<0);
}
{
 const [f]=pelea('train');paso('KeyS','KeyT');assert.equal(c.G.cine.lv,3);
 paso('KeyF');c.trainReset();const historial=c.G.T[0].hist.slice();avanzar(80);assert.equal(c.G.cine,null);assert.equal(f.atk,null);
 assert.deepEqual(c.G.T[0].hist,historial);
}
{
 const [f,o]=pelea();f.x=680;o.x=760;paso('KeyF');
 for(let i=0;i<15&&!c.G.stop;i++)paso();
 assert.ok(c.G.stop>0);paso('KeyS','KeyG');avanzar(c.G.stop+2);
 assert.equal(f.atk?.k,'2H');
}
console.log('Direcciones, especiales, acordes, dash, reinicio y combo en impacto OK')
function repetir(){
 pelea('online');let serie=[];
 for(let i=0;i<480;i++){
  c.NET.cur=[{down:i%40===0,l:i%40===0,right:i%40<14},{left:i%60<24,h:i%60===0,dash:i%60===30}];
  c.update();serie.push(c.hashG());
 }
 return serie;
}
assert.deepEqual(repetir(),repetir());console.log('Repetición determinista de 480 cuadros OK')
{
 const [f,o]=pelea();f.x=680;o.x=760;
 for(const golpe of ['L','L','H']){
  paso('KeyF');
  for(let i=0;i<35&&(!c.G.stop||!f.atk?.hit||f.atk.k!==golpe||f.seq.split(',').length!==c.G.T[0].combo);i++)paso();
  assert.equal(f.atk?.k,golpe);
  assert.ok(f.atk.hit);avanzar(c.G.stop);
 }
 assert.equal(c.G.T[0].combo,3);paso('KeyW');assert.equal(f.ground,false);
}
console.log('Combo automático y persecución aérea OK')

// Usar el ataque real y medir desde el ancla, incluyendo el semiancho del rival.
let casos=0;
for(const lado of [0,1])for(const [tipo,alcances] of [['S',[184,184,184,210,210]],['6S',[195,195,195,193,193,193]]]){
 for(let i=0;i<alcances.length;i++)for(const margen of [-1,1])for(const agachado of [true,false]){
  const par=pelea('2p',3),f=par[lado],o=par[1-lado],T=c.G.T[lado];
  f.face=lado?-1:1;f.x=720;o.crouch=agachado;o.ground=true;
  o.x=f.x+f.face*(alcances[i]+24*o.d.s+margen);
  c.startSp(T,f,o,tipo);const a=f.atk,hp=o.hp;
  assert.equal(a.ac,alcances.length);
  a.t=a.su-1;assert.equal(c.meleeBox(f,a),null);
  a.t=a.su+a.ac;assert.equal(c.meleeBox(f,a),null);
  a.t=a.su+i;c.melee(T,f,a);assert.equal(o.hp<hp,margen<0);casos++;
 }
}
for(const estado of ['salto','invulnerable','bloqueo']){
 const [f,o]=pelea('2p',3),T=c.G.T[0];f.face=1;o.face=-1;o.x=f.x+150;
 c.startSp(T,f,o,'6S');const a=f.atk;a.t=a.su;const hp=o.hp;
 if(estado==='salto'){o.ground=false;o.y=f.y-100}
 if(estado==='invulnerable')o.inv=2;
 if(estado==='bloqueo')o.guard=true;
 c.melee(T,f,a);
 if(estado==='bloqueo'){assert.ok(o.bst>0);assert.equal(o.stun,0)}
 else assert.equal(o.hp,hp);
}
{
 const [f]=pelea('train',3),T=c.G.T[0];c.startSp(T,f,c.G.T[1].m[0],'S');
 f.atk.t=f.atk.su;const antes=c.hashG();c.drawTrainingBoxes();assert.equal(antes,c.hashG());
 const alto=c.hurtBox(f).y1;f.crouch=true;assert.ok(c.hurtBox(f).y1>alto);
}
console.log(casos,'límites de cadena OK. Salto, invulnerabilidad, bloqueo y cajas OK')

// Ruta con entradas reales desde ambos lados.
for(let id=0;id<c.R.length;id++)for(const lado of [0,1]){
 const par=pelea('2p',id),f=par[lado],o=par[1-lado],T=c.G.T[lado];
 par[0].x=680;par[1].x=760;
 const [L,H,U]=lado?['KeyJ','KeyK','ArrowUp']:['KeyF','KeyG','KeyW'];
 function conectar(tecla,n){
  paso(tecla);
  for(let i=0;i<22&&T.combo<n;i++)paso();
  assert.equal(T.combo,n,f.d.id+' lado '+lado+' golpe '+n);
  assert.ok(f.atk.confirmed);avanzar(c.G.stop);
 }
 conectar(H,1);paso(U);assert.ok(!f.ground);
 conectar(L,2);paso(U);assert.equal(f.dj,0);assert.equal(T.jcU,1);
 conectar(L,3);conectar(L,4);conectar(H,5);
 assert.equal(f.atk.k,'jH');assert.ok(o.vy>0);
 avanzar(90);assert.equal(T.combo,0);assert.equal(T.jcU,0);assert.equal(o.st,'idle');
}
console.log('Extensión aérea en los dos lados y los seis personajes OK')
for(const limite of ['total','aire']){
 const [f,o]=pelea(),[T,O]=c.G.T;
 T.combo=limite==='total'?21:8;
 Object.assign(o,{st:'hit',stun:999,ground:limite==='total',launched:limite==='aire',jug:8,y:limite==='total'?452:320});
 f.st='rushing';c.G.rush={T,O,f,o,t:0,lv:3};
 avanzar(200);assert.equal(c.G.rush,null);assert.equal(o.st,'idle');assert.equal(T.combo,0);
}
{
 const [f,o]=pelea(),[T,O]=c.G.T;
 T.combo=22;Object.assign(o,{st:'hit',stun:0});
 const hp=o.hp;assert.equal(c.applyHit(T,O,100,{dir:1}),0);assert.equal(o.hp,hp);
 avanzar(4);assert.equal(o.st,'idle');
}
{
 const [f,o]=pelea(),T=c.G.T[0];f.x=680;o.x=760;
 paso('KeyF','KeyH');for(let i=0;i<24&&!T.sdU;i++)paso();
 assert.equal(T.sdU,1);avanzar(c.G.stop);
 const ataque=f.atk;paso('KeyF','KeyH');assert.equal(f.atk,ataque);
 avanzar(110);assert.equal(T.sdU,0);
}
for(const sup of [false,true]){
 let anterior=1;
 for(let i=0;i<22;i++){
  const escala=c.comboScale(i,sup);assert.ok(escala<=anterior);
  if(i<6)assert.equal(escala,1-i*.07);
  anterior=escala;
 }
 assert.equal(anterior,sup?.6:.3);
}
console.log('Topes, recuperación de súper, límite de súper dash y daño OK')
// El salto pulsado durante la pausa de impacto se conserva en la simulación en línea.
function comboEnLinea(){
 const [f,o]=pelea('online');f.x=680;o.x=760;
 const T=c.G.T[0],serie=[];
 function cuadro(inp={}){c.NET.cur=[inp,{}];c.update();serie.push([c.hashG(),T.combo,T.jcU||0,f.dj||0])}
 function hasta(n){for(let i=0;i<30&&T.combo<n;i++)cuadro();assert.equal(T.combo,n)}
 cuadro({h:true});hasta(1);cuadro({up:true});while(c.G.stop)cuadro();cuadro();
 cuadro({l:true});hasta(2);assert.ok(c.G.stop>0);cuadro({up:true});while(c.G.stop)cuadro();cuadro();
 assert.equal(T.jcU,1);assert.equal(f.dj,0);cuadro({l:true});hasta(3);
 return serie;
}
assert.deepEqual(comboEnLinea(),comboEnLinea());
for(const motivo of ['bloqueo','sin salto','ya usado']){
 const [f,o]=pelea(),T=c.G.T[0];f.x=680;o.x=760;
 Object.assign(f,{ground:false,y:340,dj:motivo==='sin salto'?0:1});
 Object.assign(o,{ground:false,y:340});
 if(motivo==='ya usado'){T.jcU=1;o.st='hit';o.stun=30;o.launched=true}
 const entrada=()=>paso(...(motivo==='bloqueo'?['ArrowRight']:[]));
 paso('KeyF','ArrowRight');for(let i=0;i<12&&!c.G.stop;i++)entrada();
 assert.ok(c.G.stop>0);if(motivo==='bloqueo')assert.ok(o.bst>0);
 const a=f.atk;avanzar(c.G.stop);paso('KeyW');assert.equal(f.atk,a);
}
console.log('Pausa de impacto y restricciones del salto de combo OK')

// Rechazo con entradas reales, en ambos sentidos y sin depender del dibujo.
for(const lado of [0,1])for(const aire of [false,true])for(const id of c.R.keys()){
 const par=pelea('2p',id),def=par[lado],at=par[1-lado],hp=def.hp;
 par[0].x=685;par[1].x=755;
 if(aire)for(const m of par)Object.assign(m,{ground:false,y:300,vy:0});
 paso(lado?'KeyF':'KeyJ');avanzar(2);
 paso(...(lado?['ArrowDown','KeyM']:['KeyS','KeyV']));avanzar(2);
 assert.equal(def.hp,hp);assert.equal(at.recoil,10);assert.equal(at.atk,null);
 assert.equal(c.G.T[1-lado].combo,0);assert.equal(c.G.T[lado].meter,0);
 avanzar(c.G.stop+2);assert.equal(def.reflect,0);assert.ok(at.recoil>0);
}
for(const t of [1,5,6,19,20]){
 const [f,o]=pelea(),[T,O]=c.G.T;
 paso('ArrowDown','KeyM');avanzar(t-1);
 assert.equal(o.reflect,20-t);
 const r=c.applyHit(T,O,50,{dir:1,direct:true});
 assert.equal(r,t<=5?'reflect':'hit');if(t>5)assert.equal(o.reflect,0);
}
{
 const [f,o]=pelea();f.x=690;o.x=750;
 paso('KeyF','KeyG','ArrowDown','KeyM');avanzar(2);
 assert.ok(c.G.grab);assert.equal(o.reflect,0);
}
for(const op of [{sup:true,direct:true,dir:1},{unb:true,direct:true,dir:1},{direct:true,dir:-1}]){
 pelea();paso('ArrowDown','KeyM');
 assert.equal(c.applyHit(...c.G.T,30,op),'hit');
}
{
 const [f,o]=pelea();f.x=600;o.x=800;const hp=o.hp;
 c.G.pr.push({T:c.G.T[0],side:0,x:792,y:370,vx:8,vy:0,r:8,life:30,stun:12,dmg:60,frz:20});
 paso('ArrowDown','KeyM');assert.equal(o.hp,hp);assert.equal(c.G.pr.length,0);
 assert.equal(o.frz,0);assert.ok(!f.recoil);assert.equal(o.reflect,2);
}
{
 const [f,o]=pelea();Object.assign(o,{ground:false,y:300});
 paso('ArrowRight');assert.equal(c.applyHit(...c.G.T,50,{dir:1,over:true}),'block');
 paso('ArrowDown','KeyM');avanzar(c.G.stop+1);assert.ok(!o.reflect);
}
{
 const [f]=pelea('train');paso('KeyS','KeyA','KeyV');assert.equal(f.st,'dash');assert.ok(f.vx<0);
 c.trainReset();paso();paso('KeyS','KeyV');assert.equal(f.reflect,19);
 c.trainReset();assert.equal(f.reflect,0);assert.equal(f.recoil,0);
}
console.log('Rechazo terrestre y aéreo, ventanas, agarres, proyectiles, guardia y reinicio OK')
{
 const [f,o]=pelea();Object.assign(o,{x:620,ground:false,y:300,face:-1});f.x=780;
 paso('ArrowLeft');assert.equal(o.face,1);assert.equal(c.applyHit(...c.G.T,50,{dir:-1}),'block');
}
function respuesta(){
 const [f,o]=pelea('online');f.x=690;o.x=750;const hp=f.hp,serie=[];
 function cuadro(p={},q={}){c.NET.cur=[p,q];c.update();serie.push(c.hashG())}
 cuadro({l:true});cuadro();cuadro();cuadro({},{down:true,dash:true});cuadro();cuadro();
 assert.equal(f.recoil,10);while(c.G.stop)cuadro();
 cuadro({},{l:true});for(let i=0;i<5;i++)cuadro();
 assert.ok(f.hp<hp);assert.equal(f.st,'hit');assert.equal(f.recoil,0);
 return serie;
}
assert.deepEqual(respuesta(),respuesta());
console.log('Guardia aérea al cruzar, contraataque y repetición determinista OK')

// Derribos mediante barrida real. La espera no alarga la protección tras levantarse.
function barrida(id,lado,espera,dir){
 const par=pelea('2p',id),f=par[lado];par[0].x=685;par[1].x=755;
 paso(...(lado?['KeyS','KeyG']:['ArrowDown','KeyK']));
 for(let i=0;i<60&&f.st!=='down';i++)paso();
 assert.equal(f.st,'down');
 const abajo=lado?'ArrowDown':'KeyS',izq=lado?'ArrowLeft':'KeyA',der=lado?'ArrowRight':'KeyD';
 let n=0,x;
 while(f.st==='down'&&n<50){
  if(f.t===16)x=f.x;
  const teclas=dir?[dir<0?izq:der]:[];
  if(f.waited<espera)teclas.push(abajo);
  paso(...teclas);n++;
 }
 assert.equal(f.st,'idle');assert.equal(n,27+Math.min(10,espera));
 assert.equal(f.waited,Math.min(10,espera));assert.equal(f.inv,7);
 if(dir)assert.ok((f.x-x)*dir>0);else assert.equal(f.x,x);
 avanzar(7);assert.equal(f.inv,0);
}
for(let id=0;id<c.R.length;id++)for(const lado of [0,1]){
 for(const espera of [0,4,99])for(const dir of [-1,0,1])barrida(id,lado,espera,dir);
}
console.log('108 levantamientos tras barrida OK')
function prepararAire(f){
 Object.assign(f,{st:'hit',ground:false,stun:3,jug:2,launched:true,y:250,vy:1,vx:0,dj:0,adash:0});
}
for(let id=0;id<c.R.length;id++)for(const lado of [0,1]){
 for(const [tecla,vx,vy] of [['Left',-5,-4],['Right',5,-4],['Up',0,-8],['Down',0,5],['',0,-4]]){
  const f=pelea('2p',id)[lado];prepararAire(f);
  const k=tecla?[lado?'Arrow'+tecla:({Left:'KeyA',Right:'KeyD',Up:'KeyW',Down:'KeyS'})[tecla]]:[];
  paso(...k);paso(...k);assert.equal(f.st,'hit');assert.equal(f.inv,0);
  paso(...k);assert.equal(f.st,'idle');assert.equal(f.vx,vx);assert.equal(f.vy,vy);
  assert.equal(f.dj,0);assert.equal(f.adash,0);assert.equal(f.inv,20);
 }
}
console.log('60 recuperaciones aéreas sin adelantar el fin del aturdimiento OK')
for(const [vy,teclas,rapida] of [[2,[],true],[-5,[],false],[2,['KeyA'],false],[2,['KeyF'],false],[2,['KeyH'],false]]){
 const [f]=pelea();Object.assign(f,{ground:false,y:230,vy});
 paso('KeyS',...teclas);assert.equal(f.vy>10,rapida);
}
{
 const [f,rival]=pelea('train');rival.x=500;Object.assign(f,{st:'down',waited:0,t:17,inv:24,x:30});
 paso('KeyS');assert.equal(f.waited,1);paso('KeyA');paso('KeyA');assert.equal(f.x,30);
 c.trainReset();assert.equal(f.waited,0);assert.equal(f.inv,0);assert.equal(f.st,'idle');
}
function repetirDerribo(){
 const [a,b]=pelea('online');a.x=685;b.x=755;const serie=[];
 for(let i=0;i<100;i++){
  c.NET.cur=[{down:i===0,h:i===0},{right:i>=20,down:i>=20}];
  c.update();serie.push(c.hashG());
 }
 assert.equal(b.waited,10);assert.equal(b.st,'idle');return serie;
}
assert.deepEqual(repetirDerribo(),repetirDerribo());
console.log('Caída rápida, esquina, reinicio y repetición de derribo en simulación de red OK')

function equipos(ids=[0,1,2],variante='A',modo='2p'){
 c.down.clear();Object.assign(c.S,{mode:modo,picks:[ids,ids],ast:ids.map(()=>Object.fromEntries(ids.map(id=>[id,variante]))).slice(0,2)});
 c.start();c.G.intro=0;c.NET.cur=[{},{}];
 c.G.T[0].m[0].x=680;c.G.T[1].m[0].x=760;
 return c.G.T
}
function esperarEquipo(fn,max=180){
 for(let i=0;i<max&&!fn();i++)paso();
 assert.ok(fn(),'No se cumplió la condición de equipo')
}
for(const variante of ['A','B'])for(const id of c.R.keys())for(const lado of [0,1]){
 const T=equipos([(id+1)%6,id,(id+2)%6],variante)[lado],m=T.m[1],key=lado?'KeyU':'KeyR';
 paso(key);avanzar(2);assert.equal(c.G.as.length,1);assert.equal(c.G.as[0].ty,m.d['as'+variante]);
 assert.equal(m.asCD,320);m.hp-=25;m.red=25;const hp=m.hp;avanzar(20);assert.equal(m.hp,hp);
 avanzar(55);assert.ok(m.hp>hp&&m.hp<=m.d.hp);assert.equal(c.G.as.length,0);
 paso(key);avanzar(2);assert.equal(c.G.as.length,0);
}
for(const lado of [0,1])for(const n of [1,2]){
 const T=equipos()[lado],key=(lado?['KeyU','KeyO']:['KeyR','KeyY'])[n-1];
 for(let i=0;i<16;i++)paso(key);
 assert.equal(T.a,n);assert.equal(T.m[n].asCD,0);assert.equal(T.tagCD,180);
 assert.equal(c.G.as.length,0);avanzar(30);
 for(let i=0;i<16;i++)paso(key);assert.equal(T.a,n);assert.equal(c.G.as.length,0);
}
{
 const [T]=equipos();paso('KeyR','KeyY');avanzar(25);
 assert.ok(T.sparkUsed);assert.equal(c.G.as.length,0);assert.equal(T.a,0);
}
for(const saldo of [99,100]){
 const [T]=equipos();T.meter=saldo;T.m[0].bst=10;paso('KeyR');avanzar(2);
 assert.equal(T.meter,saldo===100?0:99);assert.equal(T.m[1].asCD,saldo===100?420:0);
 assert.equal(c.G.as.length,saldo===100?1:0);
}
{
 const [T]=equipos();for(let i=0;i<22;i++)paso(...(i===0?['KeyR','KeyG']:['KeyR']));
 assert.equal(T.a,1);assert.equal(T.m[1].st,'idle');assert.equal(T.combo,1);
 paso('KeyF');esperarEquipo(()=>T.combo===2,12);
}
console.log('Asistencias A/B, recarga, reserva, defensa, Furia y relevo en combo OK')
for(const ids of [[0,1,2],[3,4,0],[0,3,1],[3,0,4]]){
 const [T,O]=equipos(ids);T.meter=500;paso('KeyT');
 const confirmado=()=>!!(c.G.beam?.confirmed||c.G.rush?.confirmed);
 esperarEquipo(confirmado);const saldo=T.meter;paso('KeyR');esperarEquipo(()=>T.a===1,10);
 assert.equal(T.meter,saldo-100);assert.equal(T.superMask,3);
 esperarEquipo(confirmado);paso('KeyR');avanzar(5);assert.equal(T.a,1);
 const antes=T.meter;paso('KeyS','KeyY');esperarEquipo(()=>T.a===2,12);
 assert.equal(T.meter,antes-300);assert.equal(T.superMask,7);assert.equal(c.G.cine.lv,3);
 const hp=O.m[0].hp;esperarEquipo(()=>O.m[0].hp<hp);avanzar(260);
 assert.ok(!c.G.rush&&!c.G.beam&&!c.G.cine);assert.notEqual(O.m[0].st,'hit');
}
console.log('Relevos de súper nivel 1 → 1 → 3 con rayos y embestidas OK')
for(const caso of ['fallo','bloqueo','sin barras','KO','nivel 3']){
 const [T,O]=equipos(),o=O.m[0];T.meter=500;
 if(caso==='fallo'){o.x=160;T.m[0].x=830;T.m[0].face=-1}
 if(caso==='KO')T.m[2].hp=0;
 paso('KeyT',...(caso==='nivel 3'?['KeyS']:[]));
 esperarEquipo(()=>!!c.G.beam);
 if(caso==='fallo'){o.y=60;o.ground=false;o.vy=0}
 for(let i=0;i<6;i++)paso(...(caso==='bloqueo'?['ArrowRight']:[]));
 if(caso==='fallo'||caso==='bloqueo')assert.ok(!c.G.beam.confirmed);
 else assert.ok(c.G.beam.confirmed);
 if(caso==='sin barras')T.meter=99;
 const saldo=T.meter;
 paso('KeyY');avanzar(4);
 assert.equal(T.a,0,caso);assert.equal(T.meter,saldo);
 if(caso==='fallo')assert.equal(o.stun,0);
}
function asistenciaRed(){
 const [T]=equipos([0,2,3],'A','online'),serie=[];
 for(let i=0;i<90;i++){
  c.NET.cur=[{a1:i===0,l:i===7||i===14},{}];c.update();
  serie.push([c.hashG(),T.combo,T.m[1].asCD]);
 }
 assert.ok(serie.some(x=>x[1]>=3));return serie;
}
assert.deepEqual(asistenciaRed(),asistenciaRed());
console.log('Relevos rechazados sin coste y extensión por asistencia en red simulada OK')

// La cámara recorta solo espacio libre. Nunca cambia la simulación.
let vistas=0;
for(const cam of [0,240,480])for(const altura of [170,300,452])for(const [izq,der] of [[30,920],[100,860],[380,560],[30,200],[760,930]]){
 const [a,b]=pelea();const g=c.G;g.cam=cam;a.x=cam+izq;b.x=cam+der;a.y=altura;b.y=452;
 const antes=c.hashG();g.shake=16;
 for(const lv of [1,3])for(let t=0;t<=(lv===3?72:46);t++){
  g.cine={lv,t,f:a};const {z,x,y}=c.vista2D(g,false);
  assert.ok(z>=1&&z<=1.281&&x<=0&&y<=0);
  assert.ok(960*z+x>=959.999&&540*z+y>=539.999);
  for(const f of [a,b]){
   const px=(f.x-cam)*z+x;
   assert.ok(px>=29.99&&px<=930.01&&f.y*z+y<=540);
  }
  vistas++;
 }
 assert.equal(c.hashG(),antes);assert.equal(c.vista2D(g,true).z,1);
}
{
 const [a,b]=pelea('train');a.x=660;b.x=780;const g=c.G;
 c.applyHit(...g.T,95,{dir:1,heavy:true});assert.equal(g.impacts[0].kind,'heavy');
 assert.ok(c.vista2D(g,false).z>1);
 for(let i=0;i<12;i++)c.impactFX(700,375,1,'light');
 assert.equal(g.impacts.length,6);avanzar(21);assert.equal(g.impacts.length,0);
 c.impactFX(700,375,1,'ko');c.trainReset();assert.equal(g.impacts.length,0);
}
console.log(vistas,'encuadres, cámara estable y limpieza de efectos OK')

// Cada proyectil básico debe salir delante del atacante y conectar también a quemarropa.
for(const id of [0,1,2,4,5])for(const lado of [0,1])for(const dist of [55,80,160,320]){
 const par=pelea('2p',id),o=par[1-lado],hp=o.hp;
 par[0].x=720-dist/2;par[1].x=720+dist/2;
 paso(lado?'KeyL':'KeyH');avanzar(80);
 assert.ok(o.hp<hp,c.R[id].id+' a '+dist);
 assert.equal(c.G.T[lado].lc,1);
}
for(const sup of [false,true]){
 const [f,o]=pelea();const [T,O]=c.G.T;
 c.applyHit(T,O,100,{dir:1,sup});
 assert.equal(T.meter,sup?5:20);assert.equal(O.meter,10);
 assert.equal(o.hp,o.d.hp-100);
}
console.log('40 disparos a distintas distancias y ganancia de energía OK')
if(process.argv[2]==='--equipos')
// Dos equipos complementarios por combinación, con los lados invertidos.
{
 const mathAnterior=ctx.Math;
 let semilla=0,partidas=0;
 ctx.Math=Object.create(Math);
 ctx.Math.random=()=>((semilla=(Math.imul(semilla,1664525)+1013904223)>>>0)/4294967296);
 for(let i=1;i<5;i++)for(let j=i+1;j<6;j++){
  const a=[0,i,j],b=[0,1,2,3,4,5].filter(k=>!a.includes(k));
  for(let n=0;n<3;n++){
   for(const picks of [[a,b],[b,a]]){
    semilla=i*1000+j*10+n;c.down.clear();
    Object.assign(c.S,{mode:'2p',diff:1,sound:false,classic:true,picks,ast:[{},{}]});c.start();
    const g=c.G;g.intro=0;g.T.forEach(t=>t.ai=true);
    for(let fc=0;!g.over&&fc<20000;fc++)c.update();
    assert.ok(g.over);for(const t of g.T)for(const f of t.m){
     assert.ok(Number.isFinite(f.x+f.y+f.hp));assert.ok(f.hp>=0&&f.hp<=f.d.hp+1e-6)
    }
    partidas++;
   }
   a.push(a.shift());b.push(b.shift());
  }
 }
 if(mathAnterior)ctx.Math=mathAnterior;else delete ctx.Math;
 console.log(partidas,'combates completos 3 contra 3 OK');
}
function arcoPrueba(side,index,key){
 const abajo=side?'ArrowDown':'KeyS',dir=side?(index?'ArrowRight':'ArrowLeft'):(index?'KeyA':'KeyD');
 paso(abajo);paso(abajo,dir);paso(dir,key);avanzar(2)
}
for(let i=0;i<6;i++){
 for(let side=0;side<2;side++)for(let j=0;j<2;j++)for(let n=0;n<3;n++){
  const par=pelea('2p',i),f=par[side],o=par[1-side];par[0].x=680;par[1].x=751;
  const hp=o.hp;
  arcoPrueba(side,j,(side?['KeyJ','KeyB','KeyK']:['KeyF','KeyC','KeyG'])[n]);
  const a=f.atk,label=[i,side,j,n].join('/');
  assert.equal(a?.arte?.fx,c.ARTES[f.d.id][j].fx,label);
  assert.equal(a.arte.btn,['L','M','HP'][n]);
  avanzar(40);assert.ok(o.hp<hp,label);
 }
 const [f,o]=pelea('2p',i);f.x=680;o.x=751;
 paso('KeyC');avanzar(f.atk.su);assert.ok(f.atk.confirmed);paso('KeyC');
 for(let k=0;k<16&&f.atk?.k==='M';k++)paso();
 assert.equal(f.atk?.k,'MM',f.d.id);
 const fin=f.atk;avanzar(12);assert.ok(fin.confirmed,f.d.id);
 if(fin.cross)assert.ok(f.x>o.x);
 if(fin.lift)assert.ok(!f.ground);
 if(fin.frz)assert.ok(o.frz>0);
}
console.log('72 comandos desde ambos lados y seis remates propios OK')
for(let id=0;id<c.R.length;id++){
 const [a,b]=pelea('2p',id);a.x=680;b.x=756;
 function golpe(n,...teclas){
  paso(...teclas);
  for(let i=0;i<25&&c.G.T[0].combo<n;i++)paso();
  assert.equal(c.G.T[0].combo,n,a.d.id+' '+teclas);avanzar(c.G.stop)
 }
 golpe(1,'KeyG');paso('KeyW');golpe(2,'KeyF');golpe(3,'KeyC');
 golpe(4,'KeyS','KeyG');assert.equal(a.atk.k,'j2H');paso('KeyW');assert.equal(c.G.T[0].jcU,1);
 const [f,o]=pelea('2p',id);f.x=680;o.x=756;
 golpe(1,'KeyF');golpe(2,'KeyC');arcoPrueba(0,0,'KeyG');assert.equal(f.atk?.k,'Q');
 const q=f.atk;avanzar(35);assert.ok(q.confirmed);
 if(q.second)assert.equal(c.G.T[0].lc,4);
}
{
 const [f]=pelea();paso('KeyS');paso('KeyS','KeyD');avanzar(20);paso('KeyD','KeyG');avanzar(2);assert.equal(f.atk.k,'6H');
 paso('KeyC');assert.ok(c.decIn(c.sampleLocal()).m)
}
console.log('Extensiones jM → j2H → salto, L → M → 236 HP, caducidad y codificación de M OK')
