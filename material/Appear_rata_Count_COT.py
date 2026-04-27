import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from glob import glob
import matplotlib.colors as mcolors
from scipy import ndimage
from osgeo import gdal, osr
import cartopy.crs as ccrs
import matplotlib.colors as colors
np.set_printoptions(suppress=True, precision=6)
from glob import glob
import xarray as xr
import numpy as np
from scipy.ndimage import zoom
import matplotlib.pyplot as plt
from osgeo import gdal, osr
def congrid(array, shape, order=0):
    return zoom(array, (shape[0] / array.shape[0], shape[1] / array.shape[1]), order=order)
def roll_columns_to180(arr):
    # 检查数组列数是否足够
    if arr.shape[1] < 181:
        raise ValueError("输入数组的列数必须至少为181")

    # 计算需要左滚的列数（将索引180的列移到最前面）
    n_columns = arr.shape[1]
    roll_count = 180  # 左滚180列（使索引180成为0）

    # 使用np.roll进行循环左滚，沿轴1（列方向）操作
    rolled_array = np.roll(arr, shift=-roll_count, axis=1)
    return rolled_array
def add_day(ymd: str) -> str:
    y, m, d = int(ymd[0:4]), int(ymd[4:6]), int(ymd[6:8])
    days_in_month = [0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    leap = (y % 4 == 0 and y % 100 != 0) or (y % 400 == 0)
    if leap:
        days_in_month[2] = 29
    d += 1
    if d > days_in_month[m]:      # 进位到下一月
        d = 1
        m += 1
        if m > 12:                # 进位到下一年
            m = 1
            y += 1
    return f"{y:04d}{m:02d}{d:02d}"
# DEM = Dataset(r"G:\DEM_World.nc")['DEM'].values

def file_search(inpath, condition="**"):
    return glob(inpath + "/**/" + condition, recursive=True)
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
def downsample_4x4_preserve_nan(arr):
    """
    将二维数组降采样（每4x4块计算平均值），但保持原始形状不变
    如果4x4块中有NaN，对应位置在扩展后仍然保持NaN

    参数:
    arr: 二维numpy数组

    返回:
    降采样后但保持原始形状的二维数组，NaN位置保持不变
    """
    if not isinstance(arr, np.ndarray) or arr.ndim != 2:
        raise ValueError("输入必须是二维numpy数组")

    # 获取原始形状
    original_shape = arr.shape

    # 计算需要填充的行数和列数，使其能被4整除
    pad_rows = (4 - original_shape[0] % 4) % 4
    pad_cols = (4 - original_shape[1] % 4) % 4

    # 在数组底部和右侧填充nan
    if pad_rows > 0 or pad_cols > 0:
        padded_arr = np.pad(arr, ((0, pad_rows), (0, pad_cols)),
                            mode='constant', constant_values=np.nan)
    else:
        padded_arr = arr.copy()

    padded_shape = padded_arr.shape
    new_rows = padded_shape[0] // 4
    new_cols = padded_shape[1] // 4

    # 创建结果数组（降采样后的形状）
    downsampled = np.full((new_rows, new_cols), np.nan)

    # 对每个4x4块进行处理
    for i in range(new_rows):
        for j in range(new_cols):
            # 提取4x4块
            block = padded_arr[i * 4:(i + 1) * 4, j * 4:(j + 1) * 4]

            # 检查块中是否有非nan值
            non_nan_mask = ~np.isnan(block)

            if np.any(non_nan_mask):
                # 计算非nan值的平均值
                downsampled[i, j] = np.nanmean(block)
            # 如果全部都是nan，则保持nan

    # 创建扩展后的数组，初始化为NaN
    expanded = np.full(padded_shape, np.nan)

    # 将降采样值填充到对应的4x4块中
    for i in range(new_rows):
        for j in range(new_cols):
            if not np.isnan(downsampled[i, j]):
                # 只有当下采样值不是NaN时，才填充整个4x4块
                expanded[i * 4:(i + 1) * 4, j * 4:(j + 1) * 4] = downsampled[i, j]

    # 截取到原始形状
    result = expanded[:original_shape[0], :original_shape[1]]

    return result
def plot_F(cloud_base_height,title="PLT",output="",CMAP="Paired",sum=0):
    MAX_V=np.abs(cloud_base_height).max()
    cloud_base_height=cloud_base_height*100
    cloud_base_height=np.array(cloud_base_height,dtype=float)
    #cloud_base_height[cloud_base_height==0] = np.nan
    # 获取纬度和经度数组
    lat_size, lon_size = cloud_base_height.shape
    #cloud_base_height = np.roll(cloud_base_height, lon_size // 2, axis=1)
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
    plt.title(""+fr'{title}'+"\n"+fr"case: {int(sum)}"+"\n", fontsize=35,pad=0.5)
    plt.tight_layout()
    #output = output.replace(" ", "_")
    plt.savefig(output+fr'/{title}.png', bbox_inches='tight')
    plt.show()
def read_geotiff(fname):
    dset = gdal.Open(fname)
    ncols = dset.RasterXSize
    nrows = dset.RasterYSize
    nbands = dset.RasterCount
    geo_transform = dset.GetGeoTransform()
    # dset_proj = gdal.GetProjection()
    data = np.zeros((nbands, nrows, ncols), dtype=np.float64)
    for i in range(nbands):
        data[i] = dset.GetRasterBand(i + 1).ReadAsArray(0, 0, ncols, nrows)
    # return data, geo_transform, dset_proj
    return data, geo_transform
import cartopy.feature as cfeature
from matplotlib import colors
from scipy.ndimage import gaussian_filter
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from matplotlib import colors
from scipy.ndimage import gaussian_filter
def plot_F_smooth_gaussian(cloud_base_height, title="PLT", output="", CMAP="viridis", sum=0, sigma=1.5,
                           border_handling=True,MAX=50):
    cloud_base_height = np.array(cloud_base_height * 100, dtype=float)
    nan_mask = np.isnan(cloud_base_height)
    nan_percentage = np.sum(nan_mask) / nan_mask.size * 100
    print(f"空值比例: {nan_percentage:.2f}%")

    # 用0替换NaN以便处理，保存掩码用于后续恢复
    data_filled = cloud_base_height.copy()
    data_filled[nan_mask] = 0

    # 边缘填充处理
    if border_handling:
        padding_size = int(2 * sigma) + 1
        data_filled = np.pad(data_filled, padding_size, mode='symmetric')
        nan_mask = np.pad(nan_mask, padding_size, mode='symmetric')

    # 创建权重矩阵：有效值=1，NaN位置=0
    weights = (~nan_mask).astype(float)

    # 加权高斯滤波
    smoothed = gaussian_filter(data_filled * weights, sigma=sigma, mode='reflect')
    weight_smoothed = gaussian_filter(weights, sigma=sigma, mode='reflect')

    # 避免除零，归一化
    weight_smoothed[weight_smoothed == 0] = 1e-10
    smoothed = smoothed / weight_smoothed

    # 裁剪回原始大小
    if border_handling:
        smoothed = smoothed[padding_size:-padding_size, padding_size:-padding_size]
        nan_mask = nan_mask[padding_size:-padding_size, padding_size:-padding_size]

    # 恢复NaN值
    smoothed[nan_mask] = np.nan

    # 确保非负
    smoothed = np.where(smoothed < 0, 0, smoothed)
    plt.imshow(smoothed, cmap=CMAP)
    #smoothed[~np.isnan(nan_mask) & np.isnan(smoothed)] = 0

    # === 绘图部分 ===
    lat_size, lon_size = smoothed.shape
    latitudes = np.linspace(90, -90, lat_size)
    longitudes = np.linspace(0, 360, lon_size, endpoint=False)
    lon_grid, lat_grid = np.meshgrid(longitudes, latitudes)

    fig = plt.figure(figsize=(15, 11), dpi=150)
    ax = fig.add_subplot(111, projection=ccrs.Mollweide(central_longitude=180))

    ax.set_facecolor('#F5E6D3')
    ax.add_feature(cfeature.COASTLINE, linewidth=2, edgecolor='k')
    # 注释掉或删除下面这一行，以不显示国家边境
    # ax.add_feature(cfeature.BORDERS, linewidth=0.3, edgecolor='gray')

    cmap = plt.get_cmap(CMAP)
    cmap.set_bad('#F5E6D3', 1.0)
    cmap.set_under('#F5E6D3', 1.0)
    mesh = ax.pcolormesh(
        lon_grid, lat_grid, smoothed,
        cmap=cmap,
        norm=colors.Normalize(vmin=0, vmax=MAX),
        transform=ccrs.PlateCarree(),
        shading='auto'
    )

    # gl = ax.gridlines(draw_labels=True, linewidth=0.5, color='gray', alpha=0.5, linestyle='--')
    gl = ax.gridlines(draw_labels=False, linewidth=0.5, color='gray', alpha=0.5, linestyle='--')
    gl.top_labels = gl.right_labels = False

    cbar = plt.colorbar(mesh, ax=ax, shrink=0.5, orientation='horizontal', pad=0.05, extend='max')
    cbar.set_label('Overestimation Rate (Percentage %)', fontsize=27)
    cbar.ax.tick_params(axis='both', labelsize=25)
    #plt.title(f"{title}\nCase: {int(sum)} | NaN: {nan_percentage:.1f}% | Sigma: {sigma}", fontsize=16, pad=20)
    plt.title(f"{title}\nCase: {int(sum)}", fontsize=32, pad=20)
    plt.tight_layout()

    if output:
        plt.savefig(f"{output}/{title}_gaussian_smooth.png", bbox_inches='tight', dpi=500)
    plt.show()

    return smoothed

path=r"J:\CloudSatMarchS_V2.0\COT"
# 四季配置：月份列表、季节名称、标题后缀
seasons = [
    (["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12"], "ALL", ""),
    (["12", "01", "02"], "Winter", "Winter"),
    (["03", "04", "05"], "Spring", "Spring"),
    (["06", "07", "08"], "Summer", "Summer"),
    (["09", "10", "11"], "Autumn", "Autumn")
]

for months, season_name, title_name in seasons:
    Right = np.zeros(shape=(180, 360))
    Wrong = np.zeros(shape=(180, 360))
    All = np.zeros(shape=(180, 360))
    # 读取All文件（该季节所有月份）
    # for m in months:
    #
    #     a0, b = read_geotiff(rf"J:\CloudSatMarchS_V2.0\COT\MLCsModiswrong_bin{i}File{m}.tif")
    #     All = All + a0[0]

    # 读取5个bin的Right和Wrong（该季节所有月份）
    for i in range(5):
        for m in months:
            a1, b = read_geotiff(rf"J:\CloudSatMarchS_V2.0\COT\MLCsCloudSatwrong_bin{i}File{m}.tif")
            Wrong += a1[0]
            a2, b = read_geotiff(rf"J:\CloudSatMarchS_V2.0\COT\MLCsModiswrong_bin{i}File{m}.tif")
            Right += a2[0]
    # for i in range(5):
    #     for m in months:
    #         a1, b = read_geotiff(rf"J:\CloudSatMarchS_V2.0\COT\MLCsCloudSatright_bin{i}File{m}.tif")
    #         Right += a1[0]
    #         a2, b = read_geotiff(rf"J:\CloudSatMarchS_V2.0\COT\MLCsModisright_bin{i}File{m}.tif")
    #         Wrong += a2[0]
    print(f"\n=== {season_name} ===")
    print(np.sum(Right + Wrong))
    All=Right + Wrong
    # 计算频率
    print("Right - Wrong",np.sum(Right - Wrong))
    rate = np.divide(Right - Wrong, All, where=(All != 0))
    sum_total = np.sum(Right + Wrong)
    rate[All == 0] = np.nan
    rate = downsample_2d_preserve_shape(rate, (2, 2))
    print(np.sum(Right + Wrong) / np.sum(All))

    # 绘图（保持原有格式）
    plot_F_smooth_gaussian(
        rate,
        title=fr"{title_name} TICs MLCs COT Rata 2007–2017",
        output=path,
        CMAP="turbo",
        sum=sum_total,
        MAX=100
    )