# -*- coding: utf-8 -*-
"""
qstock fork 扩展模块:资产定价模型
================================

把课本上的资产定价模型(CAPM / Fama-French 三因子)做成可调用的工程接口,
贴合经济统计专业的应用场景。

主要 API:
- compute_returns(prices, method)        价格 -> 收益率
- capm_regression(asset, market, rf)     CAPM 单因子回归,返回 alpha/beta/R²/t值/p值
- fama_french_regression(asset, mkt, smb, hml, rf)  FF 三因子回归
- rolling_beta(asset, market, window)    滚动 beta(看系统性风险随时间变化)
- get_market_returns(start, end, code)   便捷:从 qstock 拉指数 -> 收益率
- capm_summary(asset, market, rf)         友好中文汇总表 + 原始 statsmodels 结果

约定:
- 收益率默认用对数收益率(log return),适合回归(正态分布假设)
- risk_free 默认 0(无风险利率);可传日化/周化/月化数值或序列
- 输出年化 alpha 时:period='daily' 用 252,'weekly' 用 52,'monthly' 用 12
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm


def compute_returns(prices, method="log"):
    """价格序列 -> 收益率序列

    Parameters
    ----------
    prices : pd.Series or pd.DataFrame
        价格序列,用 close 列即可
    method : str
        'log' 对数收益率(默认,适合回归)
        'simple' 简单收益率

    Returns
    -------
    pd.Series or pd.DataFrame  收益率序列(首行为 NaN 已丢弃)
    """
    if not isinstance(prices, (pd.Series, pd.DataFrame)):
        raise TypeError("prices 必须是 pd.Series 或 pd.DataFrame")
    if method == "log":
        ret = np.log(prices / prices.shift(1))
    elif method == "simple":
        ret = prices.pct_change()
    else:
        raise ValueError("method 只能是 'log' 或 'simple'")
    return ret.dropna()


def _align_and_demean(ret_asset, ret_market, risk_free):
    """对齐 + 减无风险利率"""
    if isinstance(ret_asset, pd.DataFrame):
        ret_asset = ret_asset.iloc[:, 0]
    if isinstance(ret_market, pd.DataFrame):
        ret_market = ret_market.iloc[:, 0]
    df = pd.concat([ret_asset, ret_market], axis=1, join="inner").dropna()
    df.columns = ["asset", "market"]
    rf = risk_free if isinstance(risk_free, (pd.Series, pd.DataFrame)) else risk_free
    if isinstance(rf, (pd.Series, pd.DataFrame)):
        rf = pd.Series(rf).reindex(df.index).ffill().fillna(0.0)
    else:
        rf = float(rf)
    df["excess_asset"] = df["asset"] - rf
    df["excess_market"] = df["market"] - rf
    return df


def capm_regression(asset_returns, market_returns, risk_free=0.0, period="daily"):
    """CAPM 单因子回归: R_i - R_f = alpha + beta * (R_m - R_f) + epsilon

    Returns
    -------
    dict  包含 alpha, beta, r_squared, t_alpha, t_beta, p_alpha, p_beta,
          n, std_err_alpha, std_err_beta, alpha_annualized
    """
    df = _align_and_demean(asset_returns, market_returns, risk_free)
    X = sm.add_constant(df["excess_market"])
    y = df["excess_asset"]
    model = sm.OLS(y, X).fit()

    periods_per_year = {"daily": 252, "weekly": 52, "monthly": 12, "yearly": 1}.get(period, 252)

    return {
        "alpha": float(model.params["const"]),
        "beta": float(model.params["excess_market"]),
        "r_squared": float(model.rsquared),
        "adj_r_squared": float(model.rsquared_adj),
        "t_alpha": float(model.tvalues["const"]),
        "t_beta": float(model.tvalues["excess_market"]),
        "p_alpha": float(model.pvalues["const"]),
        "p_beta": float(model.pvalues["excess_market"]),
        "std_err_alpha": float(model.bse["const"]),
        "std_err_beta": float(model.bse["excess_market"]),
        "n": int(model.nobs),
        "alpha_annualized": float(model.params["const"]) * periods_per_year,
        "resid_std": float(np.sqrt(model.mse_resid)),
    }


def fama_french_regression(asset_returns, market_returns, smb, hml, risk_free=0.0):
    """Fama-French 三因子回归:
        R_i - R_f = alpha + b_mkt*(R_m-R_f) + b_smb*SMB + b_hml*HML + epsilon

    Parameters
    ----------
    smb, hml : pd.Series  SMB/HML 因子收益率序列(从 CSMAR/Wind/RESSET 等数据库获取)

    Returns
    -------
    dict  包含 alpha, beta_mkt, beta_smb, beta_hml, r_squared, 各 t 值与 p 值
    """
    if isinstance(asset_returns, pd.DataFrame):
        asset_returns = asset_returns.iloc[:, 0]
    if isinstance(market_returns, pd.DataFrame):
        market_returns = market_returns.iloc[:, 0]
    if isinstance(smb, pd.DataFrame):
        smb = smb.iloc[:, 0]
    if isinstance(hml, pd.DataFrame):
        hml = hml.iloc[:, 0]

    df = pd.concat({
        "asset": asset_returns,
        "market": market_returns,
        "smb": smb,
        "hml": hml,
    }, axis=1, join="inner").dropna()
    if df.empty:
        raise ValueError("四序列对齐后为空,检查索引是否一致(建议用日历日对齐)")

    rf = risk_free
    if isinstance(rf, (pd.Series, pd.DataFrame)):
        rf = pd.Series(rf).reindex(df.index).ffill().fillna(0.0)
    else:
        rf = float(rf)

    df["excess_asset"] = df["asset"] - rf
    df["excess_market"] = df["market"] - rf
    X = sm.add_constant(df[["excess_market", "smb", "hml"]])
    y = df["excess_asset"]
    model = sm.OLS(y, X).fit()

    return {
        "alpha": float(model.params["const"]),
        "beta_mkt": float(model.params["excess_market"]),
        "beta_smb": float(model.params["smb"]),
        "beta_hml": float(model.params["hml"]),
        "r_squared": float(model.rsquared),
        "adj_r_squared": float(model.rsquared_adj),
        "t_alpha": float(model.tvalues["const"]),
        "t_mkt": float(model.tvalues["excess_market"]),
        "t_smb": float(model.tvalues["smb"]),
        "t_hml": float(model.tvalues["hml"]),
        "p_alpha": float(model.pvalues["const"]),
        "p_mkt": float(model.pvalues["excess_market"]),
        "p_smb": float(model.pvalues["smb"]),
        "p_hml": float(model.pvalues["hml"]),
        "n": int(model.nobs),
        "resid_std": float(np.sqrt(model.mse_resid)),
    }


def rolling_beta(asset_returns, market_returns, window=60, risk_free=0.0):
    """滚动 beta:看个股系统性风险随时间变化
    Parameters
    ----------
    window : int  滚动窗口(默认 60 个交易日 ≈ 3 个月)
    """
    df = _align_and_demean(asset_returns, market_returns, risk_free)
    out = []
    for end in range(window, len(df)):
        sub = df.iloc[end - window:end]
        X = sm.add_constant(sub["excess_market"])
        y = sub["excess_asset"]
        try:
            m = sm.OLS(y, X).fit()
            out.append({"date": sub.index[-1], "beta": float(m.params["excess_market"]),
                        "alpha_annual": float(m.params["const"]) * 252})
        except Exception:
            continue
    return pd.DataFrame(out).set_index("date") if out else pd.DataFrame(columns=["beta", "alpha_annual"])


def get_market_returns(start="20260101", end="20260831", code="sh000001"):
    """便捷:从 qstock 拉指数 -> 对数收益率

    code: 'sh000001' 上证综指 / 'sh000300' 沪深300 / 'sz399006' 创业板指

    fork 改造点:
    - qstock.get_data 对指数代码在东方财富接口失败时,akshare fallback 走 A 股路径会再失败
    - 这里对指数代码直接走 akshare.stock_zh_index_daily,绕开 qstock 兼容问题
    """
    try:
        import qstock as qs
        df = qs.get_data(code, start=start, end=end)
        if not df.empty:
            return compute_returns(df["close"], method="log")
    except Exception:
        pass
    # 指数代码 fallback:akshare 新浪指数日线
    import akshare as ak
    idx = ak.stock_zh_index_daily(symbol=code)
    idx["date"] = pd.to_datetime(idx["date"])
    s_ts = pd.to_datetime(str(start))
    e_ts = pd.to_datetime(str(end))
    idx = idx[(idx["date"] >= s_ts) & (idx["date"] <= e_ts)].copy()
    if idx.empty:
        raise ValueError(f"拉不到 {code} 的指数数据")
    return compute_returns(idx.set_index("date")["close"], method="log")
def capm_summary(asset_returns, market_returns, risk_free=0.0, period="daily",
                 asset_name="个股", market_name="市场指数"):
    """返回 (summary_df, model) 元组
    summary_df: 中文友好的回归结果表
    model: statsmodels OLS 结果对象(用户可继续诊断)
    """
    df = _align_and_demean(asset_returns, market_returns, risk_free)
    X = sm.add_constant(df["excess_market"])
    y = df["excess_asset"]
    model = sm.OLS(y, X).fit()

    periods_per_year = {"daily": 252, "weekly": 52, "monthly": 12}.get(period, 252)
    summary = pd.DataFrame({
        "系数": [model.params["const"], model.params["excess_market"]],
        "标准误": [model.bse["const"], model.bse["excess_market"]],
        "t 值": [model.tvalues["const"], model.tvalues["excess_market"]],
        "p 值": [model.pvalues["const"], model.pvalues["excess_market"]],
        "显著性": [
            "***" if p < 0.01 else ("**" if p < 0.05 else ("*" if p < 0.1 else ""))
            for p in [model.pvalues["const"], model.pvalues["excess_market"]]
        ],
    }, index=[f"alpha (常数项, 年化={model.params['const']*periods_per_year:.4f})",
              f"beta ({market_name} 风险暴露)"])
    return summary, model
