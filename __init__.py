#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：Jinyi Zhang 
@Date    ：2022/9/29 20:20 
'''
#数据模块
#股票、债券、期货、基金等交易行情数据
from qstock.data.trade import *

#新闻数据
from qstock.data.news import *
#股票基本面数据
from qstock.data.fundamental import *
##行业、概念板块数据
from qstock.data.industry import *
#资金流向数据
from qstock.data.money import *
#宏观经济数据
from qstock.data.macro import *

#可视化模块
from qstock.plot.data_plot import *
from qstock.plot.chart_plot import *

#选股模块
from qstock.stock.stock_pool import *
from qstock.stock.ths_em_pool import *

#回测模块(Python 3.13 装不上 pyfolio 时跳过,不影响 data/plot/stock 使用)
try:
    from qstock.backtest.vec_backtest import *
    from qstock.backtest.turtle import *
    from qstock.backtest.bt_backtest import *
except Exception as _bt_err:
    import warnings
    warnings.warn(f'qstock.backtest 加载失败(回测功能不可用): {_bt_err}')

#问财数据
try:
    import pywencai
except Exception:
    pywencai = None

def wencai(query,query_type='stock'):
    '''获取结果'''
    if pywencai is None:
        raise RuntimeError('pywencai 未安装,问财功能不可用')
    result=pywencai.get(query=query,query_type=query_type)
    return result
    
from qstock import wencai

# ===== fork 扩展模块(2026-09):资产定价模型(CAPM / Fama-French)=====
# 贴经济统计专业:把课本上的资产定价模型做成可调用的工程接口
# 文档见 qstock/quant/asset_pricing.py
try:
    from qstock.quant import (
        compute_returns,
        capm_regression,
        fama_french_regression,
        rolling_beta,
        get_market_returns,
        capm_summary,
    )
except Exception as _quant_err:
    import warnings
    warnings.warn(f'qstock.quant 加载失败(资产定价模型不可用): {_quant_err}')
