# Setup Guide

Step-by-step instructions to get the ESG Portfolio Optimizer running on any machine.

---

## Prerequisites

- Python 3.10 or higher
- pip (comes with Python)
- Git (to clone the repo)

Check your Python version:

```bash
python3 --version
```

---

## Step 1: Clone the Repository

```bash
git clone https://github.com/sanhaaa/ESG-Portfolio-Optimzer.git
cd ESG-Portfolio-Optimzer
```

---

## Step 2: Create a Virtual Environment

This keeps all dependencies isolated from your system Python.

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

You should see `(venv)` at the start of your terminal prompt.

---

## Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs: Flask, pandas, numpy, statsmodels, cvxpy, seaborn, matplotlib, scikit-learn.

---

## Step 4: Run the Web App

```bash
python3 app.py
```

Open your browser and go to:

```
http://127.0.0.1:5000
```

---

## Step 5: Use the Dashboard

1. Drag the **E, S, G sliders** to set your minimum ESG score thresholds (0-100)
2. Drag the **Risk Aversion slider** (0 = aggressive, 5 = conservative)
3. Click sector chips to exclude specific sectors from the portfolio
4. Type stock tickers to exclude (e.g. `TSLA, AAPL`)
5. Click **Generate Portfolio** and wait ~30 seconds
6. View the allocation chart, portfolio metrics, and holdings table
7. Click **Reset** to clear everything and start over

---

## Running the Original Desktop GUI (Optional)

If you want to run the original tkinter desktop version instead:

```bash
python3 esg_investing_application.py
```

A desktop window will open with sliders and buttons. Same optimization engine, different interface.

---

## Deactivating the Virtual Environment

When you're done:

```bash
deactivate
```

---

## Troubleshooting

**"ModuleNotFoundError: No module named ..."**
Make sure your virtual environment is activated (`source venv/bin/activate`) and you ran `pip install -r requirements.txt`.

**"Address already in use" when running app.py**
Another process is using port 5000. Either kill it or run on a different port:

```bash
python3 -c "from app import app; app.run(port=5001)"
```

**Optimization fails with high ESG thresholds**
If you set E, S, and G all above ~90, there may not be enough qualifying stocks to build a valid portfolio. Lower the thresholds or reduce the number of excluded sectors.

**tkinter not found (desktop GUI only)**
On Linux you may need to install it separately:

```bash
sudo apt-get install python3-tk
```

macOS and Windows include tkinter with Python by default.
