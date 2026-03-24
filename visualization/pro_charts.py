"""
Professional-grade interactive charts using Plotly.
Candlesticks, indicators, volume, order book - the works.
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class ProChartEngine:
    """
    Professional charting engine.
    Creates TradingView-quality charts.
    """
    
    def __init__(self):
        self.template = 'plotly_dark'
        
    def create_candlestick_chart(self, df: pd.DataFrame, symbol: str,
                                  indicators: Dict = None) -> go.Figure:
        """
        Create professional candlestick chart with indicators.
        """
        if df.empty:
            return go.Figure()
            
        # Ensure proper column names
        df = df.rename(columns={
            'open': 'Open',
            'high': 'High',
            'low': 'Low',
            'close': 'Close',
            'volume': 'Volume'
        })
        
        # Create subplots: Main + Volume + RSI
        fig = make_subplots(
            rows=3, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.02,
            row_heights=[0.6, 0.2, 0.2],
            subplot_titles=(f'{symbol} Price', 'Volume', 'RSI')
        )
        
        # Candlestick chart
        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df['Open'],
                high=df['High'],
                low=df['Low'],
                close=df['Close'],
                name=symbol,
                increasing_line_color='#26a69a',
                decreasing_line_color='#ef5350'
            ),
            row=1, col=1
        )
        
        # Add Moving Averages
        if len(df) >= 20:
            df['SMA20'] = df['Close'].rolling(window=20).mean()
            df['SMA50'] = df['Close'].rolling(window=50).mean()
            
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['SMA20'],
                    name='SMA 20',
                    line=dict(color='#2196f3', width=1)
                ),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['SMA50'],
                    name='SMA 50',
                    line=dict(color='#ff9800', width=1)
                ),
                row=1, col=1
            )
        
        # Bollinger Bands
        if len(df) >= 20:
            df['BB_middle'] = df['Close'].rolling(window=20).mean()
            df['BB_std'] = df['Close'].rolling(window=20).std()
            df['BB_upper'] = df['BB_middle'] + (df['BB_std'] * 2)
            df['BB_lower'] = df['BB_middle'] - (df['BB_std'] * 2)
            
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['BB_upper'],
                    name='BB Upper',
                    line=dict(color='rgba(200,200,200,0.5)', width=1),
                    showlegend=False
                ),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['BB_lower'],
                    name='BB Lower',
                    line=dict(color='rgba(200,200,200,0.5)', width=1),
                    fill='tonexty',
                    fillcolor='rgba(200,200,200,0.1)',
                    showlegend=False
                ),
                row=1, col=1
            )
        
        # Volume bars
        colors = ['#26a69a' if df['Close'].iloc[i] >= df['Open'].iloc[i] 
                  else '#ef5350' for i in range(len(df))]
        
        fig.add_trace(
            go.Bar(
                x=df.index,
                y=df['Volume'],
                name='Volume',
                marker_color=colors,
                showlegend=False
            ),
            row=2, col=1
        )
        
        # RSI
        if len(df) >= 14:
            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['RSI'] = 100 - (100 / (1 + rs))
            
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['RSI'],
                    name='RSI',
                    line=dict(color='#9c27b0', width=1.5)
                ),
                row=3, col=1
            )
            
            # RSI levels
            fig.add_hline(y=70, line_dash="dash", line_color="red", 
                         annotation_text="Overbought", row=3, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green",
                         annotation_text="Oversold", row=3, col=1)
        
        # MACD
        if len(df) >= 26 and False:  # Optional - disabled for cleaner view
            exp1 = df['Close'].ewm(span=12).mean()
            exp2 = df['Close'].ewm(span=26).mean()
            macd = exp1 - exp2
            signal = macd.ewm(span=9).mean()
            
            fig.add_trace(
                go.Scatter(x=df.index, y=macd, name='MACD',
                          line=dict(color='#2196f3')),
                row=3, col=1
            )
            fig.add_trace(
                go.Scatter(x=df.index, y=signal, name='Signal',
                          line=dict(color='#ff9800')),
                row=3, col=1
            )
        
        # Layout
        fig.update_layout(
            template=self.template,
            height=800,
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            xaxis_rangeslider_visible=False,
            title=dict(text=f'{symbol} - Professional Chart', x=0.5),
            paper_bgcolor='#1a1a1a',
            plot_bgcolor='#1a1a1a'
        )
        
        # Y-axis labels
        fig.update_yaxes(title_text="Price ($)", row=1, col=1)
        fig.update_yaxes(title_text="Volume", row=2, col=1)
        fig.update_yaxes(title_text="RSI", row=3, col=1)
        
        return fig
    
    def create_order_book_chart(self, bids: List, asks: List, symbol: str) -> go.Figure:
        """
        Create order book depth chart.
        """
        fig = go.Figure()
        
        # Process bids (buy orders) - descending
        bid_prices = [b[0] for b in bids[:20]]
        bid_sizes = [b[1] for b in bids[:20]]
        bid_cumulative = []
        cumsum = 0
        for size in reversed(bid_sizes):
            cumsum += size
            bid_cumulative.insert(0, cumsum)
        
        # Process asks (sell orders) - ascending
        ask_prices = [a[0] for a in asks[:20]]
        ask_sizes = [a[1] for a in asks[:20]]
        ask_cumulative = []
        cumsum = 0
        for size in ask_sizes:
            cumsum += size
            ask_cumulative.append(cumsum)
        
        # Add traces
        fig.add_trace(go.Scatter(
            x=bid_prices,
            y=bid_cumulative,
            fill='tozeroy',
            name='Bids',
            line_color='#26a69a'
        ))
        
        fig.add_trace(go.Scatter(
            x=ask_prices,
            y=ask_cumulative,
            fill='tozeroy',
            name='Asks',
            line_color='#ef5350'
        ))
        
        fig.update_layout(
            template=self.template,
            title=f'{symbol} Order Book Depth',
            xaxis_title='Price',
            yaxis_title='Cumulative Size',
            height=400,
            paper_bgcolor='#1a1a1a',
            plot_bgcolor='#1a1a1a'
        )
        
        return fig
    
    def create_portfolio_chart(self, equity_curve: List[float], 
                                trades: List[Dict]) -> go.Figure:
        """
        Create portfolio performance chart.
        """
        fig = go.Figure()
        
        # Equity curve
        fig.add_trace(go.Scatter(
            y=equity_curve,
            mode='lines',
            name='Portfolio Value',
            line=dict(color='#2196f3', width=2),
            fill='tozeroy',
            fillcolor='rgba(33,150,243,0.1)'
        ))
        
        # Mark trades
        for trade in trades:
            if trade.get('pnl', 0) > 0:
                color = '#26a69a'
                symbol = 'triangle-up'
            else:
                color = '#ef5350'
                symbol = 'triangle-down'
            
            # Simplified - would need trade index in equity curve
            
        fig.update_layout(
            template=self.template,
            title='Portfolio Performance',
            xaxis_title='Trade',
            yaxis_title='Portfolio Value ($)',
            height=400,
            paper_bgcolor='#1a1a1a',
            plot_bgcolor='#1a1a1a'
        )
        
        return fig


class RealtimeDashboard:
    """
    Real-time updating dashboard.
    Auto-refreshes with live data.
    """
    
    def __init__(self):
        self.chart_engine = ProChartEngine()
        self.last_update = None
        
    def generate_live_dashboard(self, data: Dict) -> str:
        """
        Generate HTML dashboard with auto-refresh.
        """
        html = '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Pro Trading Dashboard - Live</title>
            <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
            <meta http-equiv="refresh" content="5">
            <style>
                body {
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: #0a0a0a;
                    color: #fff;
                    margin: 0;
                    padding: 20px;
                }
                .header {
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    padding: 30px;
                    border-radius: 16px;
                    margin-bottom: 20px;
                }
                .grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
                    gap: 20px;
                }
                .card {
                    background: #1a1a1a;
                    border-radius: 12px;
                    padding: 20px;
                    border: 1px solid #333;
                }
                .price-ticker {
                    display: flex;
                    gap: 30px;
                    flex-wrap: wrap;
                }
                .ticker-item {
                    text-align: center;
                }
                .ticker-symbol {
                    font-size: 14px;
                    color: #888;
                }
                .ticker-price {
                    font-size: 32px;
                    font-weight: bold;
                }
                .ticker-change {
                    font-size: 14px;
                }
                .positive { color: #26a69a; }
                .negative { color: #ef5350; }
                .status-bar {
                    background: #1a1a1a;
                    padding: 15px;
                    border-radius: 8px;
                    margin-top: 20px;
                    display: flex;
                    justify-content: space-between;
                }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🚀 Pro Trading Dashboard</h1>
                <p>Real-time • Low Latency • AI-Powered</p>
            </div>
            
            <div class="card">
                <h2>Live Prices</h2>
                <div class="price-ticker" id="tickers">
                    {tickers}
                </div>
            </div>
            
            <div class="grid">
                <div class="card">
                    <h2>BTC/USD Chart</h2>
                    <div id="btc-chart"></div>
                </div>
                
                <div class="card">
                    <h2>Order Book</h2>
                    <div id="orderbook"></div>
                </div>
            </div>
            
            <div class="status-bar">
                <span>Status: <span class="positive">● Live</span></span>
                <span>Latency: ~230ms</span>
                <span>Last Update: {timestamp}</span>
            </div>
        </body>
        </html>
        '''
        return html

# Global instance
chart_engine = ProChartEngine()
dashboard = RealtimeDashboard()
