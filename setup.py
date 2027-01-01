# -*- coding: utf-8 -*-
"""qstock fork 改造版 setup.py
让 pip install -e . 能装这份 fork 版本,覆盖 pypi 版本。
"""
from setuptools import setup

setup(
    name="qstock",
    version="1.3.8+kumu.1",
    description="qstock fork: 修复 Python 3.13 + 数据源兼容性问题,加 akshare 容错",
    packages=["qstock", "qstock.data", "qstock.plot", "qstock.stock", "qstock.backtest", "qstock.quant"],
    package_dir={"qstock": "."},
    include_package_data=False,  # never publish local cookies or caches
    exclude_package_data={"": ["cookies.json", "*.pyc"]},
    python_requires=">=3.8",
    install_requires=[
        "pandas>=1.3",
        "numpy>=1.20",
        "matplotlib>=3.5",
        "requests>=2.20",
        "beautifulsoup4", "tqdm", "jsonpath", "multitasking", "func-timeout",
        "py-mini-racer", "pyecharts", "plotly", "seaborn", "jieba",
        "akshare>=1.10",  # fork 新增:容错回退数据源
    ],
    extras_require={"quant": ["statsmodels"]},
)
