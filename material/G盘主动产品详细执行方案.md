# G盘主动产品详细执行方案

## 1. 目标

本方案面向当前 `G:` 盘已经具备的主动产品数据，目标是把现有全球 daily `MYD08_D3` 派生结果，逐步推进到下面这条完整链路：

1. 生成 `2007-2017`、`daily`、`1-degree` 的 **CALIPSO/CloudSat 实际采样区子集**
2. 在采样区内识别 `TIC-LC` 场景（= SY-TIC-LC，即上层 TIC + 下层单层 LC 的双层场景）
3. 提取主动产品里的 `TIC COT / CER`
4. 提取 MODIS 在该区域”没看到 TIC、当作单层云反演”的 `COT-LC / CER-LC`
5. 将这些结果交给马老师做 LUT 矫正，得到 `COT-true / CER-true`
6. 用矫正后的 `COT-true / CER-true` 重跑 `LWP / Nd / Albedo`
7. 对比 `IRFaci_original` 和 `IRFaci_corrected`

换句话说，这份方案不是只做”轨道裁剪”，而是把它明确放到整个 `TIC -> COT/CER 矫正 -> ACI/IRFaci` 的主线里。

> **已确认定义（2026-04-14）**
> - **SY-TIC-LC = TIC-LC**：两者是同一个意思，即上层 TIC + 下层单层 LC 的双层场景，不是两个独立场景类型。
> - **目标参数**：LWP、Nd、Albedo，共三个（无第四个参数）。

---

## 2. 当前数据清单

### 2.1 G盘已有数据

当前 `G:` 盘已确认存在以下三类主动产品和对应 PDF 说明书：

- `G:\2BCLDCLASS_LIDAR`
- `G:\2B-CWC-RO.P1_R05`
- `G:\2B-FLXHR-LIDAR.P2_R05`
- `G:\2B-CLDCLASS-LIDAR_PDICD.P1_R05.rev0_.pdf`
- `G:\2B-CWC-RO_PDICD.P1_R05.rev0_.pdf`
- `G:\2B-FLXHR-LIDAR_PDICD.P2_R05.rev0.pdf`

### 2.2 年份覆盖

已确认：

- `2BCLDCLASS_LIDAR`：至少覆盖 `2006-2020`
- `2B-CWC-RO.P1_R05`：至少覆盖 `2006-2020`
- `2B-FLXHR-LIDAR.P2_R05`：至少覆盖 `2006-2017`

对于当前任务，只需要先聚焦 `2007-2017`。

### 2.3 目录组织差异

三类产品的目录结构 **不完全一样**，这是执行时必须注意的第一件事。

#### `2BCLDCLASS_LIDAR`

按 `年 / 年_月_日` 组织，例如：

- `G:\2BCLDCLASS_LIDAR\2007\2007_01_01\2007001005141_03607_CS_2B-CLDCLASS-LIDAR_GRANULE_P1_R05_E02_F00.hdf`

#### `2B-CWC-RO.P1_R05`

按 `年 / 年积日(DDD)` 组织，例如：

- `G:\2B-CWC-RO.P1_R05\2007\001\2007001005141_03607_CS_2B-CWC-RO_GRANULE_P1_R05_E02_F00.hdf`

#### `2B-FLXHR-LIDAR.P2_R05`

同样按 `年 / 年积日(DDD)` 组织，例如：

- `G:\2B-FLXHR-LIDAR.P2_R05\2007\001\2007001005141_03607_CS_2B-FLXHR-LIDAR_GRANULE_P2_R05_E02_F00.hdf`

---

## 3. 三类产品在本任务中的职责

### 3.1 `2B-CLDCLASS-LIDAR`

本产品主要负责 **云层识别和场景分类**。说明书中已经能确认的关键字段包括：

- `CloudLayerType`
- `CloudLayerBase`
- `CloudLayerTop`
- `CloudPhase`
- `CloudFraction`

在这次任务里，它的角色是：

- 判断某个剖面上有没有 `TIC`
- 判断下层是不是 `LC`
- 判断场景是否满足 `SY`
- 给出每层云的上下边界和云型

