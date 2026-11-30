import unittest
from modelo import HISTORIAS, clave, datos_publicos, proyectar

def m(a,b,h):
    r=datos_publicos("LUNA-12",a,b,f"2026-11-24T{h}:00:00Z")
    return dict(r,id=clave(r))
def projection(events):
    hs,ints=proyectar([HISTORIAS["LUNA-12"]],events,"2026-11-26T00:00:00.000Z")
    return hs[0],ints
class Modelo(unittest.TestCase):
    def test_identidad_con_offset(self):
        a=m("cola","curso","08")
        b=datos_publicos("LUNA-12","cola","curso","2026-11-24T03:00:00.000-0500")
        self.assertEqual(a["id"],clave(b))
    def test_reordenar_y_reabrir(self):
        h,_=projection([m("hecho","curso","11"),m("curso","hecho","12"),m("cola","curso","08"),m("curso","hecho","10")])
        self.assertEqual((h["estado"],h["ciclo_h"],h["reabiertas"]),("hecho",4,1))
    def test_hueco(self):
        h,ints=projection([m("revision","hecho","10")])
        self.assertEqual((h["calidad"],h["ciclo_h"],ints[0]["horas"]),("revisar",None,None))
    def test_empate(self):
        h,_=projection([m("curso","revision","08"),m("cola","curso","08")])
        self.assertEqual(h["estado"],"revision")
        h,_=projection([m("cola","curso","08"),m("cola","listo","08")])
        self.assertIsNone(h["estado"])
    def test_catalogo_cerrado(self):
        with self.assertRaises(ValueError): datos_publicos("desconocido","cola","curso","2026-11-27T08:00:00Z")
        with self.assertRaises(ValueError): datos_publicos("LUNA-12","cola","curso","2026-11-27T08:00:00")
