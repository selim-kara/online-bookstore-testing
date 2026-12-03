
"""Run single-change mutants in disposable copies (never touches the repo)."""
import argparse
import csv
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

MUTANTS = [
    ('M01','pricing.py','subtotal >= 10000','subtotal > 10000'),
    ('M02','pricing.py','subtotal >= 15000','subtotal > 15000'),
    ('M03','pricing.py','premium and subtotal','premium or subtotal'),
    ('M04','pricing.py','return 500','return 600'),
    ('M05','pricing.py','subtotal - discount','subtotal + discount'),
    ('M06','orders.py','quantity > self.stock[sku]','quantity >= self.stock[sku]'),
    ('M07','orders.py',"if order['status'] != 'PLACED':\n            raise ValueError('invalid transition')\n        self.stock","if order['status'] != 'CANCELLED':\n            raise ValueError('invalid transition')\n        self.stock"),
    ('M08','orders.py','self.stock[sku] -= quantity','self.stock[sku] += quantity'),
    ('M09','orders.py','quantity * unit_price, premium, coupon, express','quantity * unit_price, premium, coupon, False'),
    ('M10','orders.py','quantity * unit_price, premium, coupon, express','quantity * unit_price, False, coupon, express'),
    ('M11','orders.py','quantity * unit_price, premium, coupon, express','quantity * unit_price, premium, False, express'),
]
ROOT = Path(__file__).resolve().parents[1]
SUITES = {
    'starter': ['tests/test_starter.py'],
    'expanded': ['tests/test_starter.py','tests/test_requirements.py'],
    'extended': ['tests'],
}

def run(root, paths):
    try:
        p = subprocess.run([sys.executable,'-m','pytest','-q','-rA','--tb=short',*paths],
                           cwd=root, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return 'timeout', [], 'pytest exceeded 30 seconds'
    failures = re.findall(r'^FAILED\s+(\S+)', p.stdout, re.M)
    if p.returncode == 0:
        return 'survived', [], p.stdout
    if p.returncode == 1 and failures:
        return 'killed', failures, p.stdout
    return 'invalid', [], p.stdout + p.stderr

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'evidence')
    dst = parser.parse_args().output.resolve()
    dst.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix='bookstore-mutation-') as tmp:
        root = Path(tmp)
        for sub in ('bookstore','tests'):
            shutil.copytree(ROOT/sub, root/sub, ignore=shutil.ignore_patterns('__pycache__'))
        with (dst/'mutation.csv').open('w', newline='') as cf, (dst/'mutation.log').open('w') as log:
            writer = csv.writer(cf)
            writer.writerow(['id','file','line','original','modified','suite','classification','killing tests'])
            for suite, paths in SUITES.items():
                status, _, out = run(root, paths)
                log.write(f'===== CLEAN BASELINE / {suite} / {status} =====\n{out}\n')
                if status != 'survived':
                    raise SystemExit(f'Clean {suite} baseline did not pass')
            for mid, file, old, new in MUTANTS:
                file = root/'bookstore'/file
                original = file.read_text()
                if original.count(old) != 1:
                    raise ValueError(f'{mid}: ambiguous source anchor')
                line = original[:original.index(old)].count('\n') + 1
                try:
                    file.write_text(original.replace(old,new,1))
                    cache = file.parent/'__pycache__'
                    if cache.exists():
                        shutil.rmtree(cache)
                    for suite, paths in SUITES.items():
                        status, failures, out = run(root,paths)
                        writer.writerow([mid,str(file.relative_to(root)),line,old.splitlines()[0],new.splitlines()[0],suite,status,'; '.join(failures)])
                        log.write(f'===== {mid} / {suite} / {status} =====\n{out}\n')
                finally:
                    file.write_text(original)
                    if cache.exists():
                        shutil.rmtree(cache)

if __name__ == '__main__':
    main()
