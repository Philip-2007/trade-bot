import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import yfinance as yf
import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import warnings
import time
from datetime import date
warnings.filterwarnings('ignore')

# Page setup
st.set_page_config(
    page_title="Pro Trade Bot - Full Suite",
    page_icon="🤖",
    layout="wide"
)

# Initialize session state
if 'trades' not in st.session_state:
    st.session_state.trades = []
if 'alerts_enabled' not in st.session_state:
    st.session_state.alerts_enabled = False
if 'backtest_results' not in st.session_state:
    st.session_state.backtest_results = None

st.title("🤖 Professional Trade Analysis Bot")
st.markdown("### Complete Suite: MAE/MFE | Broker API | Alerts | Backtesting")
st.markdown("---")

# ==================== SIDEBAR ====================
with st.sidebar:
    st.header("⚙️ Main Menu")
    
    app_mode = st.radio(
        "Select Module:",
        ["📊 Trade Journal", "📈 MAE/MFE Analysis", "🔌 Broker API", "📧 Alerts", "⏪ Backtesting", "📊 Dashboard"]
    )
    
    st.markdown("---")

# ==================== MODULE 1: TRADE JOURNAL ====================
if app_mode == "📊 Trade Journal":
    st.header("📊 Trade Journal")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Add Trade")
        with st.form("trade_form"):
            date = st.date_input("Date", datetime.now())
            symbol = st.text_input("Symbol", "AAPL").upper()
            direction = st.selectbox("Direction", ["LONG", "SHORT"])
            entry = st.number_input("Entry Price", min_value=0.01, step=0.01)
            exit_price = st.number_input("Exit Price", min_value=0.01, step=0.01)
            quantity = st.number_input("Quantity", min_value=1, step=1)
            notes = st.text_area("Notes", "")
            
            submitted = st.form_submit_button("💾 Save Trade", use_container_width=True)
            
            if submitted:
                if direction == "LONG":
                    pnl = (exit_price - entry) * quantity
                else:
                    pnl = (entry - exit_price) * quantity
                
                pnl_percent = (pnl / (entry * quantity)) * 100
                
                trade = {
                    "Date": date,
                    "Symbol": symbol,
                    "Direction": direction,
                    "Entry": entry,
                    "Exit": exit_price,
                    "Quantity": quantity,
                    "P&L": round(pnl, 2),
                    "P&L%": round(pnl_percent, 2),
                    "Notes": notes
                }
                st.session_state.trades.append(trade)
                st.success(f"✅ Trade saved! P&L: ${pnl:.2f}")
    
    with col2:
        st.subheader("Trade History")
        if st.session_state.trades:
            df = pd.DataFrame(st.session_state.trades)
            st.dataframe(df.sort_values('Date', ascending=False), use_container_width=True)
            
            # Export
            csv = df.to_csv(index=False)
            st.download_button("📥 Export to CSV", csv, "my_trades.csv", "text/csv")
        else:
            st.info("No trades yet. Add your first trade!")

