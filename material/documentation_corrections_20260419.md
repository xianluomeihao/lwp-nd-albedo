# 2026-04-19 Documentation Corrections

Use this note as the authoritative handoff summary before showing results to an
advisor.

## Canonical files

- `material/report_2007_A-E_full_chain_super_detailed.md`
- `material/report_2007_tic_swrf_bias_demo.md`
- `output/2007_refresh_summary.md`
- `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
- `output/ma_lut_daily_1deg/ma_lut_albedo_consistency_qa_2007_2007.csv`

## Historical files that should not be used as the main story

- `material/report_2007_irfaci_demo_direct.md`
- `material/report_2007_ma_lut_completion.md`

这些旧文档仍然包含有用的历史上下文，但它们的 downstream 表述不再是当前正式口径。

## Corrections to apply when reading older documents

1. `IRFaci` wording in old Stage-F/demo text is obsolete.
   The current output is a TIC shortwave radiative-bias demo, not the finalized
   forcing definition.

2. `Cloud_Fraction_Day_Mean` is not the current cloud-coverage term for the
   demo.
   The current implementation uses `Cloud_Retrieval_Fraction_1L_Liquid`.

3. Demo summary numbers describe the sampled daily 1-degree subset only.
   They are not a global statement about all finite Ma-LUT low-cloud grids.

4. The monotonicity question now has a standing QA file.
   See `output/ma_lut_daily_1deg/ma_lut_albedo_consistency_qa_2007_2007.csv`.

## Authoritative missing-day tables

TIC shortwave bias demo missing dates (12):

- `20070116, 20070318, 20070319, 20070320, 20070413, 20070414, 20070415, 20070425, 20070712, 20070914, 20070915, 20071016`

Strict Stage-E delivery missing dates (13), grouped by reason:

- `no_catalog_active_products`: `20070318, 20070319, 20070320, 20070413, 20070414, 20070415, 20070724`
- `no_tic_lc_cases`: `20070116, 20070425, 20070712, 20071016`
- `catalog_present_but_no_all_present_pair`: `20070914, 20070915`
