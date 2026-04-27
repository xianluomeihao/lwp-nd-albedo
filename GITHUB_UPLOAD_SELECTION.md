# GitHub 上传清单

这个仓库当前混有代码、测试、原始卫星数据、中间结果和汇报材料。GitHub 适合放“能说明方法、能复现流程、体积小”的内容；原始 HDF、NetCDF、CSV 批量输出、压缩包和论文 PDF 不建议直接上传。

## 必须上传

这些是项目的核心代码和验证脚手架。

- `scripts/active_product_utils.py`
- `scripts/index_active_products.py`
- `scripts/build_calipso_daily_mask.py`
- `scripts/subset_myd08_by_calipso_mask.py`
- `scripts/classify_sy_tic_lc_daily.py`
- `scripts/extract_tic_lc_cot_cer.py`
- `scripts/aggregate_ma_lut_daily_1deg.py`
- `scripts/process_myd08_d3_l3.py`
- `scripts/aggregate_myd08_d3_derived.py`
- `scripts/compute_tic_swrf_bias.py`
- `scripts/add_planetary_albedo_to_shz.py`
- `scripts/export_shz_nc.py`
- `scripts/export_tic_lc_stagee_daily_cubes.py`
- `scripts/rescale_lc_sw_delivery_csvs.py`
- `scripts/audit_ma_lut_monotonicity.py`
- `scripts/inspect_tic_case_profile.py`
- `scripts/report_myd08_d3_review.py`
- `scripts/plot_2007_stage_a_e_figures.py`
- `scripts/plot_ma_lut_2007_figures.py`
- `scripts/plot_myd08_d3_key_figures.py`
- `scripts/plot_tic_swrf_bias_2007_figures.py`
- `scripts/plot_20070101_nd_old_vs_current_comparison.py`
- `scripts/compute_irfaci.py`
- `scripts/plot_irfaci_demo_2007_figures.py`
- `tests/*.py`
- `requirements.txt`
- `.gitignore`

说明：`compute_irfaci.py` 和 `plot_irfaci_demo_2007_figures.py` 是兼容旧命名的 shim，虽然不是主实现，但测试和旧调用可能还依赖它们，建议保留。

## 建议上传的项目文档

这些文档能解释项目从哪里来、要解决什么问题、当前流程做到哪一步。

- `TIC-ACI-task-specification.md`
- `lwp_nd_albedo_plan.md`
- `material/任务方案.md`
- `material/G盘主动产品详细执行方案.md`
- `material/下一步改进计划_20260417.md`
- `material/documentation_corrections_20260419.md`
- `material/report_2007_ma_lut_completion.md`
- `material/report_2007_qc_filtered.md`
- `material/report_2007_tic_swrf_bias_demo.md`
- `material/report_2007_tic_swrf_bias_demo_zh.md`
- `material/final_result_figures_flow_and_explanation.md`
- `material/tic_swrf_bias_demo_figures_flow_and_explanation_zh.md`
- `material/report_2007_A-E_full_chain_super_detailed_plain_language.md`

如果 `newtask/` 目录在另一个工作副本里，建议也上传这些小体积 Markdown 文档：

- `newtask/require.md`
- `newtask/完整实施方案.md`
- `newtask/方案改进建议_基于最新调研.md`
- `newtask/chatgpt-deep-research-report.md`
- `newtask/gemini基于主动与被动卫星协同观测的上层薄冰云遮挡下液态云反演订正及全球推广研究报告.md`
- `newtask/perplexity请帮我系统调研一个云遥感订正问题。__研究背景：_我现在有 2007-2017 年 CloudSat.md`

## 可选上传

这些更像历史参考或旧代码，不是第一优先级。如果担心后续追溯需要，可以放到 `legacy/` 或 `docs/legacy/`。

- `material/CloudSatClassify_EndM.py`
- `material/Appear_rata_Count_COT.py`
- `material/Count_RightOrWrong_CiMLCs.py`
- `material/newtask.md`
- `material/newtask1.md`
- `material/newtask2.md`
- `material/task-require.md`
- `material/report_2007_A-E_full_chain_super_detailed.md`

## 不建议上传

这些文件体积大、可再生成，或属于本地原始/中间数据。建议放在本地硬盘、网盘、Zenodo、Figshare、OSF 或 GitHub Release，不要进普通 Git 仓库。

- `output/`：约 34 GB，中间结果和产品输出
- `ma/`：约 1 GB，批量 CSV
- `data/`：原始 MODIS HDF
- `material/*.hdf`
- `cot_cer_corr.zip`
- `paper/`：论文 PDF 和压缩包
- `tmp/`
- `scripts/__pycache__/`
- `tests/__pycache__/`
- `.claude/`
- `新建文件夹/`

## 推荐的 GitHub 仓库结构

```text
lwp-nd-albedo/
  README.md
  requirements.txt
  .gitignore
  GITHUB_UPLOAD_SELECTION.md
  scripts/
  tests/
  docs/
    task/
    reports/
    plans/
```

如果直接上传当前目录，至少先确认 `.gitignore` 已经生效，再执行 `git add`。重点是只让源码、测试和 Markdown 文档进仓库。
