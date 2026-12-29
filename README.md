# FreshLoop

**Concept (TRL 2)** · Offline store model and ledger: software checked on synthetic data only ([checks and limits](SOFTWARE-EVIDENCE.md)). No physical build, real data or field trial yet.

Ordering, markdown-only pricing, surplus diversion and a batch ledger for neighbourhood produce stores. Formerly "AIHUT".

FreshLoop answers four questions each day for a fruit and vegetable shop: how much to buy tomorrow, what each crate should cost on the shelf right now, which crates should leave the shelf tonight for juice, freeze-drying or pre-cut packs, and where every kilogram of every wholesale lot ended up. Prices only go down from the morning price; nothing depends on who the shopper is. No cameras on shoppers, no biometrics.

[Phase 1 preprint](https://doi.org/10.5281/zenodo.24915644) · [Blueprint V3](docs/BLUEPRINT_V3.md) · [Store trial protocol](docs/STUDY_PROTOCOL.md) · [Model sweep](docs/sweep.md) · [Parts and costs](BOM.csv) · [Live lab](https://oasisagritech.org/products/freshloop/) · [Virtual store, Sadat City](virtual-store/README.md)

**Stage: concept with working software.** The ordering, pricing and ledger code is tested. The store model runs on assumed inputs. Nothing has been run in a store yet.

## Run it

Python 3.10+, no packages needed.

    python software/freshloop_cli.py simulate              # baseline vs FreshLoop, 28 days
    python software/freshloop_cli.py simulate --decay 18   # faster-spoiling produce
    python software/freshloop_cli.py order MANGO --history 96 104 99 --carry 20 \
        --wholesale 1.10 --retail 1.60 --margin 0.35 --shrink 0.10
    python software/sweep.py                               # sensitivity table
    python paper/analysis.py                               # results tables for the paper
    python -m pytest -q tests

## What is in the code

| File | What it does |
|---|---|
| `software/freshloop/pricing.py` | Markdown-only shelf price, buy ceiling, glut test |
| `software/freshloop/ordering.py` | Forecast, usable carryover, one order-sheet line |
| `software/freshloop/ledger.py` | Append-only SQLite ledger: lots, moves by channel, mass balance, P&L per channel, hash-chain check |
| `software/freshloop/simulate.py` | One-SKU store model used by the sweep and the browser lab |

## What the model says (assumed inputs, not measurements)

Across 50 seeds, most of the gain comes from ordering less. Markdowns alone more than halve waste. Once ordering is tight, little is left to divert, so processing is a waste outlet more than a profit centre. The size of the gain depends on how much the store over-buys today. See [Blueprint V3, section 8](docs/BLUEPRINT_V3.md#8-phase-1-result-what-the-store-model-says).

## Virtual store (Sadat City)

[`virtual-store/`](virtual-store/README.md) runs a simulated vegetable shop day by day from November 2023 to October 2026 on real Egyptian prices (WFP), CPI (FAOSTAT), EgyptERA electricity tariffs and minimum wages, with honestly scored tomato price forecasts and a swappable decision interface for a later AI agent. Model output on real prices and stated assumptions; see its [results](virtual-store/results/RESULTS.md) and [data gaps](virtual-store/docs/DATA_GAPS.md).

## What it cannot tell you

- Nothing has been run in a store; all results are model output on assumed inputs.
- Freshness is a staff grading on a photo scale until a camera model is trained and tested.
- It does not decide food safety. Soft is fine for processing; mould or rot is not, and selling juice needs a licence (see Blueprint section 6).
- Elasticity, spoilage and processing yields differ by product, city and season.

## Cite

Paper (preprint, not peer reviewed):

Haddad H. (2026). FreshLoop: an offline method for ordering, markdown-only pricing, surplus diversion and kilogram-level batch accounting in neighbourhood produce stores. Zenodo. https://doi.org/10.5281/zenodo.24915644

Software (this version; [all versions](https://doi.org/10.5281/zenodo.24905379)):

Haddad H. FreshLoop (v0.4.0) [Software]. Oasis Agritech. https://doi.org/10.5281/zenodo.24905379

MIT licence (software). Documents CC BY 4.0. Author: Hicham Haddad (ORCID 0009-0006-3958-1190), Oasis Agritech. Works offline; no cloud service.

## Use of AI

Much of this repository (code, designs and documentation) was produced with generative AI tools, including Anthropic's Claude, OpenAI Codex and Google Gemini, under the direction of the author. Check anything here before you rely on it. See [AI-USE.md](.github/AI-USE.md) and [how generative AI was used](https://oasisagritech.org/pricing/#ai).

[`okh.toml`](okh.toml) lists where the parts list, build instructions and design files are, in the machine-readable Open Know-How format, so that open hardware search engines and reviewers (for example under DIN SPEC 3105) can find them.

## License

- Software: MIT, see [LICENSE](LICENSE).
- Hardware design (the bench-node parts list, [BOM.csv](BOM.csv)): CERN Open Hardware Licence Version 2, Permissive (CERN-OHL-P-2.0), see [LICENSE-HARDWARE.txt](LICENSE-HARDWARE.txt).
- Documentation (this README and the other written guides, protocols and data sheets): Creative Commons Attribution 4.0 (CC BY 4.0), see [LICENSE-DOCS.txt](LICENSE-DOCS.txt).

The [`LICENSES/`](LICENSES/) folder and [`REUSE.toml`](REUSE.toml) record which licence covers each file, in the machine-readable [REUSE](https://reuse.software/) format. Security problems: see [SECURITY.md](.github/SECURITY.md). Contributions: see [CONTRIBUTING.md](.github/CONTRIBUTING.md).

## 3D-printable parts

OpenSCAD source and STL files are in [`hardware/3d/`](hardware/3d/). [Turn them in 3D](https://oasisagritech.org/designs/freshloop/). CAD only: not yet sliced, printed or fit-checked.
