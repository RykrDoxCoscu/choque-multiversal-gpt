"""Pruebas con archivos sintéticos originales, sin recursos de juegos comerciales."""
import contextlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from zipfile import ZipFile

from validar_mugen import FormatoError, cargar_zip, leer_air, leer_sff, main, resumen


def sff_v1():
    b = bytearray(512 + 32 + 128 + 32)
    b[:12] = b'ElecbyteSpr\0'
    b[12:16] = bytes((0,0,0,1))
    struct.pack_into('<4I', b,16,1,2,512,32)
    struct.pack_into('<IIhhHHHB',b,512,672,128,3,7,0,0,0,0)
    b[544]=10
    struct.pack_into('<4H',b,548,0,0,15,31)
    struct.pack_into('<IIhhHHHB',b,672,0,0,4,8,0,1,0,1)
    return bytes(b)


def sff_v2():
    b = bytearray(512+56+4)
    b[:12]=b'ElecbyteSpr\0'
    b[12:16]=bytes((0,1,0,2))
    struct.pack_into('<8I',b,36,512,2,512,0,568,4,572,0)
    struct.pack_into('<HHHHhhHBBIIHH',b,512,0,0,16,32,3,7,0,0,8,0,4,0,0)
    struct.pack_into('<HHHHhhHBBIIHH',b,540,0,1,0,0,4,8,0,0,8,0,0,0,0)
    return bytes(b)


AIR = """[Begin Action 0]
Clsn2Default: 1
Clsn2[0] = -2,-20,2,0
Clsn1: 1
Clsn1[0] = 1,-10,8,-4
0,0,1,2,3,H,A
LoopStart
Clsn2: 0
0,1,0,0,0
-1,0,0,0,-1
"""


def crear_zip(p, sff=sff_v2(), air=AIR, extra=None):
    with ZipFile(p,'w') as z:
        z.writestr('Original/Original.def','[Info]\ndisplayname = Original\n[Files]\nsprite = A.SFF\nanim = b.air\n')
        z.writestr('Original/a.sff',sff)
        z.writestr('Original/b.air',air)
        if extra:
            for nombre, contenido in extra.items():
                z.writestr(nombre,contenido)


class TestSFF(unittest.TestCase):
    def test_v1_pcx_y_enlace(self):
        version,s=leer_sff(sff_v1())
        self.assertEqual(version[0],1)
        self.assertEqual((s[0].ancho,s[0].alto),(16,32))
        self.assertEqual((s[1].enlace,s[1].ancla_x,s[1].alto),(0,4,32))

    def test_v2_enlace(self):
        version,s=leer_sff(sff_v2())
        self.assertEqual(version,(2,0,1,0))
        self.assertEqual((s[1].ancho,s[1].alto,s[1].enlace),(16,32,0))
        self.assertEqual((s[1].ancla_x,s[1].ancla_y),(4,8))

    def test_cabecera_invalida(self):
        with self.assertRaises(FormatoError):
            leer_sff(b'nada')

    def test_v2_truncado(self):
        with self.assertRaises(FormatoError):
            leer_sff(sff_v2()[:-1])

    def test_v2_enlace_futuro(self):
        b=bytearray(sff_v2())
        struct.pack_into('<H',b,540+12,1)
        with self.assertRaises(FormatoError):
            leer_sff(b)

    def test_v1_enlace_futuro(self):
        b=bytearray(sff_v1())
        struct.pack_into('<H',b,672+16,1)
        with self.assertRaises(FormatoError):
            leer_sff(b)

    def test_v1_cadena_ciclica(self):
        b=bytearray(sff_v1())
        struct.pack_into('<I',b,512,512)
        with self.assertRaises(FormatoError):
            leer_sff(b)


class TestAIR(unittest.TestCase):
    def test_cajas_defaults_override_loop_y_ticks(self):
        a,e,w=leer_air(AIR)
        self.assertEqual((e,w),([],[]))
        self.assertEqual(a[0]['bucle'],1)
        c=a[0]['cuadros']
        self.assertEqual(c[0]['hitboxes'],[[1,-10,8,-4]])
        self.assertEqual(c[0]['hurtboxes'],[[-2,-20,2,0]])
        self.assertEqual(c[1]['hitboxes'],[])
        self.assertEqual(c[1]['hurtboxes'],[])
        self.assertEqual(c[2]['hurtboxes'],[[-2,-20,2,0]])
        self.assertEqual([x['ticks'] for x in c],[3,0,-1])
        self.assertIsNone(c[2]['sprite'])
        self.assertEqual((c[0]['flip'],c[0]['mezcla'],c[0]['offset']),('H','A',[1,2]))

    def test_caja_incompleta(self):
        _,e,_=leer_air('[Begin Action 0]\nClsn1: 2\nClsn1[0]=1,2,3,4\n0,0,0,0,2')
        self.assertTrue(e)

    def test_duplicado_y_bucle_final(self):
        a,e,w=leer_air('[Begin Action 0]\n0,0,0,0,2\nLoopStart\n[Begin Action 0]\n0,1,0,0,3')
        self.assertEqual(a[0]['cuadros'][0]['sprite'],[0,0])
        self.assertEqual(len(e),2)

    def test_default_no_cruza_accion(self):
        a,_,_=leer_air(AIR+'\n[Begin Action 1]\n0,0,0,0,1')
        self.assertEqual(a[1]['cuadros'][0]['hurtboxes'],[])

    def test_comentarios_y_atributos_extras(self):
        a,e,w=leer_air('[begin action 42] ; demo\n0,0,0,0,1,V,AS128D128,1,2,30 ; resto')
        self.assertEqual((e,w),([],[]))
        self.assertEqual(a[42]['cuadros'][0]['extra'],['1','2','30'])


class TestZIP(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'original.zip'

    def test_informe_compacto_y_manifiesto_optativo(self):
        crear_zip(self.path)
        z=cargar_zip(self.path,crc=True)
        r=z['personajes'][0]
        self.assertTrue(z['crc_verificado'])
        self.assertEqual((r['sprites'],r['cuadros'],r['referencias_ausentes']),(2,3,0))
        self.assertNotIn('manifiesto',r)
        self.assertEqual(resumen([z])['errores'],0)
        r=cargar_zip(self.path,manifiesto=True)['personajes'][0]
        self.assertEqual(len(r['manifiesto']['acciones'][0]['cuadros']),3)

    def test_referencia_ausente_impide_manifiesto(self):
        crear_zip(self.path,air=AIR+'\n0,9,0,0,1')
        r=cargar_zip(self.path,manifiesto=True)['personajes'][0]
        self.assertEqual(r['referencias_ausentes'],1)
        self.assertNotIn('manifiesto',r)

    def test_ruta_insegura(self):
        crear_zip(self.path,extra={'../escape.txt':'x'})
        with self.assertRaises(FormatoError):
            cargar_zip(self.path)

    def test_rutas_duplicadas(self):
        crear_zip(self.path,extra={'original/A.sff':'x'})
        with self.assertRaises(FormatoError):
            cargar_zip(self.path)

    def test_cli_no_sobrescribe(self):
        crear_zip(self.path)
        report=Path(self.tmp.name)/'informe.json'
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(self.path),'--json',str(report)]),0)
            self.assertEqual(main([str(self.path),'--json',str(report)]),2)
        self.assertEqual(json.loads(report.read_text())['resumen']['personajes'],1)

    def test_estricto(self):
        crear_zip(self.path,air=AIR+'\n0,99,0,0,1')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([str(self.path)]),0)
            self.assertEqual(main([str(self.path),'--estricto']),1)

if __name__=='__main__':
    unittest.main()
