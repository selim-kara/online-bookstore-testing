"""Run a deliberately order-dependent pair and its isolated repair 10 times."""
import argparse
import csv
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = """
from bookstore.orders import Bookstore
{setup}
def test_reserve({arg}):
    shop.place('O1', 'A', 2, 2000)
    assert shop.stock['A'] == 3

def test_starts_with_full_stock({arg}):
    assert shop.stock['A'] == 5
"""
SETUPS = {
    'shared': ("shop = Bookstore({'A': 5})", ''),
    'isolated': ("import pytest\n@pytest.fixture\ndef shop():\n    return Bookstore({'A': 5})", 'shop'),
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'evidence')
    dst = parser.parse_args().output.resolve()
    dst.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix='bookstore-order-') as tmp:
        testfile = Path(tmp)/'test_demo.py'
        with (dst/'flaky.csv').open('w',newline='') as cf, (dst/'flaky.log').open('w') as log:
            writer = csv.writer(cf)
            writer.writerow(['mode','run','first_test','outcome'])
            for mode, (setup,arg) in SETUPS.items():
                testfile.write_text(TEMPLATE.format(setup=setup,arg=arg))
                for n in range(1,11):
                    order = ['test_reserve','test_starts_with_full_stock']
                    if not n%2:
                        order.reverse()
                    p = subprocess.run([sys.executable,'-m','pytest','-q','--tb=short','-o',f'pythonpath={ROOT}',
                                        *(f'{testfile}::{name}' for name in order)],
                                       cwd=ROOT,capture_output=True,text=True,timeout=30)
                    if p.returncode not in (0,1):
                        raise RuntimeError(p.stdout+p.stderr)
                    status = 'pass' if p.returncode == 0 else 'fail'
                    writer.writerow([mode,n,order[0],status])
                    log.write(f'===== {mode} run {n} / {order[0]} first / {status} =====\n{p.stdout}\n{p.stderr}')
                    expected = 'fail' if mode == 'shared' and n%2 else 'pass'
                    if status != expected or status == 'fail' and 'assert 3 == 5' not in p.stdout:
                        raise RuntimeError(f'Unexpected result for {mode}/{n}: {p.stdout}')

if __name__ == '__main__':
    main()
