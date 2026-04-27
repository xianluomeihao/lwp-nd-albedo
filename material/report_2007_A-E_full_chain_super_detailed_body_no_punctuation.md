# 2007 年全链路闭环超级详细汇报

## 1. 这份汇报要回答什么问题

这份汇报专门回答下面这几个问题

1.  2007 年这一整套全链路流程 究竟是从哪些原始数据开始的
2. 每一种原始数据里 我们到底用了哪些变量 这些变量各自代表什么物理量 后续起什么作用
3. 每一个阶段 A B C D E F G 到底干了什么
4. 每个阶段产出了什么文件 这些文件的每一列 每一个变量是什么意思
5. 每个阶段的产物 后续是怎么继续往下传的
6. 如果要画图 每一阶段应该画什么图 用哪些变量画 图想说明什么
7. 到 2007 年底 实际跑出了多少结果 哪些天缺失 为什么缺

这份文档尽量按 小白也能顺着读懂 的方式写 所以会同时讲

- 数据本身是什么
- 代码怎么处理它
- 产物长什么样
- 这些产物为什么对后续重要

---

## 2. 一句话总览：2007 年闭环流程到底在做什么

这条链路的目标可以概括成一句话

 先用 CloudSat CALIPSO 主动廓线识别出 高层薄冰云 TIC 下层低云 LC 的真实场景 再把这些主动卫星场景映射到 MODIS 的 1 日尺度格点上 提取出主动产品给出的 TIC LC 光学与几何信息 以及 MODIS 在同一区域给出的 假单层云 反演结果 生成马老师 LUT 矫正所需的 daily 交付表 随后再把 Ma LUT 轨道级矫正结果聚合成 daily 1 corrected 低云产品 并在 sampled 格点上计算 TIC shortwave bias demo 与 QA 结果

这条线里有两类数据源

-  主动产品链 2B CLDCLASS LIDAR 2B CWC RO 2B FLXHR LIDAR
-  被动产品链 MYD08 D3 日尺度 L3 产品 以及由它派生出来的 Nd albedo LWP 1L 日尺度 NetCDF

其中

- 主动产品负责回答 真实垂直结构是什么
- MODIS 负责回答 如果只看被动遥感 1 格点上会看到什么

因此这条链路真正有两个下游收口

- 第一层收口是 ma delivery YYYYMMDD csv 它把主动与被动信息合并到一张可交付给 Ma LUT 的 daily 表里
- 第二层收口是 MA LUT YYYYMMDD daily 1deg nc 和 TIC SWRF bias demo YYYYMMDD daily 1deg nc 它们把外部 LUT 矫正结果重新接回当前项目的 daily 1 统计链

---

## 3. 2007 年真实运行结果总览

### 3.1 2007 年最终跑出的文件量级

按 2007 年真实产物统计

| 阶段 | 产物目录 | 文件数 | 含义 |
|---|---|---:|---|
| Stage A | output catalog | 2 | 一个 CSV 一个 Parquet catalog |
| Stage B | output calipso sampling mask 2007 | 365 | 每天一个采样掩膜 |
| Stage C | output myd08 d3 calipso subset 2007 | 365 | 每天一个 MODIS 采样区子集 |
| Stage D | output tic lc mask 2007 | 354 | 只有存在 TIC LC case 的日期才会生成 |
| Stage D | output tic lc cases 2007 | 354 | 每天一个 case 表 |
| Stage E | output ma delivery 2007 | 352 | 严格 QC 后每天一个最终交付表 |
| Stage F | output ma lut daily 1deg 2007 | 353 | 每天一个 Ma LUT corrected daily 1 NetCDF |
| Stage G | output tic swrf bias demo 2007 | 353 | 每天一个 TIC shortwave bias demo daily 1 NetCDF |
| Stage G | output tic swrf bias demo figures 2007 | 5 | 2007 年 demo 配套图 |

### 3.2 2007 年 catalog 层面的总体情况

 2007 年 catalog 一共有 5080 条轨道级记录 pair status 统计如下

| pair status | 条数 | 含义 |
|---|---:|---|
| all present | 4702 | 三个主动产品都齐全 |
| missing flxhr | 134 | 缺 FLXHR 因此无法可靠提取主动 COT 和 SW TOA |
| missing cldclass flxhr | 242 | 缺 CLDCLASS 和 FLXHR |
| missing cwc ro flxhr | 2 | 缺 CWC RO 和 FLXHR |

### 3.3 2007 年 case 和最终 delivery 数量

| 指标 | 数值 |
|---|---:|
| Stage D 单层口径 case 总数 | 8 196 478 |
| Stage E 严格 QC 最终交付总行数 | 1 317 723 |
| Stage D 到 Stage E 被过滤掉的 case 数 | 6 878 755 |

这部分差值主要来自

- 严格口径只保留单层 TIC 单层 LC
-  pair status all present 的轨道默认被跳过
-  qc passed 1 还要求主动 TIC COT TIC CER 和白天 SW TOA 条件同时满足

### 3.4 2007 年 Stage E 严格交付缺失日期

按当前严格 qc passed 1 口径 2007 年最终 ma delivery 缺失 13 天 分成三类

-  no catalog active products 7 天
  -  20070318
  -  20070319
  -  20070320
  -  20070413
  -  20070414
  -  20070415
  -  20070724
-  no tic lc cases 4 天
  -  20070116
  -  20070425
  -  20070712
  -  20071016
-  catalog present but no all present pair 2 天
  -  20070914
  -  20070915

其中最后两天并不是 Stage D 没识别出场景 而是在严格主动产品要求下 没有任何轨道达到 all present 因此最终 delivery 为空

### 3.5 2007 年 Stage F / Stage G downstream 缺失日期

 Ma LUT daily 1 和 TIC shortwave bias demo 这两条 downstream 链路的缺失日期完全一致 都是 12 天

-  20070116
-  20070318
-  20070319
-  20070320
-  20070413
-  20070414
-  20070415
-  20070425
-  20070712
-  20070914
-  20070915
-  20071016

它和 Stage E 严格交付缺失表最大的区别是

-  20070724 虽然没有 Stage E 严格 delivery 但当天仍然有 Ma LUT 结果 因此 Stage F G 可以生成产物
-  20070914 和 20070915 虽然 Stage D 有 case 但没有可用的 Ma LUT daily 结果 因此 Stage F G 仍然缺失

---

## 4. 整个链路里的基础坐标体系与关键概念

### 4.1 统一空间网格：1° × 1° 全球格点

整个全链路闭环最终都要落到统一的 1 全球格点上

脚本里定义的坐标为

-  lat 89 5 88 5 89 5
-  lon 179 5 178 5 179 5

也就是说

- 纬向共 180 行
- 经向共 360 列

行列号与经纬度的关系

-  grid row abs floor lat 90
-  grid col floor lon 180
-  grid lat 89 5 grid row
-  grid lon 179 5 grid col

所以所有 daily 掩膜 daily 子集 daily TIC LC mask 都是统一的 180 360 网格

### 4.2 什么是 orbit_key

 orbit key 是三种主动产品之间做轨道配对的主键

例如

 2007001005141 03607

它出现在

-  2B CLDCLASS LIDAR 文件名开头
-  2B CWC RO 文件名开头
-  2B FLXHR LIDAR 文件名开头

只要三种产品前缀一样 就认为它们属于同一条轨道 同一批 profile

### 4.3 什么是 TIC-LC

本项目里 TIC LC 指的是

- 上层有 TIC Thin Ice Cloud 高层薄冰云
- 下层有 LC Low Cloud 低云
- 中间没有别的 多余有效云层 掺进来

代码里的判定规则是

1. 低云层 LC

-  CloudLayerType 4 5 6
- 默认不含 7 即 Nimbostratus 默认关闭
-  CloudPhase 3 即液态
-  LC top km 3 0
- 必须且只能有一层满足条件的低云

2. 高层薄冰云 TIC

-  CloudLayerType 1 即 Cirrus
-  CloudPhase 1 即冰相
-  TIC top km 7 0
-  TIC base km LC top km

3. 结构纯净性要求

- 只允许出现 这一个低云层 一个或多个满足条件的 TIC 层
- 如果还存在别的有效云层 则整条 profile 不算 TIC LC

这套规则非常关键 因为 Stage D 的 case 表和 Stage E 的 delivery 表 都是从这一步筛出来的

---

## 5. 输入数据总表：每一种源数据是什么、用到了哪些变量

这一节只讲 真正进入全链路主链的输入数据

---

## 5.1 主动产品 1：2B-CLDCLASS-LIDAR

### 5.1.1 文件来源

- 根目录 G 2BCLDCLASS LIDAR
- 日目录形式 YYYY YYYY MM DD hdf
- 示例文件
   2007001005141 03607 CS 2B CLDCLASS LIDAR GRANULE P1 R05 E02 F00 hdf

### 5.1.2 这个产品在链路里的作用

它是 整个主动链里最核心的 几何结构识别器

它负责告诉我们

- 这条 profile 上有没有云
- 有几层云
- 每一层云的顶高 底高
- 每一层是什么云型
- 每一层是什么相态
- 每一层覆盖率是多少

所以

- Stage A 用它来判断轨道有没有对应文件
- Stage B 用它的 Latitude Longitude 做 daily 采样掩膜
- Stage D 用它识别 TIC LC 场景
- Stage E 用它提供 DEM 层高 云型 云相态等上下文信息

### 5.1.3 A-E 中实际使用的变量

| 变量名 | 数据位置 | 形状 | 含义 | 单位 取值 | 在后续中的作用 |
|---|---|---:|---|---|---|
| Latitude | VData | n profile | 每条 profile 的纬度 | 度 | Stage B D E 定位到 1 格点 |
| Longitude | VData | n profile | 每条 profile 的经度 | 度 | Stage B D E 定位到 1 格点 |
| DEM elevation | VData | n profile | 地形高程 | 近似可理解为 m | Stage E 输出 DEM |
| CloudLayerType | SDS | n profile 10 | 每层云的云型代码 | 整数代码 | Stage D 用它识别低云 卷云 |
| CloudLayerTop | SDS | n profile 10 | 每层云顶高度 | km | Stage D 判定 TIC LC 几何结构 Stage E 输出层高 |
| CloudLayerBase | SDS | n profile 10 | 每层云底高度 | km | Stage D 判定层间上下关系 Stage E 输出层高 |
| CloudPhase | SDS | n profile 10 | 每层云相态代码 | 整数代码 | Stage D 区分冰云 液态云 |
| CloudFraction | SDS | n profile 10 | 每层云分数 覆盖率 | 0 1 或缺测填充值 | Stage D Stage E 输出 TIC fraction LC fraction |

### 5.1.4 代码里真正依赖的云型代码

当前项目真正写死在判定逻辑里的云型代码是

| 代码 | 含义 | 在本项目里的作用 |
|---|---|---|
| 1 | Cirrus | 作为 TIC 候选层 |
| 4 | Stratus | 作为 LC 候选层 |
| 5 | Stratocumulus | 作为 LC 候选层 |
| 6 | Cumulus | 作为 LC 候选层 |
| 7 | Nimbostratus | 默认不纳入 LC 保留开关 |

### 5.1.5 代码里真正依赖的相态代码

当前项目真正用到的相态代码只有

| 代码 | 含义 | 用途 |
|---|---|---|
| 1 | 冰相 | TIC 必须是冰相 |
| 3 | 液态 | LC 必须是液态 |

> 这里最重要的是 本链路并不是 把所有云都用上 而是只把跟 TIC LC 物理故事线有关的云型和相态挑出来

---

## 5.2 主动产品 2：2B-CWC-RO

### 5.2.1 文件来源

- 根目录 G 2B CWC RO P1 R05
- 日目录形式 YYYY DOY hdf
- 示例文件
   2007001005141 03607 CS 2B CWC RO GRANULE P1 R05 E02 F00 hdf

### 5.2.2 这个产品在链路里的作用

