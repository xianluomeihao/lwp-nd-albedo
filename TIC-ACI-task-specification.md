# TIC 对 ACI 辐射强迫影响评估 -- 完整任务说明书

> 项目代号: TIC-ACI
> 起始日期: 2026-04-09
> 负责人: 小侍（陷落美好）、天阳、马老师
> 指导: 尚老师
> 最后更新: 2026-04-14

---

## 已确认事项（2026-04-14）

| 确认项 | 结论 |
|--------|------|
| SY-TIC-LC 与 TIC-LC | **同一个意思**，即上层 TIC + 下层单层 LC 的双层场景 |
| "四个参数" | **只有三个**：LWP、Nd、Albedo（无第四个参数） |
| 马老师 LUT 需要的输入 | CSV 已有字段 + **四个 MODIS 角度** + **TIC-COT** + **TIC-CER**；尽量多放字段以备后续算法升级 |

---

## 一、科学目标

**一句话概括**: 量化高薄卷云（TIC, Thin Ice Cloud）对 MODIS 被动遥感反演低云光学属性的污染程度，并评估该污染对气溶胶-云相互作用（ACI）瞬时辐射强迫（IRFaci）估算的影响。

**完整故事线**:

1. MODIS 被动遥感在遇到"高层TIC + 下层低云（LC）"的多层云场景时，无法分辨两层云，会将整个云柱当作**单层云**反演，导致低云的 COT 和 CER 被 TIC 污染
2. 利用 CloudSat/CALIPSO 主动廓线产品可以识别出哪些格点存在 TIC 覆盖
3. 马老师已建立查找表（LUT），可以在已知 TIC 光学属性的条件下，从 MODIS 污染后的反演值中矫正出低云的真实 COT 和 CER
4. 小侍利用矫正前后的两套 COT/CER，分别计算 LWP、Nd、Albedo，进而计算两次 ACI 导致的 IRFaci
5. 两次 IRFaci 的差异 = TIC 对 ACI 气候效应的影响

---

## 二、导师原始指令（逐句解读）

### 指令 1
> "做这个吧 要daily的 modis 对应calipao采样区的 2007-2017 nd albedo lwp 你算的四个参数 分辨率要1degree"

**解读**:
- 已有产品（`output/myd08_d3_derived/` 中 2007-2017 全球 daily 1-degree NetCDF）是全球数据
- 现在需要**提取 CALIPSO 轨道采样覆盖区域**对应的格点
- ~~"四个参数" = Nd、Albedo、LWP + 第四个~~ → **已确认：只有三个参数（Nd、Albedo、LWP），无第四个**
- **产出**: CALIPSO 采样区内的 daily 1-degree Nd/Albedo/LWP，2007-2017

### 指令 2
> "@Ma 用你帮算的查找表出对应的modis矫正后的下层云的cot和cer 这样后面小侍再跑一遍矫正后的lwp nd albedo 分别算两次云气溶胶相互作用辐射强迫"

**解读**:
- 马老师用 LUT 矫正 → 输出 COT-true, CER-true
- 小侍用矫正后的值重跑管线 → 矫正后的 LWP/Nd/Albedo
- 然后比较矫正前后，**分别算两次 ACI 辐射强迫**

### 指令 3
> "@天阳@陷落美好 你俩帮给马老师提供对应SY-TIC-LC的范围吧 注意不是MLC 是LC 然后跟马老师提供到TIC的cot cer（来自主动廓线产品）+modis该区域没看到TIC当作单层云反演的 COT-LC和CER-LC"

**解读**:
- 你和天阳需要提供给马老师的输入数据:
  - (a) SY-TIC-LC 场景的**空间范围**（哪些格点、哪些天）
  - (b) TIC 层的 COT 和 CER（来自 CloudSat/CALIPSO 主动廓线）
  - (c) 同区域 MODIS 当作单层云反演的 COT-LC 和 CER-LC
- **注意**: 是 **LC（Low Cloud，低云）**，不是 MLC（Multi-Layer Cloud 中的低云层）

### 指令 4
> "目标是得到10年SY TIC影响下的下层LC 影响前后的cot和cer 然后分别算ACI导致的瞬时辐射强迫（IRFaci）"

**解读**: 最终产品要覆盖 2007-2017 全部 10 年

---

## 三、术语与定义