这是后续 `SY / TIC-LC / LC` 识别的主骨架。

### 3.2 `2B-FLXHR-LIDAR`

本产品主要负责 **垂直光学厚度信息和辐射信息**。说明书中能确认的关键点是：

- 含有垂直分辨的 `cloud optical depth`
- 旧脚本已实际使用字段：
  - `FD`
  - `COD`
  - `Height`

在这次任务里，它的角色是：

- 对指定云层高度范围积分，得到该层的 `COT`
- 为 `TIC COT` 提供主动产品来源
- 必要时作为 `LC COT` 的主动参考

### 3.3 `2B-CWC-RO`

本产品主要负责 **微物理量和有效半径**。说明书中已确认存在：

- `RO ice effective radius`
- `RO liq effective radius`
- `RO CWC status`

在这次任务里，它的角色是：

- 为 `TIC CER` 提供冰云有效半径来源
- 为下层液态云 `LC CER` 提供主动产品或参考来源
- 提供质量控制状态

---

## 4. 产品配对规则

### 4.1 统一轨道键

三类文件虽然目录结构不同，但文件名前缀是一致的。例如：

- `2007001005141_03607_CS_2B-CLDCLASS-LIDAR...`
- `2007001005141_03607_CS_2B-CWC-RO...`
- `2007001005141_03607_CS_2B-FLXHR-LIDAR...`

建议把下面这一段作为统一轨道键：

- `orbit_key = 2007001005141_03607`

即：`_CS_` 之前的整段前缀。

### 4.2 配对优先级

每个主动轨道样本应优先按 `orbit_key` 做三产品一一匹配：

1. `2B-CLDCLASS-LIDAR`
2. `2B-FLXHR-LIDAR`
3. `2B-CWC-RO`

若三者缺一：

- 仍可生成“采样 mask”
- 但不能生成完整的 `TIC COT / CER`
- QA 中必须记录缺失原因

---

## 5. 与现有 MODIS 成果的关系

仓库里现有全球 daily MODIS 派生结果已经具备后续裁剪和重算所需基础变量：

- `lwp_liquid`
- `nd_liquid_fad1p0`
- `albedo_liquid`
- `re_liquid`
- `tau_liquid`
- `qc_valid_liquid`

这些文件位于：

- `output\myd08_d3_derived\YYYY\*_derived.nc`

因此当前重点不是重新生产全球 MODIS，而是：

1. 先按主动产品采样区裁成子集
2. 再在子集上做 `SY / TIC-LC / LC` 识别与抽样

---

## 6. 当前环境的实际阻塞

当前环境里虽然安装了 `pyhdf` 包，但导入失败：

- `ImportError: DLL load failed while importing _hdfext`

同时当前环境中未发现：

- `gdalinfo`
- `ncdump`

这意味着现在的现实状态是：

- **方案可以写**
- **旧 HDF4 主动产品脚本逻辑可以参考**
- **但要正式实现批处理，必须先解决 HDF4 读取环境**

### 6.1 建议的环境准备方案

**推荐方案：用 conda-forge 建独立环境**（Windows 下最稳）

```bash
conda create -n cloudsat_env python=3.10
conda activate cloudsat_env
conda install -c conda-forge pyhdf numpy pandas netCDF4 xarray matplotlib
```

conda-forge 的 pyhdf 包已内含 HDF4 运行时 DLL，无需手动补齐，是 Windows 下目前最可靠的方式。

**验证**：

```python
from pyhdf.SD import SD, SDC
from pyhdf import HDF, VS
print("pyhdf OK")
```

能正常打印即可进入下一步。主动产品处理与 MODIS 主流程用独立环境隔离，后续更稳定。

---

## 7. 推荐脚本拆分

不要把所有工作写进一个大脚本。建议按 6 个脚本拆开。

### 7.1 `scripts/index_active_products.py`

作用：

- 扫描 `G:` 盘三类主动产品
- 生成 `orbit_key -> file_path` 的索引表
- 产出一个 `parquet/csv`

建议字段：