# ==================== MODULE 2: MAE/MFE ANALYSIS ====================
elif app_mode == "📈 MAE/MFE Analysis":
    st.header("📈 MAE/MFE Analysis")
    st.markdown("**MAE = Maximum Adverse Excursion** (How far price went against you)")
    st.markdown("**MFE = Maximum Favorable Excursion** (How far price went in your favor)")
    st.markdown("---")
    
    if not st.session_state.trades:
        st.warning("⚠️ No trades found. Add trades first in the Trade Journal!")
    else:
        df = pd.DataFrame(st.session_state.trades)
        
        st.subheader("Select Trades to Analyze")
        selected_trades = st.multiselect(
            "Choose trades for MAE/MFE analysis:",
            options=range(len(df)),
            format_func=lambda x: f"{df.iloc[x]['Date']} - {df.iloc[x]['Symbol']} ({df.iloc[x]['Direction']})",
            default=list(range(min(5, len(df))))
        )
        
        if st.button("🔍 Run MAE/MFE Analysis", type="primary"):
            with st.spinner("Fetching price data and calculating MAE/MFE..."):
                mae_mfe_data = []
                
                progress_bar = st.progress(0)
                for idx, trade_idx in enumerate(selected_trades):
                    trade = df.iloc[trade_idx]
                    
                    try:
                        # Get 1-minute data for the trade duration
                        start_date = pd.to_datetime(trade['Date'])
                        end_date = start_date + timedelta(days=1)
                        
                        ticker = yf.Ticker(trade['Symbol'])
                        data = ticker.history(start=start_date, end=end_date, interval="1m")
                        
                        if not data.empty:
                            if trade['Direction'] == "LONG":
                                mfe = ((data['High'].max() - trade['Entry']) / trade['Entry']) * 100
                                mae = ((trade['Entry'] - data['Low'].min()) / trade['Entry']) * 100
                                actual_return = trade['P&L%']
                            else:
                                mfe = ((trade['Entry'] - data['Low'].min()) / trade['Entry']) * 100
                                mae = ((data['High'].max() - trade['Entry']) / trade['Entry']) * 100
                                actual_return = trade['P&L%']
                            
                            mae_mfe_data.append({
                                "Trade": f"{trade['Date']} {trade['Symbol']}",
                                "Direction": trade['Direction'],
                                "MFE %": round(mfe, 2),
                                "MAE %": round(mae, 2),
                                "Actual Return %": trade['P&L%'],
                                "Efficiency": round((trade['P&L%'] / mfe * 100) if mfe > 0 else 0, 1)
                            })
                        
                        progress_bar.progress((idx + 1) / len(selected_trades))
                        time.sleep(0.5)
                        
                    except Exception as e:
                        st.warning(f"Could not fetch data for {trade['Symbol']}: {str(e)}")
                
                if mae_mfe_data:
                    results_df = pd.DataFrame(mae_mfe_data)
                    st.session_state.mae_mfe_results = results_df
                    
                    st.success("✅ Analysis complete!")
                    
                    # Display results
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.subheader("MAE/MFE Results")
                        st.dataframe(results_df, use_container_width=True)
                    
                    with col2:
                        st.subheader("MAE vs MFE Scatter Plot")
                        fig = go.Figure()
                        fig.add_trace(go.Scatter(
                            x=results_df['MAE %'],
                            y=results_df['MFE %'],
                            mode='markers+text',
                            marker=dict(size=15, color=results_df['Actual Return %'], colorscale='RdYlGn', showscale=True),
                            text=results_df['Trade'],
                            textposition="top center"
                        ))
                        fig.add_hline(y=0, line_dash="dash", line_color="gray")
                        fig.add_vline(x=0, line_dash="dash", line_color="gray")
                        fig.update_layout(
                            title="MAE vs MFE - Profitable trades should be in top-right quadrant",
                            xaxis_title="MAE % (Risk)",
                            yaxis_title="MFE % (Reward)",
                            height=500
                        )
                        st.plotly_chart(fig, use_container_width=True)
                    
                    # Insights
                    st.subheader("📊 MAE/MFE Insights")
                    avg_mfe = results_df['MFE %'].mean()
                    avg_mae = results_df['MAE %'].mean()
                    avg_efficiency = results_df['Efficiency'].mean()
                    
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Avg MFE", f"{avg_mfe:.1f}%")
                    col2.metric("Avg MAE", f"{avg_mae:.1f}%")
                    col3.metric("Avg Efficiency", f"{avg_efficiency:.1f}%")
                    
                    if avg_efficiency < 50:
                        st.warning("⚠️ Your efficiency is below 50%. You're cutting winners too early!")
                    elif avg_efficiency > 70:
                        st.success("✅ Great efficiency! You're letting winners run.")
                    
                    if avg_mae > 0 and avg_mfe / avg_mae < 1.5:
                        st.warning("⚠️ Your reward-to-risk ratio is below 1.5. Consider widening your profit targets.")
                else:
                    st.error("No data could be fetched. Try selecting fewer trades or check internet connection.")