| 术语 | 全称 | 定义 |
|------|------|------|
| **TIC** | Thin Ice Cloud | 高层薄卷云，光学厚度小、MODIS被动遥感难以独立识别 |
| **LC** | Low Cloud | 低云（云顶气压通常 > 680 hPa 或云顶高度 < 3 km） |
| **SY** | Single-Layer | ~~单层云场景~~ → **已确认：SY-TIC-LC = TIC-LC，同一概念** |
| **TIC-LC** | TIC over LC | 高层有 TIC + 下层有单层 LC 的双层场景（= SY-TIC-LC） |
| **MLC** | Multi-Layer Cloud | 广义多层云（本任务**不用此定义**，只关注 TIC+LC） |
| **COT** | Cloud Optical Thickness | 云光学厚度 |
| **CER** | Cloud Effective Radius | 云有效粒子半径（也写作 re） |
| **LWP** | Liquid Water Path | 液态云水路径 (g/m^2) |
| **Nd** | Cloud Droplet Number Concentration | 云滴数浓度 (cm^-3) |
| **ACI** | Aerosol-Cloud Interaction | 气溶胶-云相互作用 |
| **IRFaci** | Instantaneous Radiative Forcing from ACI | ACI导致的瞬时辐射强迫 |
| **LUT** | Look-Up Table | 查找表（马老师用于矫正的核心工具） |
| **COT-true** | Corrected COT | 经 LUT 矫正后的低云真实 COT |
| **CER-true** | Corrected CER | 经 LUT 矫正后的低云真实 CER |

---

## 四、人员分工与职责

### 4.1 小侍（陷落美好）-- 主要执行者

| 任务编号 | 任务 | 依赖 |
|----------|------|------|
| S1 | 从已有全球产品中提取 CALIPSO 采样区对应的 Nd/Albedo/LWP/COT | 无 |
| S2 | 从 CloudSat CSV 数据中识别 SY 和 TIC-LC 场景 | 无 |
| S3 | 提取 TIC 层的 COT/CER（来自 CloudSat 主动廓线） | S2 |
| S4 | 提取 TIC-LC 场景中 MODIS 反演的 COT-LC/CER-LC | S2 |
| S5 | 将 S2-S4 的数据汇总打包交给马老师 | S2, S3, S4 |
| S6 | 接收马老师的 COT-true/CER-true，重跑 LWP/Nd/Albedo 管线 | 马老师完成 |
| S7 | 分别计算矫正前后的 IRFaci | S1, S6 |
| S8 | 量化 TIC 对 ACI 的影响，生成最终报告 | S7 |

### 4.2 天阳 -- 协助者

| 任务编号 | 任务 | 说明 |
|----------|------|------|
| T1 | 协助提供 SY-TIC-LC 空间范围 | 与小侍分工，可按年份或区域划分 |
| T2 | 协助提取 TIC 的 COT/CER 和 MODIS 的 COT-LC/CER-LC | 同上 |

### 4.3 马老师 -- 查找表矫正

| 任务编号 | 任务 | 依赖 |
|----------|------|------|
| M1 | 接收小侍和天阳提供的数据 | S5 / T2 |
| M2 | 利用 LUT 输出 COT-true 和 CER-true | M1 |
| M3 | 将矫正结果交还小侍 | M2 |

---

## 五、已有数据与基础设施盘点

### 5.1 已有的 MODIS 全球产品（可直接用）

**位置**: `output/myd08_d3_derived/{year}/`

| 属性 | 值 |
|------|------|
| 时间范围 | 2007-2017 (约 4018 天) |
| 空间范围 | 全球 1° x 1°, 180 x 360 网格 |
| 格式 | 每日一个 NetCDF4, CF-1.8 |
| 变量 | re, tau, lwp, rf, albedo, nd (f_ad=1.0 & 0.8), qc_valid |
| 双版本 | liquid (普通液态云) + 1l (单层液态云) |

**每个文件包含的关键变量**:
```
re_liquid, tau_liquid, lwp_liquid, retrieval_fraction_liquid
albedo_liquid, nd_liquid_fad1p0, nd_liquid_fad0p8, qc_valid_liquid
re_1l, tau_1l, lwp_1l, retrieval_fraction_1l
albedo_1l, nd_1l_fad1p0, nd_1l_fad0p8, qc_valid_1l
```

### 5.2 已有的 CloudSat CSV 廓线数据

