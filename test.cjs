const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const src=fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0];
const handlers={},stub=new Proxy(function(){},{get:(o,k)=>k===Symbol.iterator?function*(){}:k===Symbol.toPrimitive?()=>0:k in o?o[k]:stub,apply:()=>stub,construct:()=>stub});
let ctx={window:null,document:stub,Image:stub,performance,console,navigator:stub,location:stub,matchMedia:stub,requestAnimationFrame:stub,setInterval:stub,setTimeout:stub,addEventListener:(n,f)=>handlers[n]=f};ctx.window=ctx;
vm.runInNewContext(src.replace('window.__cm={','window.__cm={update,R,'),ctx);
const c=ctx.__cm;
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