# ==================== MODULE 3: BROKER API ====================
elif app_mode == "🔌 Broker API":
    st.header("🔌 Broker API Connection")
    st.markdown("Connect to your broker to auto-import trades")
    st.markdown("---")
    
    broker = st.selectbox("Select Broker:", ["Alpaca", "Interactive Brokers", "MetaTrader 5", "Binance"])
    
    if broker == "Alpaca":
        st.markdown("### Alpaca API Setup")
        st.markdown("Get your API keys from [alpaca.markets](https://alpaca.markets)")
        
        api_key = st.text_input("API Key", type="password")
        api_secret = st.text_input("API Secret", type="password")
        paper_trading = st.checkbox("Use Paper Trading", value=True)
        
        if st.button("🔌 Connect to Alpaca"):
            try:
                from alpaca_trade_api import REST
                
                base_url = "https://paper-api.alpaca.markets" if paper_trading else "https://api.alpaca.markets"
                api = REST(api_key, api_secret, base_url=base_url)
                account = api.get_account()
                
                st.success(f"✅ Connected! Account Status: {account.status}")
                
                if st.button("📥 Import Recent Trades"):
                    orders = api.list_orders(status='filled', limit=100)
                    
                    for order in orders:
                        if order.filled_avg_price:
                            trade = {
                                "Date": pd.to_datetime(order.filled_at).date(),
                                "Symbol": order.symbol,
                                "Direction": "LONG" if order.side == 'buy' else "SHORT",
                                "Entry": float(order.filled_avg_price),
                                "Exit": float(order.filled_avg_price),
                                "Quantity": int(order.filled_qty),
                                "P&L": 0,
                                "P&L%": 0,
                                "Notes": f"Imported from Alpaca - {order.id}"
                            }
                            st.session_state.trades.append(trade)
                    
                    st.success(f"✅ Imported {len(orders)} trades!")
                    
            except ImportError:
                st.error("Alpaca package not installed. Run: pip install alpaca-trade-api")
            except Exception as e:
                st.error(f"Connection failed: {str(e)}")
    
    elif broker == "Interactive Brokers":
        st.markdown("### Interactive Brokers Setup")
        st.markdown("Requires TWS or IB Gateway running locally")
        
        host = st.text_input("Host", "127.0.0.1")
        port = st.number_input("Port", 7497 if not st.checkbox("Paper") else 7496)
        client_id = st.number_input("Client ID", 1)
        
        if st.button("🔌 Connect to IB"):
            try:
                from ib_insync import IB
                ib = IB()
                ib.connect(host, port, client_id)
                st.success("✅ Connected to Interactive Brokers!")
                
                if st.button("📥 Import Positions"):
                    st.info("Feature coming soon - will import your trades")
            except ImportError:
                st.error("IB package not installed. Run: pip install ib-insync")
            except Exception as e:
                st.error(f"Connection failed: {str(e)}")
    
    elif broker == "MetaTrader 5":
        st.markdown("### MetaTrader 5 Setup")
        st.markdown("Requires MT5 terminal installed")
        
        login = st.text_input("Login")
        password = st.text_input("Password", type="password")
        server = st.text_input("Server")
        
        if st.button("🔌 Connect to MT5"):
            try:
                import MetaTrader5 as mt5
                
                if mt5.initialize():
                    authorized = mt5.login(int(login), password, server)
                    if authorized:
                        st.success("✅ Connected to MetaTrader 5!")
                        
                        if st.button("📥 Import History"):
                            from_date = datetime.now() - timedelta(days=30)
                            deals = mt5.history_deals_get(from_date, datetime.now())
                            
                            for deal in deals:
                                if deal.deal_type in [0, 1]:
                                    trade = {
                                        "Date": pd.to_datetime(deal.time).date(),
                                        "Symbol": deal.symbol,
                                        "Direction": "LONG" if deal.type == 0 else "SHORT",
                                        "Entry": deal.price,
                                        "Exit": deal.price,
                                        "Quantity": deal.volume,
                                        "P&L": deal.profit,
                                        "P&L%": (deal.profit / (deal.price * deal.volume)) * 100,
                                        "Notes": "Imported from MT5"
                                    }
                                    st.session_state.trades.append(trade)
                            st.success(f"✅ Imported {len(deals)} trades!")
                    else:
                        st.error("Login failed")
                else:
                    st.error("MT5 initialization failed")
                    
            except ImportError:
                st.error("MT5 package not installed. Run: pip install MetaTrader5")
            except Exception as e:
                st.error(f"Connection failed: {str(e)}")
    
    elif broker == "Binance":
        st.markdown("### Binance API Setup")
        st.markdown("Get API keys from binance.com")
        
        api_key = st.text_input("API Key", type="password")
        api_secret = st.text_input("API Secret", type="password")
        
        if st.button("🔌 Connect to Binance"):
            try:
                import ccxt
                
                exchange = ccxt.binance({
                    'apiKey': api_key,
                    'secret': api_secret,
                    'options': {'defaultType': 'spot'}
                })
                
                balance = exchange.fetch_balance()
                st.success(f"✅ Connected! USDT Balance: {balance['USDT']['free']}")
                
                if st.button("📥 Import Recent Trades"):
                    trades = exchange.fetch_my_trades(symbol='BTC/USDT', limit=100)
                    
                    for trade in trades:
                        trade_data = {
                            "Date": pd.to_datetime(trade['datetime']).date(),
                            "Symbol": "BTC",
                            "Direction": "LONG" if trade['side'] == 'buy' else "SHORT",
                            "Entry": trade['price'],
                            "Exit": trade['price'],
                            "Quantity": trade['amount'],
                            "P&L": trade['cost'] * (1 if trade['side'] == 'buy' else -1),
                            "P&L%": 0,
                            "Notes": f"Imported from Binance"
                        }
                        st.session_state.trades.append(trade_data)
                    
                    st.success(f"✅ Imported {len(trades)} trades!")
                    
            except ImportError:
                st.error("CCXT package not installed. Run: pip install ccxt")
            except Exception as e:
                st.error(f"Connection failed: {str(e)}")

