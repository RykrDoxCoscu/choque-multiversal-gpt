"""Construye una demo temporal con arte geométrico sintético y ejecuta el motor con Node."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
from PIL import Image, ImageDraw
from test_convertir_atlas import sff2
from convertir_atlas import convertir
from integrar_atlas import generar


def fixture(carpeta):
    im=Image.new("RGBA",(100,112))
    d=ImageDraw.Draw(im)
    d.rectangle((35,15,64,99),fill="#427ca2")
    d.rectangle((38,12,61,34),fill="#59d6b4")
    air="[Begin Action 0]\nClsn2Default: 1\nClsn2[0]=-8,-99,8,0\n0,0,0,0,4\nLoopstart\n0,1,1,0,6\n"
    for n in (200,1000,1100):
        air+=f"[Begin Action {n}]\nClsn2Default: 1\nClsn2[0]=-8,-99,8,0\n0,0,0,0,5\nClsn1: 2\nClsn1[0]=30,-80,45,-20\nClsn1[1]=70,-80,110,-20\n0,1,0,0,4\n0,0,0,0,7\n"
    mapa={"idle":0,"punch_light":200,"special_236":1000,"special_214":1100}
    convertir(sff2(im),air,mapa,carpeta,2)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--index",type=Path,default=Path("index.html"))
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="prueba-atlas-") as tmp:
        root=Path(tmp)
        shutil.copyfile(a.index,root/"index.html")
        fixture(root/"atlas_original")
        generar(root/"index.html",root/"atlas_original",root/"demo.html","sonda")
        return subprocess.run(["node",str(Path(__file__).with_name("test_motor_atlas.cjs")),
                               str(root/"demo.html"),str(root/"index.html")],check=False).returncode


if __name__=="__main__":raise SystemExit(main())