这个产品在本项目里最重要的作用是

 给出主动廓线意义下的有效半径 CER

更具体一点

- 对高层冰云 TIC 使用 RO ice effective radius
- 对低层液态云 LC 使用 RO liq effective radius

所以它几乎是 Stage E 中 TIC CER LC CER active 的唯一来源

### 5.2.3 A-E 中实际使用的变量

| 变量名 | 数据位置 | 形状 | 含义 | 单位 取值 | 在后续中的作用 |
|---|---|---:|---|---|---|
| Latitude | VData | n profile | profile 纬度 | 度 | 主要用于调试 对齐检查 |
| Longitude | VData | n profile | profile 经度 | 度 | 主要用于调试 对齐检查 |
| RO CWC status | VData | n profile | CWC 反演状态标志 | 状态码 | 当前主链未直接用于筛选 保留为辅助信息 |
| Height | SDS | n profile 125 | 垂直层中心高度 | 原始为 m 代码转成 km | Stage E 用它把 CWC 垂直层对齐到 TIC LC 高度范围 |
| RO ice effective radius | SDS | n profile 125 | 冰相有效半径 | 原始缩放后为 μm | Stage E 计算 TIC CER |
| RO liq effective radius | SDS | n profile 125 | 液态有效半径 | 原始缩放后为 μm | Stage E 计算 LC CER active |

### 5.2.4 它在 Stage E 中怎么被用

Stage E 会

1. 读取 case 表中某个 profile 的 TIC top km TIC base km
2. 在 Height 垂直层中找到对应的高度区间
3. 提取该高度范围内的 RO ice effective radius
4. 仅保留 0 的有效值
5. 求平均 得到 TIC CER

低云 LC 同理 只是把变量换成 RO liq effective radius

因此

-  TIC CER bin count 该层匹配到的总垂直 bin 数
-  TIC CER valid bin count 其中有效半径大于 0 的 bin 数

这两个 QA 字段可以帮助我们区分

- 是真的没有有效 CER
- 还是高度上根本没匹配到 bin

---

## 5.3 主动产品 3：2B-FLXHR-LIDAR

### 5.3.1 文件来源

- 根目录 G 2B FLXHR LIDAR P2 R05
- 日目录形式 YYYY DOY hdf
- 示例文件
   2007001005141 03607 CS 2B FLXHR LIDAR GRANULE P2 R05 E02 F00 hdf

### 5.3.2 这个产品在链路里的作用

这个产品在本项目里的核心作用有两个

1. 提供 主动廓线意义下的云光学厚度 COT
2. 提供 短波入射太阳辐射 SW TOA

所以它是 Stage E 中

-  TIC COT
-  LC COT active
-  SW TOA

的主要来源

### 5.3.3 A-E 中实际使用的变量

| 变量名 | 数据位置 | 形状 | 含义 | 单位 取值 | 在后续中的作用 |
|---|---|---:|---|---|---|
| Latitude | VData | n profile | profile 纬度 | 度 | 对齐检查 |
| Longitude | VData | n profile | profile 经度 | 度 | 对齐检查 |
| FD TOA IncomingSolar | VData | n profile | 顶层入射太阳短波辐射 | 代码中 10 后使用 | Stage E 输出 SW TOA |
| Solar zenith angle | VData | n profile | 轨道时刻太阳天顶角 | 代码中 10 后为度 | SW TOA 质量控制辅助 |
| Albedo | VData | n profile | 表面反照率 | 原始单位随产品定义 | 当前主链未进入最终交付 |
| Height | SDS | n profile 125 | 垂直高度层 | 原始 m 代码转成 km | Stage E 把 FLXHR 的垂直层对齐到 TIC LC 高度范围 |
| COD | SDS | 2 n profile 126 | 云光学厚度廓线 | 当前只用第 0 层索引 即短波通道 | Stage E 计算 TIC COT 和 LC COT active |

### 5.3.4 `COD` 在本项目里怎么用

代码里读取的是

-  COD 0

也就是短波相关那一套垂直 COD

Stage E 的计算逻辑是

1. 先根据 TIC base km TIC top km 或 LC base km LC top km
2. 在 Height 垂直层里找到对应列
3. 为了避免边界卡得太死 再把上下边界各扩一个 bin
4. 从 COD 中提取这些 bin 的值
5. 只保留 0 的值
6. 求和后再 1000

所以

-  TIC COT sum valid COD bins 1000
-  LC COT active sum valid COD bins 1000

QA 字段含义

| 字段 | 含义 |
|---|---|
| COT bin count | 该层几何范围最终选中了多少个垂直 bin |
| COT valid bin count | 其中有多少个 bin 值 0 |
| COT positive bin count | 其中有多少个 bin 值 0 |

这几个字段非常重要 因为它们能区分两种情况

-  COT NaN 通常说明没有可用 bin 或全是无效值
-  COT 0 且 valid bin count 0 说明确实匹配到了层 但该层 COD 原始值全是 0

### 5.3.5 `SW_TOA` 在本项目里的定位

 SW TOA 来源于 FD TOA IncomingSolar

它在本项目里不是 LUT 的最核心输入 但有两个很重要的作用

1. 帮助区分短波条件是否可用
2. 为后续 shortwave bias demo 和 forcing 分析提供辐射背景信息

解释这个字段时要注意

- 它是 CloudSat FLXHR 轨道时刻 的入射太阳短波
- 它不是 MODIS 日均太阳角的直接等价物
- 夜间或无效情况下 按处理版本不同 可能表现为 0 或 NaN

---

## 5.4 被动产品 4：MODIS MYD08_D3 原始 HDF

### 5.4.1 文件来源

原始 daily HDF 来源是 MYD08 D3 Collection 6 1

在本项目里实际使用的位置有两类

-  H MYD YYYY MYD08 D3 AYYYYDDD hdf
- 或本地副本 D pyproject lwp nd albedo data MYD08 D3 AYYYYDDD hdf

### 5.4.2 这个产品在链路里的作用

MYD08 D3 在本项目里分成两类用途

1.  上游派生用途
   用它生成 daily global 的 Nd LWP albedo 1L NetCDF

2.  Stage E 场景上下文用途
   对每个 TIC LC case 补充 MODIS 在同一个 1 格点上的

- 综合云光学厚度
- 云顶压力
- 云顶高度
- 云量
- 太阳天顶角 方位角
- 传感器天顶角 方位角

### 5.4.3 Stage E 中直接读取的原始 HDF 变量

| 原始变量名 | 含义 | 单位 | 在 Stage E 中输出到哪里 |
|---|---|---|---|
| Cloud Optical Thickness Combined Mean | 综合云光学厚度日均值 | 1 | MODIS COT |
| Cloud Top Pressure Day Mean | 白天云顶压力日均值 | hPa | MODIS CTP hPa |
| Cloud Top Height Mean | 云顶高度日均值 | m | MODIS CTH |
| Cloud Fraction Day Mean | 白天云量日均值 | 1 | MODIS CF |
| Solar Zenith Mean | 白天太阳天顶角日均值 | 度 | MODIS Solar Zenith |
| Solar Azimuth Mean | 白天太阳方位角日均值 | 度 | MODIS Solar Azimuth |
| Sensor Zenith Mean | 传感器天顶角日均值 | 度 | MODIS Sensor Zenith |
| Sensor Azimuth Mean | 传感器方位角日均值 | 度 | MODIS Sensor Azimuth |
| XDim | 经向坐标 | 度 | 上游派生产品使用 |
| YDim | 纬向坐标 | 度 | 上游派生产品使用 |

### 5.4.4 这些字段在交付里的意义

最需要注意的是下面两组变量

1.  MODIS COT MODIS CTP hPa MODIS CTH MODIS CF

- 这是 MODIS 对该 1 格点整体场景的被动反演背景
- 用于描述这个格点整体看上去是什么云场景

2.  MODIS COT LC MODIS CER LC

- 这是 本项目真正关心的 MODIS 把 TIC LC 当单层液态云时给出的 COT CER
- 它来自上游派生 NetCDF 里的 tau 1l 和 re 1l
- 它是马老师 LUT 矫正链的关键输入之一

---

## 5.5 上游 prerequisite：MYD08_D3 daily derived NetCDF

> 严格说 这一步不属于当前 Stage A G 正式阶段本身 而是 Stage C 的前置条件
> 但如果不把这一步讲清楚 后面 MODIS COT LC MODIS CER LC Nd albedo LWP 就无法解释

### 5.5.1 文件来源

- 目录 output myd08 d3 derived YYYY
- 文件名示例
   MYD08 D3 A2007001 061 2018037033939 derived nc

### 5.5.2 这个文件是怎么来的

它是由脚本 scripts process myd08 d3 l3 py 从原始 MYD08 D3 HDF 计算出来的

这个脚本做了三件事

1. 读取 MODIS 的液态云和单层液态云变量
2. 做统一 QC
3. 计算 Nd 和 albedo

### 5.5.3 QC 规则

对每个格点 会要求同时满足

-  tau 0
-  tau 150
-  re 4 μm
-  re 30 μm
-  LWP 0
-  retrieval fraction 0 1
- 由公式算出的 Nd 1500 cm 3

不满足就设为无效

### 5.5.4 上游派生公式

#### 1. Nd

脚本使用的公式是

 Nd m 3 alpha sqrt f ad sqrt tau re m 2 5

其中

-  alpha 1 4067e 5
- 还保留了 legacy alpha 1 37e 5
-  f ad 同时算了两套 1 0 和 0 8

最终保存为

-  nd liquid fad1p0
-  nd liquid fad0p8
-  nd 1l fad1p0
-  nd 1l fad0p8

#### 2. Albedo

脚本使用的公式是

 A tau tau gamma

其中

-  gamma 7 7

最终保存为

-  albedo liquid
-  albedo 1l

### 5.5.5 这个 derived.nc 中的变量是什么意思

| 变量名 | 含义 | 单位 | 后续作用 |
|---|---|---|---|
| re liquid | 经过 QC 的液态云有效半径 | μm | 描述标准液态云产品 |
| tau liquid | 经过 QC 的液态云光学厚度 | 1 | 描述标准液态云产品 |
| lwp liquid | 经过 QC 的液态云液水路径 | g m 2 | 后续可用于 LWP 分析 |
| retrieval fraction liquid | 经过 QC 的液态云检索比例 | 1 | 质量控制参考 |
| albedo liquid | 基于 tau liquid 推得的云反照率 | 1 | 后续 corrected 背景场和 forcing 分析使用 |
| nd liquid fad1p0 | 标准液态云 Nd f ad 1 0 | cm 3 | 后续 corrected 背景场和 forcing 分析使用 |
| nd liquid fad0p8 | 标准液态云 Nd f ad 0 8 | cm 3 | 敏感性分析 |
| re 1l | 单层液态云有效半径 | μm | Stage E 直接作为 MODIS CER LC 来源 |
| tau 1l | 单层液态云光学厚度 | 1 | Stage E 直接作为 MODIS COT LC 来源 |
| lwp 1l | 单层液态云液水路径 | g m 2 | 后续矫正前后 LWP 计算的重要比较对象 |
| retrieval fraction 1l | 单层液态云检索比例 | 1 | 单层云质量控制参考 |
| albedo 1l | 基于 tau 1l 计算的单层云反照率 | 1 | 后续矫正前后 albedo 对比的重要对象 |
| nd 1l fad1p0 | 单层液态云 Nd f ad 1 0 | cm 3 | 后续矫正前后 Nd 对比的重要对象 |
| nd 1l fad0p8 | 单层液态云 Nd f ad 0 8 | cm 3 | 敏感性分析 |
| qc valid liquid | 标准液态云 QC 有效标记 | 0 1 | 筛掉无效格点 |
| qc valid 1l | 单层液态云 QC 有效标记 | 0 1 | 筛掉无效格点 |

### 5.5.6 为什么 Stage E 只取 `tau_1l` 和 `re_1l`

