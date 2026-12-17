"""Fixtures sintéticos: figuras geométricas propias, no sprites de franquicia."""
import contextlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from PIL import Image
from convertir_atlas import convertir, Decodificador, main
from validar_mugen import FormatoError


def png(im):
    b=io.BytesIO(); im.save(b,format="PNG"); return b.getvalue()


def figura():
    im=Image.new("RGBA",(12,10))
    for y in range(2,7):
        for x in range(3,8):
            im.putpixel((x,y),(230,30,10,255))
    im.putpixel((3,2),(0,200,50,255))
    return im


def sff2(im=None,codec=12,con_prefijo=True,link=True):
    im=figura() if im is None else im
    data=png(im)
    if con_prefijo: data=struct.pack("<I",im.width*im.height*4)+data
    n=2 if link else 1
    pal=(bytes([0,0,0,255,200,100,40,255,0,100,200,128]) if im.mode=="P" else b"")
    poff=512+28*n
    ld=poff+(16 if pal else 0)
    b=bytearray(ld+len(pal)+len(data))
    b[:12]=b"ElecbyteSpr\0";b[12:16]=bytes((0,1,0,2))
    struct.pack_into("<8I",b,36,512,n,poff,int(bool(pal)),ld,len(pal)+len(data),len(b),0)
    struct.pack_into("<HHHHhhHBBIIHH",b,512,0,0,im.width,im.height,6,8,0,codec,8 if pal else 32,len(pal),len(data),0,0)
    if link:
        struct.pack_into("<HHHHhhHBBIIHH",b,540,0,1,0,0,7,9,0,0,0,0,0,0,0)
    if pal:
        struct.pack_into("<HHHHII",b,poff,1,1,len(pal)//4,0,0,len(pal))
    b[ld:ld+len(pal)]=pal
    b[ld+len(pal):]=data
    return bytes(b)


def sff1():
    im=Image.new("P",(12,10),0)
    pal=[0,0,0,220,40,30]+[0]*762
    im.putpalette(pal)
    for y in range(2,7):
        for x in range(3,8): im.putpixel((x,y),1)
    out=io.BytesIO();im.save(out,format="PCX");raw=out.getvalue()
    # Segundo cuadro usa la paleta anterior y no contiene su propia paleta.
    raw2=raw[:-769]
    p2=512+32+len(raw)
    p3=p2+32+len(raw2)
    b=bytearray(p3+32)
    b[:12]=b"ElecbyteSpr\0";b[12:16]=bytes((0,0,0,1))
    struct.pack_into("<4I",b,16,1,3,512,32)
    struct.pack_into("<IIhhHHHB",b,512,p2,len(raw),6,8,0,0,0,0)
    b[544:p2]=raw
    struct.pack_into("<IIhhHHHB",b,p2,p3,len(raw2),6,8,0,1,0,1)
    b[p2+32:p3]=raw2
    struct.pack_into("<IIhhHHHB",b,p3,0,0,7,9,0,2,0,1)
    return bytes(b)


AIR="""[Begin Action 0]
Clsn2Default: 1
Clsn2[0] = -3,-8,3,0
0,0,1,2,3
LoopStart
0,0,2,0,0
0,1,0,0,-1,H
"""


class TestDecodificar(unittest.TestCase):
    def test_png_rgba_prefijo_y_enlace(self):
        d=Decodificador(sff2())
        im,s=d.cargar((0,1))
        self.assertEqual(im.tobytes(),figura().tobytes())
        self.assertEqual((s.ancla_x,s.ancla_y),(7,9))

    def test_png_sin_prefijo(self):
        im,_=Decodificador(sff2(con_prefijo=False)).cargar((0,0))
        self.assertEqual(im.tobytes(),figura().tobytes())

    def test_png_rgb_codec_11(self):
        im=Image.new("RGB",(12,10),(13,29,41))
        rgba,_=Decodificador(sff2(im,11)).cargar((0,0))
        self.assertEqual(rgba.getpixel((0,0)),(13,29,41,255))

    def test_png_indexado_paleta_sff(self):
        im=Image.new("P",(12,10),0)
        im.putpalette([0]*768);im.putpixel((3,2),1);im.putpixel((4,2),2)
        rgba,_=Decodificador(sff2(im,10)).cargar((0,0))
        self.assertEqual(rgba.getpixel((0,0))[3],0)
        self.assertEqual(rgba.getpixel((3,2)),(200,100,40,255))
        self.assertEqual(rgba.getpixel((4,2)),(0,100,200,128))

    def test_pcx_paleta_compartida_y_enlace(self):
        d=Decodificador(sff1())
        a,_=d.cargar((0,0));b,_=d.cargar((0,1));c,s=d.cargar((0,2))
        self.assertEqual(a.tobytes(),b.tobytes())
        self.assertEqual(a.tobytes(),c.tobytes())
        self.assertEqual(a.getpixel((0,0))[3],0)
        self.assertEqual(a.getpixel((3,2)),(220,40,30,255))
        self.assertEqual((s.ancla_x,s.ancla_y),(7,9))

    def test_codec_desconocido(self):
        with self.assertRaisesRegex(FormatoError,"Codec"):
            Decodificador(sff2(codec=4)).cargar((0,0))


class TestAtlas(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.dest=self.root/"convertido"

    def test_tabla_crop_ancla_flip_dedup_movil_y_metricas(self):
        r=convertir(sff2(),AIR,{"idle":0},self.dest,2)
        self.assertEqual((r["cuadros"],r["rectangulos_unicos"],r["paginas_hd"]),(3,2,1))
        table=json.loads((self.dest/"tabla.json").read_text())["idle"]
        f=table["f"]
        self.assertEqual(f[0][3:5],[2,4])
        self.assertEqual(f[1][3:5],[1,6])
        self.assertEqual(f[2][3:5],[1,7])
        self.assertEqual(f[0][:3],f[1][:3])
        self.assertEqual(f[0][5:],[6,6])
        self.assertEqual(table["s"],2)
        with Image.open(self.dest/f[0][0]) as hd, Image.open(self.dest/f[0][0].replace("atlas/","atlas_h/")) as mov:
            self.assertEqual(mov.size,(hd.width//2,hd.height//2))
            self.assertEqual(hd.getpixel((f[0][1],f[0][2])),(0,200,50,255))
            # El pixel verde asimétrico aparece a la derecha tras flip H.
            self.assertEqual(hd.getpixel((f[2][1]+4,f[2][2])),(0,200,50,255))
            self.assertTrue(all(v%2==0 for k in f for v in [k[1],k[2],k[5],k[6]]))
        a=json.loads((self.dest/"animaciones.json").read_text())["idle"]
        self.assertEqual((a["duraciones"],a["bucle"]),([3,0,-1],1))
        self.assertEqual(a["hurtboxes"][0],[[-3,-8,3,0]])

    def test_varias_paginas(self):
        im=Image.new("RGBA",(200,200),(1,2,3,255));im.putpixel((1,1),(3,2,1,255))
        r=convertir(sff2(im),AIR,{"idle":0},self.dest,1,256)
        self.assertEqual(r["paginas_hd"],2)
        self.assertEqual(r["paginas_movil"],2)

    def test_pcx_a_webp(self):
        r=convertir(sff1(),"[Begin Action 0]\n0,0,0,0,2\n0,1,0,0,3",{"idle":0},self.dest,1)
        self.assertEqual(r["rectangulos_unicos"],1)
        self.assertTrue((self.dest/"atlas/poses_000.webp").is_file())

    def test_blend_no_simulado_y_sin_salida_parcial(self):
        with self.assertRaisesRegex(FormatoError,"mezcla"):
            convertir(sff2(),AIR+"\n0,0,0,0,1,,A",{"idle":0},self.dest,1)
        self.assertFalse(self.dest.exists())

    def test_sprite_ausente_y_no_salida_parcial(self):
        with self.assertRaisesRegex(FormatoError,"ausente"):
            convertir(sff2(),AIR+"\n0,98,0,0,1",{"idle":0},self.dest,1)
        self.assertFalse(self.dest.exists())

    def test_no_sobrescribe(self):
        self.dest.mkdir()
        (self.dest/"control").write_text("no tocar")
        with self.assertRaises(FormatoError):
            convertir(sff2(),AIR,{"idle":0},self.dest,1)
        self.assertEqual((self.dest/"control").read_text(),"no tocar")

    def test_limite_atlas(self):
        with self.assertRaisesRegex(FormatoError,"excede"):
            convertir(sff2(Image.new("RGBA",(300,300),(1,2,3,255))),AIR,{"idle":0},self.dest,1,256)
        self.assertFalse(self.dest.exists())

    def test_cli(self):
        s=self.root/"original.sff";a=self.root/"original.air";m=self.root/"mapa.json"
        s.write_bytes(sff2());a.write_text(AIR);m.write_text('{"idle":0}')
        args=["--sff",str(s),"--air",str(a),"--mapa",str(m),"--salida",str(self.dest),"--escala","2"]
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):main(args)
            self.assertEqual(main(args+["--recursos-propios"]),0)
        self.assertTrue((self.dest/"tabla.json").is_file())


if __name__=="__main__":
    unittest.main()
