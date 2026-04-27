# 2007 `tic_swrf_bias_demo_figures` 图组来路说明

## 1 这组图是什么

`output/tic_swrf_bias_demo_figures/2007` 下面这 5 张图  
是 2007 年 **TIC shortwave bias demo** 的整套结果图

它们全部由下面这个脚本生成

- `scripts/plot_tic_swrf_bias_2007_figures.py`

这个脚本不直接读取最原始的卫星文件来画图  
而是读取两类已经整理好的 Stage G 输出

- 日汇总表  
  - `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
- 年平均 NetCDF  
  - `output/tic_swrf_bias_demo/TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`

再往前追的话  
这两类文件又是由 `compute_tic_swrf_bias.py` 从 Stage F 的 `MA_LUT_YYYYMMDD_daily_1deg.nc` 和原始 `MYD08_D3 HDF` 一起算出来的

---

## 2 这组图共同的总流程

```mermaid
flowchart TD
    A["原始主动产品<br/>CLDCLASS CWC-RO FLXHR"] --> B["Stage A-E<br/>配对主动文件 生成 sampled subset<br/>识别 TIC-LC case 形成严格 ma_delivery"]
    C["原始 MODIS MYD08_D3 HDF"] --> D["process_myd08_d3_l3.py<br/>生成 MODIS 日尺度 1° derived 场"]
    D --> B
    B --> E["外部 Ma LUT 矫正<br/>输出 ma/2007/*.csv"]
    E --> F["Stage F<br/>聚合到日尺度 1° 网格"]
    F --> G["生成 MA_LUT_YYYYMMDD_daily_1deg.nc<br/>含 raw corr COT CER LWP Nd albedo"]
    C --> H["Stage G<br/>compute_tic_swrf_bias.py"]
    G --> H
    H --> I["读取 Solar_Zenith_Mean 和<br/>Cloud_Retrieval_Fraction_1L_Liquid"]
    I --> J["计算 sw_incoming_toa"]
    J --> K["计算 tic_swrf_bias_raw corr delta"]
    K --> L["逐日写 daily demo nc"]
    K --> M["逐日写 summary csv"]
    L --> N["全年聚合 annual mean nc"]
    M --> O["tic_swrf_bias_demo_summary_2007_2007.csv"]
    N --> P["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    O --> Q["plot_tic_swrf_bias_2007_figures.py"]
    P --> Q
    Q --> R["输出 figure1 到 figure5"]
```

---

## 3 图目录

- `tic_swrf_bias_demo_2007_figure1_sampling_qc_overview.png`
- `tic_swrf_bias_demo_2007_figure2_annual_bias_maps.png`
- `tic_swrf_bias_demo_2007_figure3_context_delta_maps.png`
- `tic_swrf_bias_demo_2007_figure4_daily_timeseries.png`
- `tic_swrf_bias_demo_2007_figure5_relationships.png`

---

## 4 图 1 `tic_swrf_bias_demo_2007_figure1_sampling_qc_overview.png`

![图1 样本域与有效格点总览](../output/tic_swrf_bias_demo_figures/2007/tic_swrf_bias_demo_2007_figure1_sampling_qc_overview.png)

### 4.1 这张图在干什么

这张图先不讲最后 bias 有多大  
它先讲 **哪些格点真正参与了 demo**

也就是

- 哪些格点被 sampled 到了
- 哪些格点有 corr-valid 数据
- 哪些格点最后能算 bias
- 这些有效格点在全年怎么分布 怎么变化

这是整组图里最重要的“边界条件说明图”

### 4.2 它直接用了哪些数据

- `output/tic_swrf_bias_demo/TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
  - `sampled_day_count`
  - `corr_valid_day_count`
  - `tic_swrf_bias_valid_day_count`
- `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
  - `date`
  - `grid_count_sampled`
  - `grid_count_corr_valid`
  - `grid_count_tic_swrf_bias_valid`

### 4.3 详细流程图

```mermaid
flowchart TD
    A["原始主动产品"] --> B["Stage A-E<br/>形成 sampled subset 和严格 ma_delivery"]
    C["原始 MYD08_D3 HDF"] --> B
    B --> D["外部 Ma LUT 矫正"]
    D --> E["Stage F 聚合到 1°<br/>生成 MA_LUT daily nc"]
    C --> F["Stage G compute_tic_swrf_bias.py"]
    E --> F
    F --> G["构造 sampled_mask corr_valid_mask bias_valid_mask"]
    G --> H["逐日写 daily summary row<br/>grid_count_sampled corr_valid bias_valid"]
    G --> I["全年累计 sampled_day_count corr_valid_day_count bias_valid_day_count"]
    H --> J["tic_swrf_bias_demo_summary_2007_2007.csv"]
    I --> K["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    J --> L["plot_sampling_overview<br/>读日序列和 coverage ratio"]
    K --> L
    L --> M["上排画 3 张 day count 地图<br/>左下画 daily grid count<br/>中下画 coverage ratio<br/>右下画纬向平均"]
    M --> N["tic_swrf_bias_demo_2007_figure1_sampling_qc_overview.png"]
```

### 4.4 最后是怎么画出来的

这张图一共 6 个子图

- 上排 3 张地图
  - annual sampled day count
  - annual corr-valid day count
  - annual bias-valid day count
- 左下
  - daily sampled corr-valid bias-valid 格点数时间序列
- 中下
  - `corr/sample`
  - `bias/sample`
  - `bias/corr`
  这 3 条覆盖比例曲线
- 右下
  - annual zonal mean day count 曲线

### 4.5 这张图怎么解释

最白的话就是

**后面所有图都不是在全球随便每个格点上算的  
而是在 sampled 域里算的**

所以如果图上看起来有条带 有空缺  
那不是画坏了  
而是样本域本来就不满铺全球

### 4.6 每个子图的大白话解释

- 上左 `Annual sampled day count`
  - 这张图就是在说 哪些地方这一年里真的被轨道采到过  
  - 颜色越深 说明这一年被采到的天数越多  
  - 如果有大片空白 不是没云 而是根本没被这套样本体系覆盖到
- 上中 `Annual corr-valid day count`
  - 这张图是在 sampled 的基础上再问一句 这些地方里有多少天还能做 LUT 校正  
  - 如果这里比上左淡很多 就说明很多天虽然采到了 但校正条件不够
- 上右 `Annual bias-valid day count`
  - 这张图是在说 最后真正能算出 bias 的有效天数有多少  
  - 它最接近“后面结果图到底用了多少真样本”
- 左下 `Daily sampled and valid grids`
  - 这条时间序列是在看 每一天到底有多少格点进了样本池  
  - 三条线靠得近 说明 sampled 之后并没有再损失太多格点
- 中下 `Daily corr-valid vs bias-valid coverage`
  - 这张图更像体检报告  
  - 它在看 sampled 之后 有多少比例还能继续走到 corr-valid 和 bias-valid  
  - 如果比例常年很高 就说明后面的筛选没有把样本砍得很厉害
- 右下 `Annual zonal mean day counts`
  - 这张图把经度方向都压扁了 只看不同纬度平均有多少样本天  
  - 它最适合一眼看出 样本是不是更集中在热带 副热带 还是高纬

### 4.7 汇报时一句人话

> 这张图不是在讲结果大小 而是在讲结果到底站在什么样本地基上  
> 后面所有图都要在这个地基上理解

---

## 5 图 2 `tic_swrf_bias_demo_2007_figure2_annual_bias_maps.png`

![图2 年平均 bias 地图组](../output/tic_swrf_bias_demo_figures/2007/tic_swrf_bias_demo_2007_figure2_annual_bias_maps.png)

### 5.1 这张图在干什么

这张图是整组图里最像“最终结果图”的一张  
它在讲

- 校正前的 bias 年平均
- 校正后的 bias 年平均
- 二者差值
- 以及这些空间分布背后的背景条件

### 5.2 它直接用了哪些数据

- `output/tic_swrf_bias_demo/TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
  - `tic_swrf_bias_raw`
  - `tic_swrf_bias_corr`
  - `tic_swrf_bias_delta`
  - `low_cloud_fraction_1l`
  - `sw_incoming_toa`
  - `tic_swrf_bias_valid_day_count`

### 5.3 详细流程图

```mermaid
flowchart TD
    A["原始主动产品 和 原始 MODIS HDF"] --> B["Stage A-E<br/>形成严格 ma_delivery"]
    B --> C["外部 Ma LUT 矫正"]
    C --> D["Stage F 聚合到 1°"]
    D --> E["重算 raw corr albedo"]
    E --> F["MA_LUT_YYYYMMDD_daily_1deg.nc"]
    A --> G["Stage G compute_tic_swrf_bias.py"]
    F --> G
    G --> H["读取 Solar_Zenith_Mean"]
    G --> I["读取 Cloud_Retrieval_Fraction_1L_Liquid"]
    H --> J["计算 sw_incoming_toa"]
    I --> K["提供低云覆盖代理"]
    E --> L["提供 albedo_raw albedo_corr"]
    J --> M["计算 tic_swrf_bias_raw"]
    J --> N["计算 tic_swrf_bias_corr"]
    K --> M
    K --> N
    L --> M
    L --> N
    M --> O["daily raw bias"]
    N --> P["daily corrected bias"]
    O --> Q["daily delta = corrected - raw"]
    P --> Q
    O --> R["raw 年平均"]
    P --> S["corr 年平均"]
    Q --> T["delta 年平均"]
    K --> U["low_cloud_fraction_1l 年平均"]
    J --> V["sw_incoming_toa 年平均"]
    G --> W["bias_valid_day_count 年累计"]
    R --> X["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    S --> X
    T --> X
    U --> X
    V --> X
    W --> X
    X --> Y["plot_annual_bias_maps"]
    Y --> Z["画 6 张地图<br/>raw corr delta + CF SW valid_day_count"]
    Z --> AA["tic_swrf_bias_demo_2007_figure2_annual_bias_maps.png"]
```

### 5.4 最后是怎么画出来的

这张图有 6 幅地图

- 上排
  - raw bias
  - corrected bias
  - delta bias
- 下排
  - `low_cloud_fraction_1l`
  - `sw_incoming_toa`
  - `tic_swrf_bias_valid_day_count`

其中

- raw 和 corrected 共用一套色标
- delta 用以 0 为中心的红蓝发散色标

### 5.5 这张图怎么解释

它最重要的两个信息是

- 条带结构很明显  
  说明它严格受 sampled 域约束
- `delta = corrected - raw` 大部分地方是负的  
  说明这套 demo 里 校正后 bias 往往更负

所以这张图更适合讲  
**空间上哪里变化明显**  
而不是拿它去讲“全球完整平均效应”

### 5.6 每个子图的大白话解释

- 上左 `Bias raw annual mean`
  - 这是“还没做 TIC 校正时”那套 bias 的年平均地图  
  - 颜色越深 代表这个示意量绝对值越大
- 上中 `Bias corrected annual mean`
  - 这是“做完 TIC 校正后”的年平均地图  
  - 你拿它和上左对比 就能看出校正前后整体场有没有系统偏移
- 上右 `Bias corrected - raw`
  - 这是最关键的一张差值图  
  - 如果是负值占主导 就说明校正后结果普遍比原来更负  
  - 这张图就是“改了多少 改向哪边”的核心答案
- 下左 `Low-cloud retrieval fraction annual mean`
  - 这张图不是最终结果 它是解释图  
  - 它在说 哪些地方低云检索覆盖本来就更高  
  - 这些地方通常更容易在最终 bias 图里留下稳定信号
- 下中 `Incoming shortwave annual mean`
  - 这张图也不是最终结果 它是在告诉你 哪些地方太阳进来的短波本来就强  
  - 同样的 albedo 变化 放在短波更强的地方 影响更容易被放大
- 下右 `Bias-valid day count`
  - 这张图是在补一句 这些地方不只是物理上可能更强  
  - 还要看一年里到底有多少有效天数在支撑这个年平均

### 5.7 汇报时一句人话

> 上排是结果本身 下排是结果为什么长成这样的背景解释  
> 所以这不是单纯一张结果图 而是一张结果加说明书

---

## 6 图 3 `tic_swrf_bias_demo_2007_figure3_context_delta_maps.png`

![图3 差值背景图](../output/tic_swrf_bias_demo_figures/2007/tic_swrf_bias_demo_2007_figure3_context_delta_maps.png)

### 6.1 这张图在干什么

这张图不是只看最后的 bias delta  
而是把和它一起变化的背景量也摆出来

它回答的是

- albedo 改了多少
- LWP 改了多少
- Nd 改了多少
- 最终 bias delta 和这些变化是不是一起出现

### 6.2 它直接用了哪些数据

- `output/tic_swrf_bias_demo/TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
  - `albedo_raw`
  - `albedo_corr`
  - `lwp_raw`
  - `lwp_corr`
  - `nd_raw_fad1p0`
  - `nd_corr_fad1p0`
  - `tic_swrf_bias_delta`

### 6.3 详细流程图

```mermaid
flowchart TD
    A["原始主动产品 和 原始 MODIS HDF"] --> B["Stage A-E"]
    B --> C["外部 Ma LUT 矫正"]
    C --> D["Stage F 聚合到 1°"]
    D --> E["重算 albedo_raw corr"]
    D --> F["重算 lwp_raw corr"]
    D --> G["重算 nd_raw corr"]
    E --> H["MA_LUT_YYYYMMDD_daily_1deg.nc"]
    F --> H
    G --> H
    A --> I["Stage G compute_tic_swrf_bias.py"]
    H --> I
    I --> J["计算 daily tic_swrf_bias_raw corr delta"]
    J --> K["全年聚合 annual mean nc"]
    K --> L["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    L --> M["plot_context_delta_maps"]
    M --> N["现场构造 albedo_delta = corr - raw"]
    M --> O["现场构造 lwp_delta = corr - raw"]
    M --> P["现场构造 nd_delta = corr - raw"]
    M --> Q["读取 bias_delta"]
    N --> R["4 张差值地图统一使用 0 中心发散色标"]
    O --> R
    P --> R
    Q --> R
    R --> S["tic_swrf_bias_demo_2007_figure3_context_delta_maps.png"]
```

### 6.4 最后是怎么画出来的

一共 4 张地图

- `albedo_corr - albedo_raw`
- `lwp_corr - lwp_raw`
- `nd_corr_fad1p0 - nd_raw_fad1p0`
- `tic_swrf_bias_delta`

4 张图都用以 0 为中心的发散色标  
目的是让正负变化一眼分开

### 6.5 这张图怎么解释

它最适合讲

**bias 变化更像是跟哪个背景量一起动**

如果 `albedo_delta` 的空间结构和 `bias_delta` 更像  
那就说明这套 demo 里 更稳定的驱动量更像是 albedo 的变化

### 6.6 每个子图的大白话解释

- 左上 `albedo_corr - albedo_raw`
  - 这张图在说 校正以后云到底是更亮了还是更暗了  
  - 正值多 说明校正后更亮 负值多 说明校正后更暗
- 右上 `lwp_corr - lwp_raw`
  - 这张图在看 云里的“水货”是变多还是变少  
  - 如果它正负混杂很厉害 通常就说明它不是最稳定的主导量
- 左下 `nd_corr - nd_raw`
  - 这张图在看 云滴数量倾向是变多还是变少  
  - 它更像是在补充说明微物理背景有没有跟着一起变
- 右下 `tic_swrf_bias_delta`
  - 这是最后结果差值本体  
  - 前三张图其实都在为这张图找原因

### 6.7 汇报时一句人话

> 这张图像是在做排查  
> 我们不是只说结果变了 而是顺着看 到底是亮度变了 水变了 还是云滴数变了

---

## 7 图 4 `tic_swrf_bias_demo_2007_figure4_daily_timeseries.png`

![图4 全年日序列](../output/tic_swrf_bias_demo_figures/2007/tic_swrf_bias_demo_2007_figure4_daily_timeseries.png)

### 7.1 这张图在干什么

如果 figure2 回答的是 **哪里变了**  
那这张图回答的是 **什么时候变了**

它把 2007 全年每天的变化摊开来看

### 7.2 它直接用了哪些数据

- `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
  - `date`
  - `tic_swrf_bias_raw_mean_global`
  - `tic_swrf_bias_corr_mean_global`
  - `tic_swrf_bias_delta_mean_global`
  - `albedo_raw_mean_global_bias_mask`
  - `albedo_corr_mean_global_bias_mask`
  - `lwp_raw_mean_global_bias_mask`
  - `lwp_corr_mean_global_bias_mask`
  - `nd_raw_fad1p0_mean_global_bias_mask`
  - `nd_corr_fad1p0_mean_global_bias_mask`
  - `low_cloud_fraction_1l_mean_global`
  - `sw_incoming_toa_mean_global`

### 7.3 详细流程图

```mermaid
flowchart TD
    A["原始主动产品 和 原始 MODIS HDF"] --> B["Stage A-E"]
    B --> C["外部 Ma LUT 矫正"]
    C --> D["Stage F 聚合 daily 1°"]
    D --> E["重算 daily albedo LWP Nd"]
    E --> F["MA_LUT_YYYYMMDD_daily_1deg.nc"]
    A --> G["Stage G compute_tic_swrf_bias.py"]
    F --> G
    G --> H["逐日计算 bias raw corr delta"]
    G --> I["逐日对 bias_mask 做 global summary"]
    I --> J["tic_swrf_bias_demo_summary_2007_2007.csv"]
    J --> K["plot_daily_timeseries"]
    K --> L["按日期组织 6 组 daily 序列"]
    L --> M["bias raw corr<br/>bias delta<br/>albedo raw corr<br/>LWP raw corr<br/>Nd raw corr<br/>low-cloud fraction + SW"]
    M --> N["tic_swrf_bias_demo_2007_figure4_daily_timeseries.png"]
```

### 7.4 最后是怎么画出来的

这张图是 6 幅时间序列

- daily raw bias vs corrected bias
- daily delta bias
- daily raw albedo vs corrected albedo
- daily raw LWP vs corrected LWP
- daily raw Nd vs corrected Nd
- 低云检索覆盖代理和入射短波双 y 轴

### 7.5 这张图怎么解释

它最适合回答

- 差异是不是全年都在
- 还是只集中在少数几天
- 和季节变化的短波强度有没有关系

如果 corrected 曲线几乎全年都在 raw 同一侧  
那说明这个信号不是偶然事件

### 7.6 每个子图的大白话解释

- 左上 `Daily mean TIC bias`
  - 这张图直接看校正前后两条主曲线  
  - 两条线如果长期分开 就说明校正不是偶尔动一下 而是全年都在改结果
- 右上 `Daily mean TIC bias delta`
  - 这张图只看差值  
  - 它最适合一句话回答 这一年里大多数天是往正方向改 还是往负方向改
- 左中 `Daily mean albedo`
  - 这张图在看 校正前后云亮度每天怎么变  
  - 如果 corrected 常年在 raw 上面 就说明云亮度是系统性抬高的
- 右中 `Daily mean LWP`
  - 这张图在看 云水路径每天怎么变  
  - 如果两条线贴得很近 就说明 LWP 不是最抢戏的那个变化量
- 左下 `Daily mean Nd`
  - 这张图在看 云滴数每天怎么变  
  - 它常用来补一句 微物理背景是不是跟亮度变化同方向
- 右下 `Daily low-cloud fraction and incoming shortwave`
  - 这张图像背景音乐轨道  
  - 它不是最终结果 但能帮助解释为什么某些季节 bias 更强 因为那时太阳更强 或者低云检索覆盖更多

### 7.7 汇报时一句人话

> 这张图把 2007 一天一天摊开了  
> 它能证明这个差异不是只在几天里碰巧出现 而是有全年节奏的

---

## 8 图 5 `tic_swrf_bias_demo_2007_figure5_relationships.png`

![图5 变量关系图](../output/tic_swrf_bias_demo_figures/2007/tic_swrf_bias_demo_2007_figure5_relationships.png)

### 8.1 这张图在干什么

前面几张大多在讲空间和时间  
这张图改成讲 **变量关系**

它在问

- `delta bias` 和 `delta albedo` 关系紧不紧
- 和 `delta LWP` 呢
- 和 `delta Nd` 呢
- 这些日值大体落在什么范围

### 8.2 它直接用了哪些数据

- `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
  - `albedo_corr_mean_global_bias_mask`
  - `albedo_raw_mean_global_bias_mask`
  - `lwp_corr_mean_global_bias_mask`
  - `lwp_raw_mean_global_bias_mask`
  - `nd_corr_fad1p0_mean_global_bias_mask`
  - `nd_raw_fad1p0_mean_global_bias_mask`
  - `tic_swrf_bias_delta_mean_global`

辅助解释但不直接作图的 QA 文件是

- `output/ma_lut_daily_1deg/ma_lut_albedo_consistency_qa_2007_2007.csv`

### 8.3 详细流程图

```mermaid
flowchart TD
    A["原始主动产品 和 原始 MODIS HDF"] --> B["Stage A-E"]
    B --> C["外部 Ma LUT 矫正"]
    C --> D["Stage F 聚合到 1° 并重算 albedo LWP Nd"]
    D --> E["MA_LUT_YYYYMMDD_daily_1deg.nc"]
    A --> F["Stage G compute_tic_swrf_bias.py"]
    E --> F
    F --> G["逐日计算 bias raw corr delta"]
    F --> H["逐日写 summary csv"]
    H --> I["tic_swrf_bias_demo_summary_2007_2007.csv"]
    E --> J["audit_ma_lut_monotonicity.py<br/>做 tau 到 albedo 的一致性 QA"]
    F --> J
    J --> K["ma_lut_albedo_consistency_qa_2007_2007.csv"]
    I --> L["plot_relationships"]
    L --> M["现场构造 albedo_delta lwp_delta nd_delta"]
    M --> N["画 3 张散点图 并做线性拟合"]
    M --> O["画 1 张 delta bias 直方图"]
    N --> P["tic_swrf_bias_demo_2007_figure5_relationships.png"]
    O --> P
```

### 8.4 最后是怎么画出来的

这是一个 2x2 布局

- 左上 `delta albedo` vs `delta bias`
- 右上 `delta LWP` vs `delta bias`
- 左下 `delta Nd` vs `delta bias`
- 右下 `delta bias` 直方图

前三张散点图都带线性拟合线  
并写出样本数和相关系数

### 8.5 这张图怎么解释

这张图不是讲地图格局  
而是在讲

**最后的 bias 差值更像是被哪个变量带着走**

如果 `delta albedo` 和 `delta bias` 关系最紧  
那就说明这套 demo 里  
亮度变化更像是主导因素

### 8.6 每个子图的大白话解释

- 左上 `delta albedo vs delta bias`
  - 这张散点图是在问  
  - 云亮度改得越多的时候 最后的 bias 会不会也跟着改得更多
- 右上 `delta LWP vs delta bias`
  - 这张图是在看 云水路径的变化和 bias 差值是不是绑得很紧  
  - 如果点云很散 就说明它不是最直接的带动量
- 左下 `delta Nd vs delta bias`
  - 这张图是在看 云滴数变化和 bias 差值有没有稳定关系  
  - 它更像在补一句 微物理信号有没有一起跟着动
- 右下 `Distribution of daily delta bias`
  - 这张直方图很像全年成绩分布  
  - 它告诉你 这一年的 delta 大多集中在哪个范围 是偏正还是偏负

### 8.7 汇报时一句人话

> 这张图不看地图位置 只看谁和谁关系更紧  
> 谁关系更紧 谁就更像在带着最后那个 bias 差值走

---

## 9 一句话串起这 5 张图

如果你要给老师连续讲  
最顺的顺序就是

1 先用 figure1 交代样本域  
2 再用 figure2 讲年平均空间格局  
3 用 figure3 解释和哪些背景量一起变化  
4 用 figure4 讲全年时间变化  
5 最后用 figure5 讲变量关系

也就是说  
这 5 张图不是 5 张互不相干的图  
而是一整套从 **样本范围 空间格局 背景解释 时间变化 到变量关系** 的完整链条
