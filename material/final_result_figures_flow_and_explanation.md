# 最终结果图的数据来源、作图流程与图意说明

更新日期：2026-04-19

## 1. 这份文档的范围

这份文档只讲“最终结果图”，不讲 Stage A-E 的过程诊断图。

这里的最终结果图分成两组：

1. `output/figures/` 下的标准统计结果图
   - `fig01_data_completeness.png`
   - `fig02_daily_example_maps_20070101.png`
   - `fig03_monthly_example_maps_200701.png`
   - `fig04_annual_example_maps_2007.png`
   - `fig05_annual_global_timeseries.png`
   - `fig06_liquid_vs_1l_comparison.png`
   - `fig07_fad_sensitivity.png`
2. `output/tic_swrf_bias_demo_figures/2007/` 下的 TIC shortwave bias demo 结果图
   - `tic_swrf_bias_demo_2007_figure1_sampling_qc_overview.png`
   - `tic_swrf_bias_demo_2007_figure2_annual_bias_maps.png`
   - `tic_swrf_bias_demo_2007_figure3_context_delta_maps.png`
   - `tic_swrf_bias_demo_2007_figure4_daily_timeseries.png`
   - `tic_swrf_bias_demo_2007_figure5_relationships.png`

对应脚本分别是：

- `scripts/plot_myd08_d3_key_figures.py`
- `scripts/plot_tic_swrf_bias_2007_figures.py`

---

## 2. 最终结果图总流程图

```mermaid
flowchart TD
    A["原始 MYD08_D3 HDF<br/>H:\\MYD\\YYYY\\MYD08_D3.A*.hdf"] --> B["process_myd08_d3_l3.py<br/>生成 daily derived.nc"]
    B --> C["output/myd08_d3_derived/YYYY/*.nc"]
    C --> D["monthly / annual aggregation"]
    D --> E["output/myd08_d3_aggregated/"]
    E --> F["annual_global_means_2007_2017.csv"]
    C --> G["plot_myd08_d3_key_figures.py"]
    E --> G
    F --> G
    G --> H["output/figures/<br/>fig01 - fig07"]

    I["Stage E 严格交付表<br/>ma_delivery_YYYYMMDD.csv"] --> J["外部 Ma LUT 矫正"]
    J --> K["ma/2007/*.csv"]
    K --> L["aggregate_ma_lut_daily_1deg.py<br/>生成 corrected daily 1° 场"]
    L --> M["output/ma_lut_daily_1deg/2007/*.nc"]
    M --> N["compute_tic_swrf_bias.py"]
    A --> N
    N --> O["summary CSV + annual NC + QA CSV"]
    O --> P["plot_tic_swrf_bias_2007_figures.py"]
    P --> Q["output/tic_swrf_bias_demo_figures/2007/<br/>figure1 - figure5"]
```

这张总流程图表达的是两条最终结果图链：

- 左边：`MYD08_D3 -> derived daily -> monthly/annual/global summary -> fig01-fig07`
- 右边：`Stage E -> Ma LUT -> corrected daily -> TIC shortwave bias demo -> figure1-figure5`

---

## 3. 两组最终结果图的独立流程

### 3.1 标准统计结果图流程

```mermaid
flowchart LR
    A["原始 HDF"] --> B["daily derived.nc"]
    B --> C["月均 / 年均 NetCDF"]
    C --> D["annual_global_means_2007_2017.csv"]
    B --> E["fig02"]
    C --> F["fig03 / fig04"]
    D --> G["fig05 / fig06 / fig07"]
    A --> H["fig01 输入文件计数"]
    B --> H["fig01 输出文件计数"]
```

### 3.2 TIC shortwave bias demo 结果图流程

