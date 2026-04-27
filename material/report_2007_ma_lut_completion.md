# 2007 年 Ma LUT 矫正结果接入完成情况

更新日期 2026-04-18

## 1. 本轮目标

根据以下两类要求 先把 2007 年的 Ma LUT 矫正结果接入到当前项目链路中

- `material/task-require.md` 和 `material/任务方案.md` 中提出的核心任务
  - 需要 daily
  - 需要 1 degree
  - 需要 CALIPSO 采样对应区域
  - 需要后续可用于重算 `LWP / Nd / Albedo`
- `ma/简要说明.txt` 中说明的马老师正确查找表输出
  - 关键字段是 `COT_liq_corr`
  - 关键字段是 `CER_liq_corr`

## 2. 本轮新增实现

新增脚本

- `scripts/aggregate_ma_lut_daily_1deg.py`

脚本作用

1. 读取 `ma/2007/*.csv` 轨道级 LUT 结果
2. 按 `lat/lon` 映射到 MODIS 1° 网格
3. 聚合得到 daily 1° 的原始和矫正后低云 `COT/CER`
4. 用 `COT/CER` 重算
   - `LWP`
   - `Nd`
   - `Albedo`
5. 输出 daily NetCDF 和 summary CSV

## 3. 2007 年输出位置

### 3.1 daily 1° NetCDF

目录

- `output/ma_lut_daily_1deg/2007/`

文件名格式

- `MA_LUT_YYYYMMDD_daily_1deg.nc`

### 3.2 日汇总 CSV

- `output/ma_lut_daily_1deg/ma_lut_daily_1deg_summary_2007_2007.csv`

## 4. 2007 年完成结果

| 指标 | 数值 |
|---|---:|
| Ma 轨道 CSV 文件数 | 4,699 |
| 有 Ma 结果的日期数 | 353 |
| 生成的 daily 1° NetCDF 文件数 | 353 |
| Ma 原始总行数 | 2,432,113 |
| 有效矫正行数 | 2,366,985 |
| 矫正有效率 | 97.32% |

缺失日期共 12 天

- 20070116
- 20070318
- 20070319
- 20070320
- 20070413
- 20070414
- 20070415
- 20070425
- 20070712
- 20070914
- 20070915
- 20071016

## 5. 与现有 2007 场景链路的对应关系

本轮重点确认了 Ma 文件和现有主动产品链路的对应情况

| 对应对象 | profile 级匹配率 |
|---|---:|
| `Stage D case` | 93.02% |
| 严格 QC 后的 `ma_delivery` | 29.69% |

解释

- Ma 文件和 `Stage D case` 的对应关系很好 说明它本质上是 profile 级场景结果
- Ma 文件和严格 `ma_delivery` 的重合明显更低 说明它不能直接拿当前 strict delivery 当唯一骨架
- 因此 本轮采用的正确接入方式是
  - 以 `ma/*.csv` 为主输入
  - 直接聚合成 daily 1° corrected 产品
  - 不强行先并回 strict delivery

## 6. daily 1° 输出里包含的关键变量

### 6.1 计数变量

- `profile_count_total`
- `profile_count_corr`
- `orbit_count_total`
- `orbit_count_corr`
- `correction_valid_fraction`

### 6.2 原始与矫正后的低云变量

- `cot_ice_mean`
- `cot_liq_raw`
- `cer_liq_raw`
- `cot_liq_corr`
- `cer_liq_corr`
- `cot_liq_delta`
- `cer_liq_delta`

### 6.3 用原始和矫正值重算的三个核心量

- `lwp_raw`
- `lwp_corr`
- `lwp_delta`
- `nd_raw_fad1p0`
- `nd_raw_fad0p8`
- `nd_corr_fad1p0`
- `nd_corr_fad0p8`
- `nd_delta_fad1p0`
- `nd_delta_fad0p8`
- `albedo_raw`
- `albedo_corr`
- `albedo_delta`

## 7. 2007 年日尺度总体均值

下面这些数值是对 353 个有效日期的 daily mean 再做平均

| 指标 | 数值 |
|---|---:|
| `cot_liq_raw_mean_global` | 14.886594 |
| `cot_liq_corr_mean_global` | 13.590541 |
| `cer_liq_raw_mean_global` | 15.583352 |
| `cer_liq_corr_mean_global` | 15.273220 |
| `lwp_raw_mean_global` | 125.085166 |
| `lwp_corr_mean_global` | 113.347603 |
| `nd_raw_fad1p0_mean_global` | 80.863969 |
| `nd_corr_fad1p0_mean_global` | 81.360990 |
| `albedo_raw_mean_global` | 0.590530 |
| `albedo_corr_mean_global` | 0.589222 |

从 2007 年结果上看

- 矫正后低云 `COT` 整体变小
- 矫正后 `CER` 也略有变小
- 用 `COT/CER` 重算后 `LWP` 明显下降
- `Nd` 的变化方向与 `tau` 变小、`re` 变小的共同作用有关 因此整体变化较小但不为零
- `Albedo` 主要受 `tau` 控制 因此也有下降但幅度不大

## 8. 当前已经完成到哪一步

如果对照最初任务 2007 年已经完成的是

1. Ma 正确查找表结果已经接入
2. 已经生成 2007 年 daily 1° corrected 产品
3. 已经把矫正前后 `LWP / Nd / Albedo` 在 2007 年跑出来

还没有完成的是

1. 把 2008-2017 全部同样跑完
2. 基于这套 corrected 结果继续做月均 年均或时间序列聚合
3. 计算矫正前后的 IRFaci

## 9. 结论

从任务闭环角度看 2007 年已经不只是“拿到了 Ma 的查找表结果” 而是已经进入了可直接用于后续统计和 forcing 分析的阶段

更准确地说 当前 2007 年已经完成到

- Ma LUT 结果读取
- daily 1° corrected 重建
- 矫正前后 `LWP / Nd / Albedo` 计算

因此 下一步最自然的推进方向就是

1. 按同一脚本批量跑 2008-2017
2. 对 corrected daily 产品做月均 年均聚合
3. 接上后续 IRFaci 分析
