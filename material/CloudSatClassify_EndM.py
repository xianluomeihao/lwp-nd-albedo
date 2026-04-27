from glob import glob
import xarray as xr
from pyhdf.SD import SD, SDC
import numpy as np
from bisect import bisect_left, bisect_right
from typing import List
from pyhdf import HDF, VS
from scipy.ndimage import zoom
from netCDF4 import Dataset
import pandas as pd
import h5py
import faulthandler
import sys
import csv
import matplotlib.pyplot as plt
from typing import List, Optional
import os
from osgeo import gdal, osr
from datetime import datetime, timedelta
import math
def find_columns(start: float,end: float,desc_array: List[float]) -> List[int]:
    # 1. 倒序变成升序，方便二分
    asc_array = desc_array[::-1]
    n = len(asc_array)

    # 2. 找到闭区间 [start, end] 的左右边界
    left_pos  = bisect_left(asc_array, start)   # 第一个 >= start 的位置
    right_pos = bisect_right(asc_array, end)    # 第一个 >  end 的位置

    # 3. 真正满足 start < x < end 的是 (left_pos, right_pos) 之间的元素
    candidates = list(range(left_pos, right_pos))
    # 把升序里的索引映射回原来的“降序”索引
    candidates = [n - 1 - i for i in candidates]

    if candidates:
        return candidates

    # 4. 没找到，找最近的那个
    #    最近的可能在 left_pos-1 或 right_pos
    best_idx = None
    best_dist = float('inf')

    for i in (left_pos - 1, right_pos):
        if 0 <= i < n:
            x = asc_array[i]
            # 计算 x 到区间 [start, end] 的最小距离
            if x < start:
                dist = start - x
            elif x > end:
                dist = x - end
            else:               # 理论上不会走到这里
                dist = 0
            if dist < best_dist:
                best_dist = dist
                best_idx = i

    return [n - 1 - best_idx] if best_idx is not None else []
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
def array_to_image_2d(array, figsize=(8, 6), title="2D Array Visualization.png",cmap="jet"):
    array = np.array(array)  # 转换为浮点数类型以支持 NaN
    array = array.astype(float)
    #array[array == 0] = 0
    plt.figure(figsize=figsize)
    plt.imshow(array, cmap=cmap, origin='upper')  # 使用 jet 色彩映射
    plt.colorbar()  # 添加颜色条
    plt.title(title)
    plt.xlabel("X")
    plt.ylabel("Y")
    plt.savefig(title,dpi=1000)
    plt.show(dpi=1000)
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


def classify_Cis(matrix):
    # 转换为numpy数组
    arr = np.asarray(matrix)

    # 统计每行各种元素的个数
    ones_count = np.sum(arr == 1, axis=1)

    # 检查每行非零元素的个数
    non_zero_count = np.sum(arr != 0, axis=1)

    # 检查非1的非零元素个数（即值为2,3,4,5...的元素）
    non_one_nonzero_count = np.sum((arr != 0) & (arr != 1), axis=1)

    # type1: 仅有一个1，其余全为0（恰好1个非零元素且为1）
    type1_mask = (ones_count == 1) & (non_zero_count == 1)

    # type2: 仅有一个1，且有一个非1的非零元素，其余为0（恰好2个非零元素：一个1，一个其他）
    # 修改后：不再局限于3,4，任何非1的非零元素都符合
    type2_mask = (ones_count == 1) & (non_one_nonzero_count == 1) & (non_zero_count == 2)

    # type3: 包含1，但要剔除type1和type2的情况
    type3_mask = (ones_count >= 1) & (~type1_mask) & (~type2_mask)

    # type4: type123之外的情况（不含1的行）
    type4_mask = ~(type1_mask | type2_mask | type3_mask)

    # 返回行索引数组
    return (np.where(type1_mask)[0],
            np.where(type2_mask)[0],
            np.where(type3_mask)[0],
            np.where(type4_mask)[0])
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

