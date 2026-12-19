# 2026-12-19：FRED 公開 CSV 對 GitHub 回 403；有 FRED_API_KEY 時改走官方 API，輸出同格式 CSV。
import importlib.util, io, json, os, sys, unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

class Resp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False

class FredApiFallback(unittest.TestCase):
    def setUp(self):
        import time, types, urllib.parse, urllib.request
        src = (ROOT / 'vendor/site-collector/scripts/collect-official-data.py').read_text(encoding='utf-8')
        ns = {'urllib': urllib, 'time': time}
        exec(src[src.index('def fred_api_csv('):src.index('def fetch(')], ns)   # 收集程式在載入時就會解析命令列參數，只取這個函式
        collector = types.SimpleNamespace(fred_api_csv=ns['fred_api_csv'], urllib=urllib)
        self.mods = [load('scripts/sync_keyless.py', 'k'), load('scripts/sync_cross_market.py', 'c'), collector]
    def test_no_key_returns_none(self):
        with mock.patch.dict(os.environ, {'FRED_API_KEY': ''}):
            for m in self.mods: self.assertIsNone(m.fred_api_csv('https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10&cosd=2026-11-01'))
    def test_key_uses_official_api_and_same_csv_shape(self):
        seen = []
        def fake(req, timeout=0):
            seen.append(req.full_url)
            return Resp(json.dumps({'observations': [{'date': '2026-12-17', 'value': '4.12'}, {'date': '2026-12-18', 'value': '.'}]}).encode())
        with mock.patch.dict(os.environ, {'FRED_API_KEY': 'abc123'}):
            for m in self.mods:
                with mock.patch.object(m.urllib.request, 'urlopen', fake):
                    text = m.fred_api_csv('https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10&cosd=2026-11-01&coed=2026-12-18')
                self.assertEqual(text, 'observation_date,DGS10\n2026-12-17,4.12\n2026-12-18,.\n')
        for url in seen:
            self.assertTrue(url.startswith('https://api.stlouisfed.org/fred/series/observations?'))
            self.assertIn('series_id=DGS10', url); self.assertIn('observation_start=2026-11-01', url); self.assertIn('observation_end=2026-12-18', url)
    def test_other_hosts_untouched(self):
        with mock.patch.dict(os.environ, {'FRED_API_KEY': 'abc123'}):
            for m in self.mods: self.assertIsNone(m.fred_api_csv('https://fred.stlouisfed.org/series/DGS10'))
    def test_error_hides_key(self):
        def boom(req, timeout=0): raise OSError('fail ' + req.full_url)
        with mock.patch.dict(os.environ, {'FRED_API_KEY': 'secretkey9'}), mock.patch('time.sleep'):
            m = self.mods[0]
            with mock.patch.object(m.urllib.request, 'urlopen', boom):
                with self.assertRaises(ValueError) as cm: m.fred_api_csv('https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10')
            self.assertNotIn('secretkey9', str(cm.exception))

if __name__ == '__main__': unittest.main()
