尚老师原话 

那个下行短波辐射，你给个3个数据吧，一个是TOA处的，一个是TOA处经过晴空直接到达下层LC大云顶的下短波辐射，一个是确实经过了TSC之后衰减了之后到达。下层云顶的这个短波辐射，所以说你可以把这个TA的标成TOA，然后没有经过TIC的标成原版的，然后经过TIC的标成corrected的这个短波辐射。

按这个list准备吧

cloudfraction是modis 液态云的

也就是modis 看到的low cloud LC



## 文件名：SHZ.nc

**维度/索引：** `( year, day, Lat, Lon)`

### 变量列表 (Variables)

| **变量名称**                            | **备注 / 细分项**      |
| --------------------------------------- | ---------------------- |
| **Cloud fraction**                      | (MODIS) (以 LC 为准)   |
| **Nd - 前**                             | (云滴数浓度 - 校正前)  |
| **Nd - corrected**                      | (云滴数浓度 - 校正后)  |
| **Albedo - 前**                         | (反照率 - 校正前)      |
| **Albedo - corrected**                  | (反照率 - 校正后)      |
| **SW $\downarrow$ @ toa**               | (大气层顶向下短波辐射) |
| **SW $\downarrow$ 经过晴空到达 LC top** | (其实有TIC) **前**     |
| **SW $\downarrow$ 经过TIC 到达LC top**  | **Corrected**          |