**位置**: `D:\pyproject\toa\cloudsat\{category}\{year}\`

| 属性 | 值 |
|------|------|
| 时间范围 | 2007-2017 |
| 四个分类 | Ci_Clr (单层卷云), ML_Ci (多层含卷云), Ci (其他卷云), Unci (无卷云) |
| 文件总数 | 158,396 个 CSV (每个分类约 39,599 个) |
| 空间分辨率 | 逐廓线 (CloudSat CPR 足迹级) |

**CSV 列结构 (26列, 无表头)**:

| 列号 | 名称 | 说明 | 来源 |
|------|------|------|------|
| 1 | row_index | CloudSat 颗粒内行索引 | CloudSat |
| 2 | lat | 纬度 | CloudSat |
| 3 | lon | 经度 | CloudSat |
| 4 | T1 | 第一层云顶高度 (km) | CloudSat 2B-CLDCLASS |
| 5 | B1 | 第一层云底高度 (km) | CloudSat 2B-CLDCLASS |
| 6 | COD1SW | 第一层短波光学厚度 | CloudSat 2B-FLXHR |
| 7 | T2 | 第二层云顶高度 (km) | CloudSat 2B-CLDCLASS |
| 8 | B2 | 第二层云底高度 (km) | CloudSat 2B-CLDCLASS |
| 9 | COD2SW | 第二层短波光学厚度 | CloudSat 2B-FLXHR |
| 10 | CP1 | 第一层云相态 (0=无, 1=冰, 2=混合, 3=液) | CloudSat |
| 11 | CP2 | 第二层云相态 | CloudSat |
| 12 | CF1 | 第一层云量 | CloudSat |
| 13 | CF2 | 第二层云量 | CloudSat |
| 14 | CT1 | 第一层云类型 (0=Clear, 1=Ci, 2=As, 3=Ac, 4=St, 5=Sc, 6=Cu, 7=Ns, 8=Dc) | CloudSat |
| 15 | CT2 | 第二层云类型 | CloudSat |
| 16 | MYDdata | MODIS 元数据标志 | MODIS |
| 17 | MYDCTH | MODIS 云顶高度 (mb) | MODIS MYD08 |
| 18 | MYDCOT | MODIS 云光学厚度 | MODIS MYD08 |
| 19 | MYDCTP | MODIS 云顶气压 (mb) | MODIS MYD08 |
| 20 | MYDCF | MODIS 云量 | MODIS MYD08 |
| 21 | DEM | 地表高程 (m) | DEM |
| 22 | SW_TOA | CloudSat TOA短波通量 | CloudSat 2B-FLXHR |
| 23 | MODIS_Solar_Zenith | MODIS 太阳天顶角 | MYD08_D3 |
| 24 | MODIS_Solar_Azimuth | MODIS 太阳方位角 | MYD08_D3 |
| 25 | MODIS_Sensor_Zenith | MODIS 传感器天顶角 | MYD08_D3 |
| 26 | MODIS_Sensor_Azimuth | MODIS 传感器方位角 | MYD08_D3 |

**四个分类的含义（基于 `classify_Cis` 函数）**:
- **Ci_Clr**: 恰好只有 1 层，且该层是卷云（CT=1） → **单层卷云**
- **ML_Ci**: 恰好有 2 层，其中一层是卷云（CT=1），另一层是其他云（CT=3~8）→ **卷云+低云双层** ⭐ **这就是我们要找的 TIC-LC 场景的核心数据源**
- **Ci**: 含有卷云但不属于上面两种简单分类 → **复杂卷云场景**
- **Unci**: 不含卷云 → **无卷云场景**

### 5.3 已有的计算管线代码

| 脚本 | 位置 | 用途 |
|------|------|------|
| `process_myd08_d3_l3.py` | `scripts/` | 核心：从 MODIS HDF → LWP/Nd/Albedo NetCDF |
| `aggregate_myd08_d3_derived.py` | `scripts/` | 日 → 月/年聚合 |
| `plot_myd08_d3_key_figures.py` | `scripts/` | 可视化 |
| `report_myd08_d3_review.py` | `scripts/` | 统计报告 |

**公式回顾**:
```
LWP = Cloud_Water_Path_Liquid_Mean              (直接取自 MODIS)
Nd [m^-3] = 1.4067e-5 * sqrt(f_ad) * sqrt(tau) * re_m^(-2.5)  (Quaas et al., 2006)
Albedo = tau / (tau + 7.7)                       (两流近似)
```

### 5.4 MODIS 原始 HDF 文件

**位置**: `H:\MYD\{year}\MYD08_D3.A{YYYYDDD}.061.*.hdf`

| 属性 | 值 |
|------|------|
| 产品 | MYD08_D3 Collection 6.1 (Aqua L3 Daily) |
| 格点 | 180 x 360, 1° x 1° |
| 可用液态云字段 | re, tau, lwp, retrieval_fraction (liquid & 1L) |

**本任务额外需要提取的字段**:
- `Cloud_Effective_Radius_Liquid_Mean` → CER-LC（MODIS 反演的低云有效半径）
- `Cloud_Optical_Thickness_Liquid_Mean` → COT-LC（MODIS 反演的低云光学厚度）

### 5.5 数据质量说明

| 年份 | CloudSat CSV 数量/分类 | 说明 |
|------|------------------------|------|
| 2007 | 4,701 | 正常 |
| 2008 | 4,489 | 正常 |
| 2009 | 4,217 | 正常 |
| 2010 | 4,650 | 正常 |
| **2011** | **811** | **电池异常，数据严重缺失** |
| 2012 | 2,454 | 部分恢复 |
| 2013 | 4,044 | 基本正常 |
| 2014 | 4,186 | 正常 |
| 2015 | 4,410 | 正常 |
| 2016 | 3,135 | 部分缺失 |
| 2017 | 2,502 | 部分缺失 |

---

## 六、完整执行步骤

### 阶段 A：提取 CALIPSO 采样区的已有 MODIS 产品（小侍独立完成，无依赖）

**目标**: 将已有的全球 daily 1-degree 产品裁剪到 CALIPSO/CloudSat 轨道覆盖的区域。

#### 步骤 A1：构建 CALIPSO 逐日采样掩膜

**输入**: CloudSat CSV 数据（所有四个分类）

**方法**: 
- 对每一天，遍历该天所有四个分类的 CSV 文件
- 提取每行的 lat/lon，映射到 1-degree 网格:
  ```python
  row_idx = abs(math.floor(lat) - 90) % 180
  col_idx = (math.floor(lon) + 360) % 360
  ```
- 在对应格点标记为"该天 CALIPSO 有采样"
- 同时统计每个格点的廓线数量（用于后续加权）

**输出**: `calipso_sampling_mask_{YYYYMMDD}.nc`
- 维度: (lat=180, lon=360)
- 变量: `sampled` (bool), `profile_count` (int)

**可复用代码**: `cloudsat_compare_full_execute.py` 中的 `latlon_to_indices()` 函数已经实现了完全相同的网格映射逻辑。

#### 步骤 A2：用掩膜提取已有产品

**输入**: 
- 步骤 A1 的逐日采样掩膜
- `output/myd08_d3_derived/{year}/` 中的逐日 NetCDF

**方法**:
- 对每一天，读取该天的 derived NetCDF 和 sampling mask
- 将 mask=False 的格点设为 NaN
- 保留 CALIPSO 采样区内的四个参数: **tau_liquid, lwp_liquid, nd_liquid_fad1p0, albedo_liquid**
- 同时保留 1L 版本和 qc_valid 掩膜

**输出**: `calipso_subset_{YYYYMMDD}.nc`，同原始格式但仅 CALIPSO 覆盖区有值

**产出统计估算**:
- 约 4018 天 x ~15% 全球覆盖率（CloudSat 窄条带）
- 实际有效数据量远小于全球，但空间分辨率不变

#### 步骤 A3：聚合为多时间尺度产品

**方法**: 复用 `aggregate_myd08_d3_derived.py` 的逻辑，对 CALIPSO 子集做月平均/年平均

**输出**: 
- `calipso_subset_monthly_{YYYYMM}.nc`
- `calipso_subset_annual_{YYYY}.nc`

---

### 阶段 B：识别 SY / TIC-LC 场景并提取光学属性（小侍 + 天阳）

**目标**: 从 CloudSat CSV 数据中精确识别两类场景，并提取需要交给马老师的所有信息。

#### 步骤 B1：定义场景识别规则

根据 CSV 列结构和 `classify_Cis` 分类逻辑，定义以下场景:

**场景一: SY-LC（单层低云，无卷云覆盖）**
```
来源: Unci 分类中的 CSV 文件
筛选条件:
  - 第一层云存在: CT1 in {4=St, 5=Sc, 6=Cu}  且  CP1 == 3 (液态)
  - 第二层云不存在: CT2 == 0
  - 云顶高度低: T1 < 3.0 km  (或等效地 MYDCTP > 680 hPa)
  → 这是 CALIPSO/CloudSat 确认的"真正只有一层低云"的场景
  → MODIS 在这些格点的反演不受 TIC 污染
  → 作为矫正前的"干净基准"
