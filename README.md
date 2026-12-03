# Online Bookstore testing project
Read the separate student project brief for the authoritative requirements and weekly tasks. Run commands from this directory using Python 3.12.

    python -m pip install -r requirements.txt
    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing

The supplied tests are only a starting point. Preserve the original implementation in Git before making changes. Do not treat the implementation as the specification.

## Final verification

With Python 3.12 and the dependencies installed, run:

```sh
python -m pytest -v --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml
python experiments/mutation.py --output evidence
python experiments/order_dependence.py --output evidence
```

Tests trace back to [design and requirements](docs/test_design.txt). Experiments
run in temporary directories; no active mutants or intentionally unstable tests
are included in normal pytest collection. The original application and starter
tests are preserved at commit `f4fcb84`; the final defect fixes are `3e483dd`,
`8d3aa37` and `3bbf570`. The submission ZIP also contains the evidence and report.
