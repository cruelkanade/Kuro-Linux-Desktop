import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import settings

class TestSettings(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.patches=[patch.object(settings,"CONFIG",self.root/"config"),patch.object(settings,"DATA",self.root/"data")]
        for p in self.patches:p.start()
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        self.temp.cleanup()
    def test_defaults(self):
        self.assertEqual(settings.load(),settings.DEFAULTS)
    def test_save_reload(self):
        cfg=settings.DEFAULTS.copy();cfg["texture"]=25;cfg["logo"]="abc.svg"
        settings.save(cfg);self.assertEqual(settings.load(),cfg)
    def test_invalid_config(self):
        settings.CONFIG.mkdir();(settings.CONFIG/"settings.json").write_text("{")
        self.assertEqual(settings.load(),settings.DEFAULTS)
    def test_range_validation(self):
        settings.save({"texture":999,"logo_opacity":-1,"logo_size":"bad"})
        cfg=settings.load();self.assertEqual((cfg["texture"],cfg["logo_opacity"],cfg["logo_size"]),(60,0,100))
    def make_zip(self,entries):
        p=self.root/"icons.zip"
        with zipfile.ZipFile(p,"w") as z:
            for name,value in entries.items():z.writestr(name,value)
        return p
    def test_classified_zip(self):
        p=self.make_zip({"Academies/Test/logo.svg":"<svg/>","Academies/Test/README.txt":"credit","Cards/Test/card.png":"skip","Organizations/A/logo.png":"png"})
        self.assertEqual(settings.import_zip(p),2)
        self.assertEqual(len(settings.catalog()),2)
        self.assertEqual((settings.DATA/"icons/Academies/Test/README.txt").read_text(),"credit")
        self.assertFalse((settings.DATA/"icons/Cards").exists())
    def test_zip_path_safety(self):
        p=self.make_zip({"Academies/../../outside.svg":"bad"})
        with self.assertRaises(ValueError):settings.import_zip(p)
    def test_import_image(self):
        p=self.root/"my.svg";p.write_text("<svg/>")
        dest=Path(settings.import_image(p))
        self.assertEqual(dest.read_bytes(),p.read_bytes());self.assertEqual(len(settings.catalog()),1)

if __name__=="__main__":unittest.main()