因为我们要提取的是

 MODIS 没看到 TIC 把整个场景当单层液态云时给出的光学厚度和有效半径

所以

-  MODIS COT LC tau 1l
-  MODIS CER LC re 1l

它们正好是 假单层云 这个故事里最贴切的 MODIS 量

---

## 5.6 外部矫正产品：Ma LUT 轨道级 CSV

### 5.6.1 文件来源

这部分不是卫星原始 Level 产品 而是马老师基于 Stage E 交付表和外部查找表矫正后回传的轨道级结果文件 目录是

-  ma 2007 csv

每个 CSV 对应一条主动轨道或一个轨道片段 里面已经包含了针对低云 COT CER 的 raw corrected 结果

### 5.6.2 这个产品在链路里的作用

如果说 Stage E 的目标是 给 Ma LUT 提供可矫正的 skeleton 那么 Ma CSV 的目标就是

1. 把每条轨道上的低云 COT CER 矫正结果送回来
2. 让当前项目可以重新回到 daily 1 统计口径
3. 在 corrected COT CER 基础上重算 LWP Nd albedo
4. 为后续 sampled grid TIC shortwave bias demo 提供 raw corrected 低云背景场

### 5.6.3 Stage F 中实际使用的关键字段

| 字段名 | 含义 | 在 Stage F 中怎么用 |
|---|---|---|
| lat | profile 纬度 | 映射到 1 目标格点 |
| lon | profile 经度 | 映射到 1 目标格点 |
| COT liq | 原始 MODIS 低云液态光学厚度 | 作为 cot liq raw 聚合来源 |
| CER liq | 原始 MODIS 低云液态有效半径 | 作为 cer liq raw 聚合来源 |
| COT liq corr | LUT 矫正后的低云液态光学厚度 | 作为 cot liq corr 聚合来源 |
| CER liq corr | LUT 矫正后的低云液态有效半径 | 作为 cer liq corr 聚合来源 |
| COT ice | 上层冰云光学厚度 | 作为背景说明量 可统计 cot ice mean |
| 轨道日期信息 | 轨道所属日期 | 决定写入哪一天的 daily 1 NetCDF |

这些字段并不是先并回严格 ma delivery 才能使用 而是直接以 ma csv 为主输入 独立聚合成 daily corrected 产品

### 5.6.4 为什么 Stage F 不再把 strict delivery 当唯一骨架

2007 年实测匹配关系说明

- Ma 文件和 Stage D case 的 profile 级匹配率约 93 02
- Ma 文件和严格 ma delivery 的 profile 级匹配率约 29 69

这意味着

- Ma 文件本质上仍然覆盖大量有效场景
- 但它并不等价于 严格交付留下来的那一小部分样本
- 如果强行把 strict delivery 当唯一骨架 会把大量可用 Ma 矫正结果提前丢掉

所以正确做法是 Stage E 负责生成给 Ma LUT 的严格交付表 Stage F 则以回传的 Ma CSV 自身为主输入 重新聚合 daily corrected 低云产品

---

## 6. Stage A：建立主动产品统一轨道索引

### 6.1 Stage A 要解决什么问题

三种主动产品分散在不同目录里

-  CLDCLASS 按 YYYY MM DD
-  CWC RO 按 DOY
-  FLXHR 按 DOY

Stage A 的任务是

 把同一天 同一轨道的三种产品对应起来 形成一个统一 catalog

如果没有这一步 后面就没法知道

- 哪个 CLDCLASS 对应哪个 CWC RO
- 哪个 CLDCLASS 对应哪个 FLXHR
- 某条轨道到底缺了哪个产品

### 6.2 Stage A 的输入

-  G 2BCLDCLASS LIDAR
-  G 2B CWC RO P1 R05
-  G 2B FLXHR LIDAR P2 R05

### 6.3 Stage A 的核心处理逻辑

1. 按天扫描三个目录
2. 从文件名中截取 orbit key
3. 以 orbit key 为键 把三类文件路径挂到同一个字典里
4. 根据是否缺文件 生成 pair status

#### Stage A 流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    subgraph AIN["输入数据"]
        A1["2B-CLDCLASS-LIDAR<br/>按日期目录扫描"]
        A2["2B-CWC-RO<br/>按 DOY 目录扫描"]
        A3["2B-FLXHR-LIDAR<br/>按 DOY 目录扫描"]
    end
    A1 --> B["按天汇总 3 类主动产品文件"]
    A2 --> B
    A3 --> B
    B --> C["从文件名提取 orbit_key"]
    C --> D["按 orbit_key 合并为同一条轨道记录"]
    D --> E["写入 3 个源文件路径<br/>cldclass / cwc_ro / flxhr"]
    E --> F["判断配对状态<br/>all_present / missing_*"]
    F --> G["输出 catalog<br/>active_product_index_*.csv / parquet"]
    G --> H["供 Stage B / Stage D / Stage E 统一调用"]
    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A1,A2,A3 input;
    class B,C,D,E,F process;
    class G output;
    class H downstream;
```

### 6.4 Stage A 的输出文件

-  active product index 20070101 20071231 csv
-  active product index 20070101 20071231 parquet

### 6.5 Stage A 输出表每一列是什么意思

| 列名 | 含义 | 后续作用 |
|---|---|---|
| date | 日期 格式 YYYY MM DD | 所有后续阶段按天筛选 |
| year | 年份 | 输出目录组织 |
| doy | 年内日序号 | 对应原始目录结构 |
| orbit key | 轨道主键 | 配对 CLDCLASS CWC FLXHR |
| cldclass file | 对应 CLDCLASS 文件路径 | Stage B D E 都要用 |
| cwc ro file | 对应 CWC RO 文件路径 | Stage E 用于提取 CER |
| flxhr file | 对应 FLXHR 文件路径 | Stage E 用于提取 COT SW TOA |
| pair status | 三产品配对状态 | Stage E 默认只保留 all present |

### 6.6 Stage A 产物对后续的作用

它是后续所有阶段的 总索引

- Stage B 从 catalog 找当天所有 cldclass file
- Stage D 从 catalog 找当天所有 cldclass file
- Stage E 从 catalog 找 case 对应的 cldclass cwc flxhr

### 6.7 Stage A 最适合画什么图

#### 图 A1：每日轨道数时间序列

- 横轴 date
- 纵轴 当天 catalog 行数
- 数据来源 catalog 表本身
- 作用 看哪几天轨道数异常少甚至为 0

#### 图 A2：`pair_status` 堆叠柱状图

- 横轴 date
- 纵轴 轨道数
- 分颜色 all present missing flxhr
- 作用 看缺测主要发生在哪一种产品

### 6.8 Stage A 实际生成的总览图、子图含义与配套流程图

图文件位置 output stage a e figures 2007 stageA catalog overview 2007 png

![Stage A 总览图](../output/stage_a_e_figures/2007/stageA_catalog_overview_2007.png)

#### 6.8.1 这张图的 4 个子图分别在说什么

-  左上 A1 Daily orbit pair records
  - 数据来源 Stage A catalog 的 date
  - 画法 按天统计 catalog 行数
  - 含义 表示每天成功纳入统一轨道索引的主动轨道记录总数 先看全年是否存在 某天几乎没有轨道 这种上游缺测日

-  右上 A2 Daily pair status composition
  - 数据来源 Stage A catalog 的 date pair status
  - 画法 按天对 all present missing flxhr missing cldclass flxhr 做堆叠面积图
  - 含义 表示每天轨道配对质量的构成 能直接看出缺的是哪类产品 以及缺测是偶发还是持续

-  左下 A3 Annual pair status totals
  - 数据来源 Stage A catalog 的 pair status
  - 画法 全年按状态汇总计数
  - 含义 表示 2007 全年主动产品配对质量的整体结构 是后面解释 为什么某些天无法进入 Stage E 的第一张总账图

-  右下 A4 Monthly all present ratio
  - 数据来源 Stage A catalog 的 pair status
  - 画法 按月统计 all present 占比
  - 含义 表示每个月 三个主动产品都齐全 的比例 用来判断全年不同月份的数据完整性是否稳定

#### 6.8.2 Stage A 配套流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    A["输入<br/>G 盘主动产品目录<br/>CLDCLASS / CWC-RO / FLXHR"] --> B["按文件名前缀提取 orbit_key"]
    B --> C["按 orbit_key 配对三种主动产品"]
    C --> D["标记 pair_status<br/>all_present / missing_*"]
    D --> E["输出<br/>active_product_index_20070101_20071231.csv"]
    E --> F["下游用途<br/>Stage B 找 cldclass_file<br/>Stage D/E 回查源文件"]
    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A input;
    class B,C,D process;
    class E output;
    class F downstream;
```

---

## 7. Stage B：生成 CALIPSO/CloudSat daily 采样区掩膜

### 7.1 Stage B 要解决什么问题

虽然 MODIS 是全球 1 daily 数据 但主动卫星不是全球完整覆盖 而是沿轨 profile 采样

所以必须先回答

 在 2007 01 01 这一天 主动产品到底扫到了哪些 1 格点

Stage B 就是专门做这件事

### 7.2 Stage B 的输入

- Stage A catalog
-  CLDCLASS 中的 Latitude Longitude

### 7.3 Stage B 的核心处理逻辑

对每一天

1. 从 catalog 取出当天所有 cldclass file
2. 读取每个 profile 的 lat lon
3. 用统一 1 网格规则 把每个 profile 映射到 grid row grid col
4. 对每个格点累加 profile 数
5. 生成
   -  sampled mask 该格点当天是否被扫到
   -  sample count 该格点当天共扫到多少条 profile

#### Stage B 流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    A["输入<br/>Stage A catalog"] --> B["按天筛选当天所有 cldclass_file"]
    B --> C["逐轨道读取 CLDCLASS<br/>Latitude / Longitude"]
    C --> D["把每条 profile 映射到 1° 格点<br/>grid_row / grid_col"]
    D --> E["按格点累计 profile 数"]
    E --> F["生成 sample_count"]
    F --> G["由 sample_count > 0 生成 sampled_mask"]
    G --> H["输出 daily mask nc<br/>CALIPSO_sampling_mask_YYYYMMDD.nc"]
    H --> I["供 Stage C 裁剪 MODIS daily 结果"]
    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A input;
    class B,C,D,E,F,G process;
    class H output;
    class I downstream;