```

**场景二: TIC-LC（薄卷云 + 低云双层）**
```
来源: ML_Ci 分类中的 CSV 文件  ⭐ 核心数据源
筛选条件:
  - 第一层是卷云(TIC): CT1 == 1 (Ci)  且  CP1 == 1 (冰相)
  - 第一层云顶高度高: T1 >= 7.0 km
  - 第二层是低云(LC): CT2 in {4=St, 5=Sc, 6=Cu}  且  CP2 == 3 (液态)
  - 第二层云顶高度低: T2 < 3.0 km

注意也需要检查反过来的情况（第二层是卷云、第一层是低云），
因为 CSV 中层序可能不固定:
  - CT2 == 1, CP2 == 1, T2 >= 7.0  (TIC)
  - CT1 in {4,5,6}, CP1 == 3, T1 < 3.0  (LC)
```

**为什么是 LC 而不是 MLC?**
- 尚老师特别强调"注意不是MLC 是LC"
- MLC 可能包含中层云（As, Ac 等），会引入额外复杂性
- 本任务只关注"TIC 污染低云反演"这一条干净的物理路径
- LC 限定为 CT in {4=St, 5=Sc, 6=Cu}，排除中高云类型

#### 步骤 B2：从 CSV 中提取 TIC 的光学属性

**对每个 TIC-LC 廓线，提取 TIC 层的信息**:
```
TIC_COT = COD{n}SW     (TIC 层对应的短波光学厚度, n=层号)
TIC_CER = 需从原始 HDF 补充或按经验参数化
TIC_top = T{n}         (TIC 层云顶高度)
TIC_base = B{n}        (TIC 层云底高度)
```

**关于 TIC 的 CER**:
- CloudSat CSV 中**没有直接的有效粒子半径**字段
- 选项 1: 使用经验参数化（如 Heymsfield et al., 2014）从 COT 和 IWP 估算
- 选项 2: 回查 CloudSat 2B-CWC-RO 原始 HDF 产品获取冰水含量（IWC），再推导
- 选项 3: 与马老师确认其 LUT 是否只需要 TIC-COT（不需要 TIC-CER）
- **建议**: 先与马老师确认 LUT 的输入要求

#### 步骤 B3：提取同格点 MODIS 反演的 COT-LC 和 CER-LC

**对每个 TIC-LC 廓线**:
```
MODIS_COT = MYDCOT (CSV 列18, 即 MODIS Cloud_Optical_Thickness)
MODIS_CTP = MYDCTP (CSV 列19, 即 MODIS Cloud_Top_Pressure)

