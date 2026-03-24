"""
Visualization module for generating trading charts and dashboards.
Uses Plotly for interactive HTML charts.
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path
import logging
import json

from core.database import db

logger = logging.getLogger(__name__)


class ChartGenerator:
    """Generate interactive trading charts and dashboards."""
    
    def __init__(self, output_dir: str = "data/charts"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.colors = {
            'primary': '#1f77b4',
            'secondary': '#ff7f0e',
            'success': '#2ecc71',
            'danger': '#e74c3c',
            'warning': '#f39c12',
            'neutral': '#95a5a6',
            'background': '#ffffff',
            'grid': '#ecf0f1'
        }
        logger.info("ChartGenerator initialized")
    
    def create_equity_curve(self, equity_data: List[float], timestamps: List[datetime],
                           trades: Optional[List[Dict]] = None,
                           title: str = "Equity Curve") -> go.Figure:
        """Create equity curve chart with trade markers."""
        fig = go.Figure()
        
        # Equity line
        fig.add_trace(go.Scatter(
            x=timestamps,
            y=equity_data,
            mode='lines',
            name='Equity',
            line=dict(color=self.colors['primary'], width=2),
            fill='tonexty',
            fillcolor='rgba(31, 119, 180, 0.1)'
        ))
        
        # Add buy/sell markers if trades provided
        if trades:
            buy_times = [t['entry_time'] for t in trades if t.get('entry_time')]
            buy_prices = [equity_data[min(i, len(equity_data)-1)] for i in range(len(buy_times))]
            
            sell_times = [t['exit_time'] for t in trades if t.get('exit_time')]
            sell_prices = [equity_data[min(i, len(equity_data)-1)] for i in range(len(sell_times))]
            
            # This is simplified - real implementation would map trades to equity points
        
        fig.update_layout(
            title=title,
            xaxis_title='Date',
            yaxis_title='Portfolio Value ($)',
            template='plotly_white',
            hovermode='x unified',
            showlegend=True
        )
        
        return fig
    
    def create_drawdown_chart(self, equity_data: List[float], timestamps: List[datetime],
                              title: str = "Drawdown Analysis") -> go.Figure:
        """Create drawdown chart."""
        # Calculate drawdown
        peak = equity_data[0]
        drawdowns = []
        
        for value in equity_data:
            if value > peak:
                peak = value
            drawdown = ((peak - value) / peak) * 100
            drawdowns.append(drawdown)
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=timestamps,
            y=drawdowns,
            mode='lines',
            name='Drawdown %',
            line=dict(color=self.colors['danger'], width=2),
            fill='tozeroy',
            fillcolor='rgba(231, 76, 60, 0.3)'
        ))
        
        # Max drawdown line
        max_dd = max(drawdowns) if drawdowns else 0
        fig.add_hline(y=max_dd, line_dash="dash", line_color="red",
                      annotation_text=f"Max DD: {max_dd:.2f}%")
        
        fig.update_layout(
            title=title,
            xaxis_title='Date',
            yaxis_title='Drawdown (%)',
            template='plotly_white',
            yaxis=dict(tickformat='.1f', ticksuffix='%')
        )
        
        return fig
    
    def create_monthly_returns_heatmap(self, returns: pd.Series,
                                      title: str = "Monthly Returns Heatmap") -> go.Figure:
        """Create monthly returns heatmap."""
        # Calculate monthly returns
        monthly_returns = returns.resample('M').apply(lambda x: (1 + x).prod() - 1)
        
        # Create pivot table
        monthly_data = pd.DataFrame({
            'Year': monthly_returns.index.year,
            'Month': monthly_returns.index.month,
            'Return': monthly_returns.values * 100
        })
        
        pivot = monthly_data.pivot(index='Year', columns='Month', values='Return')
        pivot.columns = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                        'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        
        # Create heatmap
        fig = go.Figure(data=go.Heatmap(
            z=pivot.values,
            x=pivot.columns,
            y=pivot.index,
            colorscale='RdYlGn',
            center=0,
            text=np.round(pivot.values, 2),
            texttemplate='%{text:.1f}%',
            textfont={"size": 10},
            hovertemplate='%{y}-%{x}: %{z:.2f}%<extra></extra>'
        ))
        
        fig.update_layout(
            title=title,
            xaxis_title='Month',
            yaxis_title='Year',
            template='plotly_white'
        )
        
        return fig
    
    def create_trade_distribution(self, trades: List[Dict],
                                   title: str = "Trade Distribution") -> go.Figure:
        """Create trade distribution histogram."""
        pnls = [t['pnl'] for t in trades if t.get('pnl') is not None]
        
        if not pnls:
            return go.Figure()
        
        fig = make_subplots(rows=2, cols=1,
                           subplot_titles=('P&L Distribution', 'Win/Loss'),
                           vertical_spacing=0.15)
        
        # Histogram
        fig.add_trace(go.Histogram(
            x=pnls,
            nbinsx=30,
            name='P&L',
            marker_color=[self.colors['success'] if p > 0 else self.colors['danger'] 
                         for p in pnls],
            opacity=0.75
        ), row=1, col=1)
        
        # Win/Loss pie chart
        wins = sum(1 for p in pnls if p > 0)
        losses = len(pnls) - wins
        
        fig.add_trace(go.Pie(
            labels=['Wins', 'Losses'],
            values=[wins, losses],
            marker_colors=[self.colors['success'], self.colors['danger']],
            textinfo='label+percent',
            hole=0.4
        ), row=2, col=1)
        
        fig.update_layout(
            title=title,
            template='plotly_white',
            showlegend=False
        )
        
        return fig
    
    def create_candlestick_chart(self, data: pd.DataFrame, symbol: str,
                                  indicators: Optional[List[str]] = None,
                                  title: str = "Price Chart") -> go.Figure:
        """Create candlestick chart with indicators."""
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                           vertical_spacing=0.03, row_heights=[0.7, 0.3])
        
        # Candlestick
        fig.add_trace(go.Candlestick(
            x=data.index,
            open=data['open'],
            high=data['high'],
            low=data['low'],
            close=data['close'],
            name=symbol
        ), row=1, col=1)
        
        # Add indicators
        if indicators:
            if 'sma_20' in data.columns and 'sma_20' in indicators:
                fig.add_trace(go.Scatter(
                    x=data.index, y=data['sma_20'],
                    mode='lines', name='SMA 20',
                    line=dict(color='orange', width=1)
                ), row=1, col=1)
            
            if 'sma_50' in data.columns and 'sma_50' in indicators:
                fig.add_trace(go.Scatter(
                    x=data.index, y=data['sma_50'],
                    mode='lines', name='SMA 50',
                    line=dict(color='blue', width=1)
                ), row=1, col=1)
            
            if 'bb_upper' in data.columns:
                fig.add_trace(go.Scatter(
                    x=data.index, y=data['bb_upper'],
                    mode='lines', name='BB Upper',
                    line=dict(color='gray', width=1),
                    showlegend=True
                ), row=1, col=1)
                fig.add_trace(go.Scatter(
                    x=data.index, y=data['bb_lower'],
                    mode='lines', name='BB Lower',
                    line=dict(color='gray', width=1),
                    fill='tonexty',
                    fillcolor='rgba(128, 128, 128, 0.1)'
                ), row=1, col=1)
        
        # Volume
        colors = [self.colors['success'] if data['close'].iloc[i] >= data['open'].iloc[i] 
                 else self.colors['danger'] for i in range(len(data))]
        
        fig.add_trace(go.Bar(
            x=data.index, y=data['volume'],
            marker_color=colors, name='Volume'
        ), row=2, col=1)
        
        fig.update_layout(
            title=title,
            xaxis_rangeslider_visible=False,
            template='plotly_white',
            height=800
        )
        
        fig.update_yaxes(title_text="Price ($)", row=1, col=1)
        fig.update_yaxes(title_text="Volume", row=2, col=1)
        
        return fig
    
    def create_correlation_heatmap(self, correlation_matrix: pd.DataFrame,
                                    title: str = "Correlation Matrix") -> go.Figure:
        """Create correlation matrix heatmap."""
        fig = go.Figure(data=go.Heatmap(
            z=correlation_matrix.values,
            x=correlation_matrix.columns,
            y=correlation_matrix.index,
            colorscale='RdBu',
            zmid=0,
            zmin=-1,
            zmax=1,
            text=np.round(correlation_matrix.values, 2),
            texttemplate='%{text:.2f}',
            textfont={"size": 10},
            hovertemplate='%{y} vs %{x}: %{z:.3f}<extra></extra>'
        ))
        
        fig.update_layout(
            title=title,
            xaxis_title='Asset',
            yaxis_title='Asset',
            template='plotly_white',
            height=600,
            width=700
        )
        
        return fig
    
    def create_performance_dashboard(self, backtest_results: Dict[str, Any],
                                      output_file: str = "dashboard.html") -> str:
        """Create comprehensive performance dashboard."""
        # Create subplots
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=('Equity Curve', 'Drawdown',
                          'Monthly Returns', 'Trade Distribution',
                          'Win Rate by Strategy', 'Performance Metrics'),
            specs=[[{"type": "scatter"}, {"type": "scatter"}],
                   [{"type": "heatmap"}, {"type": "histogram"}],
                   [{"type": "bar"}, {"type": "table"}]],
            vertical_spacing=0.1
        )
        
        # Get data from backtest results
        equity_curve = backtest_results.get('equity_curve', [])
        timestamps = backtest_results.get('timestamps', [])
        trades = backtest_results.get('trades', [])
        metrics = backtest_results.get('metrics', {})
        
        # Equity Curve
        if equity_curve and timestamps:
            fig.add_trace(go.Scatter(
                x=timestamps, y=equity_curve,
                mode='lines', name='Equity',
                line=dict(color=self.colors['primary'])
            ), row=1, col=1)
        
        # Drawdown
        if equity_curve:
            peak = equity_curve[0]
            drawdowns = []
            for value in equity_curve:
                if value > peak:
                    peak = value
                drawdowns.append(((peak - value) / peak) * 100)
            
            fig.add_trace(go.Scatter(
                x=timestamps if timestamps else list(range(len(drawdowns))),
                y=drawdowns,
                mode='lines', name='Drawdown',
                line=dict(color=self.colors['danger']),
                fill='tozeroy'
            ), row=1, col=2)
        
        # Performance metrics table
        if metrics:
            metric_items = [
                ['Total Return', f"{metrics.get('total_return', 0):.2f}%"],
                ['Win Rate', f"{metrics.get('win_rate', 0)*100:.1f}%"],
                ['Profit Factor', f"{metrics.get('profit_factor', 0):.2f}"],
                ['Sharpe Ratio', f"{metrics.get('sharpe_ratio', 0):.2f}"],
                ['Max Drawdown', f"{metrics.get('max_drawdown_percent', 0):.2f}%"],
                ['Total Trades', str(metrics.get('total_trades', 0))],
            ]
            
            fig.add_trace(go.Table(
                header=dict(values=['Metric', 'Value'],
                           fill_color=self.colors['primary'],
                           align='left',
                           font=dict(color='white', size=12)),
                cells=dict(values=[[row[0] for row in metric_items],
                                  [row[1] for row in metric_items]],
                          align='left')
            ), row=3, col=2)
        
        fig.update_layout(
            title="Trading Performance Dashboard",
            template='plotly_white',
            height=1200,
            showlegend=False
        )
        
        output_path = self.output_dir / output_file
        fig.write_html(str(output_path))
        logger.info(f"Dashboard saved to {output_path}")
        
        return str(output_path)
    
    def create_full_dashboard(self, symbols: List[str] = None) -> str:
        """Create a comprehensive trading dashboard."""
        # Get data from database
        backtest_results = db.get_backtest_results()
        portfolio_history = db.get_portfolio_history(days=30)
        agent_performance = []
        
        # Try to get agent performance
        try:
            with db._get_connection() as conn:
                cursor = conn.execute("SELECT * FROM agent_performance")
                agent_performance = [dict(row) for row in cursor.fetchall()]
        except:
            pass
        
        # Create HTML dashboard
        html_content = self._generate_html_dashboard(
            backtest_results, portfolio_history, agent_performance
        )
        
        output_path = self.output_dir / "index.html"
        with open(output_path, 'w') as f:
            f.write(html_content)
        
        logger.info(f"Full dashboard saved to {output_path}")
        return str(output_path)
    
    def _generate_html_dashboard(self, backtests: List[Dict],
                                  portfolio: List[Dict],
                                  agents: List[Dict]) -> str:
        """Generate HTML dashboard content."""
        # Calculate summary stats
        total_backtests = len(backtests)
        avg_return = sum(b.get('total_return', 0) for b in backtests) / total_backtests if total_backtests > 0 else 0
        best_strategy = max(backtests, key=lambda x: x.get('total_return', 0))['strategy_name'] if backtests else 'N/A'
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Pro Trading Platform Dashboard</title>
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    margin: 0;
                    padding: 20px;
                    min-height: 100vh;
                }}
                .container {{
                    max-width: 1400px;
                    margin: 0 auto;
                }}
                .header {{
                    background: white;
                    border-radius: 16px;
                    padding: 30px;
                    margin-bottom: 20px;
                    box-shadow: 0 10px 40px rgba(0,0,0,0.1);
                }}
                .header h1 {{
                    margin: 0;
                    color: #2c3e50;
                    font-size: 32px;
                }}
                .header p {{
                    margin: 10px 0 0 0;
                    color: #7f8c8d;
                }}
                .stats-grid {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                    gap: 20px;
                    margin-bottom: 20px;
                }}
                .stat-card {{
                    background: white;
                    border-radius: 12px;
                    padding: 24px;
                    box-shadow: 0 4px 15px rgba(0,0,0,0.1);
                    transition: transform 0.2s;
                }}
                .stat-card:hover {{
                    transform: translateY(-5px);
                }}
                .stat-card h3 {{
                    margin: 0 0 10px 0;
                    color: #7f8c8d;
                    font-size: 14px;
                    text-transform: uppercase;
                    letter-spacing: 1px;
                }}
                .stat-card .value {{
                    font-size: 36px;
                    font-weight: bold;
                    color: #2c3e50;
                }}
                .stat-card .positive {{
                    color: #27ae60;
                }}
                .stat-card .negative {{
                    color: #e74c3c;
                }}
                .section {{
                    background: white;
                    border-radius: 12px;
                    padding: 24px;
                    margin-bottom: 20px;
                    box-shadow: 0 4px 15px rgba(0,0,0,0.1);
                }}
                .section h2 {{
                    margin: 0 0 20px 0;
                    color: #2c3e50;
                    border-bottom: 2px solid #ecf0f1;
                    padding-bottom: 10px;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                }}
                th, td {{
                    text-align: left;
                    padding: 12px;
                    border-bottom: 1px solid #ecf0f1;
                }}
                th {{
                    background: #f8f9fa;
                    font-weight: 600;
                    color: #2c3e50;
                }}
                tr:hover {{
                    background: #f8f9fa;
                }}
                .badge {{
                    display: inline-block;
                    padding: 4px 8px;
                    border-radius: 4px;
                    font-size: 12px;
                    font-weight: 600;
                }}
                .badge-success {{
                    background: #d4edda;
                    color: #155724;
                }}
                .badge-danger {{
                    background: #f8d7da;
                    color: #721c24;
                }}
                .badge-warning {{
                    background: #fff3cd;
                    color: #856404;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>📈 Pro Trading Platform Dashboard</h1>
                    <p>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
                
                <div class="stats-grid">
                    <div class="stat-card">
                        <h3>Total Backtests</h3>
                        <div class="value">{total_backtests}</div>
                    </div>
                    <div class="stat-card">
                        <h3>Avg Return</h3>
                        <div class="value {'positive' if avg_return > 0 else 'negative'}">{avg_return:.2f}%</div>
                    </div>
                    <div class="stat-card">
                        <h3>Best Strategy</h3>
                        <div class="value">{best_strategy}</div>
                    </div>
                    <div class="stat-card">
                        <h3>Active Agents</h3>
                        <div class="value">{len(agents)}</div>
                    </div>
                </div>
                
                <div class="section">
                    <h2>🤖 AI Trading Agents Performance</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Agent</th>
                                <th>Strategy</th>
                                <th>Trades</th>
                                <th>Win Rate</th>
                                <th>Total P&L</th>
                                <th>Balance</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
        """
        
        # Add agent rows
        for agent in agents:
            status_class = 'badge-success' if agent.get('status') == 'active' else 'badge-warning'
            html += f"""
                            <tr>
                                <td>{agent.get('agent_name', 'N/A')}</td>
                                <td>{agent.get('strategy_type', 'N/A')}</td>
                                <td>{agent.get('total_trades', 0)}</td>
                                <td>{agent.get('win_rate', 0)*100:.1f}%</td>
                                <td class="{'positive' if agent.get('total_pnl', 0) > 0 else 'negative'}">${agent.get('total_pnl', 0):,.2f}</td>
                                <td>${agent.get('current_balance', 0):,.2f}</td>
                                <td><span class="badge {status_class}">{agent.get('status', 'unknown')}</span></td>
                            </tr>
            """
        
        html += """
                        </tbody>
                    </table>
                </div>
                
                <div class="section">
                    <h2>📊 Backtest Results</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Strategy</th>
                                <th>Symbol</th>
                                <th>Timeframe</th>
                                <th>Return</th>
                                <th>Win Rate</th>
                                <th>Sharpe</th>
                                <th>Max DD</th>
                                <th>Date</th>
                            </tr>
                        </thead>
                        <tbody>
        """
        
        # Add backtest rows
        for bt in backtests[:10]:  # Show last 10
            return_class = 'positive' if bt.get('total_return', 0) > 0 else 'negative'
            html += f"""
                            <tr>
                                <td>{bt.get('strategy_name', 'N/A')}</td>
                                <td>{bt.get('symbol', 'N/A')}</td>
                                <td>{bt.get('timeframe', 'N/A')}</td>
                                <td class="{return_class}">{bt.get('total_return', 0):.2f}%</td>
                                <td>{bt.get('win_rate', 0)*100:.1f}%</td>
                                <td>{bt.get('sharpe_ratio', 0):.2f}</td>
                                <td>{bt.get('max_drawdown_percent', 0):.2f}%</td>
                                <td>{bt.get('created_at', 'N/A')}</td>
                            </tr>
            """
        
        html += """
                        </tbody>
                    </table>
                </div>
                
            </div>
        </body>
        </html>
        """
        
        return html


# Global chart generator
chart_generator = ChartGenerator()