```

### 7.4 Stage B 的输出文件

每天一个

-  CALIPSO sampling mask YYYYMMDD nc

### 7.5 Stage B 输出 nc 的变量说明

| 变量名 | 维度 | 含义 | 单位 | 后续作用 |
|---|---|---|---|---|
| time | time | 日期时间坐标 | CF 时间单位 | 统一时间索引 |
| lat | lat | 1 纬度中心 | degrees north | 绘图 定位 |
| lon | lon | 1 经度中心 | degrees east | 绘图 定位 |
| sampled mask | time lat lon | 是否被主动卫星扫到 | 0 1 | Stage C 用它屏蔽未采样区域 |
| sample count | time lat lon | 该格点当天有多少条 profile | count | 采样密度参考 也可做权重 质量指示 |

### 7.6 Stage B 的关键全局属性

| 属性名 | 含义 |
|---|---|
| source file count | 当天使用了多少个 CLDCLASS 轨道文件 |
| profile count total | 当天总共纳入了多少条有效 profile |
| grid shape | 网格大小 固定 180x360 |
| orbit keys | 当天参与构建的轨道列表 |

### 7.7 Stage B 产物对后续的作用

它是 Stage C 的输入掩膜

如果没有这个 mask

- 就没法把全球 daily MODIS 结果裁成 只在主动采样区有效 的子集

### 7.8 Stage B 最适合画什么图

#### 图 B1：当天 `sampled_mask` 全球分布图

- 数据 sampled mask 0
- 画法 全球 pcolormesh lon lat sampled mask
- 作用 看当天主动卫星扫到了哪些地方

#### 图 B2：当天 `sample_count` 全球分布图

- 数据 sample count 0
- 画法 全球 pcolormesh lon lat sample count
- 作用 看主动采样密度高低

#### 图 B3：全年 `sampled_grid_count` 时间序列

- 每天统计 sampled mask sum
- 横轴 日期
- 纵轴 当天被扫到的格点数
- 作用 看全年采样覆盖是否稳定 哪些天是零值天

### 7.9 Stage B 实际生成的总览图、子图含义与配套流程图

图文件位置 output stage a e figures 2007 stageB sampling overview 2007 png

![Stage B 总览图](../output/stage_a_e_figures/2007/stageB_sampling_overview_2007.png)

#### 7.9.1 这张图的 4 个子图分别在说什么

-  左上 B1 Sampled mask on 2007 01 01
  - 数据来源 CALIPSO sampling mask 20070101 nc 的 sampled mask
  - 画法 全球 pcolormesh lon lat sampled mask
  - 含义 只回答一件事 当天哪些 1 格点被主动卫星扫到了 图上那一条条弧形轨迹 就是沿轨采样映射到 1 网格后的 footprint

-  右上 B2 Profile count on 2007 01 01
  - 数据来源 同一天 nc 的 sample count
  - 画法 对 sample count 0 的格点做对数色标绘图
  - 含义 不仅看 扫没扫到 还看 每个格点扫到了多少条 profile 也就是主动采样密度

-  左下 B3 Daily sampled 1 degree grids
  - 数据来源 全年每个 daily mask 的 sampled mask
  - 画法 每天统计 sampled mask 0 的格点数
  - 含义 表示全年每天实际覆盖到多少个 1 格点 适合发现采样异常日和全年覆盖稳定性

-  右下 B4 Daily CALIPSO profiles on sampled grids
  - 数据来源 全年每个 daily mask 的 sample count
  - 画法 每天统计所有格点上的 sample count 总和
  - 含义 表示当天实际落入 1 网格统计中的 profile 总数 是比 格点数 更细一级的采样强度指标

#### 7.9.2 Stage B 配套流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    A["输入<br/>Stage A catalog"] --> B["按天取出所有 cldclass_file"]
    B --> C["读取 CLDCLASS 的 Latitude / Longitude"]
    C --> D["映射到统一 1° 网格<br/>grid_row / grid_col"]
    D --> E["累计每个格点的 profile 数"]
    E --> F["输出 1<br/>sample_count"]
    F --> G["输出 2<br/>sampled_mask = sample_count > 0"]
    G --> H["写出<br/>CALIPSO_sampling_mask_YYYYMMDD.nc"]
    H --> I["下游用途<br/>Stage C 裁剪 MODIS daily 结果"]
    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A input;
    class B,C,D,E,F,G process;
    class H output;
    class I downstream;
```

---

## 8. Stage C：从全球 daily MODIS 结果切出 CALIPSO 采样区子集

### 8.1 Stage C 要解决什么问题

MODIS global daily 结果是全球满图 但主动产品只在部分格点有采样

如果直接把全球 MODIS daily 拿去和主动产品对接 会产生两个问题

1. 大量格点主动卫星根本没扫到
2. 后面 case 与 MODIS 的比较会夹杂很多 无主动约束 的区域

所以 Stage C 的目标是

 把 MODIS global daily NetCDF 裁成 只有主动采样区保留 其他格点设成 NaN 的 daily 子集

### 8.2 Stage C 的输入

- Stage B 的 CALIPSO sampling mask YYYYMMDD nc
- 上游 prerequisite 的 MYD08 D3 derived nc

### 8.3 Stage C 的核心处理逻辑

对每一天

1. 读取 sampled mask
2. 读取当天 global derived nc 中所有 time lat lon 变量
3. 对浮点变量
   - 采样区保留原值
   - 非采样区设为 NaN
4. 对整型变量
   - 采样区保留原值
   - 非采样区设为 0
5. 把结果连同 sampled mask sample count 一起写成新 nc

#### Stage C 流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    A["输入<br/>Stage B sampled_mask nc"] --> E["读取 sampled_mask / sample_count"]
    B["输入<br/>global daily derived.nc"] --> F["读取当天全部 (time, lat, lon) 变量"]
    E --> G["按 sampled_mask 对变量做掩膜"]
    F --> G
    G --> H["浮点变量：非采样区设为 NaN"]
    G --> I["整型变量：非采样区设为 0"]
    H --> J["写出 subset nc"]
    I --> J
    J["输出<br/>MYD08_D3_AYYYYDDD_calipso_subset.nc"] --> K["供 Stage E 提取<br/>MODIS_COT_LC / MODIS_CER_LC"]
    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A,B input;
    class E,F,G,H,I process;
    class J output;
    class K downstream;
```

### 8.4 Stage C 输出文件

每天一个

-  MYD08 D3 AYYYYDDD calipso subset nc

### 8.5 Stage C 输出 nc 的变量说明

Stage C 输出会继承 derived nc 的全部核心变量 并新增采样掩膜变量

#### 8.5.1 坐标与掩膜变量

| 变量名 | 含义 | 后续作用 |
|---|---|---|
| time | 日期坐标 | 文件时间索引 |
| lat | 纬度 | 绘图 定位 |
| lon | 经度 | 绘图 定位 |
| sampled mask | 主动采样区掩膜 | 说明哪些格点被保留 |
| sample count | 主动 profile 个数 | 采样密度参考 |

#### 8.5.2 标准液态云变量

| 变量名 | 含义 | 后续作用 |
|---|---|---|
| re liquid | 标准液态云有效半径 | 后续可做对照分析 |
| tau liquid | 标准液态云光学厚度 | 后续可做对照分析 |
| lwp liquid | 标准液态云液水路径 | 后续矫正前后 LWP 对比 |
| retrieval fraction liquid | 标准液态云检索比例 | QC 参考 |
| albedo liquid | 标准液态云反照率 | 后续矫正前后 albedo 对比 |
| nd liquid fad1p0 | 标准液态云 Nd | 后续 ACI 分析 |
| nd liquid fad0p8 | 标准液态云 Nd 敏感性版本 | 敏感性分析 |

#### 8.5.3 单层液态云变量

| 变量名 | 含义 | 后续作用 |
|---|---|---|
| re 1l | 单层液态云有效半径 | Stage E 直接作为 MODIS CER LC 来源 |
| tau 1l | 单层液态云光学厚度 | Stage E 直接作为 MODIS COT LC 来源 |
| lwp 1l | 单层液态云液水路径 | 后续矫正前后 LWP 的核心比较对象 |
| retrieval fraction 1l | 单层液态云检索比例 | 质量控制参考 |
| albedo 1l | 单层液态云反照率 | 矫正前 albedo 核心比较对象 |
| nd 1l fad1p0 | 单层液态云 Nd | 矫正前 Nd 核心比较对象 |
| nd 1l fad0p8 | 单层液态云 Nd 敏感性版本 | 敏感性分析 |

#### 8.5.4 QC 变量

| 变量名 | 含义 |
|---|---|
| qc valid liquid | 标准液态云格点是否通过 QC |
| qc valid 1l | 单层液态云格点是否通过 QC |

### 8.6 Stage C 产物对后续的作用

Stage E 真正直接读取的是

-  tau 1l
-  re 1l

也就是

-  MODIS COT LC
-  MODIS CER LC

但从更大的项目视角看 Stage C 也为后续 矫正前后 Nd albedo LWP 重算 准备了同一采样区下的一整套背景格点数据

### 8.7 Stage C 最适合画什么图

#### 图 C1：`tau_1l` 子集地图

- 数据 tau 1l 0
- 画法 全球 pcolormesh
- 特征 只有主动采样区有值 其余格点 NaN

#### 图 C2：`re_1l` 子集地图

- 数据 re 1l 0
- 用途 看后续 MODIS CER LC 的空间分布基础

#### 图 C3：子集前后对比图

- 左图 global derived 的 tau 1l
- 右图 subset 的 tau 1l
- 作用 证明 Stage C 干的是 裁剪采样区 而不是重新反演

### 8.8 Stage C 实际生成的总览图、子图含义与配套流程图

图文件位置 output stage a e figures 2007 stageC subset overview 2007 png

![Stage C 总览图](../output/stage_a_e_figures/2007/stageC_subset_overview_2007.png)

#### 8.8.1 这张图的 4 个子图分别在说什么

-  左上 C1 Global tau 1l
  - 数据来源 global derived nc 的 tau 1l
  - 含义 表示如果不做 Stage C 裁剪 MODIS 假单层低云光学厚度在全球每天本来就是满图分布

-  右上 C2 Sampled grid tau 1l
  - 数据来源 MYD08 D3 A2007001 calipso subset nc 的 tau 1l
  - 含义 表示经过 Stage C 之后 只保留主动采样区格点 其余格点全部置空 所以图上只剩沿轨采样对应区域

-  左下 C3 Global re 1l
  - 数据来源 global derived nc 的 re 1l
  - 含义 表示全球假单层低云有效半径背景场 是后面 MODIS CER LC 的上游原始来源

-  右下 C4 Sampled grid re 1l
  - 数据来源 subset nc 的 re 1l
  - 含义 和右上图一起证明 Stage C 做的是 按采样区掩膜裁子集 并没有改动 MODIS 本身的反演值

#### 8.8.2 Stage C 配套流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    A["输入 1<br/>Stage B sampled_mask / sample_count"] --> C["按 sampled_mask 对 daily 变量做掩膜"]
    B["输入 2<br/>global MYD08 derived.nc"] --> C
    C --> D["浮点变量<br/>非采样区设为 NaN"]
    C --> E["整型变量<br/>非采样区设为 0"]
    D --> F["输出<br/>MYD08_D3_A*_calipso_subset.nc"]
    E --> F
    F --> G["下游用途<br/>Stage E 提取 MODIS_COT_LC / MODIS_CER_LC"]
    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A,B input;
    class C,D,E process;
    class F output;
    class G downstream;
```

---

## 9. Stage D：识别 daily TIC-LC case

### 9.1 Stage D 要解决什么问题

Stage B 只回答 哪里被扫到

Stage D 要回答的是更具体的问题

 这些被扫到的 profile 里 哪些是真正符合 TIC LC 定义的场景

### 9.2 Stage D 的输入

- Stage A catalog
-  CLDCLASS 的层结构变量
  -  CloudLayerType
  -  CloudLayerTop
  -  CloudLayerBase
  -  CloudPhase
  -  CloudFraction
  -  Latitude
  -  Longitude

### 9.3 Stage D 的核心处理逻辑

对每一天 每一条 cldclass file 每一条 profile

1. 先找出所有 有效云层
2. 从中找出唯一一个低云候选层 LC
3. 再找出唯一一个满足条件的 TIC
4. 若还有其它不允许的有效层 整个 profile 判为无效
5. 对通过筛选的 profile
   - 记录其轨道 行号 经纬度 格点号
   - 记录 TIC 和 LC 的层高 相态 云型 云分数
   - 累加到 daily 的 tic lc profile count

> 2026 04 17 更新口径
> 当前正式版本不再接受 多 TIC profile 也就是说 tic layer count 必须严格等于 1 如果同一条 profile 里识别到 0 个或 2 个及以上 TIC 候选 该 profile 都不会进入 Stage D case 表

#### Stage D 流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    A["输入<br/>Stage A catalog"] --> B["按天读取所有 cldclass_file"]
    B --> C["逐 profile 读取层结构<br/>CloudLayerType / Top / Base / Phase / Fraction"]
    C --> D["识别有效云层"]
    D --> E["筛选唯一低云 LC<br/>液态且云顶 < 3 km"]
    E --> F["筛选唯一高层薄冰云 TIC<br/>Cirrus / 冰相 / 云顶 >= 7 km"]
    F --> G["检查是否存在不允许的其它有效层"]
    G --> H["保留通过规则的 TIC-LC profile"]
    H --> I["生成 case 行<br/>orbit_key / row_index / grid / TIC / LC 信息"]
    H --> J["累计每格 TIC-LC profile 数"]
    I --> K["输出 TIC_LC_cases_YYYYMMDD.csv"]
    J --> L["输出 TIC_LC_mask_YYYYMMDD.nc"]
    K --> M["供 Stage E 回到原始 HDF 提取变量"]
    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A input;
    class B,C,D,E,F,G,H,I,J process;
    class K,L output;
    class M downstream;
