"""Auditoría estática de paquetes de luchadores y manifiesto para recursos propios.
No interpreta CNS/CMD, no ejecuta contenido ni escribe en el motor. Python 3.10+.
"""
from __future__ import annotations
import argparse
from collections import Counter
from dataclasses import dataclass, asdict
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
from zipfile import ZipFile, BadZipFile

MAX_ARCHIVO = 128 * 1024 * 1024
MAX_TOTAL = 2 * 1024**3
MAX_ENTRADAS = 10000
MAX_SPRITES = 200000
FIRMA = b"ElecbyteSpr\0"


class FormatoError(ValueError):
    pass


@dataclass(frozen=True)
class Sprite:
    grupo: int
    indice: int
    ancla_x: int
    ancla_y: int
    ancho: int | None
    alto: int | None
    formato: int | None
    enlace: int | None
    paleta: int | None
    # El formato original se conserva; no se decodifica aquí.


def requerido(condicion, mensaje):
    if not condicion:
        raise FormatoError(mensaje)


def rango(datos, inicio, longitud):
    return 0 <= inicio <= len(datos) and 0 <= longitud <= len(datos) - inicio


def leer_sff(datos):
    """Lee tablas y valida sus límites. No extrae ni convierte imágenes."""
    requerido(len(datos) >= 512 and datos[:12] == FIRMA, "Cabecera SFF inválida")
    version = tuple(reversed(datos[12:16]))
    sprites = []
    if version[0] == 1:
        _, cantidad, pos, subcab = struct.unpack_from("<4I", datos, 16)
        requerido(subcab >= 32 and cantidad <= MAX_SPRITES, "Tabla SFF v1 inválida")
        vistos = set()
        for i in range(cantidad):
            requerido(pos >= 512 and rango(datos, pos, subcab) and pos not in vistos,
                      f"Subcabecera v1 inválida en registro {i}")
            vistos.add(pos)
            siguiente, longitud, x, y, g, n, enlace, compartida = struct.unpack_from("<IIhhHHHB", datos, pos)
            requerido(rango(datos, pos + subcab, longitud), f"Datos v1 fuera de rango: {i}")
            if longitud:
                w = h = None
                # PCX: solamente dimensiones declaradas, sin descomprimir.
                inicio = pos + subcab
                if longitud >= 128 and datos[inicio] == 10:
                    xmin, ymin, xmax, ymax = struct.unpack_from("<4H", datos, inicio + 4)
                    if xmax >= xmin and ymax >= ymin:
                        w, h = xmax - xmin + 1, ymax - ymin + 1
                sprite = Sprite(g, n, x, y, w, h, None, None, None)
            else:
                requerido(enlace < i, f"Enlace v1 inválido: {i} -> {enlace}")
                anterior = sprites[enlace]
                sprite = Sprite(g, n, x, y, anterior.ancho, anterior.alto, None, enlace, None)
            sprites.append(sprite)
            requerido((siguiente == 0) == (i == cantidad - 1), "Longitud de cadena v1 incoherente")
            if siguiente:
                requerido(siguiente >= pos + subcab + longitud, "Subcabeceras v1 superpuestas")
            pos = siguiente
    elif version[0] == 2:
        off, cantidad, poff, pcantidad, ldata, llen, tdata, tlen = struct.unpack_from("<8I", datos, 36)
        requerido(cantidad <= MAX_SPRITES and rango(datos, off, 28*cantidad),
                  "Tabla de sprites v2 inválida")
        requerido(rango(datos, poff, 16*pcantidad), "Tabla de paletas v2 inválida")
        requerido(rango(datos, ldata, llen) and rango(datos, tdata, tlen),
                  "Bloques de datos v2 fuera de rango")
        for i in range(cantidad):
            g,n,w,h,x,y,enlace,fmt,prof,offset,longitud,pal,flags = struct.unpack_from("<HHHHhhHBBIIHH", datos, off+i*28)
            requerido(flags in (0,1), f"Flags v2 no admitidos: {flags} en {i}")
            if longitud:
                limite = tlen if flags else llen
                requerido(offset <= limite and longitud <= limite-offset, f"Datos v2 fuera de rango: {i}")
                sprite = Sprite(g,n,x,y,w,h,fmt,None,pal)
            else:
                requerido(enlace < i, f"Enlace v2 inválido: {i} -> {enlace}")
                anterior = sprites[enlace]
                sprite = Sprite(g,n,x,y,w or anterior.ancho,h or anterior.alto,fmt,enlace,pal)
            sprites.append(sprite)
    else:
        raise FormatoError(f"Versión SFF no admitida: {version}")
    return version, sprites


