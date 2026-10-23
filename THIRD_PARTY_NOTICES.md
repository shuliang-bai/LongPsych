# 第三方组件与许可证

LongPsych 本身以 GNU General Public License v3.0（见 `LICENSE`）发布。安装包内置了以下第三方组件，它们各自的许可证均与 GPL-3.0 兼容；各组件的完整许可证文本随安装包一起保存在对应的 `*.dist-info` 目录中。

| 组件 | 用途 | 许可证 |
|---|---|---|
| Python 运行时 | 程序运行环境 | PSF License |
| Tcl/Tk（tkinter） | 桌面界面 | Tcl/Tk License（BSD 风格） |
| NumPy | 数值计算 | BSD-3-Clause（内置 OpenBLAS：BSD-3-Clause；libgfortran：GPL-3.0+ 附 GCC 运行库例外） |
| pandas | 数据读取与整理 | BSD-3-Clause |
| SciPy | 统计计算 | BSD-3-Clause |
| Matplotlib | 图形 | Matplotlib License（PSF 风格） |
| contourpy、kiwisolver、cycler | Matplotlib 依赖 | BSD-3-Clause |
| fonttools、pyparsing | Matplotlib 依赖 | MIT |
| Pillow | 图像与界面图形 | MIT-CMU（HPND） |
| openpyxl、et_xmlfile | 读取 Excel | MIT |
| python-dateutil | 日期处理 | Apache-2.0 / BSD-3-Clause 双许可 |
| pytz、six | 时区与兼容 | MIT |
| tzdata | 时区数据 | Apache-2.0 |
| PyInstaller 引导程序 | 打包 | GPL-2.0+ 附打包例外（允许分发打包后的程序） |
| Inno Setup 及其简体中文界面文件（packaging/ChineseSimplified.isl，Zhenghan Yang 维护） | Windows 安装程序 | Inno Setup License（允许免费再分发） |

## Mplus

LongPsych 不包含、也不分发 Mplus。模型估计时，程序以独立进程调用用户自行安装并获得许可的 Mplus 命令行程序。Mplus 的使用受 Muthén & Muthén 许可条款约束，与本软件的 GPL-3.0 许可证相互独立。
