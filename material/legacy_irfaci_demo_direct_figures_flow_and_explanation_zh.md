# 2007 `irfaci_demo_direct_figures` 图组来路说明 中文版

## 1 先说结论

`output/irfaci_demo_direct_figures/2007` 这个目录里的 5 张图属于旧命名时代留下来的结果图组  
它们文件名里还写着 `IRFaci`  
但按现在这套项目口径来说  
它们实际对应的是 **TIC shortwave bias demo** 这一组图  
不能再当作严格科学定义下的正式 IRFaci 图来讲

也就是说

- 旧图目录是 `output/irfaci_demo_direct_figures/2007`
- 现行脚本是 `scripts/plot_tic_swrf_bias_2007_figures.py`
- 旧脚本 `scripts/plot_irfaci_demo_2007_figures.py` 现在只是一个 deprecated shim
- 真正的输入数据来自
  - `output/tic_swrf_bias_demo/tic_swrf_bias_demo_summary_2007_2007.csv`
  - `output/tic_swrf_bias_demo/TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`

所以你如果要给老师解释这 5 张图  
最稳妥的讲法不是说  
这是正式 IRFaci 结果  
而是说  
**这是旧目录名下保留的一组示意图 它展示的是 TIC 校正前后短波 bias demo 的空间 分时间和变量关系**

---

## 2 旧图和现行图的对应关系

| 旧目录图片 | 现行意义 | 现行脚本函数 | 主要输入 |
| --- | --- | --- | --- |
| `irfaci_demo_2007_figure1_sampling_qc_overview.png` | 样本域与有效格点说明图 | `plot_sampling_overview` | annual nc + summary csv |
| `irfaci_demo_2007_figure2_annual_irfaci_maps.png` | 年平均 bias 地图组 | `plot_annual_bias_maps` | annual nc |
| `irfaci_demo_2007_figure3_context_delta_maps.png` | albedo LWP Nd 和 bias 的差值背景图 | `plot_context_delta_maps` | annual nc |
| `irfaci_demo_2007_figure4_daily_timeseries.png` | 全年日序列图 | `plot_daily_timeseries` | summary csv |
| `irfaci_demo_2007_figure5_relationships.png` | 变量关系图与直方图 | `plot_relationships` | summary csv |

---

## 3 这 5 张图共同的总流程

先给一张总图  
后面每一张图再各自单独拆

```mermaid
flowchart TD
    A["原始主动产品<br/>CLDCLASS CWC-RO FLXHR"] --> B["Stage A-E<br/>配对主动产品 生成 sampled subset<br/>筛出 TIC-LC case 形成严格 delivery"]
    C["原始 MODIS MYD08_D3 HDF"] --> D["process_myd08_d3_l3.py<br/>生成 MODIS 日尺度 1° derived 场"]
    D --> B
    B --> E["外部 Ma LUT 矫正<br/>输出 ma/2007/*.csv"]
    E --> F["Stage F<br/>aggregate_ma_lut_daily_1deg.py"]
    F --> G["聚合到日尺度 1° 网格<br/>得到 raw corr COT CER"]
    G --> H["重算 LWP Nd albedo<br/>写 MA_LUT_YYYYMMDD_daily_1deg.nc"]
    C --> I["Stage G<br/>compute_tic_swrf_bias.py"]
    H --> I
    I --> J["读取 Solar_Zenith_Mean<br/>和 Cloud_Retrieval_Fraction_1L_Liquid"]
    J --> K["计算 sw_incoming_toa"]
    K --> L["计算 tic_swrf_bias_raw corr delta"]
    L --> M["逐日输出 daily nc"]
    L --> N["逐日追加 summary csv"]
    M --> O["全年聚合 annual mean nc"]
    N --> P["tic_swrf_bias_demo_summary_2007_2007.csv"]
    O --> Q["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    P --> R["plot_tic_swrf_bias_2007_figures.py"]
    Q --> R
    R --> S["生成现行 TIC shortwave bias demo 图组"]
    S --> T["旧目录中保留的 legacy IRFaci 图组"]
```

---

## 4 图 1 `irfaci_demo_2007_figure1_sampling_qc_overview.png`

![图1 旧版采样与质控总览](../output/irfaci_demo_direct_figures/2007/irfaci_demo_2007_figure1_sampling_qc_overview.png)