ACCION = re.compile(r"^\[\s*begin\s+action\s+(-?\d+)\s*\]$", re.I)
CAJAS = re.compile(r"^clsn([12])(default)?\s*:\s*(\d+)$", re.I)
CAJA = re.compile(r"^clsn([12])\s*\[\s*(\d+)\s*\]\s*=\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)$", re.I)


def leer_air(texto):
    """Conserva duración (incluido -1), bucles, cajas por cuadro y atributos visuales."""
    acciones = {}
    actual = None
    default = {}
    particular = {}
    bloque = None
    avisos = []
    errores = []

    def cerrar_bloque():
        nonlocal bloque
        if bloque is None:
            return
        tipo, es_default, n, cajas, lin = bloque
        if len(cajas) != n or set(cajas) != set(range(n)):
            errores.append(f"Línea {lin}: cajas declaradas {n}, índices válidos recibidos {len(cajas)}")
        destino = default if es_default else particular
        destino[tipo] = [cajas[i] for i in sorted(cajas)]
        bloque = None

    for lin, raw in enumerate(texto.splitlines(), 1):
        s = raw.split(";", 1)[0].strip()
        if not s:
            continue
        if m := ACCION.fullmatch(s):
            cerrar_bloque()
            numero = int(m[1])
            if numero in acciones:
                errores.append(f"Línea {lin}: acción duplicada {numero}")
                # No sobrescribir; conservar los cuadros de la primera definición.
                actual = {"cuadros": [], "bucle": None}
            else:
                actual = acciones[numero] = {"cuadros": [], "bucle": None}
            default, particular = {}, {}
            continue
        if actual is None:
            continue
        if m := CAJA.fullmatch(s):
            if bloque is None or bloque[0] != int(m[1]):
                errores.append(f"Línea {lin}: caja sin declaración correspondiente")
            else:
                indice = int(m[2])
                if indice in bloque[3]:
                    errores.append(f"Línea {lin}: índice de caja duplicado {indice}")
                bloque[3][indice] = list(map(int, m.groups()[2:]))
            continue
        cerrar_bloque()
        if m := CAJAS.fullmatch(s):
            cantidad = int(m[3])
            if cantidad > 10000:
                raise FormatoError(f"Línea {lin}: número de cajas excesivo")
            bloque = (int(m[1]), bool(m[2]), cantidad, {}, lin)
            continue
        if s.lower() == "loopstart":
            if actual["bucle"] is not None:
                errores.append(f"Línea {lin}: bucle duplicado")
            actual["bucle"] = len(actual["cuadros"])
            continue
        valores = re.split(r"\s*,\s*", s)
        try:
            if len(valores) < 5:
                raise ValueError
            g, n, dx, dy, ticks = map(int, valores[:5])
        except ValueError:
            avisos.append(f"Línea {lin}: sintaxis AIR no interpretada")
            continue
        if ticks < -1:
            errores.append(f"Línea {lin}: duración inválida {ticks}")
        if g < -1 or (g != -1 and n < 0):
            errores.append(f"Línea {lin}: identificador de sprite inválido")
        flip = valores[5].upper() if len(valores) > 5 else ""
        if flip not in ("", "H", "V", "HV", "VH"):
            avisos.append(f"Línea {lin}: orientación no reconocida {flip}")
        mezcla = valores[6] if len(valores) > 6 else ""
        actual["cuadros"].append({
            "sprite": None if g == -1 else [g,n],
            "offset": [dx,dy], "ticks": ticks, "flip": flip, "mezcla": mezcla,
            "extra": valores[7:], "hitboxes": particular.get(1, default.get(1, [])),
            "hurtboxes": particular.get(2, default.get(2, [])),
        })
        particular = {}
    cerrar_bloque()
    for numero, accion in acciones.items():
        n = len(accion["cuadros"])
        if not n:
            avisos.append(f"Acción {numero} vacía")
        if accion["bucle"] is not None and accion["bucle"] >= n:
            errores.append(f"Acción {numero}: bucle sin cuadros siguientes")
    return acciones, errores, avisos