# ==================== MODULE 4: ALERTS ====================
elif app_mode == "📧 Alerts":
    st.header("📧 Email & SMS Alerts")
    st.markdown("Get notified about your trading performance")
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Email Alerts")
        
        email_enabled = st.checkbox("Enable Email Alerts")
        
        if email_enabled:
            smtp_server = st.text_input("SMTP Server", "smtp.gmail.com")
            smtp_port = st.number_input("SMTP Port", 587)
            sender_email = st.text_input("Sender Email")
            sender_password = st.text_input("App Password", type="password")
            recipient_email = st.text_input("Recipient Email")
            
            st.caption("For Gmail, use an App Password (not your regular password)")
            
            if st.button("📧 Test Email"):
                try:
                    msg = MIMEMultipart()
                    msg['From'] = sender_email
                    msg['To'] = recipient_email
                    msg['Subject'] = "Trade Bot Test Alert"
                    body = "Your trade bot is working!"
                    msg.attach(MIMEText(body, 'plain'))
                    
                    server = smtplib.SMTP(smtp_server, smtp_port)
                    server.starttls()
                    server.login(sender_email, sender_password)
                    server.send_message(msg)
                    server.quit()
                    
                    st.success("✅ Test email sent!")
                except Exception as e:
                    st.error(f"Failed: {str(e)}")
    
    with col2:
        st.subheader("SMS Alerts (Twilio)")
        
        sms_enabled = st.checkbox("Enable SMS Alerts")
        
        if sms_enabled:
            account_sid = st.text_input("Twilio Account SID", type="password")
            auth_token = st.text_input("Twilio Auth Token", type="password")
            from_number = st.text_input("Twilio Phone Number")
            to_number = st.text_input("Your Phone Number")
            
            st.caption("Sign up at twilio.com for free credits")
            
            if st.button("📱 Test SMS"):
                try:
                    from twilio.rest import Client
                    client = Client(account_sid, auth_token)
                    message = client.messages.create(
                        body="Trade Bot Alert: Your bot is working!",
                        from_=from_number,
                        to=to_number
                    )
                    st.success(f"✅ SMS sent! SID: {message.sid}")
                except ImportError:
                    st.error("Twilio package not installed. Run: pip install twilio")
                except Exception as e:
                    st.error(f"Failed: {str(e)}")
    
    st.markdown("---")
    st.subheader("Alert Rules")
    
    alert_type = st.selectbox("Send alerts when:", [
        "Daily P&L exceeds threshold",
        "Losing streak hits X trades",
        "Win rate drops below X%",
        "New trade added",
        "All of the above"
    ])
    
    threshold = st.number_input("Threshold", min_value=0.0, value=100.0)
    
    if st.button("💾 Save Alert Settings"):
        st.session_state.alert_settings = {
            "enabled": True,
            "type": alert_type,
            "threshold": threshold,
            "email": email_enabled,
            "sms": sms_enabled
        }
        st.success("✅ Alert settings saved!")
    
    # Daily check simulation
    if st.session_state.trades and st.button("🔔 Run Daily Alert Check"):
        df = pd.DataFrame(st.session_state.trades)
        today_trades = df[df['Date'] == pd.to_datetime(date.today())]
        
        if not today_trades.empty:
            daily_pnl = today_trades['P&L'].sum()
            st.info(f"Today's P&L: ${daily_pnl:.2f}")
            
            if abs(daily_pnl) > threshold and alert_type == "Daily P&L exceeds threshold":
                st.warning(f"🚨 ALERT: Daily P&L (${daily_pnl:.2f}) exceeds threshold of ${threshold}!")
        else:
            st.info("No trades today")

