import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

st.set_page_config(page_title="PipBrain SMC", page_icon="💰")
st.markdown("<h1 style='text-align:center;color:#FFD700;'>PIPBRAIN - SMC</h1>", unsafe_allow_html=True)
st.markdown("<h3 style='text-align:center;'>Smart Money Concept | Liquidity -> IDM -> MSS -> OB + FVG</h3>", unsafe_allow_html=True)
st.warning("⚠️ Educational tool only. Trading is risky, you can lose money. Not financial advice.")

SYMBOLS = {
    "XAUUSD - GOLD": "GC=F",
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "USDJPY=X",
    "ETH/USD": "ETH-USD",
    "BTC/USD": "BTC-USD",
    "GBP/JPY": "GBPJPY=X",
    "USD/CHF": "USDCHF=X",
}

symbol_name = st.selectbox("Choose Pair", list(SYMBOLS.keys()))
tf = st.selectbox("Timeframe", ["15m", "1h", "4h", "1d"], index=1)

if st.button("🔴 ANALYSE - SMC", use_container_width=True):
    with st.spinner("Scanning for Smart Money..."):
        try:
            ticker = SYMBOLS[symbol_name]
            interval_map = {"15m":"15m","1h":"60m","4h":"60m","1d":"1d"}
            df = yf.download(ticker, period="60d", interval=interval_map[tf], progress=False, auto_adjust=True)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.dropna()
            if len(df) < 50:
                st.error("Not enough data, try 1h")
                st.stop()

            # Use last 60 candles
            d = df.tail(60).copy()
            closes = d['Close'].values
            highs = d['High'].values
            lows = d['Low'].values
            opens = d['Open'].values
            price = float(closes[-1])

            # 1. Liquidity - equal highs/lows in last 20
            last20_high = np.max(highs[-21:-1])
            last20_low = np.min(lows[-21:-1])
            sweep_high = highs[-1] > last20_high or highs[-2] > last20_high
            sweep_low = lows[-1] < last20_low or lows[-2] < last20_low
            liquidity_taken = sweep_high or sweep_low

            # 2. MSS / BOS - structure
            # Find recent swing
            recent_high = np.max(highs[-30:-5])
            recent_low = np.min(lows[-30:-5])
            # MSS Bullish: price broke above recent high after sweeping low
            # MSS Bearish: price broke below recent low after sweeping high
            mss_bull = sweep_low and price > recent_high
            mss_bear = sweep_high and price < recent_low
            # Simpler BOS: current price vs 20 ago
            bos_bull = price > np.max(highs[-20:-10])
            bos_bear = price < np.min(lows[-20:-10])

            # 3. FVG - last 3 candles gap
            fvg_bull = False
            fvg_bear = False
            fvg_top = 0
            fvg_bottom = 0
            for i in range(len(d)-3, len(d)-1):
                if lows[i+1] > highs[i-1]: # bullish FVG
                    fvg_bull = True
                    fvg_bottom = float(highs[i-1])
                    fvg_top = float(lows[i+1])
                if highs[i+1] < lows[i-1]: # bearish FVG
                    fvg_bear = True
                    fvg_top = float(lows[i-1])
                    fvg_bottom = float(highs[i+1])

            # 4. OB - last opposite candle before move
            ob_top = float(np.max(highs[-5:]))
            ob_bottom = float(np.min(lows[-5:]))

            # 5. IFVG - price closed back inside FVG after breaking it
            ifvg = False
            if fvg_bull and price < fvg_bottom:
                ifvg = True
            if fvg_bear and price > fvg_top:
                ifvg = True

            # Decision
            score = 0
            checks = []
            if liquidity_taken:
                score += 20; checks.append("✅ Liquidity Taken - Smart Money swept SL")
            else:
                checks.append("❌ Liquidity: Not swept yet")
            if mss_bull or mss_bear:
                score += 25; checks.append("✅ MSS - Market Structure Shift")
            else:
                checks.append("❌ MSS: No shift yet")
            if bos_bull or bos_bear:
                score += 15; checks.append("✅ BOS - Break Of Structure")
            else:
                checks.append("❌ BOS: No break")
            if fvg_bull or fvg_bear:
                score += 20; checks.append("✅ FVG - Fair Value Gap Found")
            else:
                checks.append("❌ FVG: No gap")
            if ifvg:
                score += 10; checks.append("✅ IFVG - Inversion - Strong reversal!")
            else:
                checks.append("➖ IFVG: No inversion")
            # OB valid if liquidity taken
            if liquidity_taken:
                score += 10; checks.append("✅ OB Valid - Liquidity taken OUT")
            else:
                checks.append("❌ OB Invalid - Liquidity NOT taken OUT")

            direction = "WAIT"
            if mss_bull or (sweep_low and bos_bull):
                direction = "BUY"
            elif mss_bear or (sweep_high and bos_bear):
                direction = "SELL"

            # Entry / SL / TP
            if direction == "BUY":
                entry = (fvg_top + fvg_bottom)/2 if fvg_bull else price
                if entry == 0: entry = price
                sl = recent_low * 0.999 if recent_low>0 else entry*0.99
                risk = abs(entry - sl)
                tp1 = entry + risk*2
                tp2 = entry + risk*3.5
                color = "green"
            elif direction == "SELL":
                entry = (fvg_top + fvg_bottom)/2 if fvg_bear else price
                if entry == 0: entry = price
                sl = recent_high * 1.001 if recent_high>0 else entry*1.01
                risk = abs(sl - entry)
                tp1 = entry - risk*2
                tp2 = entry - risk*3.5
                color = "red"
            else:
                entry = price; sl = price; tp1 = price; tp2 = price; color = "orange"

            st.markdown(f"<h2 style='text-align:center;color:{color};'>{symbol_name} - {direction} - Score {score}%</h2>", unsafe_allow_html=True)
            st.metric("Price Now", f"{price:.4f}")
            for c in checks:
                st.write(c)
            st.divider()
            col1, col2 = st.columns(2)
            col1.metric("ENTRY (OB + FVG)", f"{entry:.4f}")
            col1.metric("SL (Below OB)", f"{sl:.4f}")
            col2.metric("TP1 (2R)", f"{tp1:.4f}")
            col2.metric("TP2 (3.5R)", f"{tp2:.4f}")

            st.info(f"Plan: Wait for price to come back to ENTRY {entry:.4f} at OB/FVG. Do NOT chase. If price closes past SL {sl:.4f}, setup is INVALID - get out.")
            if score >= 80:
                st.success("🔥 HIGH PROBABILITY SMC SETUP")
            elif score >= 60:
                st.warning("⚡ MEDIUM - Wait for MSS + FVG")
            else:
                st.error("⏳ LOW - No SMC setup yet, wait for Liquidity Sweep + MSS")

            # Chart
            st.line_chart(d['Close'].tail(40))

        except Exception as e:
            st.error(f"Error: {e} - Try another pair / timeframe")
