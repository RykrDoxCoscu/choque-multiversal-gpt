"""Genera una demo independiente del motor 2D; no modifica index.html.
Solo para atlas de recursos propios/autorizados. Requiere Pillow (offline).
"""
from __future__ import annotations
import argparse, hashlib, json, math, re, sys
from pathlib import Path
from PIL import Image
from validar_mugen import FormatoError, requerido

NOMBRE = re.compile(r"[a-z][a-z0-9_]{0,39}")
PAGINA = re.compile(r"atlas/poses_\d{3}\.webp")
REQUERIDOS = ("idle","punch_light","special_236","special_214")


def json_js(x):
    # No permitir cierre de <script> ni inyección de HTML desde JSON.
    return json.dumps(x,ensure_ascii=True,separators=(",",":"),allow_nan=False).replace("<","\\u003c").replace("&","\\u0026")


def numero(x):
    return type(x) in (int,float) and math.isfinite(x)


def validar(carpeta):
    tabla=json.loads((carpeta/"tabla.json").read_text(encoding="utf8"))
    meta=json.loads((carpeta/"animaciones.json").read_text(encoding="utf8"))
    requerido(isinstance(tabla,dict) and isinstance(meta,dict) and set(tabla)==set(meta),
              "Tabla y metadatos no coinciden")
    requerido(all(k in tabla for k in REQUERIDOS), "Faltan idle, punch_light, special_236 o special_214")
    fases={}; paginas={}; total=0
    for k,a in tabla.items():
        requerido(NOMBRE.fullmatch(k) is not None and isinstance(a,dict), "Nombre de animación inválido")
        requerido(numero(a.get("s")) and 0<a["s"]<=20, "Escala inválida")
        fs=a.get("f"); m=meta[k]
        requerido(isinstance(fs,list) and 0<len(fs)<=10000 and isinstance(m,dict), f"Cuadros inválidos: {k}")
        total+=len(fs); requerido(total<=10000, "Demasiados cuadros")
        for key in ("duraciones","hitboxes","hurtboxes"):
            requerido(isinstance(m.get(key),list) and len(m[key])==len(fs),f"Metadatos de {key} incoherentes: {k}")
        ticks=m["duraciones"]
        requerido(all(type(t) is int and -1<=t<=10000 for t in ticks) and any(t!=0 for t in ticks),
                  "Duración inválida")
        requerido(m.get("bucle") is None or type(m["bucle"]) is int and 0<=m["bucle"]<len(fs), "Bucle inválido")
        for tipo in ("hitboxes","hurtboxes"):
            for cajas in m[tipo]:
                requerido(isinstance(cajas,list) and len(cajas)<=64, "Conjunto de cajas inválido")
                for caja in cajas:
                    requerido(isinstance(caja,list) and len(caja)==4 and all(numero(v) and abs(v)<=16384 for v in caja),
                              "Coordenadas de caja inválidas")
        for f in fs:
            requerido(isinstance(f,list) and len(f) in (7,8) and isinstance(f[0],str) and PAGINA.fullmatch(f[0]) is not None,
                      f"Fila de atlas inválida: {k}")
            arch,x,y,ax,ay,w,h=f[:7]
            requerido(all(type(n) is int and n>=0 and n%2==0 for n in (x,y,w,h)) and w>0 and h>0,
                      "Rectángulo debe tener coordenadas y tamaños pares")
            requerido(numero(ax) and numero(ay) and abs(ax)<=16384 and abs(ay)<=16384 and
                      (len(f)==7 or numero(f[7]) and 0<f[7]<=20),"Ancla o escala de cuadro inválida")
            if arch not in paginas:
                hd=carpeta/arch; movil=carpeta/arch.replace("atlas/","atlas_h/")
                for img in (hd,movil):
                    requerido(img.resolve().is_relative_to(carpeta.resolve()),"Atlas fuera de la carpeta")
                with Image.open(hd,formats=["WEBP"]) as im, Image.open(movil,formats=["WEBP"]) as mi:
                    ww,hh=im.size
                    requerido(0<ww<=2048 and 0<hh<=2048 and ww%2==0 and hh%2==0 and mi.size==(ww//2,hh//2),
                              "Dimensiones HD/móvil incompatibles")
                    im.load();mi.load();paginas[arch]=(ww,hh)
            ww,hh=paginas[arch]
            requerido(x+w<=ww and y+h<=hh,"Cuadro fuera de página")
        activos=[i for i,c in enumerate(m["hitboxes"]) if c and ticks[i]>0]
        if activos and -1 not in ticks:
            pre=[i for i in range(activos[0]) if ticks[i]>0]
            act=[i for i in range(activos[0],activos[-1]+1) if ticks[i]>0]
            post=[i for i in range(activos[-1]+1,len(fs)) if ticks[i]>0]
            if pre and act and post:fases[k]=[k,pre,act,post]
    requerido(all(k in fases for k in REQUERIDOS[1:]), "Ataques de prueba requieren arranque, cajas activas y recuperación finitos")
    return tabla,meta,fases


def insertar(s,ancla,contenido):
    requerido(s.count(ancla)==1,f"Firma del motor cambió: {ancla[:65]}")
    return s.replace(ancla,contenido+ancla,1)


def sustituir(s,ancla,contenido):
    requerido(s.count(ancla)==1,f"Firma del motor cambió: {ancla[:65]}")
    return s.replace(ancla,contenido,1)


def generar(index,carpeta,salida,slug):
    requerido(NOMBRE.fullmatch(slug) is not None,"Identificador inválido")
    requerido(salida.suffix==".html" and salida.resolve().parent==index.resolve().parent and not salida.exists(),
              "Crear una demo HTML nueva junto al index; no se permite sobrescritura")
    base=carpeta.resolve().relative_to(index.resolve().parent).as_posix()
    requerido(re.fullmatch(r"[a-zA-Z0-9_/-]+",base) is not None,"Ruta de atlas no compatible")
    tabla,meta,fases=validar(carpeta)
    s=index.read_text(encoding="utf8")
    requerido("const ATLAS_IMPORT=" not in s,"La fuente ya es una demo de atlas")
    id="atlas_"+slug
    cfg={"id":id,"base":base+"/","tabla":tabla,"meta":meta,"fases":fases}
    version=hashlib.sha256((s+json_js(cfg)).encode()).hexdigest()[:16]
    perfil={"id":id,"n":"Sonda atlas "+slug,"sn":"Sonda","g":"Guerreros",
            "ds":"Perfil sintético de prueba; no es un luchador definitivo.",
            "hp":1000,"spd":3.5,"pow":1,"jmp":13,"s":1,"sp":"orb","spn":"Pulso de prueba",
            "tc":"Cadena de prueba","asA":{"t":"rush"},"asB":{"t":"rush"},
            "asAn":"Impulso","asBn":"Carga","sun3":"Prueba nivel 3",
            "mv":{"S":{"t":"proj","k":"orb","n":"Pulso"},"6S":{"t":"tackle","n":"Impulso","v":9},
                  "2S":{"t":"cut","n":"Elevación"}},"spc":"#59d6b4","su":"beam",
            "sun":"Prueba súper","suc":"#59d6b4","pal":{"base":"#427ca2","borde":"#59d6b4"},
            "look":{k:"base" for k in ("torso","sleeve","fore","glove","thigh","shin","boot","belt","neck")},
            "leg":{"b":["base",2],"c":["borde",3]},
            "head":["............","...bbbbbb...","..bbbbbbbb..","..bbbbbbbb..","..bccbccbb..","..bbbbbbbb..","..bbbbbbbb..","...bbbbbb...","............"]}
    s=insertar(s,"const SPEC={","const ATLAS_IMPORT="+json_js(cfg)+";\nR.push("+json_js(perfil)+");\n"+
               Path(__file__).with_name("atlas_motor.js").read_text(encoding="utf8")+"\n")
    artes=[]
    for k,n,reach,power in (("special_236","Prueba 236",100,75),("special_214","Prueba 214",105,80)):
        f=fases[k]
        dur=meta[k]["duraciones"]
        artes.append({"n":n,"fx":"prueba","su":max(5,sum(dur[i] for i in f[1])),
                      "ac":max(2,sum(dur[i] for i in f[2])),"re":max(6,sum(dur[i] for i in f[3])),
                      "reach":reach,"power":power,"frames":f})
    s=insertar(s,"function leerArco(","ARTES[ATLAS_IMPORT.id]="+json_js(artes)+";\n")
    s=insertar(s,"function variante214(","VAR214[ATLAS_IMPORT.id]={l:{reach:88},m:{reach:104},h:{reach:120}};\n")
    s=insertar(s,"function medio(","ESTILO[ATLAS_IMPORT.id]={n:'Prueba media',desc:'Perfil de ensayo',su:8,reach:100,step:10,frames:'punch_light',fin:'punch_light'};\n")
    s=insertar(s,"const HD={};","HDSPEC[ATLAS_IMPORT.id]={base:ATLAS_IMPORT.base,pox:50,poy:90,t:ATLAS_IMPORT.tabla};\n")
    s=sustituir(s,"function hdFrame(f){","function hdFrame(f){if(f.d.id===AtlasMotor.id)return S.classic?null:AtlasMotor.cuadro(f);")
    s=sustituir(s,"if(!contactBox(meleeBox(f,a),hurtBox(o)))return;","if(!AtlasMotor.contacto(f,a,o))return;")
    s=sustituir(s,"rect(hurtBox(f),f.inv>0?'#ffe354':'#39e6ff');","for(const b of AtlasMotor.hurt(f)??[hurtBox(f)])rect(b,f.inv>0?'#ffe354':'#39e6ff');")
    s=sustituir(s,"if(!f.atk?.hit||G.stop>0)rect(meleeBox(f,f.atk),'#ff4056');",
                 "if(!f.atk?.hit||G.stop>0)for(const b of AtlasMotor.hit(f,f.atk)??[meleeBox(f,f.atk)])rect(b,'#ff4056');")
    s=sustituir(s,"const tintas={","const tintas={[ATLAS_IMPORT.id]:'#59d6b4',")
    s=sustituir(s,"NETV='cm-net-12'","NETV='cm-atlas-"+version+"'")
    s=sustituir(s,"<title>Choque Multiverso</title>","<title>Choque Multiverso · Demo atlas aislada</title>")
    s=insertar(s,"window.__cm={","""window.__atlasDemo={
 id:AtlasMotor.id,roster:()=>R.map(d=>d.id),
 listo:()=>Object.values(HD[AtlasMotor.id]).every(a=>a.ok),
 iniciar:(modo,ids0,ids1)=>{S.mode=modo;S.picks=[ids0,ids1];S.sound=false;down.clear();start();S.paused=true;G.intro=0;},
 posicion:(x0,x1)=>{act(G.T[0]).x=x0;act(G.T[1]).x=x1;act(G.T[0]).face=x0<x1?1:-1;act(G.T[1]).face=x0<x1?-1:1;},
 paso:(n,keys=[])=>{down.clear();for(const k of keys)down.add(k);for(let i=0;i<Math.min(300,n);i++)update();render();return hashG();},
 estado:()=>({fc:G.fc,hq:HQ,hash:hashG(),f:G.T.map(T=>{const f=act(T),a=f.atk;return {id:f.d.id,hp:f.hp,x:f.x,st:f.st,ataque:a?.k||null,arte:a?.arte?.n||null,t:a?.t,btn:a?.arte?.btn||null,frame:AtlasMotor.seleccionar(f),hit:AtlasMotor.hit(f,a),hurt:AtlasMotor.hurt(f)}})})
};
""")
    with salida.open("x",encoding="utf8") as f:f.write(s)
    return {"demo":salida.name,"id":id,"acciones":len(tabla),"version_red":version,
            "motor_original_modificado":False}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--index",type=Path,required=True);p.add_argument("--atlas",type=Path,required=True)
    p.add_argument("--salida",type=Path,required=True);p.add_argument("--id",required=True)
    p.add_argument("--recursos-propios",action="store_true")
    a=p.parse_args(argv)
    if not a.recursos_propios:p.error("Solo recursos propios o autorizados")
    try:
        print(json.dumps(generar(a.index,a.atlas,a.salida,a.id),ensure_ascii=False));return 0
    except (FormatoError,ValueError,OSError,KeyError,TypeError) as e:
        print(f"Error: {e}",file=sys.stderr);return 2


if __name__=="__main__":raise SystemExit(main())
