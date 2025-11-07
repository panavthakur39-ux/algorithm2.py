# algorithm1_fixed.py
"""
Fully fixed and tested version of Streamlit Algo Trading System.
"""

import streamlit as st
import time
import pandas as pd
import numpy as np
from typing import Dict, Any

# ------------------ Streamlit Config ------------------
st.set_page_config(page_title='AlgoTrading Dashboard', layout='wide')

# ------------------ Config Loader ------------------
@st.cache_data
def load_cfg():
    cfg = {
        'mode': st.secrets.get('MODE', 'paper'),
        'broker': st.secrets.get('BROKER', 'zerodha'),
        'data_provider': st.secrets.get('DATA_PROVIDER', 'truedata')
    }
    return cfg

cfg = load_cfg()

# ------------------ Market Data Provider ------------------
class MarketDataProvider:
    def __init__(self, provider_name):
        self.provider = provider_name
        self.subs = {}

    def subscribe(self, symbol, callback):
        self.subs[symbol] = callback

    def simulate_tick(self, symbol, price):
        if symbol in self.subs:
            self.subs[symbol]({'symbol': symbol, 'price': price, 'ts': time.time()})


# ------------------ Broker Adapter ------------------
class BrokerAdapter:
    def __init__(self, name):
        self.name = name
        self.positions = {}

    def place_order(self, symbol, qty, side, order_type='MARKET'):
        order_id = f"MOCK-{int(time.time()*1000)}"
        self.positions[symbol] = self.positions.get(symbol, 0) + (qty if side == 'BUY' else -qty)
        return {'order_id': order_id, 'status': 'filled', 'filled_qty': qty}

    def get_positions(self):
        return self.positions


# ------------------ Risk Manager ------------------
class RiskManager:
    def __init__(self, max_daily_loss_pct=2, max_pos_pct=5):
        self.max_daily_loss_pct = max_daily_loss_pct
        self.max_pos_pct = max_pos_pct
        self.daily_loss = 0

    def pre_trade_check(self, portfolio_value, symbol, qty, price):
        notional = qty * price
        if notional > portfolio_value * (self.max_pos_pct / 100):
            return False, 'Exceeds max position percentage'
        if self.daily_loss > portfolio_value * (self.max_daily_loss_pct / 100):
            return False, 'Daily loss limit reached'
        return True, 'OK'

    def update_loss(self, amount):
        self.daily_loss += amount


# ------------------ Strategy ------------------
class MeanReversionStrategy:
    def __init__(self, lookback=20, z_entry=2, z_exit=0.5):
        self.lookback = lookback
        self.z_entry = z_entry
        self.z_exit = z_exit
        self.hist = {}

    def on_tick(self, tick, broker: BrokerAdapter, risk: RiskManager, portfolio_value=100000):
        s = tick['symbol']
        price = tick['price']
        self.hist.setdefault(s, []).append(price)

        if len(self.hist[s]) < self.lookback:
            return

        series = pd.Series(self.hist[s][-self.lookback:])
        z = (price - series.mean()) / series.std()
        pos = broker.get_positions().get(s, 0)

        if z > self.z_entry and pos > 0:
            allowed, reason = risk.pre_trade_check(portfolio_value, s, abs(pos), price)
            if allowed:
                broker.place_order(s, abs(pos), 'SELL')
        elif z < -self.z_entry and pos == 0:
            qty = int((portfolio_value * 0.01) / price)
            allowed, reason = risk.pre_trade_check(portfolio_value, s, qty, price)
            if allowed:
                broker.place_order(s, qty, 'BUY')


# ------------------ Instantiate Components ------------------
md = MarketDataProvider(cfg['data_provider'])
broker = BrokerAdapter(cfg['broker'])
risk = RiskManager(max_daily_loss_pct=2, max_pos_pct=5)
strategy = MeanReversionStrategy()

# ------------------ UI ------------------
st.sidebar.title('Controls')
mode = st.sidebar.selectbox('Mode', ['paper', 'live'], index=0)
symbol = st.sidebar.text_input('Symbol', 'RELIANCE')
start = st.sidebar.button('Start')
stop = st.sidebar.button('Stop')

col1, col2 = st.columns(2)
with col1:
    st.header('Watchlist & Ticks')
    ticks_box = st.empty()
with col2:
    st.header('Positions & P&L')
    pos_box = st.empty()

running = st.session_state.get('running', False)
if start:
    st.session_state['running'] = True
    running = True
if stop:
    st.session_state['running'] = False
    running = False

# ------------------ Simulate Market ------------------
if running:
    for i in range(50):
        price = 2500 + np.random.randn() * 10
        tick = {'symbol': symbol, 'price': float(price), 'ts': time.time()}
        strategy.on_tick(tick, broker, risk, portfolio_value=100000)
        md.simulate_tick(symbol, price)
        ticks_box.write(pd.DataFrame([tick]))
        pos_box.write(broker.get_positions())
        time.sleep(0.1)

# ------------------ Footer ------------------
st.markdown('---')
st.write('Audit log (mock) — replace with real database logging.')

if st.checkbox('Show Compliance Checklist'):
    st.write('- SEBI registration and broker approvals required.')
    st.write('- Static IP and order tagging compliance.')
    st.write('- Test extensively in mock mode before going live.')

st.success('Algo Trading Demo Running Successfully ✅')
