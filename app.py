"""
ESG Investing Web Application
Flask backend serving the portfolio optimization engine.
"""
import os
import io
import base64

import pandas as pd
import numpy as np
import statsmodels.api as sm
from statsmodels.stats.correlation_tools import cov_nearest
from sklearn.covariance import LedoitWolf
import cvxpy as cp
from cvxpy.atoms.affine.wraps import psd_wrap
import seaborn as sea
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
DATA_DIR = os.path.dirname(os.path.abspath(__file__))


# ── Financial Engine (unchanged logic from original) ────────────────────────

def getFamaFrench3_returns(stocks):
    ff_data = pd.read_csv(os.path.join(DATA_DIR, 'fama_french_data.csv'),
                          index_col='date', parse_dates=True)
    ff_data = ff_data.loc[ff_data.index > '2017']
    ff_data = ff_data.resample('ME').last()

    stocks = stocks.loc[stocks.index < '2022-04'].resample('ME').last()

    excess = stocks.pct_change()
    excess.ffill(inplace=True)
    excess.fillna(0, inplace=True)
    excess = excess.subtract(ff_data.RF, axis=0)

    factors = ff_data[['Mkt-RF', 'SMB', 'HML']]
    factors = sm.add_constant(factors)

    ff_betas = sm.OLS(excess, factors).fit().params
    ff_betas = ff_betas.set_axis(excess.columns, axis=1)
    ff_betas = ff_betas.transpose()

    r_f = ff_data.RF.mean()
    mkt_prem = ff_data['Mkt-RF'].mean()
    SMB = ff_data.SMB.mean()
    HML = ff_data.HML.mean()
    ff_betas = ff_betas.set_axis(['const', 'b1', 'b2', 'b3'], axis=1)

    e_r = (r_f + ff_betas.b1 * mkt_prem + ff_betas.b2 * SMB + ff_betas.b3 * HML) * 12
    return e_r


def BlackLit_opt(prices, risk_a):
    Q = getFamaFrench3_returns(prices)
    Q = Q[Q > -1]
    prices = prices.loc[:, Q.index]

    mcap_data = pd.read_csv(os.path.join(DATA_DIR, 'mktcap.csv'), index_col='ticker')
    mcap_data.index = [stock.split()[0] for stock in mcap_data.index]
    mcap_data = mcap_data.loc[prices.columns]
    mcap_data.fillna(mcap_data.mean(), inplace=True)

    returns = prices.pct_change()
    returns = returns.dropna(axis=0, how='all').dropna(axis=1, how='all')
    if len(returns.columns) < len(prices.columns):
        prices = prices.loc[:, returns.columns]
        Q = Q.loc[returns.columns]
        mcap_data = mcap_data.loc[returns.columns]
    mcap_wgts = (mcap_data / mcap_data.sum()).CUR_MKT_CAP.values

    A = risk_a
    returns = returns.fillna(0)
    cov_shrunk = LedoitWolf().fit(returns)
    S = cov_shrunk.covariance_

    pi = 2.0 * A * (S @ mcap_wgts)

    P = np.zeros((len(Q), len(Q)))
    np.fill_diagonal(P, 1)

    tau = 1.0 / float(len(prices))
    c = 1.0
    omega = np.dot(np.dot(P, S), P.T) / c

    r2 = np.linalg.inv(tau * P @ S @ P.T + omega)
    post_pi = pi + np.dot((tau * S @ P.T) @ r2, (Q - P @ pi))

    c2 = np.linalg.inv(tau * P @ S @ P.T + omega)
    post_S = (1.0 + tau) * S - np.dot(np.dot(tau ** 2.0 * np.dot(S, P.T), c2), np.dot(P, S))

    symS = (post_S + post_S.T) / 2
    semidefS = cov_nearest(symS)

    return post_pi, semidefS, Q.index


def allocate(E, S, G, r_a, no_sec=None, no_stock=None):
    esg = pd.read_csv(os.path.join(DATA_DIR, 'esg_scores.csv'), index_col='ticker')
    prices = pd.read_csv(os.path.join(DATA_DIR, 'daily_prices.csv'),
                         index_col='date', parse_dates=True)

    esg = esg.loc[prices.columns]
    sec = pd.read_csv(os.path.join(DATA_DIR, 'env.csv'),
                      usecols=['GICS_SECTOR_NAME', 'ticker'], index_col=0).loc[prices.columns]
    esg = pd.merge(esg, sec, left_index=True, right_index=True)
    esg = esg.sort_index()
    prices = prices.sort_index(axis=1)

    esg.index = [stock.split()[0] for stock in esg.index]
    esg = esg.sort_index()
    prices.columns = [stock.split()[0] for stock in prices.columns]
    prices = prices.sort_index(axis=1)

    if no_sec:
        esg = esg.loc[~esg.GICS_SECTOR_NAME.isin(no_sec)].sort_index()
        prices = prices.loc[:, esg.index]
    if no_stock:
        esg = esg.loc[~esg.index.isin(no_stock)].sort_index()
        prices = prices.loc[:, esg.index]

    ret, cov, stocks = BlackLit_opt(prices, r_a)
    cov = psd_wrap(cov)
    esg = esg.loc[stocks]

    wgts = cp.Variable(len(ret))
    E_scr = esg.E_score.values @ wgts
    S_scr = esg.S_score.values @ wgts
    G_scr = esg.G_score.values @ wgts
    risk = cp.quad_form(wgts, cov)

    cons = [cp.sum(wgts) == 1, wgts <= 0.10, wgts >= 0,
            E_scr >= E, S_scr >= S, G_scr >= G]
    obj = cp.Minimize(risk - r_a * ret @ wgts)

    prob = cp.Problem(obj, cons)
    prob.solve()

    if wgts.value is None:
        raise ValueError("Optimization failed -- try lowering your ESG thresholds or risk aversion.")

    weights = np.array(wgts.value.round(3))

    wgts_df = pd.DataFrame(weights, columns=['Weight'], index=stocks)
    wgts_df['Return'] = ret
    scores = [E_scr.value, S_scr.value, G_scr.value]

    spx = pd.read_csv(os.path.join(DATA_DIR, 'daily_spx.csv'),
                       index_col=0, parse_dates=True)
    ret_1Y = prices.iloc[-252:].pct_change()
    ret_1Y['SPX'] = spx[-252:].pct_change()
    cov_beta = ret_1Y.cov().iloc[:, -1]
    beta_1Y = cov_beta / ret_1Y.SPX.var()
    wgts_df['Beta'] = beta_1Y[:-1]

    return wgts_df, scores