```

### 9.4 Stage D 的输出文件

每天两类

1.  TIC LC mask YYYYMMDD nc
2.  TIC LC cases YYYYMMDD csv

### 9.5 Stage D mask nc 的变量说明

| 变量名 | 含义 | 后续作用 |
|---|---|---|
| time | 日期坐标 | 文件时间 |
| lat | 纬度 | 绘图 定位 |
| lon | 经度 | 绘图 定位 |
| tic lc mask | 该格点当天是否出现 TIC LC | 可以画分布图 计数图 |
| tic lc profile count | 该格点当天 TIC LC profile 数 | 表示 case 密度 |

重要全局属性

-  source file count 当天用了多少个 CLDCLASS 文件
-  case count 当天总共识别出多少条 TIC LC case
-  grid shape 网格大小

### 9.6 Stage D case csv 每一列是什么意思

#### 9.6.1 基础定位列

| 列名 | 含义 | 后续作用 |
|---|---|---|
| date | 日期 YYYYMMDD | Stage E 按天读取 |
| orbit key | 轨道主键 | 到 catalog 里找对应主动产品文件 |
| row index | 该 profile 在轨道文件中的行号 | Stage E 直接用它回到 FLXHR CWC 的同一 profile |
| lat | profile 纬度 | 定位 |
| lon | profile 经度 | 定位 |
| grid row | 1 格点行号 | 到 MODIS 子集数组取值 |
| grid col | 1 格点列号 | 到 MODIS 子集数组取值 |
| grid lat | 格点中心纬度 | 便于人读和画图 |
| grid lon | 格点中心经度 | 便于人读和画图 |

#### 9.6.2 TIC 层信息

| 列名 | 含义 | 后续作用 |
|---|---|---|
| TIC top km | TIC 云顶高度 | Stage E 垂直匹配 FLXHR CWC |
| TIC base km | TIC 云底高度 | Stage E 垂直匹配 FLXHR CWC |
| TIC phase | TIC 相态代码 | 记录场景属性 |
| TIC type | TIC 云型代码 | 记录场景属性 |
| TIC fraction | TIC 云分数 | 场景属性 |
| TIC layer index | TIC 在该 profile 多层数组中的层号 | 便于回溯和调试 |

#### 9.6.3 LC 层信息

| 列名 | 含义 | 后续作用 |
|---|---|---|
| LC top km | 低云顶高度 | Stage E 垂直匹配 FLXHR CWC |
| LC base km | 低云底高度 | Stage E 垂直匹配 FLXHR CWC |
| LC phase | 低云相态代码 | 场景属性 |
| LC type | 低云云型代码 | 场景属性 |
| LC fraction | 低云云分数 | 场景属性 |
| LC layer index | LC 在该 profile 中的层号 | 调试 回溯 |

#### 9.6.4 场景质量与来源列

| 列名 | 含义 |
|---|---|
| valid layer count | 该 profile 中总共有多少个 有效云层 |
| tic layer count | 满足 TIC 候选条件的层数 当前正式口径下应恒为 1 |
| scene type | 当前固定为 TIC LC |
| source cldclass | 原始 CLDCLASS 文件路径 |

### 9.7 Stage D 产物对后续的作用

Stage D 的 case 表是 Stage E 的直接输入

Stage E 后面所有事情 都是围绕这张表做

- 按 orbit key 回到 catalog
- 按 row index 回到 FLXHR CWC CLDCLASS 的同一 profile
- 按 grid row grid col 回到 MODIS 子集和 MODIS 原始 HDF 的同一格点

### 9.8 Stage D 最适合画什么图

#### 图 D1：`tic_lc_mask` 全球分布图

- 数据 tic lc mask 0
- 作用 看当天哪些格点有 TIC LC

#### 图 D2：`tic_lc_profile_count` 全球分布图

- 数据 tic lc profile count 0
- 作用 看 TIC LC case 密度

#### 图 D3：TIC/LC 高度直方图

- 数据 case CSV 中的 TIC top km TIC base km LC top km LC base km
- 作用 检查几何结构是否符合预期

#### 图 D4：云型/相态组合统计图

- 数据 TIC type LC type TIC phase LC phase
- 作用 确认分类规则是否把场景筛对了

### 9.9 Stage D 实际生成的总览图、子图含义与配套流程图

图文件位置 output stage a e figures 2007 stageD tic lc overview 2007 png

![Stage D 总览图](../output/stage_a_e_figures/2007/stageD_tic_lc_overview_2007.png)

#### 9.9.1 这张图的 4 个子图分别在说什么

-  左上 D1 TIC LC mask on 2007 01 01
  - 数据来源 TIC LC mask 20070101 nc 的 tic lc mask
  - 含义 表示当天哪些 1 格点里至少出现过一个 TIC LC case 是 daily 场景存在性的最直接地图

-  右上 D2 TIC LC profile count on 2007 01 01
  - 数据来源 同一天 nc 的 tic lc profile count
  - 含义 表示每个格点里累计命中了多少条 TIC LC profile 用来区分 有这个场景 和 这个场景出现得多不多

-  左下 D3 Annual height distribution
  - 数据来源 全年 TIC LC cases csv 的 TIC top km 与 LC top km
  - 含义 表示高层薄冰云和低云的层位分离是否清楚 正常情况下应看到 TIC 顶高明显高于 LC 顶高 这说明筛选规则没有把上下层结构混淆

-  右下 D4 Top TIC LC class phase combinations
  - 数据来源 全年 case 表中的 TIC type TIC phase LC type LC phase
  - 含义 表示全年最常见的 TIC LC 组合类型 用来检查分类结果是不是集中在预期的 高层冰云 低层液态云 组合上

#### 9.9.2 Stage D 配套流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    A["输入<br/>Stage A catalog + CLDCLASS 层结构变量"] --> B["逐轨道、逐 profile 读取层结构"]
    B --> C["筛选唯一低云 LC"]
    C --> D["筛选满足条件的高层薄冰云 TIC"]
    D --> E["检查是否存在不允许的其它有效层"]
    E --> F["保留通过规则的 TIC-LC profile"]
    F --> G["输出 1<br/>TIC_LC_cases_YYYYMMDD.csv"]
    F --> H["输出 2<br/>TIC_LC_mask_YYYYMMDD.nc"]
    G --> I["下游用途<br/>Stage E 以 case 表为骨架补齐变量"]
    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A input;
    class B,C,D,E,F process;
    class G,H output;
    class I downstream;
```

---

## 10. Stage E：提取最终交付所需的主动/被动联合信息

### 10.1 Stage E 要解决什么问题

Stage D 只是告诉我们

 这里是一个 TIC LC 场景

但真正给马老师交付的数据 不只是场景标签 而是要把每个 case 的关键物理量都凑齐

- TIC 的主动 COT CER
- 低云的主动 COT CER
- MODIS 对该格点给出的 假单层云 COT LC CER LC
- MODIS 的角度 云顶高度 云量等背景信息
- 地形 短波辐射等辅助量

所以 Stage E 本质上是在做

 以 Stage D 的 case 表为骨架 把所有主动和被动信息补齐 形成最终 daily delivery

### 10.2 Stage E 的输入

- Stage A catalog
- Stage D TIC LC cases YYYYMMDD csv
- Stage C MYD08 D3 AYYYYDDD calipso subset nc
- 原始 MYD08 D3 HDF
- CLDCLASS CWC RO FLXHR 原始 HDF

### 10.3 Stage E 的核心处理逻辑

对 case 表中的每一行

1. 通过 orbit key 到 catalog 里找原始文件路径
2. 若 pair status all present 默认跳过
3. 从 FLXHR 取
   -  TIC COT
   -  LC COT active
   -  SW TOA
4. 从 CWC RO 取
   -  TIC CER
   -  LC CER active
5. 从 CLDCLASS 取
   -  DEM
   - 以及几何层信息的回溯上下文
6. 从 Stage C 子集 nc 取
   -  tau 1l MODIS COT LC
   -  re 1l MODIS CER LC
7. 从原始 MODIS HDF 取
   -  MODIS COT
   -  MODIS CTP hPa
   -  MODIS CTH
   -  MODIS CF
   - 太阳 传感器角度
8. 计算 qc passed
   -  pair status all present
   -  CLDCLASS FLXHR CWC RO 三个主动产品都成功读取
   -  TIC COT positive bin count 0
   -  TIC CER valid bin count 0
9. 默认只把 qc passed 1 的 case 写入 ma delivery YYYYMMDD csv

> 2026 04 17 更新口径
> 尚老师确认后 当前正式交付不再是 只要场景识别出来就尽量写出 而是 必须有主动产品 且上层 TIC 的主动 COT CER 必须可用 因此 Stage E 现在默认就是严格质控版交付

#### Stage E 流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    A["输入<br/>Stage D case CSV"] --> F["以 orbit_key + row_index + grid_row/grid_col 为骨架逐行处理"]
    B["输入<br/>Stage A catalog"] --> F
    C["输入<br/>Stage C subset nc"] --> F
    D["输入<br/>原始 MYD08_D3 HDF"] --> F
    E["输入<br/>CLDCLASS / CWC-RO / FLXHR 原始 HDF"] --> F
    F --> G["按 orbit_key 找到<br/>cldclass_file / cwc_file / flxhr_file"]
    G --> H["按 row_index 提取主动廓线变量<br/>TIC_COT / LC_COT / TIC_CER / LC_CER / SW_TOA / DEM"]
    F --> I["按 grid_row / grid_col 提取 MODIS 变量<br/>MODIS_COT_LC / MODIS_CER_LC / 角度 / 云顶信息"]
    H --> J["合并为一条 delivery 记录并计算 qc_passed"]
    I --> J
    J --> K["默认仅保留 qc_passed = 1<br/>写出 ma_delivery_YYYYMMDD.csv"]
    K --> L["供马老师 LUT 矫正<br/>以及后续 Nd / LWP / albedo / shortwave bias demo / forcing 分析"]
    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A,B,C,D,E input;
    class F,G,H,I,J process;
    class K output;
    class L downstream;