# ==================== MODULE 5: BACKTESTING ====================
elif app_mode == "⏪ Backtesting":
    st.header("⏪ Strategy Backtesting")
    st.markdown("Test your trading strategy on historical data")
    st.markdown("---")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Strategy Parameters")
        
        symbol = st.text_input("Symbol", "AAPL").upper()
        start_date = st.date_input("Start Date", datetime.now() - timedelta(days=365))
        end_date = st.date_input("End Date", datetime.now())
        
        strategy = st.selectbox("Strategy Type", [
            "Simple Moving Average Crossover",
            "RSI Oversold/Overbought",
            "Bollinger Band Breakout",
            "Custom"
        ])
        
        if strategy == "Simple Moving Average Crossover":
            fast_ma = st.number_input("Fast MA Period", 10)
            slow_ma = st.number_input("Slow MA Period", 30)
        
        elif strategy == "RSI Oversold/Overbought":
            rsi_period = st.number_input("RSI Period", 14)
            oversold = st.number_input("Oversold Level", 30)
            overbought = st.number_input("Overbought Level", 70)
        
        elif strategy == "Bollinger Band Breakout":
            bb_period = st.number_input("BB Period", 20)
            bb_std = st.number_input("BB Standard Deviations", 2.0)
        
        initial_capital = st.number_input("Initial Capital ($)", 10000)
        position_size = st.number_input("Position Size (%)", 10)
        
        run_backtest = st.button("🚀 Run Backtest", type="primary", use_container_width=True)
    
    with col2:
        st.subheader("Backtest Results")
        
        if run_backtest:
            with st.spinner("Running backtest..."):
                try:
                    # Fetch data
                    ticker = yf.Ticker(symbol)
                    df = ticker.history(start=start_date, end=end_date)
                    
                    if df.empty:
                        st.error("No data found for this symbol")
                    else:
                        # Calculate strategy signals
                        if strategy == "Simple Moving Average Crossover":
                            df['SMA_Fast'] = df['Close'].rolling(window=fast_ma).mean()
                            df['SMA_Slow'] = df['Close'].rolling(window=slow_ma).mean()
                            df['Signal'] = 0
                            df.loc[df['SMA_Fast'] > df['SMA_Slow'], 'Signal'] = 1
                            df.loc[df['SMA_Fast'] <= df['SMA_Slow'], 'Signal'] = -1
                            df['Position'] = df['Signal'].shift(1)

                        elif strategy == "RSI Oversold/Overbought":
                            delta = df['Close'].diff()
                            gain = delta.where(delta > 0, 0.0)
                            loss = -delta.where(delta < 0, 0.0)
                            avg_gain = gain.rolling(window=rsi_period).mean()
                            avg_loss = loss.rolling(window=rsi_period).mean()
                            rs = avg_gain / avg_loss.replace(0, np.nan)
                            df['RSI'] = 100 - (100 / (1 + rs))
                            df['Signal'] = 0
                            df.loc[df['RSI'] < oversold, 'Signal'] = 1
                            df.loc[df['RSI'] > overbought, 'Signal'] = -1
                            df['Signal'] = df['Signal'].replace(0, np.nan).ffill().fillna(0)
                            df['Position'] = df['Signal'].shift(1)

                        elif strategy == "Bollinger Band Breakout":
                            df['BB_Mid'] = df['Close'].rolling(window=bb_period).mean()
                            df['BB_Std'] = df['Close'].rolling(window=bb_period).std()
                            df['BB_Upper'] = df['BB_Mid'] + bb_std * df['BB_Std']
                            df['BB_Lower'] = df['BB_Mid'] - bb_std * df['BB_Std']
                            df['Signal'] = 0
                            df.loc[df['Close'] > df['BB_Upper'], 'Signal'] = 1
                            df.loc[df['Close'] < df['BB_Lower'], 'Signal'] = -1
                            df['Signal'] = df['Signal'].replace(0, np.nan).ffill().fillna(0)
                            df['Position'] = df['Signal'].shift(1)

                        else:
                            st.warning("Custom strategy not yet implemented. Using buy-and-hold as default.")
                            df['Position'] = 1
                        
                        # Calculate returns
                        df['Returns'] = df['Close'].pct_change()
                        df['Strategy_Returns'] = df['Position'] * df['Returns']
                        
                        # Calculate equity curve
                        df['Equity'] = initial_capital * (1 + df['Strategy_Returns'].fillna(0)).cumprod()
                        df['Buy_Hold'] = initial_capital * (1 + df['Returns'].fillna(0)).cumprod()
                        
                        # Metrics
                        total_trades = (df['Position'].diff() != 0).sum()
                        winning_trades = len(df[df['Strategy_Returns'] > 0])
                        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
                        total_return = ((df['Equity'].iloc[-1] - initial_capital) / initial_capital) * 100
                        buy_hold_return = ((df['Buy_Hold'].iloc[-1] - initial_capital) / initial_capital) * 100
                        
                        # Display results
                        col_a, col_b, col_c, col_d = st.columns(4)
                        col_a.metric("Total Return", f"{total_return:.1f}%")
                        col_b.metric("Buy & Hold", f"{buy_hold_return:.1f}%")
                        col_c.metric("Win Rate", f"{win_rate:.1f}%")
                        col_d.metric("Total Trades", total_trades)
                        
                        # Equity curve
                        fig = go.Figure()
                        fig.add_trace(go.Scatter(x=df.index, y=df['Equity'], name='Strategy', line=dict(color='green', width=2)))
                        fig.add_trace(go.Scatter(x=df.index, y=df['Buy_Hold'], name='Buy & Hold', line=dict(color='blue', width=2)))
                        fig.update_layout(title=f"Backtest Results - {symbol}", xaxis_title="Date", yaxis_title="Portfolio Value ($)", height=500)
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Store results
                        st.session_state.backtest_results = df
                        
                except Exception as e:
                    st.error(f"Backtest failed: {str(e)}")
    
    if st.session_state.backtest_results is not None:
        with st.expander("📊 Detailed Backtest Data"):
            st.dataframe(st.session_state.backtest_results.tail(50), use_container_width=True)

