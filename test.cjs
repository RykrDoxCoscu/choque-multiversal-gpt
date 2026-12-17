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