注意: CSV 中的 MYDCOT 是 Cloud_Optical_Thickness_Combined_Mean
     (见 CloudSatClassify_EndM.py 第426行)
     这是全云类型的组合值，不是液态云专用值
```

**更精确的方案**: 从 MYD08_D3 HDF 中直接提取液态云专用字段:
```python
COT_LC = Cloud_Optical_Thickness_Liquid_Mean   (液态云 COT)
CER_LC = Cloud_Effective_Radius_Liquid_Mean    (液态云 CER)
```
需要用 CloudSat 廓线的 lat/lon 映射到 MYD08 的 1-degree 网格取值。
映射规则（已在 `append_myd08_angles_to_cloudsat.py` 中验证过）:
```python
row_idx = abs(math.floor(lat) - 90) % 180
col_idx = (math.floor(lon) + 360) % 360
```

#### 步骤 B4：汇总为交付格式

**交给马老师的数据包**:

| 字段 | 说明 | 来源 |
|------|------|------|
| date | 日期 (YYYYMMDD) | CSV 文件名 |
| lat | 纬度 | CSV 列2 |
| lon | 经度 | CSV 列3 |
| scene_type | "SY-LC" 或 "TIC-LC" | 步骤 B1 的分类结果 |
| lat_1deg | 1-degree 格点纬度中心 | 映射后 |
| lon_1deg | 1-degree 格点经度中心 | 映射后 |
| TIC_COT | TIC 层光学厚度 | CloudSat COD (步骤 B2) |
| TIC_CER | TIC 层有效粒子半径 | 待确认 (步骤 B2) |
| TIC_top_km | TIC 层云顶高度 | CloudSat |
| TIC_base_km | TIC 层云底高度 | CloudSat |
| MODIS_COT_LC | MODIS 反演的低云 COT | MYD08 液态云字段 |
| MODIS_CER_LC | MODIS 反演的低云 CER | MYD08 液态云字段 |
| LC_CT | 低云云类型编号 | CloudSat CT |
| LC_top_km | 低云云顶高度 | CloudSat |

**输出格式**: 建议 CSV 或 NetCDF
- 逐廓线 CSV: 方便马老师逐行查表
- 或聚合到 1-degree NetCDF: 格点级日均值

**注意**: 与马老师提前沟通确认其 LUT 需要的具体输入字段和格式。

#### 步骤 B5：生成 1-degree 网格化的场景统计

**额外产出**（供后续分析使用）:

对每天、每个 1-degree 格点，统计:
- SY-LC 廓线数量
- TIC-LC 廓线数量
- Unci (无卷云) 廓线数量
- 总廓线数量
- TIC-LC 发生频率 = TIC-LC 数 / 总数

**输出**: `scene_statistics_{YYYYMMDD}.nc`

---

### 阶段 C：马老师执行 LUT 矫正（等待阶段）

**输入**: 阶段 B 的交付数据包

**马老师执行**:
1. 对每个 TIC-LC 廓线/格点，用 LUT 输入 (TIC_COT, TIC_CER, MODIS_COT_LC, MODIS_CER_LC)
2. 输出矫正后的真实低云光学属性: **COT-true**, **CER-true**

**期望输出格式**: 与输入对应的 CSV 或 NetCDF
- 理想情况: Daily 1-degree, 2007-2017

**注意事项**:
- SY-LC 场景不需要矫正（本身就是干净的），COT-true = MODIS_COT_LC, CER-true = MODIS_CER_LC
- TIC-LC 场景需要矫正: COT-true ≠ MODIS_COT_LC

---

### 阶段 D：用矫正后的数据重跑 LWP/Nd/Albedo（小侍）

**目标**: 将马老师返回的 COT-true/CER-true 代入已有管线，得到矫正后的云参数。

#### 步骤 D1：构建矫正后的 COT/CER 网格

**方法**:
- 对于 TIC-LC 格点: 使用马老师返回的 COT-true, CER-true
- 对于 SY-LC 格点: 保持原始 MODIS 值
- 对于其他格点（无 CloudSat 覆盖）: 标记为 NaN（不参与分析）

**输出**: `corrected_cot_cer_{YYYYMMDD}.nc`

#### 步骤 D2：重跑 LWP/Nd/Albedo 计算

**复用 `process_myd08_d3_l3.py` 中的核心函数**:

```python
# 矫正后的 LWP (注意: LWP 本身不是从 COT/CER 计算的，是 MODIS 独立产品)
# 但如果用绝热关系重算: LWP_corrected = (5/9) * rho_w * CER_true * COT_true
# 或者直接用: LWP_corrected = MODIS_LWP (如果认为 LWP 反演独立于多层污染)
# → 需与导师确认用哪种方式

