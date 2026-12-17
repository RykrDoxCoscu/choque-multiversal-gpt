/* Adaptador de pruebas; se inyecta solamente en la demo aislada. */
const AtlasMotor=(()=>{
 const id=ATLAS_IMPORT.id, tabla=ATLAS_IMPORT.tabla, meta=ATLAS_IMPORT.meta, fases=ATLAS_IMPORT.fases;
 const ataques={L:'punch_light',H:'punch_heavy','6L':'forward_light','4L':'back_light',
  '6H':'forward_heavy','2L':'kick_light','2H':'kick_heavy',TC:'combo_basic',
  jL:'air_light',jM:'air_medium',jH:'combo_air',j2H:'air_heavy',T:'grab',
  TA:'taunt',SD:'dash',V:'vanish',M:'punch_medium',MM:'combo_basic','2M':'sweep','6M':'kick_heavy'};
 function nombre(f,a){
  if(a){const k=a.arte?.frames?.[0]||a.normal||ataques[a.k]||
    (a.k==='S'?(a.proj?'fireball_char':a.move?'tackle':'special_neutral'):null);
   return k&&tabla[k]?k:null;
  }
  const st=f.st;
  const k=st==='ko'?'defeat':st==='down'?'knockdown':st==='hit'?'hit_light':
    st==='cast'?'super1_char':st==='grab'?'grab':st==='dash'?'dash':
    f.blocking||f.bst>0?(f.crouch?'block_low':'block_high'):!f.ground?'jump':
    f.crouch?'crouch':Math.abs(f.vx)>.5?(f.vx*f.face>0?'walk_fwd':'walk_back'):'idle';
  return tabla[k]?k:null;
 }
 function peso(k,i){return Math.max(1,meta[k].duraciones[i]||1)}
 function porFase(k,indices,p){
  const fs=indices.filter(i=>Number.isInteger(i)&&i>=0&&i<tabla[k].f.length&&meta[k].duraciones[i]!==0);
  if(!fs.length)return null;
  let t=Math.min(.999999,Math.max(0,p))*fs.reduce((n,i)=>n+peso(k,i),0);
  for(const i of fs){t-=peso(k,i);if(t<0)return i}return fs.at(-1);
 }
 function porTiempo(k,t){
  const d=meta[k].duraciones,b=meta[k].bucle;
  let inicio=0;
  if(b!==null&&b>=0&&b<d.length){
   if(d.slice(0,b).includes(-1))inicio=0;
   else{
    const pre=d.slice(0,b).reduce((n,x)=>n+Math.max(0,x),0);
    if(t>=pre){inicio=b;t-=pre;const resto=d.slice(b);
     const longitud=resto.reduce((n,x)=>n+Math.max(0,x),0);
     if(!resto.includes(-1)&&longitud>0)t%=longitud;
    }
   }
  }
  for(let i=inicio;i<d.length;i++){if(d[i]===-1||t<d[i])return i;t-=Math.max(0,d[i])}
  for(let i=d.length-1;i>=0;i--)if(d[i]!==0)return i;
  return 0;
 }
 function seleccionar(f,a=f.atk){
  if(f.d.id!==id)return null;
  const k=nombre(f,a);if(!k)return null;
  const ph=a?.arte?.frames||fases[k];
  let i;
  if(a&&ph){
   const activo=a.t>=a.su,fin=a.t>=a.su+a.ac;
   const p=!activo?a.t/Math.max(1,a.su):!fin?(a.t-a.su)/Math.max(1,a.ac):(a.t-a.su-a.ac)/Math.max(1,a.re);
   i=porFase(k,ph[!activo?1:!fin?2:3],p);
  }else if(a)i=porFase(k,tabla[k].f.map((_,i)=>i),a.t/Math.max(1,a.su+a.ac+a.re));
  else i=porTiempo(k,Math.max(0,f.tm));
  return i===null?null:{k,i};
 }
 function cajaMundo(f,seleccion,tipo){
  const {k,i}=seleccion,escala=tabla[k].s*(tabla[k].f[i][7]||1)*.5;
  return meta[k][tipo][i].map(([x1,y1,x2,y2])=>{
   const a=f.x+f.face*x1*escala,b=f.x+f.face*x2*escala;
   return {x1:Math.min(a,b),x2:Math.max(a,b),y1:f.y+Math.min(y1,y2)*escala,y2:f.y+Math.max(y1,y2)*escala};
  });
 }
 function hit(f,a){
  if(f.d.id!==id)return null;
  if(!a||a.noHit||a.thr||a.t<a.su||a.t>=a.su+a.ac)return [];
  const s=seleccionar(f,a);return s?cajaMundo(f,s,'hitboxes'):null;
 }
 function hurt(f){
  const s=seleccionar(f);if(!s)return null;
  const cajas=cajaMundo(f,s,'hurtboxes');
  return cajas.length?cajas:null; // no otorgar invulnerabilidad implícita
 }
 function contacto(f,a,o){
  const aa=hit(f,a),bb=hurt(o);
  if(aa===null&&bb===null)return contactBox(meleeBox(f,a),hurtBox(o));
  return (aa??[meleeBox(f,a)]).some(x=>(bb??[hurtBox(o)]).some(y=>contactBox(x,y)));
 }
 function cuadro(f){
  const s=seleccionar(f);return s?ga(HD[id],s.k)?.[s.i]||null:null;
 }
 return {id,seleccionar,porTiempo,hit,hurt,contacto,cuadro};
})();