```mermaid
flowchart LR
    A["Ma LUT 轨道级 CSV<br/>ma/2007/*.csv"] --> B["Stage F<br/>MA_LUT_YYYYMMDD_daily_1deg.nc"]
    C["MYD08_D3 daily HDF"] --> D["Stage G<br/>TIC_SWRF_bias_demo daily"]
    B --> D
    D --> E["summary CSV"]
    D --> F["annual mean NC"]
    B --> G["QA CSV<br/>tau -> albedo 一致性"]
    E --> H["figure1 / figure4 / figure5"]
    F --> I["figure1 / figure2 / figure3"]
    G --> J["figure5 的解释和汇报 QA"]
```

---

## 4. 标准统计结果图：数据来源、画法和图意

这组图全部由 `scripts/plot_myd08_d3_key_figures.py` 生成。

### 4.1 `fig01_data_completeness.png`

- 输出位置：`output/figures/fig01_data_completeness.png`
- 生成函数：`plot_completeness`
- 直接数据来源：
  - `H:\MYD\2007-2017\MYD08_D3.A*.hdf`
  - `output/myd08_d3_derived/YYYY/*_derived.nc`
- 具体画法：
  - 对每一年分别统计原始 HDF 文件数
  - 再统计该年 daily derived NetCDF 文件数
  - 用双柱状图并排画出来
- 这张图在讲什么：
  - 它不是物理结果图，而是完整性总览图
  - 主要回答“输入数据齐不齐”“上游 daily 派生有没有成功跑完”
- 结果说明：
  - 2007-2017 年输入 HDF 数与输出 derived daily 文件数逐年完全一致，平年都是 365 对 365，2008/2012/2016 三个闰年都是 366 对 366。
  - 这说明标准 MYD08_D3 日尺度派生链条没有系统性漏天，后面多年的均值图和趋势图可以优先按真实物理变化理解，而不是先怀疑文件缺测。

### 4.2 `fig02_daily_example_maps_20070101.png`

- 输出位置：`output/figures/fig02_daily_example_maps_20070101.png`
- 生成函数：`plot_daily_maps`
- 直接数据来源：
  - `output/myd08_d3_derived/2007/MYD08_D3.A2007001.061.2018037033939_derived.nc`
- 读取变量：
  - `lwp_liquid`
  - `nd_liquid_fad1p0`
  - `albedo_liquid`
  - `qc_valid_liquid`
- 具体画法：
  - 用 `lat` / `lon` 网格做 `pcolormesh`
  - 四个变量画成 2×2 子图
  - 每幅图使用固定色标范围，便于和月均、年均图对比
- 这张图在讲什么：
  - 它展示“某一天的全球 daily 派生场长什么样”
  - 同时让人一眼看到 QC 掩膜覆盖了哪些区域
- 结果说明：
  - 2007-01-01 这一天已经能看到很典型的海洋云带结构：LWP 在北太平洋、北大西洋和南大洋风暴轨道最强，albedo 与这些高云水区基本同相。
  - Nd 的空间分布比 LWP 更碎、更受检索条件影响，说明单日尺度上它对采样和反演噪声更敏感；QC 有效区则主要落在有稳定液态云检索的海洋区域。

### 4.3 `fig03_monthly_example_maps_200701.png`

- 输出位置：`output/figures/fig03_monthly_example_maps_200701.png`
- 生成函数：`plot_monthly_maps`
- 直接数据来源：
  - `output/myd08_d3_aggregated/monthly/2007/MYD08_D3_derived_200701_monthly.nc`
- 读取变量：
  - `lwp_liquid`
  - `nd_liquid_fad1p0`
  - `albedo_liquid`
  - `qc_valid_liquid_fraction`
- 具体画法：
  - 同样是 2×2 地图排版
  - 但这里画的是月均值和月度 QC 有效比例
- 这张图在讲什么：
  - 它回答“把 daily 场聚合到月尺度后，空间分布是否仍然合理”
  - 对老师来说，这张图通常比单日图更稳，更适合讨论气候态背景