# 矫正后的 Nd
nd_corrected = calc_nd_cm3(COT_true, CER_true, alpha=1.4067e-5, f_ad=1.0, nd_max=1500)

# 矫正后的 Albedo
albedo_corrected = calc_albedo(COT_true, gamma=7.7)
```

**输出**: `corrected_derived_{YYYYMMDD}.nc`，包含:
- `lwp_corrected`, `nd_corrected`, `albedo_corrected`
- `tau_corrected` (= COT-true), `re_corrected` (= CER-true)

#### 步骤 D3：聚合矫正后产品

复用 `aggregate_myd08_d3_derived.py` 对矫正后的日数据做月/年聚合。

---

### 阶段 E：计算 IRFaci 并评估 TIC 影响（小侍）

**目标**: 分别计算矫正前后的 ACI 辐射强迫，量化 TIC 的干扰。

#### 步骤 E1：定义 IRFaci 计算方法

IRFaci 通常通过以下方式估算:

**方法 1: Albedo 差异法**
```
IRFaci = -S * f_cloud * delta_Albedo * T_atm
其中:
  S = 太阳常数 (~1361 W/m^2)
  f_cloud = 云量
  delta_Albedo = Albedo 对气溶胶变化的敏感性
  T_atm = 大气透过率
```

**方法 2: Twomey 效应分解**
```
dAlbedo/dln(Nd) = Albedo * (1 - Albedo) / 3   (for constant LWP)
IRFaci = -S * f_cloud * (dAlbedo/dln(Nd)) * dln(Nd)/dln(AOD) * dln(AOD)
```

**方法 3: 直接对比**
```
IRFaci_original = f(Albedo_original, LWP_original, Nd_original)
IRFaci_corrected = f(Albedo_corrected, LWP_corrected, Nd_corrected)
delta_IRFaci = IRFaci_corrected - IRFaci_original
```

**建议**: 与尚老师确认采用哪种 IRFaci 计算框架。

#### 步骤 E2：执行两次 IRFaci 计算

- **第一次**: 使用原始 MODIS 反演（阶段 A 的 CALIPSO 子集产品）
- **第二次**: 使用 TIC 矫正后的反演（阶段 D 的产品）

#### 步骤 E3：量化 TIC 影响

```
TIC_impact = IRFaci_corrected - IRFaci_original
```

分析维度:
- 全球平均 TIC 影响
- 纬度带分布（热带 vs 中纬度）
- 季节变化
- 年际趋势（2007-2017）
- 与 TIC 发生频率的空间相关性

---

## 七、当前第一优先级：小侍现在要做什么

### 立即可做的两条并行路线:

**路线 1 (阶段 A): 提取 CALIPSO 采样区已有产品**

```
输入: CloudSat CSV (所有分类) + 已有 derived NetCDF
工具: Python (numpy, netCDF4)
耗时估计: 编码 1-2 天，运行 ~数小时
依赖: 无
```

**路线 2 (阶段 B): 场景识别与数据提取**

```
输入: CloudSat CSV (主要是 ML_Ci 和 Unci 分类)
工具: Python (numpy, pandas)
耗时估计: 编码 2-3 天，运行 ~数小时到 1 天
依赖: 无
需要确认:
  (1) TIC 的 CER 从哪里获取? → 问马老师其 LUT 的输入要求
  (2) "四个参数"的第四个具体是什么? → 问尚老师
  (3) 与天阳如何分工? → 按年份还是按区域拆分
