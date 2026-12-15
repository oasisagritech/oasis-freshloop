# FreshLoop · software checks

15 December 2026 · Stage: Concept (TRL 2). These are software checks on synthetic data, not a hardware or field result.

**Tested function** — Offline store model and ledger. Store operations are simulated. The separate virtual-store analysis uses historical price data.

## Result

32 automated tests passed. The existing command-line tool compared two policies over 28 simulated days. Tests covered the ledger, pricing, ordering and analysis.

## Repeat the run

Run from this project directory using Python 3.13 and pytest. Use NumPy for sensor models and signal simulations, Pillow for AquaGreen, Node.js for browser parity and Drumline, and a C++17 compiler for firmware replay. The combined package includes the tested versions.

```
python -m pip install -r virtual-store/requirements.txt
python -m pytest -q
python software/freshloop_cli.py simulate --seed 7 --days 28 --json
```

## Evidence still needed

Replay actual store records and reconcile stock before a pilot. The simulated finances are assumptions.

Base revision before this release: [70b9117c70](https://github.com/oasisagritech/oasis-freshloop/commit/70b9117c701c531e66e31304c98263dd3403e05e). See [test log](software-evidence/run.txt).
