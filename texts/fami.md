
## Low-Light Image Enhancement Based on Improved Retinex with Guided Filtering and Adaptive Gamma Correction


# 经典Retinex算法的OpenCV实现，其中SSR通过高斯滤波估计光照，再在对数域中计算反射分量
编号	算法	中文名称	用途
01	Gamma	Gamma校正	基础对照组
02	CLAHE	限制对比度自适应直方图均衡化	传统方法对照组
03	SSR	单尺度Retinex	基础算法
04	MSR	多尺度Retinex	进阶算法
05	Improved Retinex	改进Retinex	最终核心算法



# 整个系统可以分成五个核心模块：
1. 图像预处理。
2. 光照分量估计。
3. 反射分量估计。
4. 分量增强。
5. 图像重建与质量评价。

Retinex理论认为，一张图像可以分解为两个部分：

I(x,y)=R(x,y) * L(x,y)

其中：
符号	 含义	    通俗理解
I	    原始图像	相机拍到的照片
R	    反射分量	物体本身的颜色、纹理
L	    光照分量	环境中的光照强度
odot	逐像素乘法	对应位置相乘

整个项目最核心的问题就是如何合理地估计光照分量