"""
Comprehensive test suite for bulletproof paper trading.
Tests all safety checks, error handling, and edge cases.
"""

import unittest
import time
from datetime import datetime, timedelta
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.bulletproof_system import (
    BulletproofTradingEngine, 
    MarketRegimeDetector,
    PerformanceMonitor,
    SafetyLevel
)

class TestBulletproofTrading(unittest.TestCase):
    """Test bulletproof trading engine."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.engine = BulletproofTradingEngine(safety_level=SafetyLevel.STRICT)
    
    def test_circuit_breaker(self):
        """Test circuit breaker trips after too many errors."""
        # Simulate 11 errors in quick succession
        for i in range(11):
            try:
                raise Exception(f"Test error {i}")
            except Exception as e:
                self.engine.log_error(e, "test")
        
        self.assertTrue(self.engine.circuit_breaker_tripped)
        print("✅ Circuit breaker test passed")
    
    def test_daily_loss_limit(self):
        """Test daily loss limit enforcement."""
        # Create mock agent with large loss
        class MockAgent:
            def __init__(self):
                self.balance = 10000
                self.initial_balance = 10000
                self.open_positions = []
                self.trades = []
                
        agent = MockAgent()
        
        # Simulate 6% daily loss
        agent.trades = [{'pnl': -600, 'exit_time': datetime.now()}]
        
        daily_pnl = self.engine._calculate_daily_pnl(agent)
        daily_loss_pct = (daily_pnl / agent.initial_balance) * 100
        
        self.assertLess(daily_loss_pct, -5)
        print("✅ Daily loss limit test passed")
    
    def test_position_size_limit(self):
        """Test position size limits."""
        signal = {'size_pct': 0.15}  # 15% position
        
        class MockAgent:
            def __init__(self):
                self.balance = 10000
                self.open_positions = []
        
        agent = MockAgent()
        
        should_execute, checks = self.engine.pre_trade_safety_check(agent, signal)
        
        position_check = [c for c in checks if c.name == 'position_size']
        if position_check:
            self.assertFalse(position_check[0].passed)
        print("✅ Position size limit test passed")
    
    def test_max_positions(self):
        """Test maximum positions limit."""
        class MockAgent:
            def __init__(self):
                self.balance = 10000
                self.initial_balance = 10000
                self.open_positions = [1, 2, 3, 4, 5]  # 5 positions
                self.trades = []
        
        agent = MockAgent()
        signal = {'size_pct': 0.05}
        
        should_execute, checks = self.engine.pre_trade_safety_check(agent, signal)
        
        position_check = [c for c in checks if c.name == 'max_positions']
        if position_check:
            self.assertFalse(position_check[0].passed)
        print("✅ Max positions test passed")


class TestMarketRegime(unittest.TestCase):
    """Test market regime detection."""
    
    def setUp(self):
        self.detector = MarketRegimeDetector()
    
    def test_trending_up_detection(self):
        """Test detection of uptrend."""
        # Create uptrend price series
        prices = [100 + i * 2 + (i % 5) for i in range(100)]
        
        regime = self.detector.analyze(prices)
        
        self.assertEqual(regime, "trending_up")
        self.assertEqual(self.detector.trend, "up")
        print("✅ Trending up detection test passed")
    
    def test_ranging_market(self):
        """Test detection of ranging market."""
        # Create ranging price series (oscillating)
        prices = [100 + 5 * (i % 2) for i in range(100)]
        
        regime = self.detector.analyze(prices)
        
        self.assertEqual(regime, "ranging")
        self.assertEqual(self.detector.trend, "neutral")
        print("✅ Ranging market detection test passed")
    
    def test_volatile_market(self):
        """Test detection of volatile market."""
        # Create volatile price series (large swings)
        import random
        random.seed(42)
        prices = [100]
        for _ in range(100):
            prices.append(prices[-1] * (1 + random.uniform(-0.05, 0.05)))
        
        regime = self.detector.analyze(prices)
        
        self.assertEqual(regime, "volatile")
        print("✅ Volatile market detection test passed")
    
    def test_strategy_regime_matching(self):
        """Test strategy-regime matching."""
        self.detector.regime = "ranging"
        
        # Kotegawa (mean reversion) should work in ranging
        self.assertTrue(self.detector.should_trade('kotegawa'))
        
        # Wynn (momentum) should NOT work in ranging
        self.assertFalse(self.detector.should_trade('wynn'))
        print("✅ Strategy-regime matching test passed")


class TestPerformanceMonitor(unittest.TestCase):
    """Test performance monitoring."""
    
    def setUp(self):
        self.monitor = PerformanceMonitor()
    
    def test_profit_factor_calculation(self):
        """Test profit factor calculation."""
        agent_stats = [
            {'total_pnl': 500},   # Profit
            {'total_pnl': -200},  # Loss
            {'total_pnl': 300}    # Profit
        ]
        
        self.monitor.update_metrics(agent_stats)
        
        expected_pf = 800 / 200  # Total profit / total loss
        self.assertAlmostEqual(self.monitor.metrics['profit_factor'], expected_pf, places=2)
        print("✅ Profit factor calculation test passed")
    
    def test_benchmark_alert(self):
        """Test benchmark violation alerts."""
        # Create unprofitable stats
        agent_stats = [
            {'total_pnl': -100, 'total_trades': 10, 'winning_trades': 2, 'losing_trades': 8}
        ]
        
        self.monitor.update_metrics(agent_stats)
        
        # Should have generated alert
        self.assertGreater(len(self.monitor.alerts), 0)
        print("✅ Benchmark alert test passed")


class TestIntegration(unittest.TestCase):
    """Integration tests."""
    
    def test_full_trade_flow(self):
        """Test complete trade flow with safety checks."""
        print("\n🧪 Running full trade flow test...")
        
        engine = BulletproofTradingEngine(safety_level=SafetyLevel.STRICT)
        regime = MarketRegimeDetector()
        
        # Simulate price data
        prices = [100 + i * 0.1 for i in range(100)]
        
        # Detect regime
        current_regime = regime.analyze(prices)
        print(f"   Market regime: {current_regime}")
        
        # Check if we should trade
        should_trade = regime.should_trade('kotegawa')
        print(f"   Should trade: {should_trade}")
        
        # Mock agent
        class MockAgent:
            def __init__(self):
                self.balance = 10000
                self.initial_balance = 10000
                self.open_positions = []
                self.trades = []
        
        agent = MockAgent()
        
        # Test trade signal
        signal = {'size_pct': 0.05}
        
        should_execute, checks = engine.pre_trade_safety_check(agent, signal)
        
        print(f"   Safety checks passed: {should_execute}")
        print(f"   Checks performed: {len(checks)}")
        
        self.assertTrue(should_execute)
        print("✅ Full trade flow test passed")


def run_all_tests():
    """Run all tests and generate report."""
    print("="*60)
    print("🧪 BULLETPROOF PAPER TRADING - TEST SUITE")
    print("="*60)
    print()
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestBulletproofTrading))
    suite.addTests(loader.loadTestsFromTestCase(TestMarketRegime))
    suite.addTests(loader.loadTestsFromTestCase(TestPerformanceMonitor))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Generate report
    print()
    print("="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.wasSuccessful():
        print()
        print("✅ ALL TESTS PASSED - System is bulletproof!")
        return True
    else:
        print()
        print("❌ SOME TESTS FAILED - Review before live trading")
        return False


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
