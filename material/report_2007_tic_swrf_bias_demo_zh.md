# 2007 年 TIC 短波偏差示意报告

更新日期：2026-04-19

## 1. 定义

这个产物表示的是 **TIC 污染造成的短波辐射偏差示意量**，**不是** 正式定义下的
IRFaci。

当前示意公式为：

- `SW_in = S0 * (1 + 0.033 * cos(2*pi*doy/365)) * cos(SZA)`
- `TIC_SWRF_bias_demo = -SW_in * Cloud_Retrieval_Fraction_1L_Liquid * Albedo`
- `delta = corrected - raw`

几个关键说明：

- 这里使用的云覆盖项是 `Cloud_Retrieval_Fraction_1L_Liquid`，不是
  `Cloud_Fraction_Day_Mean`。
- `delta` 表示 TIC 矫正前后，在 sampled 短波偏差示意量上的变化，
  不是最终定稿的 ACI forcing 估计值。
- `Cloud_Retrieval_Fraction_1L_Liquid = 0` 现在被视为一个合法的零偏差格点，
  不再直接剔除。

## 2. 2007 年输出位置

- 日尺度 NetCDF：
  `output/tic_swrf_bias_demo/2007/TIC_SWRF_bias_demo_YYYYMMDD_daily_1deg.nc`
- 日汇总 CSV：
  `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
- 年平均 NetCDF：
  `output/tic_swrf_bias_demo/TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
- 图件目录：
  `output/tic_swrf_bias_demo_figures/2007/`
- QA CSV：
  `output/ma_lut_daily_1deg/ma_lut_albedo_consistency_qa_2007_2007.csv`

运行情况：

- 成功处理日期数：353
- 缺失的 Ma LUT daily 日期数：12
- 缺失日期：
  `20070116, 20070318, 20070319, 20070320, 20070413, 20070414, 20070415, 20070425, 20070712, 20070914, 20070915, 20071016`

## 3. 2007 年 headline 数字

### bias-demo sampled 子集

- `mean_albedo_raw = 0.581387`
- `mean_albedo_corr = 0.589299`
- `mean_tic_swrf_bias_delta_area_weighted = -1.778248 W m^-2`
- `Negative-delta days = 353 / 353`
- 每天平均有效 bias 格点数：`359.082153`

### Ma-LUT all-finite QA 子集

- `mean_cot_raw = 14.886594`
- `mean_cot_corr = 13.590541`
- `mean_albedo_raw = 0.590530`
- `mean_albedo_corr = 0.589222`

解释：

- 在 all-finite Ma-LUT 子集上，corrected 的 COT 和 albedo 年平均都更小。
- 但在 bias-demo 使用的 sampled 晴空子集上，corrected 的 albedo 平均反而更大。
- 这两句话并不矛盾，因为它们统计的不是同一批格点。这个 demo 数字
  不能被解读成“全球低云 TIC 效应”。

## 4. mask 与采样说明

- 现在的 summary CSV 同时写出 `_bias_mask` 和 `_corr_mask` 两套统计列，
  覆盖 `cot/albedo/lwp/nd/tic_swrf_bias`。
- 在 2007 年这次重跑中，这两套 summary mask 下的 annual mean bias 数字
  到小数点后 6 位都一致：
  - `tic_swrf_bias_delta_mean_global = -1.791771 W m^-2`
  - `tic_swrf_bias_delta_mean_area_weighted = -1.778248 W m^-2`
- Figure 1 现在会把 sampled、corr-valid、bias-valid 三套 coverage 一起画出来，
  还包括 daily ratio 和纬向 day-count 曲线，因此 sampled-domain 的限制
  可以在一页里看清楚。

## 5. albedo 一致性 QA

这份 QA CSV 用来检查 gridded daily 产品里存储的 albedo，
是否与 `tau / (tau + 7.7)` 数值上一致。

353 天全年汇总结果：

- Raw albedo 的平均绝对差：`2.59e-06`
- Corrected albedo 的平均绝对差：`6.61e-05`
- Raw daily 最大绝对差：`2.422971e-02`
- Corrected daily 最大绝对差：`2.193853e-02`
- `tau/albedo` 符号相反的单调性违例出现在 15 天里，而且任何一天都不超过
  1 个格点

解释：

- 在大多数日尺度聚合结果里，存储的 albedo 和 `tau / (tau + 7.7)` 都非常接近。
- 仍然有极少数 daily grid cell 不满足严格单调性，这和聚合顺序效应是一致的，
  因此目前仍然保留为一个需要继续标记的 QA caveat。