# ==================== MODULE 6: DASHBOARD ====================
elif app_mode == "📊 Dashboard":
    st.header("📊 Complete Performance Dashboard")
    
    if not st.session_state.trades:
        st.warning("No trades to display. Add trades in the Trade Journal first!")
    else:
        df = pd.DataFrame(st.session_state.trades)
        
        # Top metrics
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Trades", len(df))
        col2.metric("Win Rate", f"{(len(df[df['P&L'] > 0]) / len(df) * 100):.1f}%")
        col3.metric("Total P&L", f"${df['P&L'].sum():.2f}")
        col4.metric("Avg P&L", f"${df['P&L'].mean():.2f}")
        
        # Equity curve
        st.subheader("Equity Curve")
        df_sorted = df.sort_values('Date')
        df_sorted['Cumulative'] = df_sorted['P&L'].cumsum()
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df_sorted['Date'], y=df_sorted['Cumulative'], mode='lines+markers', fill='tozeroy'))
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
        
        # Performance by symbol
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("P&L by Symbol")
            symbol_pnl = df.groupby('Symbol')['P&L'].sum().sort_values(ascending=True)
            fig2 = px.bar(x=symbol_pnl.values, y=symbol_pnl.index, orientation='h', color=symbol_pnl.values, color_continuous_scale='RdYlGn')
            st.plotly_chart(fig2, use_container_width=True)
        
        with col2:
            st.subheader("Win/Loss Distribution")
            win_loss = df['P&L'].apply(lambda x: 'Win' if x > 0 else 'Loss')
            fig3 = px.pie(values=win_loss.value_counts(), names=win_loss.value_counts().index, color=win_loss.value_counts().index, color_discrete_map={'Win': 'green', 'Loss': 'red'})
            st.plotly_chart(fig3, use_container_width=True)
        
        # Trade history
        st.subheader("Trade History")
        st.dataframe(df.sort_values('Date', ascending=False), use_container_width=True)

# Footer
st.markdown("---")
st.caption("🤖 Professional Trade Bot | Data stays on your device")
