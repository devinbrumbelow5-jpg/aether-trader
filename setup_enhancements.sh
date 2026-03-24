#!/usr/bin/bash
# Aether Enhancement Setup Script
# Run this after implementing enhancements to verify setup

echo "======================================"
echo "Aether Trading System Enhancement Setup"
echo "======================================"
echo ""

# Check Python
echo "Checking Python version..."
python3 --version

# Check if we're in the right directory
if [ ! -f "Aether_Commander.py" ]; then
    echo "ERROR: Please run this script from /root/.openclaw/workspace/pro-trader/"
    exit 1
fi

echo ""
echo "Installing required dependencies..."
pip install -q scikit-learn requests beautifulsoup4 flask

echo ""
echo "Creating necessary directories..."
mkdir -p ml_models
mkdir -p logs
mkdir -p data

echo ""
echo "Testing module imports..."
python3 << 'PYTHON_EOF'
import sys
sys.path.insert(0, '.')

modules = [
    ('aether_ml_predictor', 'get_predictor'),
    ('sentiment_scraper', 'get_sentiment_scraper'),
    ('risk_manager', 'get_risk_manager'),
    ('alert_manager', 'get_alert_manager'),
    ('strategy_selector', 'get_strategy_selector'),
    ('mcp_integration', 'get_mcp_integration'),
    ('dashboard_server', 'get_dashboard_server'),
]

print("\nModule Import Test:")
print("-" * 50)

success = 0
failed = 0

for module, func in modules:
    try:
        mod = __import__(module)
        getattr(mod, func)()
        print(f"✅ {module}")
        success += 1
    except Exception as e:
        print(f"❌ {module}: {e}")
        failed += 1

print("-" * 50)
print(f"Results: {success} passed, {failed} failed")
PYTHON_EOF

echo ""
echo "======================================"
echo "Setup complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo "1. Configure Telegram alerts (optional):"
echo "   - Create bot with @BotFather"
echo "   - Edit alert_manager.py to add bot_token and chat_id"
echo ""
echo "2. Start the enhanced trading system:"
echo "   python3 Aether_Commander.py"
echo ""
echo "3. Access dashboard at: http://localhost:5000"
echo ""
echo "4. View documentation:"
echo "   - aether_enhancement_report.md"
echo "   - PROGRESS.md"
echo ""
