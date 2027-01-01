"""Offline wheel smoke test; no live market data or distribution upload."""
import email
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

class WheelTest(unittest.TestCase):
    def test_installed_namespace_and_metadata(self):
        root=pathlib.Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as td:
            work=pathlib.Path(td)
            src=work/'src'
            shutil.copytree(root,src,ignore=shutil.ignore_patterns('.git','__pycache__','*.egg-info','build','dist','__pycache__'))
            cmd=[sys.executable,'-m','pip','--disable-pip-version-check','wheel','--no-index','--no-deps','--no-build-isolation','-w',str(work),str(src)]
            subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL)
            wheel,=work.glob('qstock-*.whl')
            with zipfile.ZipFile(wheel) as z:
                names=set(z.namelist())
                expected={'qstock/__init__.py','qstock/data/trade.py','qstock/plot/data_plot.py','qstock/stock/stock_pool.py','qstock/backtest/__init__.py','qstock/quant/asset_pricing.py'}
                self.assertLessEqual(expected,names)
                self.assertFalse(any(n.startswith(('data/','stock/','quant/','tests/')) or n.endswith(('/cookies.json','.pyc')) for n in names))
                m=email.message_from_bytes(z.read(next(n for n in names if n.endswith('.dist-info/METADATA'))))
                self.assertEqual(m['Version'],'1.3.8+kumu.1')
            target=work/'installed'
            subprocess.run([sys.executable,'-m','pip','--disable-pip-version-check','install','--no-deps','--no-index','--target',str(target),str(wheel)],check=True,stdout=subprocess.DEVNULL)
            # Resolve without executing the eager optional/network-facing imports.
            from importlib.machinery import PathFinder
            spec=PathFinder.find_spec('qstock',[str(target)])
            self.assertEqual(pathlib.Path(spec.origin),target/'qstock'/'__init__.py')

if __name__=='__main__':
    unittest.main()