```

### 10.4 Stage E 输出文件

每天一个

-  ma delivery YYYYMMDD csv

### 10.5 Stage E delivery csv 每一列是什么意思

下面按 基础定位 TIC LC MODIS QA与来源 五组来解释

#### 10.5.1 基础定位列

| 列名 | 含义 | 作用 |
|---|---|---|
| date | 日期 | 标识当天 |
| orbit key | 轨道主键 | 回溯原始文件 |
| row index | profile 行号 | 回溯到原始 HDF 中的同一条廓线 |
| lat | profile 纬度 | 空间定位 |
| lon | profile 经度 | 空间定位 |
| grid row | 1 格点行号 | 提取 MODIS 格点值 |
| grid col | 1 格点列号 | 提取 MODIS 格点值 |
| grid lat | 格点中心纬度 | 便于画图和人读 |
| grid lon | 格点中心经度 | 便于画图和人读 |

#### 10.5.2 TIC（高层薄冰云）列

| 列名 | 含义 | 来源 | 用途 |
|---|---|---|---|
| TIC top km | TIC 云顶高度 | CLDCLASS | 几何结构与垂直匹配 |
| TIC base km | TIC 云底高度 | CLDCLASS | 垂直匹配 |
| TIC COT | TIC 主动光学厚度 | FLXHR | TIC 光学约束核心量 |
| TIC COT bin count | 匹配到的总垂直 bin 数 | FLXHR | QA |
| TIC COT valid bin count | 有效 COD bin 数 | FLXHR | QA |
| TIC COT positive bin count | 正 COD bin 数 | FLXHR | QA |
| TIC CER | TIC 冰相有效半径 | CWC RO | TIC 微物理核心量 |
| TIC CER bin count | 匹配到的 CER 垂直 bin 数 | CWC RO | QA |
| TIC CER valid bin count | 有效 CER bin 数 | CWC RO | QA |
| TIC phase | TIC 相态代码 | CLDCLASS | 场景属性 |
| TIC type | TIC 云型代码 | CLDCLASS | 场景属性 |
| TIC fraction | TIC 云分数 | CLDCLASS | 场景属性 |

#### 10.5.3 LC（低云）列

| 列名 | 含义 | 来源 | 用途 |
|---|---|---|---|
| LC top km | 低云顶高度 | CLDCLASS | 几何结构 |
| LC base km | 低云底高度 | CLDCLASS | 几何结构 |
| LC COT active | 低云主动光学厚度 | FLXHR | 与 MODIS 假单层云结果做比较 |
| LC COT bin count | 低云 COT 总 bin 数 | FLXHR | QA |
| LC COT valid bin count | 低云 COT 有效 bin 数 | FLXHR | QA |
| LC COT positive bin count | 低云 COT 正值 bin 数 | FLXHR | QA |
| LC CER active | 低云液态有效半径 | CWC RO | 与 MODIS 假单层云结果做比较 |
| LC CER bin count | 低云 CER 总 bin 数 | CWC RO | QA |
| LC CER valid bin count | 低云 CER 有效 bin 数 | CWC RO | QA |
| LC phase | 低云相态代码 | CLDCLASS | 场景属性 |
| LC type | 低云云型代码 | CLDCLASS | 场景属性 |
| LC fraction | 低云云分数 | CLDCLASS | 场景属性 |

#### 10.5.4 MODIS 场景与“假单层云”列

| 列名 | 含义 | 来源 | 用途 |
|---|---|---|---|
| MODIS COT | MODIS 综合云光学厚度 | 原始 MYD08 D3 | 场景背景 |
| MODIS CTP hPa | MODIS 云顶压力 | 原始 MYD08 D3 | 场景背景 |
| MODIS CTH | MODIS 云顶高度 | 原始 MYD08 D3 | 场景背景 |
| MODIS CF | MODIS 云量 | 原始 MYD08 D3 | 场景背景 |
| MODIS COT LC | MODIS 单层液态云光学厚度 | Stage C 子集 tau 1l | LUT 矫正关键输入 |
| MODIS CER LC | MODIS 单层液态云有效半径 | Stage C 子集 re 1l | LUT 矫正关键输入 |
| MODIS Solar Zenith | MODIS 日均太阳天顶角 | 原始 MYD08 D3 | 几何背景 |
| MODIS Solar Azimuth | MODIS 日均太阳方位角 | 原始 MYD08 D3 | 几何背景 |
| MODIS Sensor Zenith | MODIS 日均观测天顶角 | 原始 MYD08 D3 | 几何背景 |
| MODIS Sensor Azimuth | MODIS 日均观测方位角 | 原始 MYD08 D3 | 几何背景 |

#### 10.5.5 辅助、QA 与来源列

| 列名 | 含义 | 说明 |
|---|---|---|
| DEM | 地形高程 | 来自 CLDCLASS 的 DEM elevation |
| SW TOA | 顶层入射太阳短波 | 来自 FLXHR |
| scene type | 场景类型 | 当前固定为 TIC LC |
| pair status | 配对状态 | 默认只保留 all present |
| source cldclass | CLDCLASS 源文件路径 | 可追溯性 |
| source cwc ro | CWC RO 源文件路径 | 可追溯性 |
| source flxhr | FLXHR 源文件路径 | 可追溯性 |
| source modis subset | Stage C 子集文件路径 | 可追溯性 |
| qc passed | 严格主动质控是否通过 | 当前正式交付默认只保留 1 |
| source modis daily hdf | 原始 MODIS HDF 路径 | 可追溯性 |

### 10.6 为什么 Stage E 同时保留 `MODIS_COT` 和 `MODIS_COT_LC`

这两个不是重复字段

-  MODIS COT 综合场景的被动云光学厚度
-  MODIS COT LC MODIS 把场景当单层液态云时的反演结果

本项目真正要交给马老师用于 LUT 的核心 是

-  TIC COT
-  TIC CER
-  MODIS COT LC
-  MODIS CER LC

也就是

- 上层 TIC 的主动 COT CER
- 下层 LC 在 MODIS 假单层液态云 框架下的 COT CER

而 MODIS COT MODIS CTH MODIS CF angles 更多是上下文背景和筛选辅助

### 10.7 Stage E 最适合画什么图

#### 图 E1：`LC_COT_active` vs `MODIS_COT_LC` 密度图

- 横轴 LC COT active
- 纵轴 MODIS COT LC
- 作用 看被动 假单层云 与主动低云 COT 的偏差

#### 图 E2：`LC_CER_active` vs `MODIS_CER_LC` 密度图

- 横轴 LC CER active
- 纵轴 MODIS CER LC
- 作用 看有效半径偏差

#### 图 E3：`TIC_COT` 直方图

- 数据 TIC COT
- 作用 看高层薄冰云到底有多 薄

#### 图 E4：`TIC_CER` 直方图

- 数据 TIC CER
- 作用 看高层冰云粒子尺度范围

#### 图 E5：daily row_count 时间序列

- 每天统计 delivery 行数
- 作用 看全年交付稳定性 缺失日位置

#### 图 E6：QA 柱状图

- 比较
  -  TIC COT bin count
  -  TIC COT valid bin count
  -  TIC COT positive bin count
- 作用 区分 真零值 与 无有效值
- 备注 在 2026 04 17 之后的正式 strict QC 交付里 这张图更适合作为诊断图 如果要完全复现 需要基于 no qc filter 审计输出或过滤前统计来画

### 10.8 Stage E 实际生成的总览图、子图含义与配套流程图

图文件位置 output stage a e figures 2007 stageE delivery overview 2007 png

![Stage E 总览图](../output/stage_a_e_figures/2007/stageE_delivery_overview_2007.png)

#### 10.8.1 这张图的 6 个子图分别在说什么

-  左上 E1 LC COT active vs MODIS
  - 数据来源 delivery 表的 LC COT active 与 MODIS COT LC
  - 画法 二维 hexbin 密度图 横轴是主动低云 COT 纵轴是 MODIS 假单层云 COT
  - 含义 表示主动和被动在低云光学厚度上的对应关系 点云越偏离 1 1 线 说明 假单层云 偏差越明显

-  上中 E2 LC CER active vs MODIS
  - 数据来源 delivery 表的 LC CER active 与 MODIS CER LC
  - 画法 二维 hexbin 密度图 横轴是主动低云 CER 纵轴是 MODIS 假单层云 CER
  - 含义 表示主动和被动在低云粒子尺度上的系统差异

-  右上 E3 Daily delivery row count
  - 数据来源 全年 ma delivery csv
  - 画法 按天统计每个 daily delivery 的行数
  - 含义 表示最终交付链路在全年是否稳定 也能直接看出缺失日和低产出日

-  左下 E4 Annual TIC COT distribution
  - 数据来源 delivery 表的 TIC COT
  - 含义 表示高层薄冰云光学厚度的全年分布 能直接回答 这些 TIC 到底有多薄

-  下中 E5 Annual TIC CER distribution
  - 数据来源 delivery 表的 TIC CER
  - 含义 表示高层薄冰云有效半径的全年分布 帮助判断粒子尺度是否落在合理冰云范围内

-  右下 E6 Monthly TIC COT QA share
  - 数据来源 delivery 表的 TIC COT bin count TIC COT valid bin count TIC COT positive bin count
  - 画法 按月汇总成 QA 构成比例堆叠柱图
  - 含义 表示 TIC COT 0 背后究竟是 没有重叠 bin 有重叠但无有效 bin 还是 有有效 bin 但正值为 0 用于区分物理零值和数据不可用
  - 更新说明 在新的正式交付口径下 qc passed 1 样本已经要求 TIC COT positive bin count 0 因此这张图现在主要承担 阶段 E 调试诊断图 的角色

#### 10.8.2 Stage E 配套流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    A["输入 1<br/>Stage D TIC_LC_cases_YYYYMMDD.csv"] --> E["以 case 表为骨架逐行补齐变量"]
    B["输入 2<br/>Stage C subset nc"] --> E
    C["输入 3<br/>FLXHR / CWC-RO / CLDCLASS"] --> E
    D["输入 4<br/>原始 MYD08_D3 HDF"] --> E
    E --> F["提取主动量<br/>TIC/LC 的 COT / CER / DEM / SW_TOA"]
    E --> G["提取被动量<br/>MODIS_COT_LC / MODIS_CER_LC / 角度 / 背景云参数"]
    F --> H["计算 qc_passed<br/>并默认过滤 qc_passed = 0"]
    G --> H
    H --> I["写出<br/>ma_delivery_YYYYMMDD.csv"]
    I --> J["下游用途<br/>LUT 矫正、Nd/LWP/albedo 分析、TIC shortwave bias demo / forcing 分析"]
    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A,B,C,D input;
    class E,F,G process;
    class I output;
    class J downstream;
```

### 10.9 2026-04-17 更新后的正式交付口径与 2007 年重跑结果

这一小节汇总的是最近一次代码修正和 2007 年整年重跑后的正式结果 它优先级高于本报告前面基于旧版宽松交付思路的描述

#### 10.9.1 正式交付口径

老师最新确认后的正式规则可以压缩成三句话

1. Stage D 只保留单层 TIC 单层 LC
2. Stage E 必须有主动产品
3. 最终交付必须保留上层 TIC 的主动 TIC COT 和主动 TIC CER

对应到代码实现就是

- Stage D 中 tic layer count 必须等于 1
- Stage E 中新增 qc passed
- 默认开启 qc filter 只写出 qc passed 1 的样本

#### 10.9.2 2007 年整年重跑统计

| 指标 | 数值 |
|---|---:|
| Stage D 输出文件数 | 354 |
| Stage D 单层口径 case 总数 | 8 196 478 |
| 旧版 Stage E 宽松 QC 行数 | 2 610 278 |
| 新版 Stage E 严格 QC 行数 | 1 317 723 |
| 严格 QC 相对 Stage D 保留率 | 16 08 |
| 严格 QC 相对旧版 Stage E 保留率 | 50 48 |
| 最终 delivery 文件数 | 352 |
| Stage D 有 case 但 delivery 缺失的日期数 | 2 |

缺失 delivery 的 2 天是

-  20070914
-  20070915

这两天并不是 Stage D 没识别出场景 而是在严格主动质控下没有任何样本通过最终筛选

#### 10.9.3 关键问题修复后的结果

| 检查项 | 结果 |
|---|---:|
| qc passed 1 行数 | 1 317 723 |
| qc passed 0 行数 | 0 |
| TIC COT 0 行数 | 0 |
| TIC CER 0 行数 | 0 |
| TIC COT NaN 行数 | 0 |
| TIC CER NaN 行数 | 0 |
| SW TOA 0 行数 | 0 |
| 白天 SW TOA 0 行数 | 0 |
| MODIS COT LC 有效行数 | 733 039 |
| MODIS CER LC 有效行数 | 733 039 |

这说明前面 review 里最关键的三个问题 目前已经都收敛了

-  TIC COT 不再成片出现 0
-  TIC CER 不再成片出现 NaN
-  SW TOA 的白天 0 值污染在最终交付表里已经消失

#### 10.9.4 对后续 2008 到 2017 年批处理的意义

现在 2007 年已经完成了 代码修复 全年重跑 结果复核 严格 QC 收口 的闭环 因此后续多年批处理可以直接沿用当前 Stage D 和 Stage E 口径 不需要再回到旧版宽松交付思路