- 结果说明：
  - 月平均以后，日尺度的斑驳噪声和轨道感明显被压低，副热带层积云区、中高纬风暴轨道和大陆下游高 Nd 带都更清楚了。
  - QC valid fraction 在热带和副热带海洋较高，在撒哈拉、青藏高原和高纬冬季区明显偏低，说明到了月尺度以后，这套产品已经能稳定给出合理的背景气候态。

### 4.4 `fig04_annual_example_maps_2007.png`

- 输出位置：`output/figures/fig04_annual_example_maps_2007.png`
- 生成函数：`plot_annual_maps`
- 直接数据来源：
  - `output/myd08_d3_aggregated/annual/2007/MYD08_D3_derived_2007_annual.nc`
- 读取变量：
  - `lwp_liquid`
  - `nd_liquid_fad1p0`
  - `albedo_liquid`
  - `qc_valid_liquid_fraction`
- 具体画法：
  - 延续月均图的 2×2 布局
  - 只是把月均文件换成 2007 年年均文件
- 这张图在讲什么：
  - 它是 2007 年标准液态云背景态的年平均地图
  - 适合放在汇报里作为“项目原始 daily 派生产品的基线结果”
- 结果说明：
  - 2007 年的全球年平均基线是：LWP = 131.32 g m^-2、Nd = 79.38 cm^-3、albedo = 0.547、QC 有效率 = 0.477。
  - 空间上，高 LWP 和高 albedo 主要落在中高纬风暴轨道与海洋层云区，Nd 在高纬和大陆外流区更高；这张图很适合作为后面 TIC demo 的背景参照。

### 4.5 `fig05_annual_global_timeseries.png`

- 输出位置：`output/figures/fig05_annual_global_timeseries.png`
- 生成函数：`plot_annual_global_timeseries`
- 直接数据来源：
  - `output/myd08_d3_aggregated/annual_global_means_2007_2017.csv`
- 读取统计量：
  - `lwp_liquid_global_mean`
  - `nd_liquid_fad1p0_global_mean`
  - `albedo_liquid_global_mean`
  - `qc_valid_liquid_fraction_global_mean`
- 具体画法：
  - 做 2×2 时间序列图
  - 每个变量一幅图
  - 折线之外，还叠加一条线性拟合趋势线
- 这张图在讲什么：
  - 它回答“2007-2017 年全球年平均是否存在稳定趋势”
  - 同时也能看出 QC 有效率是否随年份明显漂移
- 结果说明：
  - 2007-2017 年间，LWP 只有很弱的下降趋势，而且年际起伏比趋势本身更显著；Nd 的下降更清楚，从 79.38 cm^-3 降到 77.22 cm^-3。
  - albedo 也有轻微下降，而 QC 有效率基本稳定在 0.47 左右，所以这套标准产品里最稳的长期信号是 Nd 缓慢下降，而不是 LWP 的单调变化。

### 4.6 `fig06_liquid_vs_1l_comparison.png`

- 输出位置：`output/figures/fig06_liquid_vs_1l_comparison.png`
- 生成函数：`plot_liquid_vs_1l`
- 直接数据来源：
  - `output/myd08_d3_aggregated/annual_global_means_2007_2017.csv`
- 读取统计量：
  - `lwp_liquid_global_mean` vs `lwp_1l_global_mean`
  - `nd_liquid_fad1p0_global_mean` vs `nd_1l_fad1p0_global_mean`
  - `albedo_liquid_global_mean` vs `albedo_1l_global_mean`
  - `qc_valid_liquid_fraction_global_mean` vs `qc_valid_1l_fraction_global_mean`
- 具体画法：
  - 2×2 折线对比图
  - 每个变量都把 `liquid` 和 `1L` 两条线同时画出来
- 这张图在讲什么：
  - 它专门用来回答“标准液态云产品”和“单层液态云产品”到底差多少
  - 这张图对理解后面为什么 Stage E / Stage G 更偏向 `1L` 口径很重要