### 4.1 这张图是干什么的

这张图不是在讲最后那个 bias 数值本身  
它更像一张 **先交代这套结果到底是在哪些格点上算出来的说明图**

它回答的是

- 哪些 1° 格点被 sampled 过
- 哪些格点同时有 corr-valid 数据
- 哪些格点最终真的能算 bias demo
- 这些有效格点在全年是怎么变化的

如果你不先讲这张图  
老师很容易把后面那些地图误解成全球低云平均结果  
但其实它们只是在 sampled 域里成立

### 4.2 直接用了哪些数据

- `TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
  - `sampled_day_count`
  - `corr_valid_day_count`
  - `tic_swrf_bias_valid_day_count`
- `tic_swrf_bias_demo_summary_2007_2007.csv`
  - `date`
  - `grid_count_sampled`
  - `grid_count_corr_valid`
  - `grid_count_tic_swrf_bias_valid`

### 4.3 详细流程图

```mermaid
flowchart TD
    A["原始主动产品<br/>CLDCLASS CWC-RO FLXHR"] --> B["Stage A<br/>按 orbit_key 配对主动产品"]
    B --> C["Stage B<br/>根据主动经纬度生成 sampled_mask"]
    D["原始 MYD08_D3 HDF"] --> E["process_myd08_d3_l3.py<br/>生成 global daily derived nc"]
    C --> F["Stage C<br/>把 global MODIS 日产品裁到 sampled subset"]
    E --> F
    B --> G["Stage D<br/>识别单层 TIC 和单层液态云 case"]
    G --> H["TIC_LC_cases_YYYYMMDD.csv"]
    F --> I["Stage E<br/>抽取 COT CER 等字段 形成严格 ma_delivery"]
    H --> I
    I --> J["ma_delivery_YYYYMMDD.csv"]
    J --> K["外部 Ma LUT 矫正"]
    K --> L["ma/2007/*.csv"]
    L --> M["Stage F 聚合到 1°"]
    M --> N["得到 MA_LUT_YYYYMMDD_daily_1deg.nc"]
    D --> O["Stage G compute_tic_swrf_bias.py"]
    N --> O
    O --> P["从 MODIS 读 Solar_Zenith_Mean<br/>和 Cloud_Retrieval_Fraction_1L_Liquid"]
    P --> Q["构造 sampled_mask corr_valid_mask bias_valid_mask"]
    Q --> R["每日写 daily demo nc"]
    Q --> S["每日写 summary row<br/>grid_count_sampled corr_valid bias_valid"]
    R --> T["全年累计 sampled_day_count corr_valid_day_count bias_valid_day_count"]
    S --> U["tic_swrf_bias_demo_summary_2007_2007.csv"]
    T --> V["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    U --> W["plot_sampling_overview"]
    V --> W
    W --> X["上排三张 day count 地图<br/>左下 daily grid count 时序<br/>中下 coverage ratio 时序<br/>右下纬向平均曲线"]
    X --> Y["irfaci_demo_2007_figure1_sampling_qc_overview.png"]
```

### 4.4 最后是怎么画出来的

这张图一共 6 个子图

- 上排 3 张地图
  - 年累计 sampled day count
  - 年累计 corr-valid day count
  - 年累计 bias-valid day count
- 左下
  - 每天 sampled corr-valid bias-valid 的格点数量时间序列
- 中下
  - `corr/sample`
  - `bias/sample`
  - `bias/corr`
  这三条 coverage ratio 曲线
- 右下
  - 三条纬向平均曲线

### 4.5 这张图该怎么解释

最白的话就是

**这张图先告诉你 我们不是拿全球所有 1° 格点都在算 而是只在真正被 sampled 且后续条件都满足的那一小部分格点上算**

所以它的作用不是给物理结论  
而是给后面的所有图一个边界条件

### 4.6 汇报时可以怎么讲

可以直接说

> 这张图先别看数值大小 先看样本范围  
> 我们后面所有图都不是全球随便每个格点都有  
> 而是只在主动卫星真正采到 同时又能通过后续 MODIS 和 LUT 条件的格点上成立  
> 所以后面那些条带和稀疏区域 不是画坏了 而是样本域本来就是这样

---

## 5 图 2 `irfaci_demo_2007_figure2_annual_irfaci_maps.png`

![图2 旧版年平均地图](../output/irfaci_demo_direct_figures/2007/irfaci_demo_2007_figure2_annual_irfaci_maps.png)

### 5.1 这张图是干什么的

这是旧目录里最像“最终结果图”的一张  
但它旧文件名里写 `IRFaci`  
现在要改口解释成

**TIC shortwave bias demo 的年平均空间图**

前 3 幅在讲 bias 本身  
后 3 幅在讲为什么这些地方会强一些 弱一些

### 5.2 直接用了哪些数据

- `TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
  - `tic_swrf_bias_raw`
  - `tic_swrf_bias_corr`
  - `tic_swrf_bias_delta`
  - `low_cloud_fraction_1l`
  - `sw_incoming_toa`
  - `tic_swrf_bias_valid_day_count`

### 5.3 详细流程图

```mermaid
flowchart TD
    A["原始主动产品 和 原始 MYD08_D3 HDF"] --> B["Stage A-E<br/>形成严格 ma_delivery"]
    B --> C["外部 Ma LUT 矫正"]
    C --> D["Stage F 聚合到 1°<br/>生成 raw corr COT CER"]
    D --> E["重算 LWP Nd albedo"]
    E --> F["MA_LUT_YYYYMMDD_daily_1deg.nc"]
    A --> G["Stage G compute_tic_swrf_bias.py"]
    F --> G
    G --> H["从 MODIS 读取 Solar_Zenith_Mean"]
    G --> I["从 MODIS 读取 Cloud_Retrieval_Fraction_1L_Liquid"]
    H --> J["计算 sw_incoming_toa"]
    I --> K["提供低云覆盖代理"]
    E --> L["提供 albedo_raw 和 albedo_corr"]
    J --> M["计算 tic_swrf_bias_raw = -SW * CF * albedo_raw"]
    J --> N["计算 tic_swrf_bias_corr = -SW * CF * albedo_corr"]
    K --> M
    K --> N
    L --> M
    L --> N
    M --> O["得到 daily raw bias"]
    N --> P["得到 daily corrected bias"]
    O --> Q["daily delta = corrected - raw"]
    P --> Q
    O --> R["全年聚合 raw 年平均"]
    P --> S["全年聚合 corr 年平均"]
    Q --> T["全年聚合 delta 年平均"]
    K --> U["全年聚合 low_cloud_fraction_1l"]
    J --> V["全年聚合 sw_incoming_toa"]
    G --> W["全年累计 bias_valid_day_count"]
    R --> X["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    S --> X
    T --> X
    U --> X
    V --> X
    W --> X
    X --> Y["plot_annual_bias_maps"]
    Y --> Z["画 6 张地图<br/>raw corr delta + CF SW valid_day_count"]
    Z --> AA["irfaci_demo_2007_figure2_annual_irfaci_maps.png"]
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
  - `bias_valid_day_count`

其中

- raw 和 corrected 共用一套色标
- delta 用的是以 0 为中心的红蓝发散色标

### 5.5 这张图该怎么解释

这张图最该看的其实不是“全球是不是都一样”  
而是两点

第一  
条带结构特别明显  
说明它严格受 sampled 域控制  
不是完整全球场

第二  
`delta = corrected - raw` 大部分地方都是负的  
说明在这套 demo 里  
校正后得到的 bias 往往更负

### 5.6 汇报时可以怎么讲

可以直接说

> 这张图是旧目录里最像最终结果的一张  
> 但现在不能叫正式 IRFaci 图  
> 更准确的说法是 TIC shortwave bias demo 的年平均空间分布  
> 上排是校正前 校正后和它们的差  
> 下排是在解释为什么有些地方更强 因为那里短波更强 低云检索覆盖更多 有效天数也更多

---

## 6 图 3 `irfaci_demo_2007_figure3_context_delta_maps.png`

![图3 旧版差值背景图](../output/irfaci_demo_direct_figures/2007/irfaci_demo_2007_figure3_context_delta_maps.png)

### 6.1 这张图是干什么的

这张图是承上启下的一张图  
它不是只给你最后的 bias delta  
而是把和它一起变化的几个背景量也摆出来

它回答的是

**校正以后 bias 变了 那到底是因为 albedo 变了 还是 LWP 变了 还是 Nd 变了**

### 6.2 直接用了哪些数据

- `TIC_SWRF_bias_demo_annual_mean_2007_2007.nc`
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
    A["原始主动产品 和 原始 MODIS HDF"] --> B["Stage A-E<br/>生成可供 Ma LUT 使用的严格 delivery"]
    B --> C["外部 Ma LUT 矫正"]
    C --> D["Stage F 聚合到 1°"]
    D --> E["得到 raw corr COT CER"]
    E --> F["重算 albedo_raw albedo_corr"]
    E --> G["重算 lwp_raw lwp_corr"]
    E --> H["重算 nd_raw nd_corr"]
    F --> I["MA_LUT_YYYYMMDD_daily_1deg.nc"]
    G --> I
    H --> I
    A --> J["Stage G compute_tic_swrf_bias.py"]
    I --> J
    J --> K["读取 Solar_Zenith_Mean 和 1L retrieval fraction"]
    K --> L["计算 daily tic_swrf_bias_raw corr delta"]
    L --> M["全年聚合 annual mean nc"]
    M --> N["TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"]
    N --> O["plot_context_delta_maps"]
    O --> P["现场构造 albedo_delta = albedo_corr - albedo_raw"]
    O --> Q["现场构造 lwp_delta = lwp_corr - lwp_raw"]
    O --> R["现场构造 nd_delta = nd_corr - nd_raw"]
    O --> S["读取 bias_delta"]
    P --> T["4 张差值地图统一用 0 中心发散色标"]
    Q --> T
    R --> T
    S --> T
    T --> U["irfaci_demo_2007_figure3_context_delta_maps.png"]
```

### 6.4 最后是怎么画出来的

一共 4 张图

- `albedo_corr - albedo_raw`
- `lwp_corr - lwp_raw`
- `nd_corr_fad1p0 - nd_raw_fad1p0`
- `tic_swrf_bias_delta`

4 张图全部都用以 0 为中心的发散色标  
这样你一眼就能看出哪里是正 哪里是负

### 6.5 这张图该怎么解释

这张图其实是在给 figure2 找原因  
也就是

- 不是只告诉你 bias 变了
- 而是告诉你 bias 变化更像是跟哪一个背景量绑定在一起

在这套 2007 demo 里  
通常最稳的故事线是  
**albedo 的变化和 bias delta 更像是绑在一起的**

### 6.6 汇报时可以怎么讲

可以直接说

> 这张图是专门用来解释上一张图的  
> 我们不只看 bias 自己变了多少  
> 还把和它一起变化的云亮度 云水路径 云滴数都摆出来  
> 这样能看出这套 demo 更像是亮度变化在带着最后的 bias 变化走

---

## 7 图 4 `irfaci_demo_2007_figure4_daily_timeseries.png`

![图4 旧版全年日序列](../output/irfaci_demo_direct_figures/2007/irfaci_demo_2007_figure4_daily_timeseries.png)

### 7.1 这张图是干什么的

如果说 figure2 回答的是  
**哪里变化了**

那这张图回答的就是  
**什么时候变化了**

它把 2007 整年一天一天地摊开给你看

### 7.2 直接用了哪些数据

- `tic_swrf_bias_demo_summary_2007_2007.csv`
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
  - `date`

### 7.3 详细流程图

```mermaid
flowchart TD
    A["原始主动产品 和 原始 MODIS HDF"] --> B["Stage A-E<br/>形成严格 ma_delivery"]
    B --> C["外部 Ma LUT 矫正"]
    C --> D["Stage F 聚合 daily 1°"]
    D --> E["重算 daily albedo LWP Nd"]
    E --> F["MA_LUT_YYYYMMDD_daily_1deg.nc"]
    A --> G["Stage G compute_tic_swrf_bias.py"]
    F --> G
    G --> H["逐日计算 bias raw corr delta"]
    G --> I["逐日对 bias_mask 做 global summary"]
    I --> J["写入 tic_swrf_bias_demo_summary_2007_2007.csv"]
    J --> K["plot_daily_timeseries"]
    K --> L["读取 date 和各字段 daily mean"]
    L --> M["画 6 组时序图<br/>bias raw corr  bias delta  albedo raw corr<br/>LWP raw corr  Nd raw corr  low-cloud fraction + SW"]
    M --> N["irfaci_demo_2007_figure4_daily_timeseries.png"]
```

### 7.4 最后是怎么画出来的

这张图是 6 幅时间序列

- daily mean raw bias vs corrected bias
- daily mean delta bias
- daily mean raw albedo vs corrected albedo
- daily mean raw LWP vs corrected LWP
- daily mean raw Nd vs corrected Nd
- 低云检索覆盖代理和入射短波双 y 轴

### 7.5 这张图该怎么解释

它最适合用来回答两个问题

- 这种差异是全年一直都有 还是只在少数几天出现
- 它的季节变化和短波强度 低云覆盖有没有关系

如果 corrected 曲线几乎全年都在 raw 曲线的同一侧  
那就说明这个信号不是偶然的

### 7.6 汇报时可以怎么讲

可以直接说

> 这张图把全年日变化摊开了  
> 我们可以看到校正前后差异不是偶尔几天才有  
> 而是在很多天上都保持同一个方向  
> 同时它又会被季节性的短波变化和低云检索覆盖调制

---

## 8 图 5 `irfaci_demo_2007_figure5_relationships.png`

![图5 旧版关系图](../output/irfaci_demo_direct_figures/2007/irfaci_demo_2007_figure5_relationships.png)

### 8.1 这张图是干什么的

前几张图大多是在讲

- 空间分布
- 时间变化

这张图改成讲

**变量之间的关系**

它更像是在问

- bias delta 跟 albedo delta 关系强不强
- 跟 LWP delta 呢
- 跟 Nd delta 呢
- 这些日值大致都落在什么范围

### 8.2 直接用了哪些数据

- `tic_swrf_bias_demo_summary_2007_2007.csv`
  - `albedo_corr_mean_global_bias_mask`
  - `albedo_raw_mean_global_bias_mask`
  - `lwp_corr_mean_global_bias_mask`
  - `lwp_raw_mean_global_bias_mask`
  - `nd_corr_fad1p0_mean_global_bias_mask`
  - `nd_raw_fad1p0_mean_global_bias_mask`
  - `tic_swrf_bias_delta_mean_global`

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
    J --> K["ma_lut_albedo_consistency_qa_2007_2007.csv<br/>用于辅助解释"]
    I --> L["plot_relationships"]
    L --> M["现场构造 albedo_delta lwp_delta nd_delta"]
    M --> N["画 3 张散点图 每张都做线性拟合"]
    M --> O["画 1 张 delta bias 直方图"]
    N --> P["irfaci_demo_2007_figure5_relationships.png"]
    O --> P
```

### 8.4 最后是怎么画出来的

这张图是一个 2x2 布局

- 左上 `delta albedo` vs `delta bias`
- 右上 `delta LWP` vs `delta bias`
- 左下 `delta Nd` vs `delta bias`
- 右下 `delta bias` 直方图

前三张散点图都带一条线性拟合线  
同时写出样本数和相关系数

### 8.5 这张图该怎么解释

这张图的价值在于  
它把“看图觉得像”变成“至少有个简单统计关系能支撑”

也就是说  
如果 `delta albedo` 和 `delta bias` 的关系最强  
那我们就更有底气说  
这套 demo 里最终的 bias 变化更像是跟亮度变化走得最紧

### 8.6 汇报时可以怎么讲

可以直接说

> 这张图不是看地图 而是看关系  
> 它在回答最后那个 bias 差值更像是被哪个变量带着走  
> 如果某个散点关系更紧 相关更高 那它就是更像主导因素  
> 右下角的直方图则告诉我们 全年这些日值大概集中在什么范围

---

## 9 如果你要给老师一句话概括这 5 张图

可以直接这样讲

> 这 5 张旧图其实是一整套逻辑  
> 第一张先交代样本域  
> 第二张给年平均空间分布  
> 第三张解释 bias 变化和哪些背景量一起变  
> 第四张看全年每天怎么变  
> 第五张看变量关系  
> 只是它们保留了老的 IRFaci 命名 现在更准确的解释应该是 TIC shortwave bias demo 图组

---

## 10 最后一句提醒

如果以后还要继续引用这组图  
建议优先引用现行目录

- `output/tic_swrf_bias_demo_figures/2007`

旧目录

- `output/irfaci_demo_direct_figures/2007`

更适合当作历史副本或老师以前版本材料的对照  
这样能减少 `IRFaci` 这个旧名字带来的误读