def leer_def(texto):
    seccion = ""
    datos = {}
    for raw in texto.splitlines():
        linea = raw.split(";", 1)[0].strip()
        if linea.startswith("[") and linea.endswith("]"):
            seccion = linea[1:-1].lower()
        elif "=" in linea:
            clave, valor = linea.split("=", 1)
            datos.setdefault(seccion, {})[clave.strip().lower()] = valor.strip().strip('"')
    return datos


def normalizar_ruta(ruta):
    if "\0" in ruta or re.match(r"^[A-Za-z]:", ruta):
        raise FormatoError("Ruta inválida")
    ruta = ruta.replace("\\", "/")
    p = PurePosixPath(ruta)
    requerido(not p.is_absolute() and ".." not in p.parts, "Ruta fuera del paquete")
    return p.as_posix()


def cargar_zip(path, crc=False, manifiesto=False):
    with ZipFile(path) as z:
        infos = z.infolist()
        requerido(len(infos) <= MAX_ENTRADAS, "ZIP con demasiadas entradas")
        requerido(sum(i.file_size for i in infos) <= MAX_TOTAL, "ZIP excede límite descomprimido")
        mapa = {}
        for i in infos:
            nombre = normalizar_ruta(i.filename)
            if i.is_dir():
                continue
            modo = (i.external_attr >> 16) & 0o170000
            requerido(modo != 0o120000, "No se permiten enlaces simbólicos")
            clave = nombre.casefold()
            requerido(clave not in mapa, "Rutas duplicadas (ignorando mayúsculas)")
            mapa[clave] = i
        if crc:
            requerido(z.testzip() is None, "CRC de algún archivo incorrecto")
        def leer(info):
            requerido(info.file_size <= MAX_ARCHIVO, "Recurso excede límite individual")
            return z.read(info)
        reportes = []
        for k, entry in sorted(mapa.items()):
            if not k.endswith(".def"):
                continue
            raiz = PurePosixPath(normalizar_ruta(entry.filename)).parent
            r = {"def": entry.filename, "errores": [], "avisos": []}
            reportes.append(r)
            try:
                d = leer_def(leer(entry).decode("latin1"))
                f = d.get("files", {})
                r["nombre"] = d.get("info", {}).get("displayname", raiz.name)
                res = {}
                for clave, valor in f.items():
                    if not valor:
                        continue
                    if clave in ("sprite","anim","sound","cmd","cns","stcommon","st") or re.fullmatch(r"(st|pal)\d+", clave):
                        try:
                            relativo = normalizar_ruta(valor)
                            buscada = normalizar_ruta(str(raiz / relativo)).casefold()
                            if buscada in mapa:
                                res[clave] = mapa[buscada]
                            else:
                                r["avisos"].append(f"Archivo no localizado: {clave} (puede ser compartido)")
                        except FormatoError:
                            r["errores"].append(f"Ruta inválida en DEF: {clave}")
                requerido("sprite" in res and "anim" in res, "No se localizaron SFF y AIR")
                version, sprites = leer_sff(leer(res["sprite"]))
                acciones, errores, avisos = leer_air(leer(res["anim"]).decode("latin1"))
                r["errores"].extend(errores)
                r["avisos"].extend(avisos)
                ids = Counter((s.grupo,s.indice) for s in sprites)
                cuadros = [c for a in acciones.values() for c in a["cuadros"]]
                refs = Counter(tuple(c["sprite"]) for c in cuadros if c["sprite"] is not None)
                duplicados = sum(n-1 for n in ids.values() if n > 1)
                ausentes = set(refs) - set(ids)
                r.update(version_sff=".".join(map(str,version)), sprites=len(sprites),
                         acciones=sum(bool(a["cuadros"]) for a in acciones.values()),
                         cuadros=len(cuadros), registros_duplicados=duplicados,
                         referencias_ausentes=len(ausentes), usos_ausentes=sum(refs[x] for x in ausentes),
                         cuadros_con_hitbox=sum(bool(c["hitboxes"]) for c in cuadros),
                         cuadros_con_hurtbox=sum(bool(c["hurtboxes"]) for c in cuadros),
                         cuadros_indefinidos=sum(c["ticks"] == -1 for c in cuadros),
                         formatos=dict(Counter(str(s.formato) for s in sprites)))
                if duplicados:
                    r["avisos"].append("Identificadores SFF duplicados; requieren resolución")
                if ausentes:
                    r["avisos"].append("Sprites AIR no localizados; pueden depender de recursos compartidos")
                # El manifiesto es opcional y se usa exclusivamente con recursos propios/autorizados.
                if manifiesto and not r["errores"] and not ausentes and not duplicados:
                    r["manifiesto"] = {"sprites": [asdict(s) for s in sprites], "acciones": acciones}
                elif manifiesto and "manifiesto" not in r:
                    r["avisos"].append("Manifiesto omitido por inconsistencias")
            except (FormatoError, KeyError, struct.error, BadZipFile, RuntimeError, NotImplementedError) as e:
                r["errores"].append(str(e))
        requerido(bool(reportes), "No se encontraron definiciones DEF")
        return {"paquete": Path(path).name, "crc_verificado": crc, "personajes": reportes}