def subtract_day(ymd: str) -> str:
    y, m, d = int(ymd[0:4]), int(ymd[4:6]), int(ymd[6:8])
    days_in_month = [0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    leap = (y % 4 == 0 and y % 100 != 0) or (y % 400 == 0)
    if leap:
        days_in_month[2] = 29
    d -= 1                      # 改为减1
    if d < 1:                   # 退位到上一月（原为 d > days_in_month[m]）
        m -= 1                    # 月份减1（原为 m += 1）
        if m < 1:               # 退位到上一年（原为 m > 12）
            m = 12                # 设为12月（原为 m = 1）
            y -= 1                # 年份减1（原为 y += 1）
        d = days_in_month[m]      # 设为上一月最后一天（原为 d = 1）
    return f"{y:04d}{m:02d}{d:02d}"
# DEM = Dataset(r"G:\DEM_World.nc")['DEM'].values
DEM = xr.open_dataset(rf'G:/DEM_World.nc')
# 访问特定变量（同样需要替换'elevation'为实际变量名）
DEM = DEM['DEM']
DEM = congrid(DEM, shape=(180, 360), order=0)
#array_to_image_2d(DEM, title="DEM")
# DEM = roll_columns_to180(DEM)

np.set_printoptions(precision=5, suppress=True)

# 启用faulthandler
faulthandler.enable()

def file_search(inpath, condition="**"):
    return glob(inpath + "/**/" + condition, recursive=True)

def getcloudsattime(dt_v):
    seconds = np.array(dt_v.attach('Profile_time')[:])[:, 0]
    TAI = dt_v.attach('TAI_start')[0][0]
    start = pd.to_datetime('1993-01-01') + pd.Timedelta(seconds=TAI)
    offsets = pd.to_timedelta(seconds, unit='s')
    time = pd.date_range(start=start, end=start, periods=offsets.size)
    time = time + offsets
    oub1 = math.ceil(start.minute * 0.1) * 10 - start.minute
    oub2 = start + np.timedelta64(8, 'm')
    time_dt0 = oub2.strftime("%Y%m%d_%H%M")
    start = start.strftime("%Y%m%d_%H%M")
    return str(start)
def getMYDtime(polderfilename):
    time = polderfilename[24:28] + polderfilename[29:31] + polderfilename[32:34] + "_" + polderfilename[
                                                                                         35:37] + polderfilename[38:40]
    return time
import os

def find_earliest_in_last_2hours(basename_list):
    earliest_time = None
    earliest_basename = None
    for bn in basename_list:
        basename = os.path.basename(bn)
        # 提取时间部分（第8到11字符）
        time_part = basename[7:11]
        hour = int(time_part[:2])
        minute = int(time_part[2:])
        # 筛选小时大于等于22的时间（22:00-23:59）
        if hour >= 22:
            # 转换为分钟数便于比较（只比较小时内的分钟，因为都是22-23点）
            total_minutes = hour * 60 + minute
            if earliest_time is None or total_minutes < earliest_time:
                earliest_time = total_minutes
                earliest_basename = basename
    return earliest_basename
def find_earliest_before_2am(basename_list):
    earliest_time = None
    earliest_basename = None
    for bn in basename_list:
        basename = os.path.basename(bn)
        # 提取时间部分（第8到11字符）
        time_part = basename[7:11]
        hour = int(time_part[:2])
        minute = int(time_part[2:])
        # 筛选小时小于2的时间
        if hour < 2:
            # 转换为分钟数便于比较
            total_minutes = hour * 60 + minute
            if earliest_time is None or total_minutes < earliest_time:
                earliest_time = total_minutes
                earliest_basename = basename
    return earliest_basename
def find_strings_with_substring(lst, key):
    if key==None:
        return None
    if not isinstance(key, str):
        raise TypeError("key 必须是字符串")
    result = None
    for s in lst:
        if isinstance(s, str) and key in s:
            result=s
    return result
def remove_items_containing(string_list: List[str], target: str) -> List[str]:
    if target==None:
        return string_list
    if not isinstance(target, str):
        raise TypeError("target 必须是字符串")
    return [s for s in string_list if target not in s]
def time_difference_in_minutes(time_str1, time_str2):
    # 定义时间格式
    time_format = "%Y%m%d_%H%M"
    # 将时间字符串转换为datetime对象
    datetime1 = datetime.strptime(time_str1, time_format)
    datetime2 = datetime.strptime(time_str2, time_format)
    # 计算两个时间点之间的差异
    delta = datetime2 - datetime1
    # 将差异转换为分钟
    minutes_difference = delta.total_seconds() / 60
    return abs(minutes_difference)
def yyyymmdd_to_yyyydd(date_str):
    dt = datetime.strptime(date_str, "%Y%m%d")
    return f"{dt.year}{dt.timetuple().tm_yday:03d}"
def find_within_range(arr, target, range_val=0.01):
    def binary_search(arr, target):
        left, right = 0, len(arr) - 1
        while left <= right:
            mid = left + (right - left) // 2
            if arr[mid] == target:
                return mid
            elif arr[mid] < target:
                left = mid + 1
            else:
                right = mid - 1
        return left
    # 使用二分查找找到目标值的位置或者最接近的位置
    index = binary_search(arr, target)
    # 扩散搜索
    results = []
    left, right = index, index
    # 向左扩散
    while left > 0 and abs(arr[left - 1] - target) < range_val:
        left -= 1
    # 向右扩散
    while right < len(arr) - 1 and abs(arr[right + 1] - target) < range_val:
        right += 1
    # 记录所有符合条件的索引
    for i in range(left, right + 1):
        results.append(i)
    results = [x for x in results if x <len(arr)]
    # print(results)
    # print(len(arr))
    return results
def find_closest_index(arr, target, tolerance=0.01):
    def binary_search(left, right):
        while left <= right:
            mid = left + (right - left) // 2
            if abs(arr[mid] - target) <= tolerance:
                # 检查是否是最近的数
                if mid == 0 or abs(arr[mid] - target) < abs(arr[mid - 1] - target):
                    if mid == len(arr) - 1 or abs(arr[mid] - target) < abs(arr[mid + 1] - target):
                        return mid
                return mid - 1 if mid > 0 and abs(arr[mid - 1] - target) <= tolerance else mid + 1
            elif arr[mid] < target:
                left = mid + 1
            else:
                right = mid - 1
        return -1  # 未找到

    return binary_search(0, len(arr) - 1)
def find_special_rows(matrix: np.ndarray):
    if matrix.ndim != 2:
        raise ValueError("输入必须是 2-D NumPy 数组")

    good_rows = []
    for idx, row in enumerate(matrix):
        count_1 = (row == 1).sum()
        count_4 = (row == 4).sum()
        count_5 = (row == 5).sum()
        count_0 = (row == 0).sum()

        # 非 0/1/4/5 的元素个数
        other = len(row) - count_0 - count_1 - count_4 - count_5

        if (count_1 == 1 and
            (count_4 == 1 or count_5 == 1) and
            (count_4 + count_5) == 1 and
            other == 0):
            good_rows.append(idx)

    return good_rows
def add_borders(arr):
    if not arr:
        return arr  # 空数组直接返回

    min_border = min(arr) - 1
    max_border = max(arr) + 1

    return [min_border] + arr + [max_border]
def closest_integer(value: float) -> int:
    return round(value)
def row_col_sum(row: int, cols, arr: np.ndarray) -> float:
    # 统一把 cols 转成 1-D 数组，方便 NumPy 高级索引
    cols = np.asarray(cols, dtype=int).ravel()
    # 获取指定行列的值
    values = arr[row, cols]
    # 过滤小于0的数，只保留大于等于0的数参与求和
    return values[values >= 0].sum()
def plot_positive_lines(array1, array2, title="PLT", xlabel="X", ylabel="Y",
                        label1="1", label2="2", figsize=(30, 6)):


    # 确保输入是numpy数组
    arr1 = np.array(array1)
    arr2 = np.array(array2)

    # 创建图形
    plt.figure(figsize=figsize)

    # 创建x轴索引
    x = np.arange(len(arr1))

    # 将负数替换为NaN，这样就不会被绘制
    arr1_positive = np.where(arr1 >= 0, arr1, np.nan)
    arr2_positive = np.where(arr2 >= 0, arr2, np.nan)

    # 绘制两条线
    plt.plot(x, arr1_positive, 'b-', linewidth=0.5, label=label1, marker='o', markersize=4)
    plt.plot(x, arr2_positive, 'r-', linewidth=0.5, label=label2, marker='s', markersize=4)

    # 设置图表属性
    plt.title(title, fontsize=14)
    plt.xlabel(xlabel, fontsize=12)
    plt.ylabel(ylabel, fontsize=12)

    # 设置y轴从0开始
    plt.ylim(bottom=0)

    # 添加网格和图例
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=12)

    # 显示图表
    plt.tight_layout()
    plt.show()