- `date`
- `year`
- `doy`
- `orbit_key`
- `cldclass_file`
- `cwc_ro_file`
- `flxhr_file`
- `pair_status`

### 7.2 `scripts/build_calipso_daily_mask.py`

作用：

- 按天读取所有主动轨道
- 用轨道点 `lat/lon` 落到 `1-degree` 网格
- 生成 `sampled_mask` 和 `sample_count`

建议输出：

- `output/calipso_sampling_mask/YYYY/CALIPSO_sampling_mask_YYYYMMDD.nc`

### 7.3 `scripts/subset_myd08_by_calipso_mask.py`

作用：

- 读取当天全球 MODIS 派生结果
- 读取当天采样 mask
- 只保留被采样格点

建议输出：

- `output/myd08_d3_calipso_subset/YYYY/MYD08_D3_AYYYYDDD_calipso_subset.nc`

### 7.4 `scripts/classify_sy_tic_lc_daily.py`

作用：

- 读取 `CLDCLASS-LIDAR`
- 在采样区内判别：
  - `SY`
  - `TIC-LC`
  - `LC`
- 输出 daily 1-degree 分类结果和 case 清单

建议输出：

- `output/sy_tic_lc_mask/YYYY/SY_TIC_LC_mask_YYYYMMDD.nc`
- `output/sy_tic_lc_cases/YYYY/SY_TIC_LC_cases_YYYYMMDD.csv`

### 7.5 `scripts/extract_tic_lc_cot_cer.py`

作用：

- 对 `SY-TIC-LC` case 表逐条提取：
  - `TIC COT`，来自 `FLXHR-LIDAR`
  - `TIC CER`，来自 `CWC-RO`
  - `COT-LC / CER-LC`，来自 MODIS 子集文件

建议输出：

- `output/ma_lookup_input/YYYY/ma_lookup_input_YYYYMMDD.csv`

### 7.6 `scripts/report_active_subset_qa.py`

作用：

- 汇总每一天的样本量、配对成功率、空值率、缺数情况

建议输出：

- `output/qa/active_subset_daily_summary_2007_2017.csv`

---

## 8. 分阶段执行方案

## 8.1 阶段 A：先做主动产品索引

### 目标

把三类主动产品做成统一索引，而不是每次按目录临时搜索。

### 具体动作

1. 扫描：
   - `G:\2BCLDCLASS_LIDAR\2007-2017`
   - `G:\2B-CWC-RO.P1_R05\2007-2017`
   - `G:\2B-FLXHR-LIDAR.P2_R05\2007-2017`
2. 对每个文件提取：
   - `year`
   - `doy`
   - `orbit_key`
3. 按 `orbit_key` 外连接
4. 生成统一索引表

### 阶段产物

- `output/catalog/active_product_index_2007_2017.parquet`
- `output/catalog/active_product_index_2007_2017.csv`

### 验收标准

- 任意一天都能快速查到当天有哪些 `orbit_key`
- 能一眼看出缺哪个产品

---

## 8.2 阶段 B：先做 daily 采样 mask

### 目标

先不急着分类，只回答一个问题：

> 某一天 CALIPSO/CloudSat 主动产品实际扫到了哪些 1-degree 格点？

### 具体动作

1. 读取当天所有配对成功的主动轨道
2. 从 `CLDCLASS-LIDAR` 读 `Latitude / Longitude`
3. 用旧脚本口径映射到 `1-degree` 网格：
   - `row_idx = abs(floor(lat) - 90) % 180`
   - `col_idx = (floor(lon) + 360) % 360`
4. 统计：
   - `sampled_mask`
   - `sample_count`
5. 输出 daily mask

### 阶段产物

- `output/calipso_sampling_mask/YYYY/CALIPSO_sampling_mask_YYYYMMDD.nc`

### 验收标准

- mask 图应呈现轨道带
- 非轨道区必须为 0

---

## 8.3 阶段 C：用 mask 裁全球 MODIS

### 目标

把现有全球 daily MODIS 结果转成“主动产品实际采样过的 daily 子集”。

### 具体动作