def resumen(paquetes):
    todos = [p for z in paquetes for p in z["personajes"]]
    campos = ("sprites","acciones","cuadros","referencias_ausentes","registros_duplicados")
    return {"paquetes":len(paquetes), "personajes":len(todos),
            "errores":sum(len(p["errores"]) for p in todos),
            "personajes_con_avisos":sum(bool(p["avisos"]) for p in todos),
            **{k:sum(p.get(k,0) for p in todos) for k in campos}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("zip", type=Path, nargs="+")
    ap.add_argument("--crc", action="store_true", help="Comprueba integridad de todo el ZIP")
    ap.add_argument("--json", type=Path, help="Informe JSON; si existe no se sobrescribe")
    ap.add_argument("--manifiesto-propio", action="store_true",
                    help="Incluye metadatos de animación únicamente para recursos propios o autorizados")
    ap.add_argument("--estricto", action="store_true", help="Retorna 1 también ante avisos")
    args = ap.parse_args(argv)
    try:
        paquetes = [cargar_zip(p, args.crc, args.manifiesto_propio) for p in args.zip]
        total = resumen(paquetes)
        salida = {"resumen":total, "paquetes":paquetes}
        if args.json:
            with args.json.open("x", encoding="utf8") as f:
                json.dump(salida, f, ensure_ascii=False, indent=2)
                f.write("\n")
        print(json.dumps(total, ensure_ascii=False, indent=2))
        return int(bool(total["errores"] or (args.estricto and total["personajes_con_avisos"])))
    except (FormatoError, OSError, BadZipFile, RuntimeError, NotImplementedError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