- 结果说明：
  - `1L` 和 `standard liquid` 的年际位相很一致，但 `1L` 的绝对量值系统性更低；11 年平均下来，standard liquid 比 `1L` 高约 11.09 g m^-2 的 LWP、0.47 cm^-3 的 Nd、0.015 的 albedo 和 0.032 的 QC fraction。
  - 这说明 `1L` 更像是在 standard liquid 里进一步挑出更严格、覆盖更小的一部分样本，所以后面 Stage F/G 改用 `1L` 口径时，不能把绝对值直接和 standard liquid 混读。

### 4.7 `fig07_fad_sensitivity.png`

- 输出位置：`output/figures/fig07_fad_sensitivity.png`
- 生成函数：`plot_fad_sensitivity`
- 直接数据来源：
  - `output/myd08_d3_aggregated/annual_global_means_2007_2017.csv`
- 读取统计量：
  - `nd_liquid_fad1p0_global_mean`
  - `nd_liquid_fad0p8_global_mean`
- 具体画法：
  - 左图：直接画 `f_ad = 1.0` 和 `f_ad = 0.8` 的 Nd 时间序列
  - 右图：画两者比值 `Nd(0.8) / Nd(1.0)`
  - 再叠加一条 `sqrt(0.8)` 参考线
- 这张图在讲什么：
  - 它不是讲空间分布，而是讲参数敏感性
  - 用来检查 Nd 对次绝热系数设定是否符合理论预期
- 结果说明：
  - 把 `f_ad` 从 1.0 改到 0.8 之后，Nd 整体按比例下移，但 11 年的年际变化形状几乎不变。
  - `Nd(f_ad=0.8) / Nd(f_ad=1.0)` 的平均比值是 0.894576，非常接近理论参考线 `sqrt(0.8)=0.894427`，说明 Nd 派生公式对 `f_ad` 的敏感性是稳定且符合预期的。

---

## 5. TIC shortwave bias demo 结果图：数据来源、画法和图意

这组图全部由 `scripts/plot_tic_swrf_bias_2007_figures.py` 生成。

### 5.1 `tic_swrf_bias_demo_2007_figure1_sampling_qc_overview.png`

- 输出位置：
  - `output/tic_swrf_bias_demo_figures/2007/tic_swrf_bias_demo_2007_figure1_sampling_qc_overview.png`
- 生成函数：`plot_sampling_overview`
- 单图流程图：

```mermaid
flowchart TD
    A["原始主动产品<br/>CLDCLASS / CWC-RO / FLXHR"] --> B["Stage A<br/>按 orbit_key 配对主动文件<br/>active_product_index"]
    B --> C["Stage B<br/>用 CLDCLASS 经纬度生成<br/>daily sampled_mask"]
    D["原始 MYD08_D3 HDF"] --> E["process_myd08_d3_l3.py<br/>生成 global daily derived.nc"]
    C --> F["Stage C<br/>把 global derived.nc 裁成<br/>CALIPSO sampled subset"]
    E --> F
    B --> G["Stage D<br/>按 CLDCLASS 层结构识别<br/>单层 TIC + 单层 LC cases"]
    G --> H["TIC_LC_cases_YYYYMMDD.csv"]
    F --> I["Stage E<br/>extract_tic_lc_cot_cer.py"]
    H --> I
    A --> I
    D --> I
    I --> J["ma_delivery_YYYYMMDD.csv<br/>严格 qc_passed 交付表"]
    J --> K["外部 Ma LUT 矫正<br/>返回 ma/2007/*.csv"]
    K --> L["Stage F<br/>aggregate_ma_lut_daily_1deg.py"]
    L --> M["按 lat/lon 映射到 1° 格点<br/>聚合 raw/corr COT/CER"]
    M --> N["重算 LWP / Nd / albedo<br/>写 MA_LUT_YYYYMMDD_daily_1deg.nc"]
    D --> O["Stage G<br/>读取当日 MYD08_D3 HDF"]
    N --> O
    O --> P["提取 Solar_Zenith_Mean<br/>和 Cloud_Retrieval_Fraction_1L_Liquid"]
    P --> Q["计算 SW_incoming_TOA<br/>构造 sampled / corr_valid / bias_valid mask"]
    Q --> R["计算 tic_swrf_bias_raw / corr / delta<br/>写 daily demo nc"]
    R --> S["追加 daily summary row<br/>grid_count_sampled / corr_valid / bias_valid"]
    R --> T["累计 annual sampled_day_count /<br/>corr_valid_day_count / bias_valid_day_count"]
    S --> U["tic_swrf_bias_demo_summary_2007_2007.csv"]
    T --> V["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    U --> W["plot_sampling_overview<br/>读 daily count 时间序列和 coverage ratio"]
    V --> W
    W --> X["从 annual nc 画 3 张 day-count 地图<br/>+ 1 张 zonal mean 曲线"]
    X --> Y["figure1_sampling_qc_overview.png"]
```

