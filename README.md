# ESG Portfolio Optimizer

A web-based portfolio allocation tool that integrates Environmental, Social, and Governance (ESG) criteria into quantitative equity portfolio construction. Users set ESG preferences and risk tolerance through an interactive dashboard, and the system generates an optimized portfolio using modern portfolio theory.

Built as part of **FIN620** by Luc C. Smith & Samuel M. Reisgys.

---

## How It Works

The application combines three financial models to produce ESG-constrained portfolios:

1. **Proprietary ESG Scoring** — Raw ESG data from the Bloomberg Terminal (500+ fields across Environmental, Social, and Governance pillars) is normalized, weighted, and converted into percentile-ranked scores for ~1,960 Nasdaq Composite stocks.

2. **Fama-French 3-Factor Model** — Predicts expected annual returns for each stock using market risk premium, size premium (SMB), and value premium (HML) factor loadings estimated via OLS regression.

3. **Black-Litterman Model** — Blends the Fama-French return predictions with market-implied equilibrium returns (derived from market-cap weights) to produce more stable posterior return and covariance estimates. Uses Ledoit-Wolf covariance shrinkage.

4. **Mean-Variance Optimization** — Solves for optimal portfolio weights using convex optimization (CVXPY) subject to:
   - Weights sum to 1 (fully invested)
   - Max 10% per stock (diversification)
   - No short selling
   - Portfolio E, S, and G scores meet user-specified minimums

---

## ESG Score Methodology

Each pillar score is a weighted combination of sub-components, converted to a percentile rank (0-100):

**Environmental (E)**
| Component | Weight | Fields |
|-----------|--------|--------|
| GHG Emissions | 35% | Scope 1, Scope 2, total GHG estimates (revenue-normalized, inverted) |
| Policies | 15% | Biodiversity, green building, emission reduction, climate change, water (Y/N) |
| EU Taxonomy / Paris Compliance | 50% | DNSH adaptation, biodiversity, mitigation, pollution, waste |

**Social (S)**
| Component | Weight | Fields |
|-----------|--------|--------|
| Policies | 80% | Anti-bribery, ethics, whistleblower, health/safety, human rights, child labor, modern slavery |
| Employee Unionization | 20% | Percentage of unionized employees |

**Governance (G)**
| Component | Weight | Fields |
|-----------|--------|--------|
| Meeting Commitments | 30% | Audit/board meetings per year, nomination attendance, committee sizes |
| Board Diversity | 20% | Age range, female executives, women on board, executive turnover |
| Independence / Integrity | 50% | Independent directors, non-executive directors, executive shareholding |

**Total ESG** = Average of E, S, G percentile ranks.

---

## Project Structure

```
.
├── app.py                          # Flask web application (backend + optimization engine)
├── esg_investing_application.py    # Original tkinter desktop GUI
├── templates/
│   └── index.html                  # Web dashboard (single-page frontend)
├── static/
│
├── esg_scores.csv                  # Final ESG scores (E, S, G, total) per stock
├── daily_prices.csv                # Daily closing prices (2017-2022)
├── daily_spx.csv                   # S&P 500 benchmark prices
├── fama_french_data.csv            # Fama-French 3-factor data
├── mktcap.csv                      # Market capitalization per stock
├── env.csv                         # Environmental data + sector info
│
├── data/
│   ├── esg_scores/
│   │   ├── calc_esg_scores.py      # ESG score calculation script
│   │   ├── calc_esg_scores.ipynb   # Jupyter notebook report
│   │   ├── env.csv, soc.csv, gov.csv, revenue_adj.csv
│   │   └── esg_scores.csv
│   │
│   ├── nasdaq-comp/
│   │   ├── bloomAPI_ESG_data.py    # Bloomberg API data gathering
│   │   ├── symbols.csv             # Nasdaq Composite member symbols
│   │   ├── environmental_fields.csv, social_fields.csv, governance_fields.csv
│   │   └── esg-data-gathered/      # Raw Bloomberg output (~47 MB)
│   │
│   └── price-data/
│       ├── get_prices.py           # Bloomberg price data gathering
│       ├── daily_prices.csv, daily_spx.csv, esg_scores.csv
│       └── README.md
│
├── .gitignore
└── README.md
```

---

## Setup & Usage

### Quick Start

```bash
git clone https://github.com/sanhaaa/ESG-Portfolio-Optimzer.git
cd ESG-Portfolio-Optimzer
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python3 app.py
```

Open **http://127.0.0.1:5000** in your browser.

No Bloomberg Terminal access needed — all data is pre-gathered in CSV files.

For detailed setup instructions, see **[SETUP.md](SETUP.md)**.

---

## Using the Dashboard

1. **Set ESG thresholds** (0-100) — minimum Environmental, Social, and Governance scores the portfolio must meet
2. **Set risk aversion** (0-5) — controls the return vs. volatility tradeoff
3. **Exclude sectors** — click sector chips to toggle exclusion
4. **Exclude stocks** — type tickers separated by commas
5. **Generate Portfolio** — runs the optimization (~30 seconds)
6. **Reset** — returns all inputs to defaults

The output shows:
- Portfolio summary metrics (annual return, beta, ESG scores, number of holdings)
- Donut allocation chart
- Holdings breakdown table with individual weights and betas

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML, CSS, JavaScript (no frameworks) |
| Backend | Flask |
| Optimization | CVXPY (convex programming) |
| Factor Model | statsmodels (OLS regression) |
| Covariance | scikit-learn (Ledoit-Wolf shrinkage) |
| Visualization | matplotlib, seaborn |
| Data | pandas, numpy |
| Data Source | Bloomberg Terminal (via pdblp, pre-gathered) |

---

## Data Sources

- **Bloomberg Terminal** — ESG metrics, stock prices, market capitalization for Nasdaq Composite members
- **Kenneth French Data Library** — Fama-French 3-factor daily returns (Mkt-RF, SMB, HML, RF)
- **S&P 500 Index** — Benchmark for beta calculations
