import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from glob import glob
import matplotlib.colors as mcolors
from scipy import ndimage
from osgeo import gdal, osr
import cartopy.crs as ccrs
import os
import matplotlib.colors as colors
np.set_printoptions(suppress=True, precision=6)
def file_search(inpath, condition="**"):
    return glob(inpath + "/**/" + condition, recursive=True)


def file_search_plus(inpath, condition="**", need="01"):
    # 第一步：用 glob 粗筛
    candidates = glob(os.path.join(inpath, "**", condition), recursive=True)

    # 第二步：精确过滤 basename 的第5、6位是 '01'
    filtered = []
    for path in candidates:
        basename = os.path.basename(path)
        if len(basename) >= 6 and basename[4:6] == need:
            print(basename)
            filtered.append(path)
    return filtered
def closest_integer(value: float) -> int:
    return round(value)
def plot_N(cloud_base_height,title="NUM",output="",CMAP="Paired"):
    MAX_V=np.abs(cloud_base_height).max()*0.6
    #cloud_base_height=cloud_base_height*100
    cloud_base_height=np.array(cloud_base_height,dtype=float)
    cloud_base_height[cloud_base_height==0] = np.nan
    # 获取纬度和经度数组
    lat_size, lon_size = cloud_base_height.shape
    cloud_base_height = np.roll(cloud_base_height, lon_size // 2, axis=1)
    latitudes = np.linspace(90, -90, lat_size)
    longitudes = np.linspace(0, 360, lon_size, endpoint=False)

    # 创建经纬度网格
    lon_grid, lat_grid = np.meshgrid(longitudes, latitudes)

    # 创建图形和地图投影
    fig = plt.figure(figsize=(15, 11))
    ax = fig.add_subplot(111, projection=ccrs.Mollweide(central_longitude=180))

    # ==== 关键修改1：设置地图背景为灰色 ====
    ax.set_facecolor('#d3d3d3')  # 设置整个地图背景为浅灰色
    # ax.add_feature(cfeature.OCEAN, zorder=0, facecolor='#d3d3d3')  # 海洋区域灰色
    #ax.add_feature(cfeature.LAND, zorder=0, facecolor='#d3d3d3')  # 陆地区域灰色

    # ==== 关键修改2：设置NaN值的显示颜色为灰色 ====
    cmap = plt.get_cmap(CMAP)
    cmap.set_bad('#d3d3d3', 1.0)  # 将NaN值设置为灰色

    # 绘制云底高度数据
    mesh = ax.pcolormesh(
        lon_grid, lat_grid, cloud_base_height,
        cmap=cmap,
        #norm=colors.Normalize(vmin=0, vmax=200),
        norm=colors.Normalize(vmin=0,vmax=MAX_V),
        transform=ccrs.PlateCarree()
    )

    # 添加地图特征
    ax.coastlines(color='k', linewidth=0.5)  # 黑色海岸线
    g = ax.gridlines(draw_labels=False, linewidth=0.5, color='gray', alpha=0.5,
                     xlocs=np.arange(-180, 181, 60),
                     ylocs=np.arange(-90, 91, 30))
    g.xlabel_style = {'size': 25}
    g.ylabel_style = {'size': 25}

    # 添加颜色条
    cbar = plt.colorbar(mesh, ax=ax, shrink=0.5, orientation='horizontal', pad=0.01, extend='max')
    cbar.set_label('Num)', fontsize=30)
    cbar.ax.tick_params(axis='both', labelsize=25)
    # 设置标题并优化布局
    plt.title(""+fr'{title}'+"\n", fontsize=35,pad=0.5)
    plt.tight_layout()
    output = output.replace(" ", "_")
    plt.savefig(output+fr'{title}.png', bbox_inches='tight')
    plt.show()

def downsample_2d_preserve_shape(array, block_size=(2, 2), fill_value=np.inf):
    """
    将二维数组降采样但保持形状不变（中间过程不再写入 nan）

    参数:
    array: 二维 numpy 数组
    block_size: 降采样的块大小，默认为 (2, 2)
    fill_value: 用于填充的“哨兵值”，默认 np.inf（保证不会与正常数据冲突）

    返回:
    降采样后的二维数组，形状与原数组相同，外部可见的 nan 与原版完全一致
    """
    if not isinstance(array, np.ndarray):
        array = np.array(array)

    rows, cols = array.shape
    block_rows, block_cols = block_size

    # 计算需要填充的行数和列数
    pad_rows = (block_rows - rows % block_rows) % block_rows
    pad_cols = (block_cols - cols % block_cols) % block_cols

    # 用哨兵值填充，而不再用 nan
    if pad_rows > 0 or pad_cols > 0:
        padded_array = np.pad(array, ((0, pad_rows), (0, pad_cols)),
                              mode='constant', constant_values=fill_value)
    else:
        padded_array = array.copy()

    # 把原始 nan 也临时替换成哨兵值，防止后续被当成“有效值”参与平均
    nan_mask = np.isnan(padded_array)
    padded_array[nan_mask] = fill_value

    padded_rows, padded_cols = padded_array.shape
    downsampled_rows = padded_rows // block_rows
    downsampled_cols = padded_cols // block_cols

    # 重塑以便逐块计算
    reshaped = padded_array.reshape(downsampled_rows, block_rows,
                                    downsampled_cols, block_cols)

    # 预分配结果
    downsampled = np.full((downsampled_rows, downsampled_cols), fill_value,
                          dtype=padded_array.dtype)

    for i in range(downsampled_rows):
        for j in range(downsampled_cols):
            block = reshaped[i, :, j, :]
            # 只把“非哨兵”值视为有效
            valid = block[block != fill_value]
            if valid.size > 0:
                downsampled[i, j] = np.mean(valid)
            # 若全为哨兵，则保持 fill_value（后面会再换回 nan）

    # 上采样回填充后的形状
    upsampled = np.repeat(np.repeat(downsampled, block_rows, axis=0),
                          block_cols, axis=1)

    # 把哨兵值换回 nan，保证对外表现与原版一致
    upsampled[upsampled == fill_value] = np.nan

    # 裁剪回原始形状
    result = upsampled[:rows, :cols]
    return result
def write_tiff(filename, im_data, im_proj=None, im_geotrans=None, sample_data=None):

    # Step 1: Check sample_data is offering?
    if sample_data is not None:
        sample_data_dataset = gdal.Open(sample_data)
        im_proj = sample_data_dataset.GetProjection()
        im_geotrans = sample_data_dataset.GetGeoTransform()
        del sample_data_dataset

    # Step 2: determine data type and dimensions.
    if 'int8' in im_data.dtype.name:
        datatype = gdal.GDT_Byte
    elif 'int16' in im_data.dtype.name:
        datatype = gdal.GDT_UInt16
    else:
        datatype = gdal.GDT_Float32

    if im_data.ndim == 2:
        im_bands, (im_height, im_width) = 1, im_data.shape

    elif im_data.ndim == 3:
        if im_data.shape[0] <= 10:
            im_bands, im_height, im_width = im_data.shape
        if im_data.shape[1] <= 10:
            im_height, im_bands, im_width = im_data.shape
        if im_data.shape[2] <= 10:
            im_height, im_width, im_bands = im_data.shape

    # Step 3: create a tiff file.
    dataset = gdal.GetDriverByName("GTiff").Create(filename, im_width, im_height, im_bands, datatype,['COMPRESS=LZW'])


    if (im_geotrans is not None) & (im_proj is not None):
        dataset.SetGeoTransform(im_geotrans)  # 写入仿射变换参数
        dataset.SetProjection(im_proj)        # 写入投影

    if im_bands == 1:
        dataset.GetRasterBand(1).WriteArray(im_data)  # 写入数组数据

    if 1 < im_bands <= 10:
        if im_data.shape[0] <= 10:
            for i in range(im_bands):
                dataset.GetRasterBand(i + 1).WriteArray(im_data[i, :, :])
        if im_data.shape[1] <= 10:
            for i in range(im_bands):
                dataset.GetRasterBand(i + 1).WriteArray(im_data[:, i, :])
        if im_data.shape[2] <= 10:
            for i in range(im_bands):
                dataset.GetRasterBand(i + 1).WriteArray(im_data[:, :, i])

    del dataset
def plot_F(cloud_base_height,title="PLT",output="",CMAP="Paired"):
    MAX_V=np.abs(cloud_base_height).max()
    cloud_base_height=cloud_base_height*100
    cloud_base_height=np.array(cloud_base_height,dtype=float)
    #cloud_base_height[cloud_base_height==0] = np.nan
    # 获取纬度和经度数组
    lat_size, lon_size = cloud_base_height.shape
    cloud_base_height = np.roll(cloud_base_height, lon_size // 2, axis=1)
    latitudes = np.linspace(90, -90, lat_size)
    longitudes = np.linspace(0, 360, lon_size, endpoint=False)

    # 创建经纬度网格
    lon_grid, lat_grid = np.meshgrid(longitudes, latitudes)

    # 创建图形和地图投影
    fig = plt.figure(figsize=(15, 11))
    ax = fig.add_subplot(111, projection=ccrs.Mollweide(central_longitude=180))

    # ==== 关键修改1：设置地图背景为灰色 ====
    ax.set_facecolor('#F5E6D3')  # 设置整个地图背景为浅灰色
    # ax.add_feature(cfeature.OCEAN, zorder=0, facecolor='#d3d3d3')  # 海洋区域灰色
    #ax.add_feature(cfeature.LAND, zorder=0, facecolor='#d3d3d3')  # 陆地区域灰色

    # ==== 关键修改2：设置NaN值的显示颜色为灰色 ====
    cmap = plt.get_cmap(CMAP)
    cmap.set_bad('#F5E6D3', 1.0)  # 将NaN值设置为灰色

    # 绘制云底高度数据
    mesh = ax.pcolormesh(
        lon_grid, lat_grid, cloud_base_height,
        cmap=cmap,
        #norm=colors.Normalize(vmin=0, vmax=200),
        norm=colors.Normalize(vmin=0,vmax=100),
        transform=ccrs.PlateCarree()
    )

    # 添加地图特征
    ax.coastlines(color='k', linewidth=0.5)  # 黑色海岸线
    g = ax.gridlines(draw_labels=False, linewidth=0.5, color='gray', alpha=0.5,
                     xlocs=np.arange(-180, 181, 60),
                     ylocs=np.arange(-90, 91, 30))
    g.xlabel_style = {'size': 25}
    g.ylabel_style = {'size': 25}

    # 添加颜色条
    cbar = plt.colorbar(mesh, ax=ax, shrink=0.5, orientation='horizontal', pad=0.01, extend='max')
    cbar.set_label('Occurrence Rate(Percentage %)', fontsize=30)
    cbar.ax.tick_params(axis='both', labelsize=25)
    # 设置标题并优化布局
    plt.title(""+fr'{title}'+fr""+"\n", fontsize=35,pad=0.5)
    plt.tight_layout()
    output = output.replace(" ", "_")
    plt.savefig(output+fr'{title}.png', bbox_inches='tight')
    plt.show()



rightcount=np.zeros((180, 360))
wrongcount=np.zeros((180, 360))

# 1.row不用管
# 2.cloudsat_lat纬度
# 3.cloudsat_lon经度
# 4.T1云顶高低1
# 5.B1云底高度1
# 6.COD1SW CloudSat短波云光学厚度1
# 7.T2云顶高度2
# 8.B2云底高度2
# 9.COD2SW CloudSat云光学厚度2
# 10.CP1云相态1
# 11.CP2云相态2
# 12.CF1云量1
# 13.CF2云量2
# 14.CT1云类型1
# 15.CT2云类型2（从这里上面的数据都来自CloudSat）
# 16.MYDdata不用管
# 17MYDCTH Modis的云顶高度
# 18.MYDCOT Modis的云光学厚度
# 19.MYDCTP Modis的云顶压强
# 20.MYDCF Modis的云量
# 21.DEM 地形
# 22.SW CloudSat的大气顶短波
#cloudsat_lat纬度，cloudsat_lon经度，T2云顶高度2，Modis的云顶高度，CloudSat云光学厚度2，Modis的云光学厚度，T1云顶高低1，CP2云相态2
Data_Abstract = [1, 2, 6, 16,8,17,3,9,5,5]
import math
# 假设 file_search, closest_integer, write_tiff 已定义

files = file_search(rf"J:\CloudSatMarchS_V2.0\ML_Ci", fr"*csv*")
print(len(files))



# 用于分组的边界（左闭右开，最后一个区间包含1.0）
bins = [0.2, 0.4, 0.6, 0.8, 1.0]
def classify_by_month(file_list):
    # 创建12个月份的分类字典
    monthly_files = {f"File{i:02d}": [] for i in range(1, 13)}

    for file_path in file_list:
        # 获取basename用于提取月份
        basename = os.path.basename(file_path)

        # 从文件名中提取月份（格式：20131219...，第5-6位是月份）
        if len(basename) >= 6:
            month_str = basename[4:6]  # 提取"12"这样的月份
            month = int(month_str)

            if 1 <= month <= 12:
                key = f"File{month:02d}"
                # 保留完整的原始路径，不是basename
                monthly_files[key].append(file_path)

    return monthly_files
print(len(files))
FileResult = classify_by_month(files)
total = sum(len(v) for v in FileResult.values())
for key in sorted(FileResult.keys()):
    # 初始化五个范围的计数数组
    CloudSatrightcounts = [np.zeros((180, 360), dtype=int) for _ in range(5)]
    CloudSatwrongcounts = [np.zeros((180, 360), dtype=int) for _ in range(5)]
    Modisrightcounts = [np.zeros((180, 360), dtype=int) for _ in range(5)]
    Modiswrongcounts = [np.zeros((180, 360), dtype=int) for _ in range(5)]
    for file_path in FileResult[key]:
        print(file_path)
        try:
            df = pd.read_csv(file_path, header=None)
        except pd.errors.EmptyDataError:
            print(f"跳过空文件: {file_path}")
            continue
        data = df.values

        # 原始过滤条件（保持原样）
        mask = data[:, 21] > 0
        filtered_array = data[mask][:, Data_Abstract]   # Data_Abstract 需提前定义
        mask = filtered_array[:, 4] < 1# 主动卫星卷云光学厚度
        filtered_array = filtered_array[mask]
        mask = filtered_array[:, 5] > 3.6# Modis光学厚度
        filtered_array = filtered_array[mask]
        mask = filtered_array[:, 6] < 3.3# 主动卫星水云高度
        filtered_array = filtered_array[mask]
        mask = filtered_array[:, 7] == 3# 主动卫星下层云云相态
        filtered_array = filtered_array[mask]

        # 数据预处理（取整、单位转换）
        for row in filtered_array:
            row[0] = closest_integer(row[0])
            row[1] = closest_integer(row[1])
            row[3] = row[3] / 1000

        # 统计：根据第五列的值划分到不同范围
        for row in filtered_array:
            row_idx = abs(math.floor(row[0]) - 90) % 180
            col_idx = (math.floor(row[1]) + 360) % 360
            if 0 <= row_idx < 180 and 0 <= col_idx < 360:
                # 确定所属的bin索引 (0~4)
                bin_idx = np.digitize(row[4], bins, right=False)  # 返回0~5
                if bin_idx == 5:   # 处理>=1.0的情况（实际已被过滤，但保留安全）
                    bin_idx = 4
                # 更新对应范围的计数
                if row[3] >= 7:
                    CloudSatrightcounts[bin_idx][row_idx, col_idx] += (row[4]+row[9])
                    Modisrightcounts[bin_idx][row_idx, col_idx] += row[5]
                else:
                    CloudSatwrongcounts[bin_idx][row_idx, col_idx] += (row[4]+row[9])
                    Modiswrongcounts[bin_idx][row_idx, col_idx] += row[5]
                print("DATA:",(row[4]+row[9]),row[5])
            else:
                print(f"警告: 索引超出范围 ({row_idx}, {col_idx})")

    # 保存五个范围的TIFF文件
    sr = osr.SpatialReference()
    sr.ImportFromEPSG(4326)
    im_proj = sr.ExportToWkt()
    im_geotrans = (-180, 1, 0, 90, 0, -1)
    continue
    for i in range(5):
        write_tiff(rf"J:\CloudSatMarchS_V2.0\COT\MLCsCloudSatright_bin{i}{key}.tif", CloudSatrightcounts[i],
                   im_proj=im_proj, im_geotrans=im_geotrans)
        write_tiff(rf"J:\CloudSatMarchS_V2.0\COT\MLCsModisright_bin{i}{key}.tif", Modisrightcounts[i],
                   im_proj=im_proj, im_geotrans=im_geotrans)
        write_tiff(rf"J:\CloudSatMarchS_V2.0\COT\MLCsCloudSatwrong_bin{i}{key}.tif", CloudSatwrongcounts[i],
                   im_proj=im_proj, im_geotrans=im_geotrans)
        write_tiff(rf"J:\CloudSatMarchS_V2.0\COT\MLCsModiswrong_bin{i}{key}.tif", Modiswrongcounts[i],
                   im_proj=im_proj, im_geotrans=im_geotrans)


    # 打印统计信息（可选）
    print(f"rightcount 总和: {np.sum(rightcount)}")
    print(f"wrongcount 总和: {np.sum(wrongcount)}")
    plot_N(rightcount,title="right")
    plot_N(wrongcount,title="wrong")
    # 安全的除法计算
    denominator = wrongcount + rightcount
    error_rate = np.where(denominator != 0, wrongcount / denominator, 0)

    print("错误计数:",np.sum(wrongcount))
    print("正确计数:",np.sum(rightcount))
    sum=np.sum(wrongcount)+np.sum(rightcount)
    print("错误率:")
    print(error_rate)
    # 绘制结果
    plot_F(error_rate)
    denominator = wrongcount + rightcount
    rate = np.divide(wrongcount, denominator, where=(denominator != 0))

    # 可选：将除零的位置设为 NaN 或 0
    rate[denominator == 0] = np.nan  # 或者 0
    GN=rate
    rate=downsample_2d_preserve_shape(rate,(4,4))
    rate[GN==np.nan]=np.nan
    # 然后绘图
    plot_F(rate,title="rate",CMAP="coolwarm")
    print("OK")
    # print(filtered_array.shape)
    # print(filtered_array[0][0])
    # print(filtered_array)
    # for i in filtered_array:
    #     print(i)