```

### 优先级排序

| 优先级 | 任务 | 原因 |
|--------|------|------|
| **P0** | 与马老师确认 LUT 输入格式和字段要求 | 避免返工 |
| **P0** | 与尚老师确认"四个参数"具体是哪四个 | 明确产出规格 |
| **P1** | 编写阶段 B 的场景识别脚本 | 在阻塞路径上，马老师在等 |
| **P1** | 编写阶段 A 的采样区提取脚本 | 无依赖，可并行 |
| **P2** | 与天阳协商分工方案 | 提高效率 |
| **P3** | 提前规划 IRFaci 计算框架 | 非当前阻塞项 |

---

## 八、数据流全景图

```
                              ┌─────────────────────────────────┐
                              │  已有: MODIS MYD08_D3 HDF 原始  │
                              │  H:\MYD\{year}\*.hdf            │
                              │  (2007-2017, daily, 1-deg)      │
                              └────────────┬────────────────────┘
                                           │
                    ┌──────────────────────┼──────────────────────────┐
                    │                      │                          │
                    ▼                      ▼                          ▼
    ┌──────────────────────┐  ┌─────────────────────────┐  ┌─────────────────────┐
    │ 已完成: 全球 derived  │  │ 阶段 B: 从 CloudSat CSV │  │ 阶段 A: 构建 CALIPSO │
    │ LWP/Nd/Albedo/COT   │  │ 识别 SY-LC & TIC-LC    │  │ 采样掩膜             │
    │ (output/myd08_d3_    │  │ 提取 TIC-COT/CER       │  │ 提取采样区产品       │
    │  derived/{year}/)    │  │ 提取 MODIS COT-LC/CER  │  │                     │
    └──────────┬───────────┘  └────────┬────────────────┘  └─────────┬───────────┘
               │                       │                             │
               │                       ▼                             │
               │          ┌─────────────────────────┐                │
               │          │ 交付给马老师:            │                │
               │          │ TIC-COT, TIC-CER,       │                │
               │          │ MODIS COT-LC, CER-LC    │                │
               │          │ + 场景范围               │                │
               │          └────────┬────────────────┘                │
               │                   │                                 │
               │                   ▼                                 │
               │          ┌─────────────────────────┐                │
               │          │ 阶段 C: 马老师 LUT 矫正  │                │
               │          │ → COT-true, CER-true    │                │
               │          └────────┬────────────────┘                │
               │                   │                                 │
               │                   ▼                                 │
               │          ┌─────────────────────────┐                │
               │          │ 阶段 D: 重跑管线         │                │
               │          │ → LWP/Nd/Albedo         │                │
               │          │   (矫正后)               │                │
               │          └────────┬────────────────┘                │
               │                   │                                 │
               ▼                   ▼                                 ▼
    ┌────────────────────────────────────────────────────────────────────┐
    │                     阶段 E: 计算 IRFaci                           │
    │                                                                    │
    │   IRFaci_original  (基于原始MODIS, CALIPSO采样区内)                │
    │   IRFaci_corrected (基于TIC矫正后)                                 │
    │   delta = TIC 对 ACI 辐射强迫的影响                                │
    └────────────────────────────────────────────────────────────────────┘