---

## 11. Stage F：接入 Ma LUT 矫正结果并聚合 daily 1° corrected 低云场

### 11.1 Stage F 要解决什么问题

Stage E 的 ma delivery YYYYMMDD csv 只是把可矫正样本交给 Ma LUT 真正的矫正结果是在外部查找表跑完之后 重新以轨道级 CSV 的形式回传

所以 Stage F 要解决的是

 怎样把 Ma 返回的轨道级 corrected COT CER 重新映射回当前项目的 daily 1 格点体系 并重建 raw corrected 两套低云 LWP Nd albedo

如果没有这一步

-  ma delivery 只是一张 待矫正交付表
- 我们没法把 corrected 结果重新拉回 daily 统计链
- 后续 sampled grid bias demo 也没有统一口径的 raw corrected 低云背景场

### 11.2 Stage F 的输入

Stage F 的主输入不是 strict delivery 本身 而是

-  ma 2007 csv

辅助上游口径包括

- 统一的 1 1 全球格点
- 与 MODIS 日尺度派生产品一致的 LWP Nd albedo 重算公式

### 11.3 Stage F 的核心处理逻辑

Stage F 的逻辑可以概括成四步

1. 按日期读取 ma csv 轨道级 corrected 结果
2. 用 lat lon 把每条 profile 映射到目标 1 网格
3. 在格点内分别聚合 raw corrected 的 COT CER
4. 基于格点平均后的 COT CER 重算
   -  LWP
   -  Nd
   -  albedo

这里最关键的设计点是

- Stage F 以 ma csv 自身为主输入
- 不强行先并回 strict ma delivery
- 因为实测上 Ma 文件和 Stage D case 的匹配率高 但和严格 delivery 的重合显著更低

### 11.4 Stage F 输出文件

Stage F 会写出两类产物

1. daily 1 NetCDF
   -  output ma lut daily 1deg 2007 MA LUT YYYYMMDD daily 1deg nc
2. 全年 summary CSV
   -  output ma lut daily 1deg ma lut daily 1deg summary 2007 2007 csv

### 11.5 Stage F daily nc 的关键变量说明

| 变量名 | 含义 | 作用 |
|---|---|---|
| profile count total | 该格点参与聚合的总 profile 数 | 统计覆盖度 |
| profile count corr | 该格点 corrected 有效 profile 数 | corrected 样本量 |
| orbit count total | 贡献该格点的轨道数 | 轨道覆盖度 |
| orbit count corr | corrected 有效轨道数 | corrected 轨道覆盖度 |
| correction valid fraction | corrected 有效率 | QA 参考 |
| cot ice mean | 上层冰云平均 COT | 背景说明量 |
| cot liq raw cer liq raw | 原始低云 COT CER | raw 背景场 |
| cot liq corr cer liq corr | LUT 矫正后的低云 COT CER | corrected 背景场 |
| lwp raw lwp corr | 用 raw corrected COT CER 重算的 LWP | 后续比较 |
| nd raw fad1p0 nd corr fad1p0 | 用 raw corrected COT CER 重算的 Nd | 后续比较 |
| albedo raw albedo corr | 用 raw corrected COT 重算的云反照率 | Stage G 直接输入 |

### 11.6 Stage F 产物对后续的作用

Stage F 的作用就是把 外部 LUT 矫正结果 重新拉回当前项目自己的 daily 1 世界里

它后面直接支撑两件事

1. 后续月均 年均和时间序列统计
2. sampled grid TIC shortwave bias demo 的 raw corrected 低云背景场

### 11.7 Stage F 最适合画什么图

Stage F 最适合直接画下面几类图

| 图名建议 | 用哪些变量画 | 图想说明什么 |
|---|---|---|
| raw vs corrected cot liq 年平均图 | cot liq raw cot liq corr | LUT 主要改变了哪里 |
| albedo delta 年平均图 | albedo corr albedo raw | 低云亮度偏差的空间分布 |
| daily global mean 时间序列 | summary CSV 里的 raw corr mean | 看全年改变量是否稳定 |
| correction valid fraction 图 | correction valid fraction | 哪些区域 corrected 结果最稳 |

### 11.8 Stage F 2007 年整年重跑结果

| 指标 | 数值 |
|---|---:|
| Ma 轨道 CSV 文件数 | 4 699 |
| 有 Ma 结果的日期数 | 353 |
| 生成的 daily 1 NetCDF 文件数 | 353 |
| Ma 原始总行数 | 2 432 113 |
| 有效矫正行数 | 2 366 985 |
| 矫正有效率 | 97 32 |

2007 年 daily mean 再平均的关键量为

| 指标 | 数值 |
|---|---:|
| cot liq raw mean global | 14 886594 |
| cot liq corr mean global | 13 590541 |
| lwp raw mean global | 125 085166 |
| lwp corr mean global | 113 347603 |
| nd raw fad1p0 mean global | 80 863969 |
| nd corr fad1p0 mean global | 81 360990 |
| albedo raw mean global | 0 590530 |
| albedo corr mean global | 0 589222 |

这些数说明

- corrected COT 整体偏小
- corrected LWP 也随之下降
-  Nd 变化较小但并不为零
-  albedo 的总体变化幅度不大 但已经足够影响 sampled grid shortwave bias demo

---

## 12. Stage G：计算 sampled-grid TIC shortwave bias demo 与 QA 产物

### 12.1 Stage G 要解决什么问题

Stage F 给出了 daily 1 的 raw corrected 低云背景场 但老师汇报时还需要一个更直接的 sampled grid 短波量级示意

Stage G 要解决的是

 在 sampled 白天 单层液态云可检索的格点上 利用 raw corrected 低云 albedo 计算 TIC correction 对短波偏差示意量的影响

这里要特别强调

- 这一步是 TIC shortwave bias demo
- 它不是论文正式定义的 IRFaci
-  delta 表示的是 sampled grid 矫正前后 shortwave bias demo 的变化 不是最终 forcing 结论

### 12.2 Stage G 的输入

Stage G 直接读取两类输入

1. Stage F 输出的 daily corrected 场
   -  output ma lut daily 1deg 2007 MA LUT YYYYMMDD daily 1deg nc
2. MODIS 原始日尺度 HDF
   -  H MYD 2007 MYD08 D3 AYYYYDDD hdf

其中它真正要用的是

- Stage F 提供的 albedo raw albedo corr
- MODIS HDF 提供的 Solar Zenith Mean
- MODIS 单层液态云检索覆盖代理 Cloud Retrieval Fraction 1L Liquid

### 12.3 Stage G 的核心处理逻辑

当前 demo 公式是

 TIC SWRF bias demo SW incoming TOA Cloud Retrieval Fraction 1L Liquid Albedo

其中

-  SW incoming TOA S0 1 0 033 cos 2 pi doy 365 cos SZA
- raw corrected 两套结果只在 Albedo 上不同

当前代码口径有三个关键点

1.  Cloud Retrieval Fraction 1L Liquid 取代旧版 Cloud Fraction Day Mean
2.  Cloud Retrieval Fraction 1L Liquid 0 视为合法零偏差格点 而不是直接剔除
3. summary 同时写出 bias mask 和 corr mask 两套统计列 方便核对 sampled 子集和 corrected 子集的差别

### 12.4 Stage G 输出文件

Stage G 会写出四类产物

1. daily 1 NetCDF
   -  output tic swrf bias demo 2007 TIC SWRF bias demo YYYYMMDD daily 1deg nc
2. 全年 summary CSV
   -  output tic swrf bias demo tic swrf bias demo summary 2007 2007 csv
3. annual mean NetCDF
   -  output tic swrf bias demo TIC SWRF bias demo annual mean 2007 2007 nc
4. 2007 年配套图
   -  output tic swrf bias demo figures 2007 png

此外 Stage G 的 QA 配套还包括

-  output ma lut daily 1deg ma lut albedo consistency qa 2007 2007 csv

### 12.5 Stage G daily nc / summary 的关键变量说明

| 变量名 | 含义 | 作用 |
|---|---|---|
| sampled mask | 当天 sampled 格点 | 覆盖范围 |
| tic swrf bias valid mask | 当天 bias demo 有效格点 | 有效样本域 |
| low cloud fraction 1l | 单层液态云检索覆盖代理 | cloud coverage proxy |
| sw incoming toa | 顶层入射短波 | 辐射背景 |
| albedo raw albedo corr | Stage F 提供的 raw corrected 低云反照率 | bias demo 核心输入 |
| tic swrf bias raw tic swrf bias corr | raw corrected bias demo | 两套结果主体 |
| tic swrf bias delta | corr raw | demo 差值 |
| grid count sampled | 当天 sampled grid 数 | coverage |
| grid count corr valid | corrected 场可用 grid 数 | corrected 子集 |
| grid count tic swrf bias valid | bias demo 有效 grid 数 | bias 子集 |

### 12.6 Stage G 的关键 QA 与口径修正

这一阶段对应了最近几轮 review 中最敏感的几个问题

1.  命名修正
   - canonical 脚本改为 compute tic swrf bias py
   -  compute irfaci py 只保留兼容 shim

2.  mask 修正
   -  low cloud fraction 1l 0 改成 0
   -  tic swrf bias 本体也进入 dual mask summary

3.  采样偏向显式化
   - figure1 同时画 sampled corr valid bias valid 的地图 日序列 coverage ratio 和纬向均值
   - 汇报时可以直接看出 bias demo 只是 sampled grid 量 不是全球 low cloud 量

4.  单调性 QA 常态化
   - 不再只抽查一天
   - 全年 daily tau albedo 一致性写入独立 QA CSV

### 12.7 Stage G 产物对后续的作用

Stage G 不是最终 forcing 定义 但它很适合作为三种用途

1. 汇报时给出 2007 年 sampled grid 量级示意
2. 快速检查 LUT correction 是否把 low cloud shortwave 背景显著改亮或改暗
3. 在扩到 2008 2017 之前 先验证整条 corrected 日尺度链路是否数值自洽

### 12.8 Stage G 最适合画什么图

| 图名建议 | 用哪些变量画 | 图想说明什么 |
|---|---|---|
| sampled corr valid bias valid 对比图 | day count daily counts | demo 样本域到底在哪 |
| annual raw corr delta bias map | tic swrf bias raw tic swrf bias corr tic swrf bias delta | 空间分布 |
| albedo delta 与 cot delta 背景图 | Stage F Stage G 字段 | 亮度变化来自哪里 |
| daily time series | summary CSV 中 raw corr delta | 时间变化 |
| monotonicity QA 散点或统计表 | QA CSV | tau albedo 关系是否自洽 |

### 12.9 Stage G 2007 年整年重跑结果

| 指标 | 数值 |
|---|---:|
| 生成的 daily NetCDF 文件数 | 353 |
| summary CSV 行数 | 353 |
| annual mean NetCDF 文件数 | 1 |
| figure 文件数 | 5 |
| QA CSV 行数 | 353 |

当前 2007 年 headline 数字是

| 指标 | 数值 |
|---|---:|
| mean albedo raw bias demo 子集 | 0 581387 |
| mean albedo corr bias demo 子集 | 0 589299 |
| tic swrf bias delta mean global | 1 791771 W m 2 |
| tic swrf bias delta mean area weighted | 1 778248 W m 2 |
| grid count tic swrf bias valid 日均 | 359 082153 |
| grid count corr valid 日均 | 359 458924 |
| Negative delta days | 353 353 |

这里最重要的解释是

- 在 all finite Ma LUT 子集上 cot corr 和 albedo corr 的全年平均都比 raw 更小
- 但在 bias demo sampled 子集上 albedo corr 平均反而更大
- 两者并不矛盾 因为它们本来就不是同一批格点

全年 QA 结果还显示

- raw albedo 相对 tau tau 7 7 的 mean abs diff 约 2 59e 06
- corrected albedo 的 mean abs diff 约 6 61e 05
- 共有 15 天出现 opposite sign 单调性违例 而且任何一天都不超过 1 个格点