1. 读取当天：
   - `output/myd08_d3_derived/YYYY/*_derived.nc`
   - `output/calipso_sampling_mask/YYYY/CALIPSO_sampling_mask_YYYYMMDD.nc`
2. 对保留变量应用 mask
3. 未采样格点写成 `NaN`
4. 输出 sampled-only 文件

### 阶段产物

- `output/myd08_d3_calipso_subset/YYYY/MYD08_D3_AYYYYDDD_calipso_subset.nc`

### 验收标准

- sampled-only 文件非空值仅出现在轨道带
- 与原始全球 daily 文件变量名尽量保持一致

---

## 8.4 阶段 D：识别 `TIC-LC` 场景

### 目标

在主动产品采样区内，筛出要交给马老师的关键场景。

> **已确认（2026-04-14）**：SY-TIC-LC 即 TIC-LC，两者等价。目标场景是”上层 TIC + 下层单层低云”，不需要区分 SY_strict 和 SY_tic_lc，统一叫 `TIC-LC`。

### 判别逻辑

#### 第一步：识别下层 LC（低云）

基于 `CloudLayerType`：

- `4 = Stratus`
- `5 = Stratocumulus`
- `6 = Cumulus`

Nimbostratus（`7`）默认关闭，做开关，需要时再开启。

附加条件：

- `CloudPhase == 3`（液态）
- 云顶高度 `CloudLayerTop < 3.0 km`（或等效地 MODIS 云顶气压 > 680 hPa）

#### 第二步：识别上层 TIC（高薄冰云）

- `CloudLayerType == 1`（Cirrus）
- `CloudPhase == 1`（冰相）
- 云顶高度 `CloudLayerTop >= 7.0 km`
- 层位置高于下层 LC

TIC 的”thin”约束（COT 阈值）暂不在分类阶段施加，而是在提取 COT 后作为后处理过滤条件，保留灵活性。

#### 第三步：TIC-LC 场景的完整条件

同一廓线同时满足第一步和第二步，且下层 LC 是单层（无其他非 TIC 的中高云层），记为 `TIC-LC`。

### 阶段产物

- `output/sy_tic_lc_mask/YYYY/TIC_LC_mask_YYYYMMDD.nc`
- `output/sy_tic_lc_cases/YYYY/TIC_LC_cases_YYYYMMDD.csv`

---

## 8.5 阶段 E：提取 TIC-LC 场景的完整属性并生成交付 CSV

### 目标

形成可以直接交给马老师的输入表。

> **已确认（2026-04-14）**：马老师需要 CSV 里已有的字段 + 四个 MODIS 角度 + 上层 TIC 的 COT/CER。为了后续算法升级的灵活性，**尽量多放字段**，一次性提取完整。

### 交付 CSV 字段清单（完整版）

下表按来源分组，**全部纳入交付 CSV**：

#### 基础定位信息

| 字段 | 说明 | 来源 |
|------|------|------|
| `date` | 日期 YYYYMMDD | CSV 文件名 |
| `orbit_key` | 轨道标识 | CSV 文件名 |
| `row_index` | CloudSat 颗粒内行号 | CSV 列 1 |
| `lat` | 廓线纬度 | CSV 列 2 |
| `lon` | 廓线经度 | CSV 列 3 |
| `grid_lat` | 1-degree 网格中心纬度 | 映射计算 |
| `grid_lon` | 1-degree 网格中心经度 | 映射计算 |

#### TIC 层属性（上层薄卷云）— 马老师明确需要

| 字段 | 说明 | 来源 |
|------|------|------|
| `TIC_top_km` | TIC 云顶高度 (km) | CSV 列 4 或 7（取卷云层） |
| `TIC_base_km` | TIC 云底高度 (km) | CSV 列 5 或 8 |
| `TIC_COT` | TIC 光学厚度 ⭐ | CSV 列 6 或 9（COD1SW/COD2SW）|
| `TIC_CER` | TIC 有效粒子半径 (μm) ⭐ | 2B-CWC-RO `RO_ice_effective_radius` |
| `TIC_phase` | TIC 云相态 | CSV 列 10 或 11 |
| `TIC_type` | TIC 云类型 | CSV 列 14 或 15 |
| `TIC_fraction` | TIC 云量 | CSV 列 12 或 13 |