- 直接数据来源：
  - `output/tic_swrf_bias_demo/TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
  - `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
- annual nc 读取变量：
  - `sampled_day_count`
  - `corr_valid_day_count`
  - `tic_swrf_bias_valid_day_count`
- summary csv 读取变量：
  - `grid_count_sampled`
  - `grid_count_corr_valid`
  - `grid_count_tic_swrf_bias_valid`
  - `date`
- 具体画法：
  - 上排三张地图：分别画 annual sampled、corr-valid、bias-valid day count
  - 左下：画 daily sampled / corr-valid / bias-valid grid count 时间序列
  - 中下：画 `corr/sample`、`bias/sample`、`bias/corr` 三条 coverage ratio 曲线
  - 右下：画三条 annual zonal mean day count 曲线
- 这张图在讲什么：
  - 这是最关键的样本域说明图
  - 它不是讲最终物理量，而是讲“哪些格点真正参与了 bias demo”
  - 汇报时用它来防止老师把 sampled-grid 结果误读成全球 low-cloud 结果
- 结果说明：
  - 2007 年平均每天有 372.7 个 sampled 格点、359.5 个 corr-valid 格点、359.1 个 bias-valid 格点；`corr/sample` 平均为 96.4%，`bias/sample` 为 96.3%，`bias/corr` 为 99.9%。
  - 这说明新增的 bias mask 并没有再大量删格点，真正限制样本的主要还是 sampled 域本身；同时有效样本明显集中在热带和副热带海洋带，所以这套 demo 不能被读成“全球低云平均”。

### 5.2 `tic_swrf_bias_demo_2007_figure2_annual_bias_maps.png`

- 输出位置：
  - `output/tic_swrf_bias_demo_figures/2007/tic_swrf_bias_demo_2007_figure2_annual_bias_maps.png`
- 生成函数：`plot_annual_bias_maps`
- 单图流程图：

```mermaid
flowchart TD
    A["原始主动产品<br/>CLDCLASS / CWC-RO / FLXHR"] --> B["Stage A-E<br/>完成 paired active catalog、sampled subset、TIC-LC cases、严格 ma_delivery"]
    C["原始 MYD08_D3 HDF"] --> B
    B --> D["外部 Ma LUT 矫正<br/>ma/2007/*.csv"]
    D --> E["Stage F<br/>聚合 1° raw/corr COT/CER"]
    E --> F["重算 LWP / Nd / albedo<br/>写 MA_LUT daily nc"]
    C --> G["Stage G<br/>读取当日 MYD08_D3 HDF"]
    F --> G
    G --> H["读取 Solar_Zenith_Mean +<br/>Cloud_Retrieval_Fraction_1L_Liquid"]
    H --> I["逐日计算 sw_incoming_toa、<br/>tic_swrf_bias_raw/corr/delta"]
    I --> J["逐日写 TIC_SWRF_bias_demo daily nc"]
    J --> K["全年聚合 annual mean<br/>raw / corr / delta / cloud fraction / sw / valid_day_count"]
    K --> L["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    L --> M["plot_annual_bias_maps"]
    M --> N["读取 raw/corr/delta + low_cloud_fraction_1l +<br/>sw_incoming_toa + bias_valid_day_count"]
    N --> O["raw/corr 共用色标<br/>delta 用 0 中心发散色标"]
    O --> P["figure2_annual_bias_maps.png"]
```

