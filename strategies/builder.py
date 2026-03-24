"""
Strategy Builder module for creating and managing trading strategies.
Supports JSON-based configuration and various technical indicators.
"""

import json
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class StrategyType(Enum):
    """Supported strategy types."""
    MOVING_AVERAGE_CROSSOVER = "ma_crossover"
    RSI = "rsi"
    MACD = "macd"
    BOLLINGER_BANDS = "bollinger_bands"
    BREAKOUT = "breakout"
    MEAN_REVERSION = "mean_reversion"
    CUSTOM = "custom"


@dataclass
class StrategyConfig:
    """Strategy configuration dataclass."""
    name: str
    type: str
    symbol: str
    timeframe: str
    parameters: Dict[str, Any]
    risk_management: Dict[str, Any]
    entry_conditions: List[Dict[str, Any]]
    exit_conditions: List[Dict[str, Any]]
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'StrategyConfig':
        """Create from dictionary."""
        return cls(**data)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'StrategyConfig':
        """Create from JSON string."""
        return cls.from_dict(json.loads(json_str))


class StrategyBuilder:
    """Builder for creating trading strategies from JSON configuration."""
    
    def __init__(self):
        self.indicators = {
            'sma': self._sma_params,
            'ema': self._ema_params,
            'rsi': self._rsi_params,
            'macd': self._macd_params,
            'bollinger': self._bollinger_params,
            'atr': self._atr_params,
            'volume': self._volume_params,
        }
        logger.info("StrategyBuilder initialized")
    
    def _sma_params(self) -> Dict[str, Any]:
        """Simple Moving Average parameters."""
        return {
            'period': {'type': 'int', 'default': 20, 'min': 5, 'max': 200},
            'source': {'type': 'choice', 'default': 'close', 'options': ['open', 'high', 'low', 'close']},
        }
    
    def _ema_params(self) -> Dict[str, Any]:
        """Exponential Moving Average parameters."""
        return {
            'period': {'type': 'int', 'default': 20, 'min': 5, 'max': 200},
            'source': {'type': 'choice', 'default': 'close', 'options': ['open', 'high', 'low', 'close']},
        }
    
    def _rsi_params(self) -> Dict[str, Any]:
        """RSI parameters."""
        return {
            'period': {'type': 'int', 'default': 14, 'min': 5, 'max': 50},
            'overbought': {'type': 'int', 'default': 70, 'min': 50, 'max': 95},
            'oversold': {'type': 'int', 'default': 30, 'min': 5, 'max': 50},
        }
    
    def _macd_params(self) -> Dict[str, Any]:
        """MACD parameters."""
        return {
            'fast': {'type': 'int', 'default': 12, 'min': 5, 'max': 50},
            'slow': {'type': 'int', 'default': 26, 'min': 10, 'max': 100},
            'signal': {'type': 'int', 'default': 9, 'min': 5, 'max': 50},
        }
    
    def _bollinger_params(self) -> Dict[str, Any]:
        """Bollinger Bands parameters."""
        return {
            'period': {'type': 'int', 'default': 20, 'min': 5, 'max': 100},
            'std_dev': {'type': 'float', 'default': 2.0, 'min': 0.5, 'max': 5.0},
            'source': {'type': 'choice', 'default': 'close', 'options': ['open', 'high', 'low', 'close']},
        }
    
    def _atr_params(self) -> Dict[str, Any]:
        """ATR parameters."""
        return {
            'period': {'type': 'int', 'default': 14, 'min': 5, 'max': 50},
        }
    
    def _volume_params(self) -> Dict[str, Any]:
        """Volume parameters."""
        return {
            'period': {'type': 'int', 'default': 20, 'min': 5, 'max': 100},
            'multiplier': {'type': 'float', 'default': 1.5, 'min': 0.5, 'max': 5.0},
        }
    
    def get_indicator_params(self, indicator: str) -> Optional[Dict[str, Any]]:
        """Get parameter schema for an indicator."""
        if indicator in self.indicators:
            return self.indicators[indicator]()
        return None
    
    def create_ma_crossover_strategy(self, name: str, symbol: str, timeframe: str,
                                     fast_period: int = 20, slow_period: int = 50,
                                     ma_type: str = 'ema',
                                     risk_per_trade: float = 0.02) -> StrategyConfig:
        """Create a moving average crossover strategy."""
        config = StrategyConfig(
            name=name,
            type=StrategyType.MOVING_AVERAGE_CROSSOVER.value,
            symbol=symbol,
            timeframe=timeframe,
            parameters={
                'fast_period': fast_period,
                'slow_period': slow_period,
                'ma_type': ma_type,
            },
            risk_management={
                'risk_per_trade': risk_per_trade,
                'stop_loss_atr_multiplier': 2.0,
                'take_profit_risk_reward': 2.0,
            },
            entry_conditions=[
                {
                    'type': 'crossover',
                    'fast_indicator': f'{ma_type}_{fast_period}',
                    'slow_indicator': f'{ma_type}_{slow_period}',
                    'direction': 'above',
                }
            ],
            exit_conditions=[
                {
                    'type': 'crossover',
                    'fast_indicator': f'{ma_type}_{fast_period}',
                    'slow_indicator': f'{ma_type}_{slow_period}',
                    'direction': 'below',
                },
                {
                    'type': 'stop_loss',
                },
                {
                    'type': 'take_profit',
                }
            ],
            description=f"{ma_type.upper()} Crossover strategy with {fast_period}/{slow_period} periods"
        )
        logger.info(f"Created MA crossover strategy: {name}")
        return config
    
    def create_rsi_strategy(self, name: str, symbol: str, timeframe: str,
                           period: int = 14, oversold: int = 30, overbought: int = 70,
                           risk_per_trade: float = 0.02) -> StrategyConfig:
        """Create an RSI-based strategy."""
        config = StrategyConfig(
            name=name,
            type=StrategyType.RSI.value,
            symbol=symbol,
            timeframe=timeframe,
            parameters={
                'period': period,
                'oversold': oversold,
                'overbought': overbought,
            },
            risk_management={
                'risk_per_trade': risk_per_trade,
                'stop_loss_percent': 0.05,
                'take_profit_percent': 0.10,
            },
            entry_conditions=[
                {
                    'type': 'rsi_oversold',
                    'indicator': f'rsi_{period}',
                    'threshold': oversold,
                    'condition': 'below',
                }
            ],
            exit_conditions=[
                {
                    'type': 'rsi_overbought',
                    'indicator': f'rsi_{period}',
                    'threshold': overbought,
                    'condition': 'above',
                }
            ],
            description=f"RSI mean reversion strategy with {period} period"
        )
        logger.info(f"Created RSI strategy: {name}")
        return config
    
    def create_macd_strategy(self, name: str, symbol: str, timeframe: str,
                            fast: int = 12, slow: int = 26, signal: int = 9,
                            risk_per_trade: float = 0.02) -> StrategyConfig:
        """Create a MACD strategy."""
        config = StrategyConfig(
            name=name,
            type=StrategyType.MACD.value,
            symbol=symbol,
            timeframe=timeframe,
            parameters={
                'fast': fast,
                'slow': slow,
                'signal': signal,
            },
            risk_management={
                'risk_per_trade': risk_per_trade,
                'stop_loss_atr_multiplier': 2.0,
                'take_profit_risk_reward': 3.0,
            },
            entry_conditions=[
                {
                    'type': 'macd_crossover',
                    'direction': 'bullish',
                }
            ],
            exit_conditions=[
                {
                    'type': 'macd_crossover',
                    'direction': 'bearish',
                }
            ],
            description=f"MACD momentum strategy with {fast}/{slow}/{signal} parameters"
        )
        logger.info(f"Created MACD strategy: {name}")
        return config
    
    def create_bollinger_strategy(self, name: str, symbol: str, timeframe: str,
                                  period: int = 20, std_dev: float = 2.0,
                                  risk_per_trade: float = 0.02) -> StrategyConfig:
        """Create a Bollinger Bands strategy."""
        config = StrategyConfig(
            name=name,
            type=StrategyType.BOLLINGER_BANDS.value,
            symbol=symbol,
            timeframe=timeframe,
            parameters={
                'period': period,
                'std_dev': std_dev,
            },
            risk_management={
                'risk_per_trade': risk_per_trade,
                'stop_loss_atr_multiplier': 1.5,
                'take_profit_middle_band': True,
            },
            entry_conditions=[
                {
                    'type': 'price_touch_lower',
                    'indicator': 'bollinger_lower',
                }
            ],
            exit_conditions=[
                {
                    'type': 'price_touch_upper',
                    'indicator': 'bollinger_upper',
                },
                {
                    'type': 'price_touch_middle',
                    'indicator': 'bollinger_middle',
                }
            ],
            description=f"Bollinger Bands mean reversion with {period} period"
        )
        logger.info(f"Created Bollinger strategy: {name}")
        return config
    
    def create_breakout_strategy(self, name: str, symbol: str, timeframe: str,
                                 lookback: int = 20, volume_multiplier: float = 1.5,
                                 risk_per_trade: float = 0.02) -> StrategyConfig:
        """Create a breakout strategy."""
        config = StrategyConfig(
            name=name,
            type=StrategyType.BREAKOUT.value,
            symbol=symbol,
            timeframe=timeframe,
            parameters={
                'lookback': lookback,
                'volume_multiplier': volume_multiplier,
            },
            risk_management={
                'risk_per_trade': risk_per_trade,
                'stop_loss_breakdown': 0.02,
                'take_profit_multiple': 3.0,
            },
            entry_conditions=[
                {
                    'type': 'price_breakout',
                    'lookback': lookback,
                    'volume_confirmation': True,
                    'volume_multiplier': volume_multiplier,
                }
            ],
            exit_conditions=[
                {
                    'type': 'trailing_stop',
                    'atr_multiplier': 2.0,
                }
            ],
            description=f"Price breakout strategy with {lookback} period lookback"
        )
        logger.info(f"Created breakout strategy: {name}")
        return config
    
    def create_mean_reversion_strategy(self, name: str, symbol: str, timeframe: str,
                                       ma_period: int = 25, deviation_threshold: float = 0.20,
                                       risk_per_trade: float = 0.02) -> StrategyConfig:
        """Create a mean reversion strategy (Kotegawa style)."""
        config = StrategyConfig(
            name=name,
            type=StrategyType.MEAN_REVERSION.value,
            symbol=symbol,
            timeframe=timeframe,
            parameters={
                'ma_period': ma_period,
                'deviation_threshold': deviation_threshold,
                'ma_type': 'sma',
            },
            risk_management={
                'risk_per_trade': risk_per_trade,
                'stop_loss_atr_multiplier': 1.5,
                'take_profit_ma_touch': True,
            },
            entry_conditions=[
                {
                    'type': 'mean_reversion',
                    'indicator': f'sma_{ma_period}',
                    'deviation_threshold': deviation_threshold,
                    'direction': 'below',
                }
            ],
            exit_conditions=[
                {
                    'type': 'mean_reversion',
                    'indicator': f'sma_{ma_period}',
                    'deviation_threshold': 0.05,
                    'direction': 'above',
                }
            ],
            description=f"Mean reversion strategy: buy {deviation_threshold*100:.0f}% below {ma_period} MA"
        )
        logger.info(f"Created mean reversion strategy: {name}")
        return config
    
    def create_custom_strategy(self, name: str, symbol: str, timeframe: str,
                              config_dict: Dict[str, Any]) -> StrategyConfig:
        """Create a custom strategy from dictionary."""
        config = StrategyConfig(
            name=name,
            type=StrategyType.CUSTOM.value,
            symbol=symbol,
            timeframe=timeframe,
            parameters=config_dict.get('parameters', {}),
            risk_management=config_dict.get('risk_management', {}),
            entry_conditions=config_dict.get('entry_conditions', []),
            exit_conditions=config_dict.get('exit_conditions', []),
            description=config_dict.get('description', 'Custom strategy')
        )
        logger.info(f"Created custom strategy: {name}")
        return config
    
    def save_strategy_to_file(self, config: StrategyConfig, filepath: str):
        """Save strategy to JSON file."""
        with open(filepath, 'w') as f:
            f.write(config.to_json())
        logger.info(f"Strategy saved to {filepath}")
    
    def load_strategy_from_file(self, filepath: str) -> StrategyConfig:
        """Load strategy from JSON file."""
        with open(filepath, 'r') as f:
            return StrategyConfig.from_json(f.read())


# Global builder instance
strategy_builder = StrategyBuilder()