#### LC 层属性（下层低云）

| 字段 | 说明 | 来源 |
|------|------|------|
| `LC_top_km` | LC 云顶高度 (km) | CSV 对应层 |
| `LC_base_km` | LC 云底高度 (km) | CSV 对应层 |
| `LC_COT_active` | LC 主动产品光学厚度 | CSV 对应层 COD |
| `LC_CER_active` | LC 主动产品有效半径 (μm) | 2B-CWC-RO `RO_liq_effective_radius` |
| `LC_phase` | LC 云相态 | CSV 对应层 |
| `LC_type` | LC 云类型 | CSV 对应层 |
| `LC_fraction` | LC 云量 | CSV 对应层 |

#### MODIS 反演值（被 TIC 污染的"假单层"反演）

| 字段 | 说明 | 来源 |
|------|------|------|
| `MODIS_COT` | MODIS 云光学厚度（Combined） | CSV 列 18 (MYDCOT) |
| `MODIS_CTP_hPa` | MODIS 云顶气压 (hPa) | CSV 列 19 (MYDCTP) |
| `MODIS_CTH` | MODIS 云顶高度 | CSV 列 17 (MYDCTH) |
| `MODIS_CF` | MODIS 云量 | CSV 列 20 (MYDCF) |
| `MODIS_COT_LC` | MODIS 液态云光学厚度 | MYD08 `tau_1l` |
| `MODIS_CER_LC` | MODIS 液态云有效半径 (μm) | MYD08 `re_1l` |

#### MODIS 观测几何（四个角度）— 马老师明确需要 ⭐

| 字段 | 说明 | 来源 |
|------|------|------|
| `MODIS_Solar_Zenith` | 太阳天顶角 (°) | CSV 列 23 |
| `MODIS_Solar_Azimuth` | 太阳方位角 (°) | CSV 列 24 |
| `MODIS_Sensor_Zenith` | 传感器天顶角 (°) | CSV 列 25 |
| `MODIS_Sensor_Azimuth` | 传感器方位角 (°) | CSV 列 26 |

#### 辅助信息（备用，方便后续算法扩展）

| 字段 | 说明 | 来源 |
|------|------|------|
| `DEM` | 地表高程 (m) | CSV 列 21 |
| `SW_TOA` | TOA 短波通量 | CSV 列 22 |
| `scene_type` | 场景分类标签 | "TIC-LC" |
| `source_cldclass` | CLDCLASS 文件名 | 记录溯源 |
| `source_cwc_ro` | CWC-RO 文件名 | 记录溯源 |
| `source_flxhr` | FLXHR 文件名 | 记录溯源 |

### TIC-CER 的提取方法

CSV 中没有直接的 CER 字段，需要从 `2B-CWC-RO` 产品提取：

1. 用 `orbit_key` 定位对应的 `2B-CWC-RO` HDF 文件
2. 读取 `RO_ice_effective_radius` 垂直廓线
3. 用 TIC 层的高度范围（`TIC_base_km` ~ `TIC_top_km`）在 CWC-RO 的 Height 轴上截取
4. 对该层取平均或加权平均，得到 `TIC_CER`

同理，`LC_CER_active` 从 `RO_liq_effective_radius` 提取。

### CLDCLASS → FLXHR / CWC-RO 高度轴映射

旧脚本 `CloudSatClassify_EndM.py` 的 `find_columns` 函数已实现此逻辑：

```python
def find_columns(start: float, end: float, desc_array: List[float]) -> List[int]:
    """在降序高度数组中找到 [start, end] 范围内的索引"""
    # 二分查找 + 边界扩展
```

需要注意单位：
- `2B-CLDCLASS-LIDAR` 的 `CloudLayerTop/Base` 单位是 **km**
- `2B-FLXHR-LIDAR` 的 `Height` 原始单位是 **m**，需要 `/1000` 转换
- `2B-CWC-RO` 的高度轴单位需确认并对齐

