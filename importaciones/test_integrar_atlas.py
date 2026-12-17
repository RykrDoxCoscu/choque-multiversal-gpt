import json
from pathlib import Path
import tempfile
import unittest
from integrar_atlas import validar,generar
from prueba_motor_atlas import fixture
from validar_mugen import FormatoError


class TestIntegracion(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.atlas=self.root/"atlas"
        fixture(self.atlas)

    def editar(self,path,fn):
        p=self.atlas/path;d=json.loads(p.read_text());fn(d);p.write_text(json.dumps(d))

    def test_manifest_valido_y_fases(self):
        t,m,f=validar(self.atlas)
        self.assertEqual(len(t),4)
        self.assertEqual(f["special_214"],["special_214",[0],[1],[2]])

    def test_rectangulo_fuera_atlas(self):
        self.editar("tabla.json",lambda a:a["idle"]["f"][0].__setitem__(1,2048))
        with self.assertRaisesRegex(FormatoError,"fuera"):validar(self.atlas)

    def test_ruta_no_autorizada(self):
        self.editar("tabla.json",lambda a:a["idle"]["f"][0].__setitem__(0,"../../escape.webp"))
        with self.assertRaises(FormatoError):validar(self.atlas)

    def test_metadatos_incompatibles(self):
        self.editar("animaciones.json",lambda a:a["idle"]["duraciones"].pop())
        with self.assertRaises(FormatoError):validar(self.atlas)

    def test_sin_cajas_activas(self):
        self.editar("animaciones.json",lambda a:a["special_214"].__setitem__("hitboxes",[[],[],[]]))
        with self.assertRaises(FormatoError):validar(self.atlas)

    def test_firma_motor_incompatible_no_genera(self):
        i=self.root/"index.html";i.write_text("motor desconocido");s=self.root/"demo.html"
        with self.assertRaisesRegex(FormatoError,"Firma"):generar(i,self.atlas,s,"sonda")
        self.assertFalse(s.exists());self.assertEqual(i.read_text(),"motor desconocido")

    def test_no_sobrescribe_index(self):
        i=self.root/"index.html";i.write_text("sin cambios")
        with self.assertRaises(FormatoError):generar(i,self.atlas,i,"sonda")
        self.assertEqual(i.read_text(),"sin cambios")


if __name__=="__main__":unittest.main()
