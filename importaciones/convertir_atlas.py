"""Conversor offline de SFF/AIR propios a atlas WebP del motor 2D.
Admite PCX indexado v1 y PNG v2 (códigos 10/11/12); no interpreta CNS/CMD.
Requiere Pillow, ya utilizado por las herramientas de importación del proyecto.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile
from PIL import Image, UnidentifiedImageError
from validar_mugen import MAX_ARCHIVO, FormatoError, leer_air, leer_sff, requerido

MAX_PIXELES = 4096 * 4096
MAX_CUADROS = 10000
PNG = b"\x89PNG\r\n\x1a\n"


def archivo_limitado(path):
    requerido(path.stat().st_size <= MAX_ARCHIVO, "Archivo de entrada demasiado grande")
    return path.read_bytes()


def imagen_abrir(raw, fmt):
    """Decodifica dentro de límites de recursos y de tamaño antes de cargar."""
    with Image.open(io.BytesIO(raw), formats=[fmt]) as im:
        requerido(im.width > 0 and im.height > 0 and im.width * im.height <= MAX_PIXELES,
                  "Dimensiones de imagen fuera de límite")
        im.load()
        return im.copy()


class Decodificador:
    def __init__(self, datos):
        self.datos = datos
        self.version, self.sprites = leer_sff(datos)
        self.recursos = []
        self.indices = {}
        self.duplicados = set()
        for i, s in enumerate(self.sprites):
            k = (s.grupo, s.indice)
            if k in self.indices:
                self.duplicados.add(k)
            else:
                self.indices[k] = i
        if self.version[0] == 1:
            _, _, pos, sub = struct.unpack_from("<4I", datos, 16)
            pal = None
            for i, s in enumerate(self.sprites):
                sig, size, _, _, _, _, _, compartida = struct.unpack_from("<IIhhHHHB", datos, pos)
                inicio = pos + sub
                if size:
                    tiene_pal = size >= 769 and datos[inicio+size-769] == 12
                    if not compartida:
                        pal = datos[inicio+size-768:inicio+size] if tiene_pal else None
                    self.recursos.append((inicio, size, pal))
                else:
                    self.recursos.append(None)
                pos = sig
        else:
            off, count, poff, pcount, ld, llen, td, tlen = struct.unpack_from("<8I", datos, 36)
            self.paletas = []
            for i in range(pcount):
                _, _, colores, link, pos, size = struct.unpack_from("<HHHHII", datos, poff+16*i)
                if not size:
                    requerido(link < i, f"Enlace de paleta inválido: {i}")
                    self.paletas.append(self.paletas[link])
                else:
                    requerido(0 < colores <= 256 and size >= colores*4 and pos+size <= llen,
                              f"Paleta v2 fuera de rango: {i}")
                    self.paletas.append(datos[ld+pos:ld+pos+colores*4])
            for i, s in enumerate(self.sprites):
                _, _, _, _, _, _, _, fmt, _, pos, size, pal, flags = struct.unpack_from("<HHHHhhHBBIIHH", datos, off+i*28)
                self.recursos.append(((td if flags else ld)+pos, size, fmt, pal) if size else None)

    def cargar(self, clave):
        requerido(clave in self.indices, f"Sprite ausente: {clave}")
        requerido(clave not in self.duplicados, f"Sprite duplicado: {clave}")
        i = self.indices[clave]
        s = self.sprites[i]
        base = i
        while self.sprites[base].enlace is not None:
            base = self.sprites[base].enlace
        recurso = self.recursos[base]
        requerido(recurso is not None, "Enlace sin recurso")
        if self.version[0] == 1:
            pos, size, pal = recurso
            raw = self.datos[pos:pos+size]
            requerido(len(raw) >= 128 and raw[0] == 10 and raw[3] == 8 and raw[65] == 1,
                      "Solo PCX v1 indexado de 8 bits es compatible")
            requerido(pal is not None, "PCX sin paleta local/compartida")
            # La paleta compartida puede no estar anexada al bloque PCX.
            if len(raw) < 769 or raw[-769] != 12:
                raw += b"\x0c" + pal
            im = imagen_abrir(raw, "PCX")
            if im.mode == "L":
                im = Image.frombytes("P", im.size, im.tobytes())
            requerido(im.mode == "P", "PCX no indexado")
            im.putpalette(pal)
            rgba = im.convert("RGBA")
            rgba.putalpha(im.point([0]+[255]*255, "L"))
        else:
            pos, size, fmt, pal = recurso
            requerido(fmt in (10,11,12), f"Codec SFF v2 aún no compatible: {fmt}")
            raw = self.datos[pos:pos+size]
            if raw[4:12] == PNG:
                raw = raw[4:]
            requerido(raw.startswith(PNG), "Firma PNG v2 inválida")
            im = imagen_abrir(raw, "PNG")
            if im.mode == "P":
                # En los recursos indexados, las paletas están en la tabla SFF.
                # Los enlaces pueden elegir una paleta distinta; no usar una por defecto.
                pal = s.paleta
                requerido(pal is not None and pal < len(self.paletas), "Paleta v2 no localizada")
                colores = self.paletas[pal]
                requerido(im.getextrema()[1] < len(colores)//4, "Índice PNG fuera de la paleta SFF")
                rgb = bytes(v for j,v in enumerate(colores) if j%4 != 3)
                im.putpalette(rgb.ljust(768, b"\0"))
                rgba = im.convert("RGBA")
                # Convención conservadora indexada: índice cero transparente.
                # El alfa del resto de los índices se conserva de la paleta SFF.
                alfa = [0] + list(colores[7::4])
                rgba.putalpha(im.point(alfa + [0]*(256-len(alfa)), "L"))
            else:
                rgba = im.convert("RGBA")
        requerido((s.ancho in (None,0,rgba.width)) and (s.alto in (None,0,rgba.height)),
                  "Dimensiones decodificadas no coinciden con SFF")
        return rgba, s


def par(n):
    return n + n % 2


class Atlas:
    def __init__(self, salida, lado):
        self.salida = salida
        self.lado = lado
        self.x = self.y = self.fila = self.maxx = self.maxy = 0
        self.pag = 0
        self.img = Image.new("RGBA", (lado,lado))
        self.cache = {}
        (salida/"atlas").mkdir()
        (salida/"atlas_h").mkdir()

    def guardar(self):
        if not self.maxx:
            return
        nombre = f"poses_{self.pag:03}.webp"
        hd = self.img.crop((0,0,self.maxx,self.maxy))
        hd.save(self.salida/"atlas"/nombre, lossless=True, method=4)
        hd.resize((hd.width//2, hd.height//2), Image.Resampling.BOX).save(
            self.salida/"atlas_h"/nombre, lossless=True, method=4)
        self.pag += 1
        requerido(self.pag <= 128, "Demasiadas páginas de atlas")
        self.img = Image.new("RGBA", (self.lado,self.lado))
        self.x = self.y = self.fila = self.maxx = self.maxy = 0

    def poner(self, img):
        # Guardar rectángulos con coordenadas pares: HQ=.5 conserva rectángulos enteros.
        w,h=par(img.width),par(img.height)
        requerido(w <= self.lado and h <= self.lado, "Sprite excede tamaño de página")
        clave=(img.size,hashlib.sha256(img.tobytes()).digest())
        if clave in self.cache:
            return self.cache[clave]
        if self.x+w > self.lado:
            self.x=0; self.y+=self.fila+2; self.fila=0
        if self.y+h > self.lado:
            self.guardar()
        x,y=self.x,self.y
        self.img.paste(img,(x,y))
        nombre=f"atlas/poses_{self.pag:03}.webp"
        rect=(nombre,x,y,w,h)
        self.cache[clave]=rect
        self.x+=w+2; self.fila=max(self.fila,h)
        self.maxx=max(self.maxx,x+w); self.maxy=max(self.maxy,y+h)
        return rect


def cuadro_grafico(dec, cuadro):
    if cuadro["sprite"] is None:
        return Image.new("RGBA",(2,2)),0,0
    img,s=dec.cargar(tuple(cuadro["sprite"]))
    ax,ay=s.ancla_x,s.ancla_y
    flip=cuadro["flip"]
    requerido(flip in ("","H","V","HV","VH"), "Orientación desconocida")
    if "H" in flip:
        img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT); ax=img.width-ax
    if "V" in flip:
        img=img.transpose(Image.Transpose.FLIP_TOP_BOTTOM); ay=img.height-ay
    dx,dy=cuadro["offset"]
    ax-=dx; ay-=dy
    bbox=img.getbbox(alpha_only=True)
    if not bbox:
        return Image.new("RGBA",(2,2)),ax,ay
    return img.crop(bbox),ax-bbox[0],ay-bbox[1]


def convertir(sff, air, mapa, salida, escala, lado=1024):
    """Convierte acciones seleccionadas; el motor aún requiere registro manual."""
    requerido(isinstance(mapa,dict) and mapa and all(isinstance(k,str) and re.fullmatch(r"[a-z][a-z0-9_]*",k) and type(v) is int for k,v in mapa.items()),
              "Mapa debe ser nombre_de_animacion -> número entero de acción")
    requerido(math.isfinite(escala) and 0 < escala <= 20, "Escala no válida")
    requerido(lado in (256,512,1024,2048), "Tamaño de página no válido")
    requerido(not salida.exists(), "La salida ya existe; use una carpeta nueva")
    acciones, errores, avisos=leer_air(air)
    requerido(not errores, f"AIR contiene {len(errores)} incidencias; audítelo antes de convertir")
    requerido(all(k in acciones and acciones[k]["cuadros"] for k in mapa.values()), "Acción seleccionada ausente o vacía")
    requerido(sum(len(acciones[k]["cuadros"]) for k in mapa.values()) <= MAX_CUADROS, "Demasiados cuadros")
    dec=Decodificador(sff)
    # Preparar todo en carpeta temporal; no dejar salidas parciales ante errores.
    salida.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".atlas-",dir=salida.parent) as tmp:
        root=Path(tmp)/"resultado"; root.mkdir()
        atlas=Atlas(root,lado)
        tabla={}; datos={}
        for nombre,num in sorted(mapa.items()):
            a=acciones[num]
            cuadros=[]
            for c in a["cuadros"]:
                # El render actual no aplica mezcla ni transformaciones AIR extendidas.
                # Fallar explícitamente en lugar de declarar una equivalencia visual falsa.
                requerido(not c["mezcla"] and not any(c["extra"]),
                          f"Acción {num}: mezcla/transformación AIR aún no compatible con el render")
                img,ax,ay=cuadro_grafico(dec,c)
                arch,x,y,w,h=atlas.poner(img)
                cuadros.append([arch,x,y,ax,ay,w,h])
            tabla[nombre]={"s":escala,"f":cuadros}
            datos[nombre]={"accion_origen":num,"bucle":a["bucle"],
                           "duraciones":[c["ticks"] for c in a["cuadros"]],
                           "hitboxes":[c["hitboxes"] for c in a["cuadros"]],
                           "hurtboxes":[c["hurtboxes"] for c in a["cuadros"]],
                           "orientacion":[c["flip"] for c in a["cuadros"]],
                           "offset":[c["offset"] for c in a["cuadros"]]}
        atlas.guardar()
        for n, obj in [("tabla.json",tabla),("animaciones.json",datos)]:
            (root/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        resumen={"version_sff":".".join(map(str,dec.version)), "acciones":len(tabla),
                 "cuadros":sum(len(t["f"]) for t in tabla.values()),
                 "rectangulos_unicos":len(atlas.cache),"paginas_hd":atlas.pag,
                 "paginas_movil":atlas.pag,"avisos_air":len(avisos),
                 "integrado_motor":False}
        (root/"resumen.json").write_text(json.dumps(resumen,indent=2)+"\n",encoding="utf8")
        requerido(not salida.exists(), "La salida ya existe")
        root.rename(salida)
    return resumen


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sff",required=True,type=Path)
    ap.add_argument("--air",required=True,type=Path)
    ap.add_argument("--mapa",required=True,type=Path)
    ap.add_argument("--salida",required=True,type=Path)
    ap.add_argument("--escala",required=True,type=float)
    ap.add_argument("--lado",type=int,default=1024,choices=(256,512,1024,2048))
    ap.add_argument("--recursos-propios",action="store_true",help="Confirma que el material es propio o autorizado")
    a=ap.parse_args(argv)
    if not a.recursos_propios:
        ap.error("Utilizar exclusivamente recursos propios o autorizados")
    try:
        mapa=json.loads(archivo_limitado(a.mapa).decode("utf8"))
        r=convertir(archivo_limitado(a.sff),archivo_limitado(a.air).decode("latin1"),mapa,a.salida,a.escala,a.lado)
        print(json.dumps(r,ensure_ascii=False,indent=2)); return 0
    except (FormatoError,OSError,UnidentifiedImageError,Image.DecompressionBombError,ValueError,struct.error) as e:
        print(f"Error: {e}",file=sys.stderr); return 2


if __name__=="__main__":
    raise SystemExit(main())