- 直接数据来源：
  - `output/tic_swrf_bias_demo/TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
- 读取变量：
  - `tic_swrf_bias_raw`
  - `tic_swrf_bias_corr`
  - `tic_swrf_bias_delta`
  - `low_cloud_fraction_1l`
  - `sw_incoming_toa`
  - `tic_swrf_bias_valid_day_count`
- 具体画法：
  - 共 6 张地图
  - 上排是 raw、corr、delta
  - 下排补充低云检索覆盖代理、入射短波、valid day count
  - raw/corr 共用一套色标，delta 用以 0 为中心的双向色标
- 这张图在讲什么：
  - 它是 Stage G 的核心年平均结果图
  - 前三张给出示意量本身，后三张解释这些空间分布为什么会长成那样
- 结果说明：
  - raw 和 corrected 两套年平均 bias 地图都保留了明显的条带化 sampled 结构，说明结果严格受 CALIPSO 采样域约束，而不是完整的全球 1° 场。
  - `delta = corrected - raw` 地图几乎通篇为负，这和 summary 里 353/353 天日平均 delta 都为负是相互一致的；更强的 bias 幅度主要出现在低纬高短波入射、同时又有一定 `1L` 检索覆盖的海洋带。

### 5.3 `tic_swrf_bias_demo_2007_figure3_context_delta_maps.png`

- 输出位置：
  - `output/tic_swrf_bias_demo_figures/2007/tic_swrf_bias_demo_2007_figure3_context_delta_maps.png`
- 生成函数：`plot_context_delta_maps`
- 单图流程图：

```mermaid
flowchart TD
    A["原始主动产品 + 原始 MYD08_D3 HDF"] --> B["Stage A-E<br/>生成可供 Ma LUT 矫正的严格 delivery"]
    B --> C["外部 Ma LUT 矫正<br/>ma/2007/*.csv"]
    C --> D["Stage F<br/>聚合到 1° 网格"]
    D --> E["Stage F 重算<br/>albedo_raw/corr、lwp_raw/corr、nd_raw/corr"]
    E --> F["MA_LUT_YYYYMMDD_daily_1deg.nc"]
    F --> G["Stage G<br/>叠加 Solar_Zenith_Mean 和 1L retrieval fraction"]
    G --> H["逐日计算 tic_swrf_bias_raw/corr/delta"]
    H --> I["全年聚合 annual mean nc"]
    I --> J["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    J --> K["plot_context_delta_maps"]
    K --> L["从 annual nc 现场构造<br/>albedo_delta、lwp_delta、nd_delta、bias_delta"]
    L --> M["四幅 delta map 共用 0 中心发散色标逻辑"]
    M --> N["figure3_context_delta_maps.png"]
```

- 直接数据来源：
  - `output/tic_swrf_bias_demo/TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
- 读取变量并现场构造差值：
  - `albedo_corr - albedo_raw`
  - `lwp_corr - lwp_raw`
  - `nd_corr_fad1p0 - nd_raw_fad1p0`
  - `tic_swrf_bias_delta`
- 具体画法：
  - 4 张 delta 地图并排
  - 所有差值图都用以 0 为中心的发散色标
- 这张图在讲什么：
  - 它回答“bias delta 到底和哪些背景量变化一起出现”
  - 是把 Stage F 的 corrected 背景场和 Stage G 的最终示意量接起来的一张桥接图
- 结果说明：
  - 在 bias-demo 子集上，全年平均 `albedo_corr - albedo_raw = +0.0079`，`Nd_corr - Nd_raw = +6.15 cm^-3`，而 `LWP_corr - LWP_raw` 只有 `+0.38 g m^-2`，说明校正后的主要信号是云更亮、Nd 更大，而不是 LWP 大幅抬升。
  - 空间上 LWP delta 仍然是正负并存，但 bias delta 基本以负值为主，说明这套 demo 里更稳定的驱动量是 albedo 侧的变化；配套 QA 也表明 `tau -> albedo` 一致性很好，全年 raw/corr 的平均绝对差分别只有 `2.6e-6` 和 `6.6e-5`。

### 5.4 `tic_swrf_bias_demo_2007_figure4_daily_timeseries.png`

- 输出位置：
  - `output/tic_swrf_bias_demo_figures/2007/tic_swrf_bias_demo_2007_figure4_daily_timeseries.png`
- 生成函数：`plot_daily_timeseries`
- 单图流程图：

```mermaid
flowchart TD
    A["原始主动产品 + 原始 MYD08_D3 HDF"] --> B["Stage A-E<br/>生成严格 ma_delivery"]
    B --> C["外部 Ma LUT 矫正<br/>ma/2007/*.csv"]
    C --> D["Stage F<br/>聚合 daily 1° raw/corr COT/CER"]
    D --> E["重算 LWP / Nd / albedo<br/>写 MA_LUT daily nc"]
    A --> F["Stage G<br/>compute_tic_swrf_bias.py"]
    E --> F
    F --> G["逐日读取 albedo_raw/corr +<br/>Solar_Zenith_Mean + 1L retrieval fraction"]
    G --> H["逐日计算 raw/corr/delta bias<br/>并对有效 sampled 子集做 global summary"]
    H --> I["tic_swrf_bias_demo_summary_2007_2007.csv"]
    I --> J["plot_daily_timeseries"]
    J --> K["按 date 组织 6 组 daily 序列：<br/>bias、delta、albedo、LWP、Nd、low_cloud_fraction+SW"]
    K --> L["figure4_daily_timeseries.png"]
```

- 直接数据来源：
  - `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
- 读取变量：
  - `tic_swrf_bias_raw_mean_global`
  - `tic_swrf_bias_corr_mean_global`
  - `tic_swrf_bias_delta_mean_global`
  - `albedo_raw/corr`
  - `lwp_raw/corr`
  - `nd_raw_fad1p0/corr`
  - `low_cloud_fraction_1l_mean_global`
  - `sw_incoming_toa_mean_global`
- 具体画法：
  - 共 6 幅时间序列图
  - 依次画 bias raw/corr、bias delta、albedo raw/corr、LWP raw/corr、Nd raw/corr
  - 最后一幅用双 y 轴同时画低云检索覆盖代理和入射短波
- 这张图在讲什么：
  - 它把全年演变过程完整摊开
  - 如果年平均图回答“哪里变了”，这张图就在回答“什么时候变了”
- 结果说明：
  - 全年日序列里，corrected bias 基本全年都比 raw 更负，`delta` 的日平均均值为 `-1.79 W m^-2`，范围约为 `-0.81` 到 `-4.41 W m^-2`。
  - `albedo` 和 `Nd` 的 corrected 曲线几乎全年都压在 raw 之上，而 `LWP` 的 raw/corr 差别很小；同时入射短波在夏季增大、低云检索覆盖在年内起伏，说明 bias seasonality 是 sampling、SW 和 retrieval coverage 共同调制的。

### 5.5 `tic_swrf_bias_demo_2007_figure5_relationships.png`

- 输出位置：
  - `output/tic_swrf_bias_demo_figures/2007/tic_swrf_bias_demo_2007_figure5_relationships.png`
- 生成函数：`plot_relationships`
- 单图流程图：

```mermaid
flowchart TD
    A["原始主动产品 + 原始 MYD08_D3 HDF"] --> B["Stage A-E<br/>生成严格 ma_delivery"]
    B --> C["外部 Ma LUT 矫正<br/>ma/2007/*.csv"]
    C --> D["Stage F<br/>聚合 daily 1° raw/corr COT/CER"]
    D --> E["重算 raw/corr 的 LWP / Nd / albedo<br/>写 MA_LUT daily nc"]
    A --> F["Stage G<br/>compute_tic_swrf_bias.py"]
    E --> F
    F --> G["逐日计算 bias raw/corr/delta"]
    G --> H["tic_swrf_bias_demo_summary_2007_2007.csv"]
    E --> I["audit_ma_lut_monotonicity.py<br/>对 MA_LUT daily 做 tau -> albedo QA"]
    G --> I
    I --> J["ma_lut_albedo_consistency_qa_2007_2007.csv<br/>用于解释，不直接作图"]
    H --> K["plot_relationships"]
    K --> L["现场构造 albedo_delta、lwp_delta、nd_delta"]
    L --> M["画 3 张散点图：<br/>delta albedo/LWP/Nd vs delta bias"]
    L --> N["画 1 张 delta bias 直方图"]
    M --> O["figure5_relationships.png"]
    N --> O
```

- 直接数据来源：
  - `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
- 读取变量并现场构造：
  - `albedo_delta`
  - `lwp_delta`
  - `nd_delta`
  - `tic_swrf_bias_delta_mean_global`
- 具体画法：
  - 左上：`delta albedo` vs `delta bias` 散点图
  - 右上：`delta LWP` vs `delta bias` 散点图
  - 左下：`delta Nd` vs `delta bias` 散点图
  - 右下：`delta bias` 的日值分布直方图
  - 每张散点图都叠加线性拟合，并写出样本数和相关系数
- 这张图在讲什么：
  - 它不是给空间格局，而是给变量关系
  - 适合回答“bias delta 更像是被 albedo 驱动，还是被 LWP / Nd 驱动”
- 结果说明：
  - 散点关系里，`delta bias` 与 `delta albedo` 的相关最强 (`r = -0.511`)，与 `delta LWP` 次之 (`r = -0.485`)，而与 `delta Nd` 只有较弱正相关 (`r = 0.315`)。
  - 直方图主峰集中在 `-1.5` 到 `-2.0 W m^-2`，而且 353 天里没有一天是正值，所以 2007 这套 sampled demo 的日尺度结论非常一致：校正后得到的 TIC shortwave bias 基本都是更负。

---

## 6. 每张图在汇报中的推荐定位

如果只挑最值得讲的几张，我建议这样用：

- `fig04_annual_example_maps_2007.png`
  - 作为“项目原始标准产品基线图”
- `fig06_liquid_vs_1l_comparison.png`
  - 作为“为什么后续更看重 1L 口径”的过渡图
- `tic_swrf_bias_demo_2007_figure1_sampling_qc_overview.png`
  - 作为“样本域解释图”
- `tic_swrf_bias_demo_2007_figure2_annual_bias_maps.png`
  - 作为“最终示意量主图”
- `tic_swrf_bias_demo_2007_figure4_daily_timeseries.png`
  - 作为“全年时间变化图”
- `tic_swrf_bias_demo_2007_figure5_relationships.png`
  - 作为“机理与关系图”

如果老师只给很短时间：

1. 先放 figure1 说明 sampled 域
2. 再放 figure2 讲空间分布
3. 最后放 figure5 讲 delta 跟 albedo/LWP/Nd 的关系

---

## 7. 一句话总结

这套最终结果图本质上有两条线：

- 一条线是 `MYD08_D3 -> derived / aggregated -> fig01-fig07`，负责给出标准背景场和多年统计结果
- 另一条线是 `Stage E -> Ma LUT -> corrected daily -> TIC shortwave bias demo -> figure1-figure5`，负责给出 sampled-grid corrected 背景场、示意量和 QA 解释

所以在汇报时，最稳妥的讲法不是把所有图当成同一种“最终结果”，而是明确区分：

- 哪些图是在讲**标准背景态**
- 哪些图是在讲**LUT corrected 结果**
- 哪些图是在讲**sampled-grid 的 TIC shortwave bias demo**