因此当前最稳妥的口径是

 Stage G 已经能提供 sampled grid 的 TIC shortwave bias demo 但它必须和 all finite Ma LUT 统计 dual mask summary 以及全年 QA CSV 一起解释 不能单独当成全球 forcing 结论

---

## 13. 2007 年这条链路中，文件之间是怎么接力的

### 13.1 文件来源与去向总表

| 文件 目录 | 谁产生它 | 它包含什么 | 后面被谁使用 |
|---|---|---|---|
| G 2BCLDCLASS LIDAR | 外部原始数据 | 云层结构 云型 相态 经纬度 | Stage A B D E |
| G 2B CWC RO P1 R05 | 外部原始数据 | 冰云 液态云有效半径垂直廓线 | Stage A E |
| G 2B FLXHR LIDAR P2 R05 | 外部原始数据 | COD 垂直廓线 SW TOA | Stage A E |
| MYD08 D3 AYYYYDDD hdf | 外部原始数据 | MODIS 日尺度 L3 云参数 | 上游派生 Stage E Stage G |
| derived nc | process myd08 d3 l3 py | global daily Nd LWP albedo 1L | Stage C |
| active product index csv parquet | Stage A | 轨道索引与配对状态 | Stage B D E |
| CALIPSO sampling mask nc | Stage B | 主动卫星采样掩膜 | Stage C |
| MYD08 D3 A calipso subset nc | Stage C | 采样区 MODIS 子集 | Stage E |
| TIC LC mask nc | Stage D | daily TIC LC 格点掩膜 | 阶段检查 画图 |
| TIC LC cases csv | Stage D | 每条单层 TIC 单层 LC 廓线的 case 表 | Stage E |
| ma delivery csv | Stage E | 含 qc passed 的严格 QC 最终 daily 交付 | 马老师 LUT 矫正 |
| ma 2007 csv | 外部 Ma LUT | 轨道级 raw corrected 低云 COT CER 结果 | Stage F |
| MA LUT nc | Stage F | daily 1 raw corrected COT CER LWP Nd albedo | Stage G 月均 年均统计 |
| ma lut daily 1deg summary csv | Stage F | daily global area weighted 汇总 | 报告与 QA |
| TIC SWRF bias demo nc | Stage G | daily 1 TIC shortwave bias demo | annual 聚合 图 QA |
| tic swrf bias demo summary csv | Stage G | daily bias demo 汇总 | 报告与时间序列 |
| TIC SWRF bias demo annual mean nc | Stage G | 2007 annual mean bias demo | 年平均地图 |
| ma lut albedo consistency qa csv | QA | 全年 tau albedo 一致性检查 | 汇报口径核对 |

### 13.2 关键接力关系

最重要的五条接力线

1.  主动轨道接力

 CLDCLASS CWC FLXHR Stage A catalog Stage E

2.  主动采样区接力

 CLDCLASS 经纬度 Stage B sampled mask Stage C subset

3.  场景与交付接力

 CLDCLASS 层结构 Stage D cases Stage E delivery

4.  外部矫正结果回流接力

 Stage E delivery Ma LUT 外部查找表 ma csv Stage F daily corrected

5.  corrected 背景场到 bias demo 的接力

 Stage F albedo raw albedo corr Stage G TIC shortwave bias demo annual map QA 汇报图

---

## 14. 代码库里已有的图，以及它们分别是怎么画出来的

现在代码库里的图大致分成三组

1. 上游 MODIS 日尺度派生产品图
2. Stage A E 五个上游阶段图
3. Stage G 的 TIC shortwave bias demo 图

### 14.1 `fig01_data_completeness.png`

画法

- 统计每年原始 MYD08 D3 HDF 文件数
- 统计每年 derived nc 文件数
- 画双柱状图

变量来源

- 输入文件数量 glob MYD08 D3 A hdf
- 输出文件数量 glob derived nc

说明的问题

- 上游 daily global 派生产品有没有按年完整生成

### 14.2 `fig02_daily_example_maps_20070101.png`

画法

- 从 2007 01 01 的 derived nc 读取
  -  lwp liquid
  -  nd liquid fad1p0
  -  albedo liquid
  -  qc valid liquid
- 分四幅全球图画出来

说明的问题

- 全球 daily 派生变量长什么样

### 14.3 `fig03_monthly_example_maps_200701.png`

画法

- 从月均文件里读取
  -  lwp liquid
  -  nd liquid fad1p0
  -  albedo liquid
  -  qc valid liquid fraction

说明的问题

- 月均场在空间上是否合理

### 14.4 `fig04_annual_example_maps_2007.png`

画法与月均类似 只是换成年均文件

### 14.5 `fig05_annual_global_timeseries.png`

画法

- 从 annual global means 2007 2017 csv 读取 yearly global mean
- 画
  -  LWP
  -  Nd
  -  albedo
  -  QC fraction

### 14.6 `fig06_liquid_vs_1l_comparison.png`

画法

- 比较 yearly global mean 的
  -  liquid 版本
  -  1L 版本

说明的问题

-  所有液态云 与 单层液态云 之间的系统差异

### 14.7 `fig07_fad_sensitivity.png`

画法

- 比较 f ad 1 0 与 f ad 0 8 下的 Nd
- 右图画两者比值 并与 sqrt 0 8 作参考线

说明的问题

-  Nd 对 f ad 设定的敏感性

### 14.8 Stage A-E 五个阶段总览图

这些图由 scripts plot 2007 stage a e figures py 生成 输出到

-  output stage a e figures 2007

它们分别已经插入到 Stage A 到 Stage E 的小节里 最适合用来讲上游主动 被动联合处理链

### 14.9 Stage G 的 TIC shortwave bias demo 图

这些图由 scripts plot tic swrf bias 2007 figures py 生成 输出到

-  output tic swrf bias demo figures 2007

五张图分别对应

- figure1 sampling corr valid bias valid 对比
- figure2 annual raw corr delta bias map
- figure3 cot albedo 背景与 delta map
- figure4 daily time series
- figure5 关系图和对比图

---

## 15. 如果要给全链路单独出图，最推荐的作图清单

下面这套图最适合直接放到 2007 年全链路主动 被动 矫正 示意量汇报 里

| 阶段 | 图名建议 | 用哪些变量画 | 图想说明什么 |
|---|---|---|---|
| A | 每日 orbit 数 pair status 堆叠图 | catalog 的 date pair status | 数据配对是否稳定 |
| B | 每日 sampled mask sample count 全球图 | sampled mask sample count | 主动卫星扫到了哪里 |
| C | tau 1l re 1l 子集图 | subset nc 的 tau 1l re 1l | 采样区上的 MODIS 假单层云背景 |
| D | tic lc mask tic lc profile count 图 | tic lc mask tic lc profile count | TIC LC 场景集中在哪些区域 |
| D | TIC LC 高度分布图 | TIC top km LC top km TIC base km LC base km | 分类结构是否合理 |
| E | LC COT active vs MODIS COT LC | delivery 表对应两列 | 看 MODIS 假单层云偏差 |
| E | LC CER active vs MODIS CER LC | delivery 表对应两列 | 看有效半径偏差 |
| E | daily row count 时间序列 | 每天 delivery 行数 | 看全年严格 QC 后保留率 |
| F | raw vs corrected cot liq 图 | cot liq raw cot liq corr | LUT 主要修正了哪些区域 |
| F | albedo delta 图 | albedo corr albedo raw | 低云亮度变化空间分布 |
| G | sampled corr valid bias valid 对比图 | day count daily counts | bias demo 的有效样本域在哪里 |
| G | annual raw corr delta bias map | tic swrf bias raw tic swrf bias corr tic swrf bias delta | 2007 年示意量空间分布 |
| G | daily bias delta 时间序列 | summary CSV 中的 tic swrf bias delta | 时间变化 |
| QA | tau albedo 一致性统计表 | QA CSV | sampled 子集和 all finite 子集是否自洽 |

---

## 16. 总流程图

```mermaid
%%{init: {'themeVariables': {'fontSize': '22px'}}}%%
flowchart TD
    subgraph RAW1["主动原始数据"]
        A["2B-CLDCLASS-LIDAR<br/>层结构 / 云型 / 相态 / 经纬度"]
        C["2B-CWC-RO<br/>冰云 / 液态云有效半径垂直廓线"]
        D["2B-FLXHR-LIDAR<br/>COD 垂直廓线 / SW_TOA"]
    end

    subgraph RAW2["被动原始数据"]
        E["MYD08_D3 daily HDF"]
    end

    subgraph RAW3["外部矫正结果"]
        N["ma/2007/*.csv<br/>Ma LUT 轨道级 corrected 结果"]
    end

    A --> B["Stage A<br/>active_product_index<br/>按 orbit_key 配对三种主动产品"]
    C --> B
    D --> B

    E --> F["上游 prerequisite<br/>process_myd08_d3_l3.py<br/>生成 global daily derived.nc<br/>re / tau / lwp / albedo / Nd / 1L"]

    B --> G["Stage B<br/>build_calipso_daily_mask.py<br/>生成 daily 1° sampled_mask"]
    G --> H["Stage C<br/>subset_myd08_by_calipso_mask.py<br/>把 global derived.nc 裁成采样区 subset"]
    F --> H

    B --> I["Stage D<br/>classify_sy_tic_lc_daily.py<br/>按 CLDCLASS 识别单层 TIC 单层 LC case"]
    I --> J["TIC_LC_cases_YYYYMMDD.csv<br/>每条 profile 的单层场景骨架"]
    I --> K["TIC_LC_mask_YYYYMMDD.nc<br/>每天 TIC-LC 格点掩膜"]

    B --> L["Stage E<br/>extract_tic_lc_cot_cer.py<br/>补齐变量并做严格 qc_passed 过滤"]
    H --> L
    J --> L
    E --> L
    A --> L
    C --> L
    D --> L

    L --> M["ma_delivery_YYYYMMDD.csv<br/>严格 QC 后的最终 daily 交付表"]
    M --> N
    N --> O["Stage F<br/>aggregate_ma_lut_daily_1deg.py<br/>聚合 daily corrected COT/CER<br/>并重算 LWP / Nd / albedo"]
    O --> P["MA_LUT_YYYYMMDD_daily_1deg.nc<br/>+ annual summary"]
    P --> Q["Stage G<br/>compute_tic_swrf_bias.py<br/>计算 sampled-grid TIC shortwave bias demo"]
    E --> Q
    Q --> R["TIC_SWRF_bias_demo_YYYYMMDD_daily_1deg.nc<br/>+ summary / annual / figures"]
    P --> S["QA<br/>audit_ma_lut_monotonicity.py<br/>检查 tau -> albedo 一致性"]
    R --> T["汇报解释层<br/>sampled-grid bias demo / coverage / 年平均图"]
    S --> T

    classDef input fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef process fill:#FFF8E1,stroke:#FB8C00,color:#E65100,stroke-width:2px;
    classDef output fill:#E8F5E9,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef downstream fill:#FBE9E7,stroke:#F4511E,color:#BF360C,stroke-width:2px;
    class A,C,D,E,N input;
    class B,F,G,H,I,L,O,Q,S process;
    class J,K,M,P,R output;
    class T downstream;
```

---

## 17. 最后一句话总结

如果把这套链路压缩成最核心的一句话 就是

 CLDCLASS 负责 识别单层结构 CWC RO 和 FLXHR 负责 补主动微物理与光学 MYD08 D3 负责 补被动场景与假单层云反演 Stage A E 先把信息收束成可交付给 Ma LUT 的严格 daily 表 Stage F 再把外部 corrected 结果重新聚合成 daily 1 low cloud 背景场 Stage G 则在 sampled 格点上给出 TIC shortwave bias demo 与 QA 结果 最终形成一条从原始主动 被动观测一直贯通到 corrected daily product 和汇报示意量的完整 2007 年链路
