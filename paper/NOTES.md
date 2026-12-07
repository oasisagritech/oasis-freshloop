# Notes on publishing the Phase 1 paper

Decision (6 Dec 2026): no journal for now. The paper is published as an open preprint on Zenodo and OSF Preprints and linked to Hicham's ORCID record. MethodsX was dropped because of its fee (below). Rebuild the PDF with `python paper/build_pdf.py`.

Earlier notes, kept for a later journal submission:

1. **Journal.** MethodsX fits a method article with a model and no field data yet. It is open access with an article charge: USD 1,660 excluding tax (EUR 1,510, GBP 1,330), from Elsevier's APC price list dated 2 Dec 2026. Elsevier's discounts depend on where every author is based, not the study site; check before submitting. Alternative: a short paper in *Sustainability* or *Foods* once Phase 2 data exist.
2. **Template.** MethodsX has its own template (specifications table, method details, method validation, limitations). `manuscript.md` follows its order; move the text into the template at submission.
3. **Results come only from `paper/analysis.py`.** Re-run `python paper/analysis.py` and paste nothing by hand. If the model changes, restore the `{{RESULTS}}` marker from git history and run `--fill` again.
4. **Model revision.** The manuscript discloses that a first model version (all shoppers freshest-first; refusing shoppers counted as served) made markdowns look useless, and that it was corrected before the results. Keep that disclosure.
5. **Validation section.** MethodsX expects evidence that the method works. Here that is software tests plus a model exploration, clearly labelled. Reviewers may ask for real data; the answer is the Phase 2 protocol. Decide whether to submit now or after a first A block.
6. **Competing interests.** Confirm the wording (author develops the open-source tool; no commercial interest yet?).
7. **Release.** After the paper text is final, make release v0.2.0 so the archived code matches the manuscript, and cite that version DOI in the data-availability statement.
8. **Name.** FreshLoop has no trademark search yet.