def build_chart(port, scores):
    """Generate the donut pie chart and return it as a base64 PNG string."""
    po = port.Weight
    po = po[po > 0]
    p_b = port.Beta.loc[po.index]
    beta = np.round(np.dot(po, p_b), 2)

    p = port.Weight * 100
    p.index = [stock.split()[0] for stock in p.index]
    annual_ret = np.round(np.dot(port.Return, port.Weight) * 252 * 100, 2)

    sea.set_theme()
    fig, ax = plt.subplots(figsize=(10, 8))
    wedges, texts, autotexts = ax.pie(
        p[p > 0], labels=p[p > 0].index,
        autopct='%.1f%%', explode=np.full(len(p[p > 0].index), 0.05))

    center = plt.Circle((0, 0), 0.45, fc='white')
    ax.add_artist(center)

    ax.set_title('Investment Portfolio:',
                 bbox={'facecolor': 'none', 'edgecolor': 'black', 'boxstyle': 'round'},
                 fontdict={'family': 'serif', 'color': 'black', 'weight': 'bold', 'size': 20})
    ax.legend(loc='upper left', title='Stocks:', bbox_to_anchor=(1.02, 1), borderaxespad=0)

    esg_string = (f"ESG Ratings: \n\nE:         {np.round(scores[0], 1)} "
                  f"\nS:         {np.round(scores[1], 1)} "
                  f"\nG:         {np.round(scores[2], 1)} "
                  f"\nTotal:   {np.round((scores[0] + scores[1] + scores[2]) / 3, 1)}")
    risk_ret_string = f'Annual Return: {annual_ret}% \n1-Year Beta:        {beta}'

    ax.annotate(risk_ret_string, xy=(-1.2, 0.85), xytext=(-2, 0.85), fontsize=14, weight='bold',
                bbox=dict(boxstyle="round", facecolor='lightblue', edgecolor='steelblue', alpha=0.4))
    ax.annotate(esg_string, xy=(-1.2, 0.45), xytext=(-2, 0.21), fontsize=14, weight='bold',
                bbox=dict(boxstyle="round", facecolor='lightblue', edgecolor='steelblue', alpha=0.3))

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


# ── Flask Routes ────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/optimize', methods=['POST'])
def optimize():
    try:
        data = request.get_json()
        E = float(data['E'])
        S = float(data['S'])
        G = float(data['G'])
        r_a = float(data['risk_aversion'])

        no_sec = [s.strip() for s in data.get('exclude_sectors', []) if s.strip()]
        no_stock = [s.strip().upper() for s in data.get('exclude_stocks', '').split(',') if s.strip()]

        no_sec = no_sec or None
        no_stock = no_stock or None

        port, scores = allocate(E, S, G, r_a, no_sec, no_stock)
        chart_b64 = build_chart(port, scores)

        # Build holdings table (only stocks with weight > 0)
        holdings = port[port.Weight > 0][['Weight', 'Beta']].copy()
        holdings['Weight_pct'] = (holdings.Weight * 100).round(1)
        holdings['Beta'] = holdings.Beta.round(2)
        holdings = holdings.sort_values('Weight', ascending=False)

        annual_ret = np.round(np.dot(port.Return, port.Weight) * 252 * 100, 2)
        po = port.Weight[port.Weight > 0]
        p_b = port.Beta.loc[po.index]
        port_beta = np.round(np.dot(po, p_b), 2)

        return jsonify({
            'success': True,
            'chart': chart_b64,
            'metrics': {
                'annual_return': float(annual_ret),
                'beta': float(port_beta),
                'E_score': round(float(scores[0]), 1),
                'S_score': round(float(scores[1]), 1),
                'G_score': round(float(scores[2]), 1),
                'ESG_total': round(float((scores[0] + scores[1] + scores[2]) / 3), 1),
                'num_stocks': int((port.Weight > 0).sum()),
            },
            'holdings': [
                {'ticker': idx, 'weight': row.Weight_pct, 'beta': row.Beta}
                for idx, row in holdings.iterrows()
            ]
        })

    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f'Optimization error: {str(e)}'}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)
