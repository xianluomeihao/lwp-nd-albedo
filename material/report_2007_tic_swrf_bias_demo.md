# 2007 TIC Shortwave Bias Demo Report

Updated: 2026-04-19

## 1. Definition

This product is a TIC contamination shortwave radiative-bias demo, not the
formal IRFaci definition.

Current demo formula:

- `SW_in = S0 * (1 + 0.033 * cos(2*pi*doy/365)) * cos(SZA)`
- `TIC_SWRF_bias_demo = -SW_in * Cloud_Retrieval_Fraction_1L_Liquid * Albedo`
- `delta = corrected - raw`

Key clarifications:

- The cloud-fraction term is `Cloud_Retrieval_Fraction_1L_Liquid`, not
  `Cloud_Fraction_Day_Mean`.
- `delta` is the change induced by TIC correction in the sampled shortwave bias
  demo, not a finalized ACI forcing estimate.
- `Cloud_Retrieval_Fraction_1L_Liquid = 0` is treated as a valid zero-bias case.

## 2. 2007 outputs

- Daily NetCDF: `output/tic_swrf_bias_demo/2007/TIC_SWRF_bias_demo_YYYYMMDD_daily_1deg.nc`
- Daily summary: `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
- Annual NetCDF: `output/tic_swrf_bias_demo/TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
- Figures: `output/tic_swrf_bias_demo_figures/2007/`
- QA CSV: `output/ma_lut_daily_1deg/ma_lut_albedo_consistency_qa_2007_2007.csv`

Run status:

- Processed days: 353
- Missing Ma LUT daily dates: 12
- Missing dates: `20070116, 20070318, 20070319, 20070320, 20070413, 20070414, 20070415, 20070425, 20070712, 20070914, 20070915, 20071016`

## 3. Headline numbers

Bias-demo sampled subset:

- `mean_albedo_raw = 0.581387`
- `mean_albedo_corr = 0.589299`
- `mean_tic_swrf_bias_delta_area_weighted = -1.778248 W m^-2`
- Negative-delta days: `353 / 353`
- Mean valid bias grids per day: `359.082153`

Ma-LUT all-finite QA subset:

- `mean_cot_raw = 14.886594`
- `mean_cot_corr = 13.590541`
- `mean_albedo_raw = 0.590530`
- `mean_albedo_corr = 0.589222`

Interpretation:

- The all-finite Ma-LUT subset says corrected COT and albedo are lower on
  average.
- The bias-demo subset says corrected albedo is higher on the sunny sampled
  grids used by the demo.
- Those two statements can coexist because they are not the same sample. The
  demo number must not be read as a global low-cloud TIC effect.

## 4. Masking and sampling notes

- Summary CSV now carries both `_bias_mask` and `_corr_mask` columns for
  `cot/albedo/lwp/nd/tic_swrf_bias`.
- In the 2007 rerun, the annual mean bias numbers under the two summary masks
  are identical to six decimals:
  - `tic_swrf_bias_delta_mean_global = -1.791771 W m^-2`
  - `tic_swrf_bias_delta_mean_area_weighted = -1.778248 W m^-2`
- Figure 1 now shows sampled, corr-valid, and bias-valid coverage together,
  plus daily ratios and zonal-mean day counts, so the sampled-domain caveat is
  visible in one page.

## 5. QA on albedo consistency

The QA CSV audits whether stored albedo is numerically consistent with
`tau / (tau + 7.7)` on the gridded daily products.

Annual summary over 353 days:

- Raw albedo mean absolute difference: `2.59e-06`
- Corrected albedo mean absolute difference: `6.61e-05`
- Raw daily max absolute difference: `2.422971e-02`
- Corrected daily max absolute difference: `2.193853e-02`
- Opposite-sign tau/albedo violations occurred on 15 days, with at most one
  grid cell on any affected day.

Interpretation:

- The stored albedo is usually very close to `tau / (tau + 7.7)` in the daily
  aggregates.
- A small number of daily grid cells still violate strict monotonicity, which
  is consistent with aggregation-order effects and should remain flagged as a
  QA caveat.