### MODIS_COT_LC / MODIS_CER_LC 的提取

CSV 里的 `MYDCOT` 是 `Cloud_Optical_Thickness_Combined_Mean`（全云类型组合），不是液态云专用。

从已有的 derived NetCDF 中提取单层液态云版本（推荐）：

```python
# 使用单层液态云版本，物理含义上更匹配 TIC-LC 场景
MODIS_COT_LC = myd08_derived['tau_1l'][grid_lat_idx, grid_lon_idx]
MODIS_CER_LC = myd08_derived['re_1l'][grid_lat_idx, grid_lon_idx]
```

### 阶段产物

- `output/ma_delivery/YYYY/ma_delivery_YYYYMMDD.csv`

每日一个 CSV，字段完整齐全，可直接交付马老师，也为后续算法升级预留扩展空间。

---

## 8.6 阶段 F：接回矫正结果，重跑 MODIS 派生参数

这一阶段是后续工作，但这里先把接口预留好。

### 马老师预计返回

- `COT-true`
- `CER-true`

### 你这边后续动作

1. 用 `COT-true / CER-true` 替换原始 `tau / re`
2. 重跑 `LWP / Nd / Albedo`
3. 得到：
   - `IRFaci_original`
   - `IRFaci_corrected`

---

## 9. 建议输出目录结构

建议统一在仓库下使用：

```text
output/
  catalog/                      # 主动产品索引
  calipso_sampling_mask/        # 逐日采样掩膜
  myd08_d3_calipso_subset/      # MODIS 采样区子集
  tic_lc_mask/                  # TIC-LC 场景掩膜
  tic_lc_cases/                 # TIC-LC 场景 case 列表
  ma_delivery/                  # 交给马老师的完整 CSV
  myd08_corrected_derived/      # 矫正后的 LWP/Nd/Albedo（阶段 F）
  irfaci/                       # IRFaci 对比结果（阶段 F）
  qa/                           # 质量控制统计
```

---

## 10. 建议的执行顺序

不要直接全量开跑。推荐严格按下面顺序推进，**每一步完成后做快速验证**。

1. **先修主动产品读取环境** → 验证：`from pyhdf.SD import SD` 无报错
2. **先做 active index**（可与步骤 1 并行，不需要读 HDF 内容）→ 验证：索引表有 ~4万行
3. **先跑 1 天 sampling mask** → 验证：画图呈现清晰轨道带
4. **再跑 1 天 MODIS subset** → 验证：非空值只在轨道带
5. **再做 1 天 TIC-LC 分类** → 验证：case 数量级合理（数百到数千）
6. **再做 1 天完整字段提取** → 验证：CSV 字段齐全、无大面积空值
7. **确认单日链路闭环后，再扩到 1 个月**
8. **月尺度无误后，再扩到 `2007-2017` 全量**

---

## 11. 第一周最小落地计划

### 第 1 天

- 修 HDF4 环境
- 做 `active_product_index_2007_2017.csv`

### 第 2 天

- 写 `build_calipso_daily_mask.py`
- 跑 1 天样例
- 画 1 张 mask 图

### 第 3 天

- 写 `subset_myd08_by_calipso_mask.py`
- 跑 1 天子集
- 画 1 张 subset 图

### 第 4 天

- 写 `classify_sy_tic_lc_daily.py`
- 先跑 1 天 case 表

### 第 5 天

- 写 `extract_tic_lc_cot_cer.py`
- 产出 1 天 `ma_lookup_input.csv`

只要这 5 天走通，后面就从“讨论方案”进入“批处理放量”阶段。

---

## 12. 当前最关键的判断

当前最重要的不是再去算一遍全球 MODIS，而是：

- **先把 `G:` 盘主动产品读通**
- **先把轨道级三产品配对做稳**
- **先把 daily 1-degree sampling mask 和 sampled-only MODIS 子集做出来**

因为这一步一旦稳定，后面的 `SY / TIC-LC / LC` 分类、`COT/CER` 提取、LUT 矫正、重跑 `Nd/LWP/Albedo` 就都会顺下去。