def find_last_one(arr):
    """找到数组最后一个1的位置(1-based),无则返回1"""
    arr = np.atleast_1d(arr)
    idx = np.where(arr == 1)[0]
    return idx[-1] if len(idx) else 1
def GetCloudData(MYDdata, FILE_NAMECLOUDSAT,FILE_NAMECLOUDSATFLUX,MYDday,CloudSatdata,year):
    MYDDataFiles=file_search(fr"L:\MYD\{CloudSatdata[:4]}",fr"MYD08_D3.A{yyyymmdd_to_yyyydd(MYDday)}***.hdf")
    if MYDDataFiles!=[]:
        MYD08file=MYDDataFiles[0]
        MYDCOT = xr.open_dataset(MYD08file, engine='netcdf4')["Cloud_Optical_Thickness_Combined_Mean"].values
        MYDCTP = xr.open_dataset(MYD08file, engine='netcdf4')["Cloud_Top_Pressure_Day_Mean"].values
        MYDCTH = xr.open_dataset(MYD08file, engine='netcdf4')["Cloud_Top_Height_Mean"].values
        MYDCF = xr.open_dataset(MYD08file, engine='netcdf4')['Cloud_Fraction_Day_Mean'].values
        MYDCOT=roll_columns_to180(MYDCOT)
        MYDCOT[np.isnan(MYDCOT)]=0
        MYDCTP=roll_columns_to180(MYDCTP)
        MYDCTP[np.isnan(MYDCTP)]=0
        MYDCF=roll_columns_to180(MYDCF)
        MYDCF[np.isnan(MYDCF)]=0
        MYDCTH=roll_columns_to180(MYDCTH)
        MYDCTH[np.isnan(MYDCTH)]=0
    else:
        MYDCOT=np.zeros(shape=(180, 360))
        MYDCTP=np.zeros(shape=(180, 360))
        MYDCF=np.zeros(shape=(180, 360))
        MYDCTH=np.zeros(shape=(180, 360))

    MYDdata = roll_columns_to180(MYDdata)
    cloudsathdf = HDF.HDF(FILE_NAMECLOUDSAT, HDF.HC.READ)
    cloudsat = cloudsathdf.vstart()
    cloudsat_lat = cloudsat.attach('Latitude')[:]
    cloudsat_lon = cloudsat.attach('Longitude')[:]
    cloudsatFLUX = SD(rf"{FILE_NAMECLOUDSATFLUX}")
    cloudsat_FDSW = cloudsatFLUX.select('FD')[:][0]
    cloudsat_CODSW = cloudsatFLUX.select('COD')[:][0]
    cloudsat_Height = cloudsatFLUX.select('Height')[:]
    cloudsat_Height = cloudsat_Height / 1000
    cloudsat_FDSW = cloudsat_FDSW[:,0]


    cloudsat_lat=np.asarray(cloudsat_lat)
    cloudsat_lon=np.asarray(cloudsat_lon)

    print(FILE_NAMECLOUDSAT)
    cloudsatnew = SD(FILE_NAMECLOUDSAT)
    cloudsat_cldtype = cloudsatnew.select('CloudLayerType')[:]
    cloudsat_cldtop = cloudsatnew.select('CloudLayerTop')[:]
    cloudsat_cldbase = cloudsatnew.select('CloudLayerBase')[:]
    cloudsat_cldtfraction = cloudsatnew.select('CloudFraction')[:]
    cloudsat_cldphase = cloudsatnew.select('CloudPhase')[:]

    # cloudsat_lat = cloudsat_lat[cloudsat_FDSW>0]
    # cloudsat_lon = cloudsat_lon[cloudsat_FDSW>0]
    # cloudsat_cldtype=cloudsat_cldtype[cloudsat_FDSW>0]
    print(cloudsat_cldtype.shape)
    print(cloudsat_lat.shape)
    Now_Ci_Clr = np.zeros(shape=(180, 360))
    Now_ML_Ci = np.zeros(shape=(180, 360))
    Now_Ci = np.zeros(shape=(180, 360))
    Now_Unci = np.zeros(shape=(180, 360))
    Ci_Clr,ML_Ci,Ci,Unci=classify_Cis(cloudsat_cldtype)

    DataAdd_Ci_Clr = []
    DataAdd_ML_Ci = []
    DataAdd_Ci = []
    DataAdd_Unci = []
    '''
    1.row
    2.cloudsat_la
    3.cloudsat_lon
    4.T1
    5.B1
    6.COD1SW
    7.T2
    8.B2
    9.COD2SW
    10.CP1
    11.CP2
    12.CF1
    13.CF2
    14.CT1
    15.CT2
    16.MYDdata
    17MYDCTH
    18.MYDCOT
    19.MYDCTP
    20.MYDCF
    21.DEM
    '''
    for row in Ci_Clr:
        row_idx = abs(math.floor(cloudsat_lat[row]) - 90) % 180
        col_idx = (math.floor(cloudsat_lon[row]) + 360) % 360
        CT1 = cloudsat_cldtype[row][0]
        CT2 = cloudsat_cldtype[row][1]
        if CT1 >= 1 and CT1 <= 9:
            T1=cloudsat_cldtop[row][0]
            CF1=cloudsat_cldtfraction[row][0]
            B1=cloudsat_cldbase[row][0]
            CP1=cloudsat_cldphase[row][0]
            Cols1=find_columns(B1,T1,cloudsat_Height[row])
            Cols1=add_borders(Cols1)
            COD1SW=row_col_sum(row,Cols1,cloudsat_CODSW)/1000
        else:
            T1=0
            CF1=0
            B1=0
            CP1=0
            COD1SW=0
        if CT2 >= 1 and CT2 <= 9:
            T2=cloudsat_cldtop[row][1]
            CF2=cloudsat_cldtfraction[row][1]
            B2=cloudsat_cldbase[row][1]
            CP2=cloudsat_cldphase[row][1]
            Cols2 = find_columns(B2, T2, cloudsat_Height[row])
            Cols2 = add_borders(Cols2)
            COD2SW=row_col_sum(row,Cols2,cloudsat_CODSW)/1000
        else:
            T2=0
            CF2=0
            B2=0
            CP2=0
            COD2SW=0
        ArAdd = [row, cloudsat_lat[row][0], cloudsat_lon[row][0], T1, B1, COD1SW, T2, B2,COD2SW,
                 CP1,CP2, CF1, CF2,CT1, CT2, MYDdata[row_idx, col_idx],MYDCTH[row_idx, col_idx],MYDCOT[row_idx, col_idx],
                 MYDCTP[row_idx, col_idx] ,MYDCF[row_idx, col_idx],DEM[row_idx, col_idx],cloudsat_FDSW[row]]
        DataAdd_Ci_Clr.append(ArAdd)
        if COD1SW<=1 and cloudsat_FDSW[row]>0:
            Now_Ci_Clr[row_idx, col_idx] += 1
    for row in ML_Ci:
        row_idx = abs(math.floor(cloudsat_lat[row]) - 90) % 180
        col_idx = (math.floor(cloudsat_lon[row]) + 360) % 360
        CT1 = cloudsat_cldtype[row][0]
        CT2 = cloudsat_cldtype[row][1]
        if CT1 >= 1 and CT1 <= 9:
            T1=cloudsat_cldtop[row][0]
            CF1=cloudsat_cldtfraction[row][0]
            B1=cloudsat_cldbase[row][0]
            CP1=cloudsat_cldphase[row][0]
            Cols1=find_columns(B1,T1,cloudsat_Height[row])
            Cols1=add_borders(Cols1)
            COD1SW=row_col_sum(row,Cols1,cloudsat_CODSW)/1000
        else:
            T1=0
            CF1=0
            B1=0
            CP1=0
            COD1SW=0
        if CT2 >= 1 and CT2 <= 9:
            T2=cloudsat_cldtop[row][1]
            CF2=cloudsat_cldtfraction[row][1]
            B2=cloudsat_cldbase[row][1]
            CP2=cloudsat_cldphase[row][1]
            Cols2 = find_columns(B2, T2, cloudsat_Height[row])
            Cols2 = add_borders(Cols2)
            COD2SW=row_col_sum(row,Cols2,cloudsat_CODSW)/1000
        else:
            T2=0
            CF2=0
            B2=0
            CP2=0
            COD2SW=0
        ArAdd = [row, cloudsat_lat[row][0], cloudsat_lon[row][0], T1, B1, COD1SW, T2, B2,COD2SW,
                 CP1,CP2, CF1, CF2,CT1, CT2, MYDdata[row_idx, col_idx],MYDCTH[row_idx, col_idx],MYDCOT[row_idx, col_idx],
                 MYDCTP[row_idx, col_idx] ,MYDCF[row_idx, col_idx],DEM[row_idx, col_idx], cloudsat_FDSW[row]]
        DataAdd_ML_Ci.append(ArAdd)
        if COD2SW <= 1 and MYDCOT[row_idx, col_idx]>=3.6 and  cloudsat_FDSW[row]>0:
            Now_ML_Ci[row_idx, col_idx] += 1
    for row in Ci:
        row_idx = abs(math.floor(cloudsat_lat[row]) - 90) % 180
        col_idx = (math.floor(cloudsat_lon[row]) + 360) % 360
        CTCi=find_last_one(cloudsat_cldtype[row])
        CT1 = cloudsat_cldtype[row][0]
        CT2 = cloudsat_cldtype[row][CTCi]
        if CT1 >= 1 and CT1 <= 9:
            T1=cloudsat_cldtop[row][0]
            CF1=cloudsat_cldtfraction[row][0]
            B1=cloudsat_cldbase[row][0]
            CP1=cloudsat_cldphase[row][0]
            Cols1=find_columns(B1,T1,cloudsat_Height[row])
            Cols1=add_borders(Cols1)
            COD1SW=row_col_sum(row,Cols1,cloudsat_CODSW)/1000
        else:
            T1=0
            CF1=0
            B1=0
            CP1=0
            COD1SW=0
        if CT2 >= 1 and CT2 <= 9:
            T2=cloudsat_cldtop[row][CTCi]
            CF2=cloudsat_cldtfraction[row][CTCi]
            B2=cloudsat_cldbase[row][CTCi]
            CP2=cloudsat_cldphase[row][CTCi]
            Cols2 = find_columns(B2, T2, cloudsat_Height[row])
            Cols2 = add_borders(Cols2)
            COD2SW=row_col_sum(row,Cols2,cloudsat_CODSW)/1000
        else:
            T2=0
            CF2=0
            B2=0
            CP2=0
            COD2SW=0
        ArAdd = [row, cloudsat_lat[row][0], cloudsat_lon[row][0], T1, B1, COD1SW, T2, B2,COD2SW,
                 CP1,CP2, CF1, CF2,CT1, CT2, MYDdata[row_idx, col_idx],MYDCTH[row_idx, col_idx],MYDCOT[row_idx, col_idx],
                 MYDCTP[row_idx, col_idx] ,MYDCF[row_idx, col_idx],DEM[row_idx, col_idx], cloudsat_FDSW[row]]
        DataAdd_Ci.append(ArAdd)
        if COD2SW <= 1 and  cloudsat_FDSW[row]>0:
            Now_Ci[row_idx, col_idx] += 1
    for row in Unci:
        row_idx = abs(math.floor(cloudsat_lat[row]) - 90) % 180
        col_idx = (math.floor(cloudsat_lon[row]) + 360) % 360

        CT1 = cloudsat_cldtype[row][0]
        CT2 = cloudsat_cldtype[row][1]
        if CT1 >= 1 and CT1 <= 9:
            T1=cloudsat_cldtop[row][0]
            CF1=cloudsat_cldtfraction[row][0]
            B1=cloudsat_cldbase[row][0]
            CP1=cloudsat_cldphase[row][0]
            Cols1=find_columns(B1,T1,cloudsat_Height[row])
            Cols1=add_borders(Cols1)
            COD1SW=row_col_sum(row,Cols1,cloudsat_CODSW)/1000
        else:
            T1=0
            CF1=0
            B1=0
            CP1=0
            COD1SW=0
        if CT2 >= 1 and CT2 <= 9:
            T2=cloudsat_cldtop[row][1]
            CF2=cloudsat_cldtfraction[row][1]
            B2=cloudsat_cldbase[row][1]
            CP2=cloudsat_cldphase[row][1]
            Cols2 = find_columns(B2, T2, cloudsat_Height[row])
            Cols2 = add_borders(Cols2)
            COD2SW=row_col_sum(row,Cols2,cloudsat_CODSW)/1000
        else:
            T2=0
            CF2=0
            B2=0
            CP2=0
            COD2SW=0
        ArAdd = [row, cloudsat_lat[row][0], cloudsat_lon[row][0], T1, B1, COD1SW, T2, B2,COD2SW,
                 CP1,CP2, CF1, CF2,CT1, CT2, MYDdata[row_idx, col_idx],MYDCTH[row_idx, col_idx],MYDCOT[row_idx, col_idx],
                 MYDCTP[row_idx, col_idx] ,MYDCF[row_idx, col_idx],DEM[row_idx, col_idx], cloudsat_FDSW[row]]

        DataAdd_Unci.append(ArAdd)
        if  cloudsat_FDSW[row]>0:
            Now_Unci[row_idx, col_idx] += 1

    with open(fr'J:\CloudSatMarchS_V2.0\Ci_Clr\{year}\{MYDday}-{CloudSatdata}.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(DataAdd_Ci_Clr)
    with open(fr'J:\CloudSatMarchS_V2.0\ML_Ci\{year}\{MYDday}-{CloudSatdata}.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(DataAdd_ML_Ci)
    with open(fr'J:\CloudSatMarchS_V2.0\Ci\{year}\{MYDday}-{CloudSatdata}.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(DataAdd_Ci)
    with open(fr'J:\CloudSatMarchS_V2.0\Unci\{year}\{MYDday}-{CloudSatdata}.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(DataAdd_Unci)
    return Now_Ci_Clr, Now_ML_Ci, Now_Ci, Now_Unci


pixel_size = 1
sr = osr.SpatialReference()
sr.ImportFromEPSG(4326)
im_proj = sr.ExportToWkt()
im_geotrans = (-180, pixel_size, 0, 90, 0, -pixel_size)
def getmodistime(day,time):
    return str(day)+"_"+time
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
def match():
    inpathMYD = r"L:\MYD08_CloudType"
    inpathcloudsat = r"G:\2BCLDCLASS_LIDAR/"
    inpathcloudsatFlux = r"G:\2B-FLXHR-LIDAR.P2_R05/"

    for year in range(2012, 2018):

        for Month in range(1, 13):
            formatted_month = f"{Month:02d}"
            Ci_Clr = np.zeros(shape=(180, 360))
            ML_Ci = np.zeros(shape=(180, 360))
            Ci = np.zeros(shape=(180, 360))
            Unci = np.zeros(shape=(180, 360))
           # MYD=file_search(inpathMYD,fr"*MODIS_CT_{year}*")
            MYD=file_search(inpathMYD,fr"*MODIS_CT_{year}{formatted_month}*")
            for MYDCloudYtpe in MYD:
                MYDdata,b=read_geotiff(MYDCloudYtpe)
                MYDdata=MYDdata[0]
                MYDbn=os.path.basename(MYDCloudYtpe)
                Daytime=MYDbn[9:17]
                Tomorrowtime=add_day(Daytime)
                Yesterdaytime=subtract_day(Tomorrowtime)
                cloudsatfiles=file_search(inpathcloudsat+Daytime[:4]+"/"+Daytime[:4]+"_"+Daytime[4:6]+"_"+Daytime[6:],fr"*{Daytime[:4]}**.hdf*")
                #cloudsatfiles=file_search(inpathcloudsat+Daytime[:4]+"/"+Daytime[:4]+"_"+Daytime[4:6]+"_"+Daytime[6:],fr"*2012145004159_32300*")
                # cloudsatfilesTomorrowtime=file_search(inpathcloudsat+Tomorrowtime[:4]+"/"+Tomorrowtime[:4]+"_"+Tomorrowtime[4:6]+"_"+Tomorrowtime[6:],
                #                                       fr"*2012145004159_32300*")
                cloudsatfilesTomorrowtime=file_search(inpathcloudsat+Tomorrowtime[:4]+"/"+Tomorrowtime[:4]+"_"+Tomorrowtime[4:6]+"_"+Tomorrowtime[6:],
                                                      fr"*{Tomorrowtime[:4]}**.hdf*")
                cloudsatfilesYesterdaytime=file_search(inpathcloudsat+Yesterdaytime[:4]+"/"+Yesterdaytime[:4]+"_"+Yesterdaytime[4:6]+"_"+Yesterdaytime[6:],
                                                      fr"*{Yesterdaytime[:4]}**.hdf*")
                TDE=find_earliest_before_2am(cloudsatfiles)
                TME=find_earliest_before_2am(cloudsatfilesTomorrowtime)
                # YDE=find_earliest_in_last_2hours(cloudsatfiles)
                # YME=find_earliest_in_last_2hours(cloudsatfilesTomorrowtime)

                cloudsatfiles=remove_items_containing(cloudsatfiles,TDE)
                addfile=find_strings_with_substring(cloudsatfilesTomorrowtime,TME)

                # cloudsatfiles=remove_items_containing(cloudsatfiles,YDE)
                # addfile=find_strings_with_substring(cloudsatfilesTomorrowtime,YME)
                # if addfile !=None:
                #     cloudsatfiles.append(addfile)

               #cloudsatfilesTomorrowtime=remove_items_containing(cloudsatfilesTomorrowtime,TME)
                #TME = find_earliest_before_2am(cloudsatfilesTomorrowtime)
                #addfile = find_strings_with_substring(cloudsatfilesTomorrowtime, TME)
                if addfile !=None:
                    cloudsatfiles.append(addfile)
                    print(addfile)
                for cloudsatfile in cloudsatfiles:
                    CloudSatbn=os.path.basename(cloudsatfile)
                    CloudSatday=CloudSatbn[:19]
                    print(CloudSatday[:7])
                    CloudSatFlux=file_search(inpathcloudsatFlux+Daytime[:4],fr"*{CloudSatday}*.hdf*")
                    if CloudSatFlux!=[]:
                        CloudSatFlux=CloudSatFlux[0]
                    else:
                        continue
                    print(MYDbn)
                    print(Daytime)
                    print(cloudsatfile)
                    print(CloudSatFlux)
                    #将错误信息写入文件
                    # Now_Ci_Clr, Now_ML_Ci, Now_Ci, Now_Unci = GetCloudData(MYDdata, cloudsatfile, CloudSatFlux, Daytime,
                    #                                                        CloudSatday, year)
                    # Ci_Clr += Now_Ci_Clr
                    # ML_Ci += Now_ML_Ci
                    # Ci += Now_Ci
                    # Unci += Now_Unci
                    try:
                        Now_Ci_Clr, Now_ML_Ci, Now_Ci, Now_Unci = GetCloudData(MYDdata, cloudsatfile, CloudSatFlux, Daytime, CloudSatday, year)
                        Ci_Clr+=Now_Ci_Clr
                        ML_Ci+=Now_ML_Ci
                        Ci+=Now_Ci
                        Unci+=Now_Unci
                    except Exception as e:
                        print(f"Python异常: {e}")
                    finally:
                        faulthandler.disable()
            #im_geotrans = (90, 360./im_data.shape[1], 0, 60, 0, -180./im_data.shape[0])
            write_tiff(rf"J:\CloudSatMarchS_V2.0\Ci_Clr{year}{formatted_month}.tif", Ci_Clr, im_proj=im_proj, im_geotrans=im_geotrans)
            write_tiff(rf"J:\CloudSatMarchS_V2.0\ML_Ci{year}{formatted_month}.tif", ML_Ci, im_proj=im_proj, im_geotrans=im_geotrans)
            write_tiff(rf"J:\CloudSatMarchS_V2.0\Ci{year}{formatted_month}.tif", Ci, im_proj=im_proj, im_geotrans=im_geotrans)
            write_tiff(rf"J:\CloudSatMarchS_V2.0\Unci{year}{formatted_month}.tif", Unci, im_proj=im_proj, im_geotrans=im_geotrans)


match()