```

---

## 九、风险与待确认事项

| 编号 | 风险/待确认 | 影响 | 建议应对 |
|------|------------|------|----------|
| R1 | TIC 的 CER 来源不明确 | 可能无法满足马老师 LUT 的输入要求 | **P0: 立即与马老师确认** |
| R2 | "四个参数"第四个是什么 | 产出规格不确定 | **P0: 与尚老师确认** |
| R3 | 2011年 CloudSat 数据严重缺失 | 该年统计结果不可靠 | 在报告中标注，可能需排除 |
| R4 | CSV 中 MYDCOT 是 Combined 而非 Liquid | COT-LC 需从 HDF 重新提取 | 步骤 B3 中已规划 |
| R5 | IRFaci 计算方法未确定 | 最终产品可能需要调整 | 提前与尚老师讨论框架 |
| R6 | LWP 矫正方式未确定 | 矫正后的 LWP 来源需明确 | 是用绝热关系重算还是保持 MODIS 原值 |
| R7 | 天阳的具体分工范围未定 | 可能重复劳动 | 尽快协商 |
| R8 | ML_Ci 中可能不全是 TIC+LC | 需要严格筛选条件 | 步骤 B1 中已加入 CT/CP 限制 |

---

## 十、预期最终产出物清单

| 编号 | 产出 | 格式 | 覆盖范围 |
|------|------|------|----------|
| P1 | CALIPSO 采样区逐日 Nd/LWP/Albedo/COT | NetCDF | 2007-2017, daily, 1-deg |
| P2 | SY-LC / TIC-LC 场景分类数据 | CSV/NetCDF | 2007-2017, daily |
| P3 | TIC-LC 场景发生频率统计 | NetCDF | 2007-2017, monthly/annual, 1-deg |
| P4 | 给马老师的数据交付包 | CSV | 2007-2017 |
| P5 | 矫正后的逐日 LWP/Nd/Albedo | NetCDF | 2007-2017, daily, 1-deg |
| P6 | IRFaci (矫正前) | NetCDF | 2007-2017, monthly/annual, 1-deg |
| P7 | IRFaci (矫正后) | NetCDF | 2007-2017, monthly/annual, 1-deg |
| P8 | TIC 对 ACI 影响评估报告 | Markdown/PDF | -- |

---

## 十一、新脚本文件规划

| 文件名 | 用途 | 对应阶段 |
|--------|------|----------|
| `build_calipso_sampling_mask.py` | 从 CloudSat CSV 构建逐日 1-deg 采样掩膜 | A1 |
| `extract_calipso_subset.py` | 用掩膜提取已有产品到 CALIPSO 采样区 | A2-A3 |
| `identify_sy_tic_lc_scenes.py` | 从 ML_Ci/Unci CSV 识别场景并提取光学属性 | B1-B4 |
| `build_scene_statistics.py` | 生成 1-deg 场景统计 | B5 |
| `prepare_delivery_for_ma.py` | 汇总打包交给马老师的数据 | B4 |
| `apply_correction_and_rederive.py` | 接收矫正数据、重跑管线 | D1-D3 |
| `compute_irfaci.py` | 计算两次 IRFaci 并对比 | E1-E3 |

---

*文档结束。如有更新请同步修改此文件。*
