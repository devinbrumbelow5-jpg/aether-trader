/**
 * Professional drawing tools for charts.
 * Trend lines, support/resistance, Fibonacci, patterns.
 */

class ChartDrawingTools {
    constructor(chart) {
        this.chart = chart;
        this.activeTool = null;
        this.drawings = [];
        this.selectedDrawing = null;
        this.isDrawing = false;
        this.startPoint = null;
        
        this.tools = {
            TREND_LINE: 'trend_line',
            HORIZONTAL_LINE: 'horizontal_line',
            RAY: 'ray',
            RECTANGLE: 'rectangle',
            FIBONACCI: 'fibonacci',
            TEXT: 'text',
            MEASURE: 'measure',
            ERASER: 'eraser'
        };
        
        this.init();
    }
    
    init() {
        // Subscribe to chart events
        this.chart.subscribeClick(this.onChartClick.bind(this));
        this.chart.subscribeCrosshairMove(this.onCrosshairMove.bind(this));
        
        // Add keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.cancelDrawing();
            }
            if (e.key === 'Delete' && this.selectedDrawing) {
                this.deleteDrawing(this.selectedDrawing);
            }
        });
    }
    
    setTool(toolName) {
        this.activeTool = toolName;
        this.isDrawing = false;
        this.startPoint = null;
        
        // Update cursor
        const chartElement = document.getElementById('mainChart');
        chartElement.style.cursor = toolName === this.tools.ERASER ? 'crosshair' : 'crosshair';
        
        console.log(`Tool selected: ${toolName}`);
    }
    
    onChartClick(param) {
        if (!this.activeTool || !param.point) return;
        
        const price = param.seriesPrices.get(this.candleSeries);
        const time = param.time;
        
        if (!this.isDrawing) {
            // Start drawing
            this.startPoint = { time, price, x: param.point.x, y: param.point.y };
            this.isDrawing = true;
        } else {
            // Complete drawing
            const endPoint = { time, price, x: param.point.x, y: param.point.y };
            this.completeDrawing(this.startPoint, endPoint);
            this.isDrawing = false;
            this.startPoint = null;
        }
    }
    
    onCrosshairMove(param) {
        if (!this.isDrawing || !this.startPoint || !param.point) return;
        
        // Preview line while drawing
        this.drawPreview(param.point);
    }
    
    completeDrawing(start, end) {
        const drawing = {
            id: Date.now().toString(),
            type: this.activeTool,
            start: start,
            end: end,
            style: this.getDefaultStyle()
        };
        
        this.drawings.push(drawing);
        this.renderDrawing(drawing);
        this.saveDrawings();
        
        // Reset tool
        if (this.activeTool !== this.tools.ERASER) {
            this.activeTool = null;
        }
    }
    
    renderDrawing(drawing) {
        switch(drawing.type) {
            case this.tools.TREND_LINE:
                this.renderTrendLine(drawing);
                break;
            case this.tools.HORIZONTAL_LINE:
                this.renderHorizontalLine(drawing);
                break;
            case this.tools.RAY:
                this.renderRay(drawing);
                break;
            case this.tools.FIBONACCI:
                this.renderFibonacci(drawing);
                break;
            case this.tools.RECTANGLE:
                this.renderRectangle(drawing);
                break;
        }
    }
    
    renderTrendLine(drawing) {
        const line = this.chart.addLineSeries({
            color: drawing.style.color,
            lineWidth: drawing.style.lineWidth,
            lineStyle: drawing.style.lineStyle,
            lastValueVisible: false,
            title: 'Trend Line'
        });
        
        line.setData([
            { time: drawing.start.time, value: drawing.start.price },
            { time: drawing.end.time, value: drawing.end.price }
        ]);
        
        drawing.series = line;
    }
    
    renderHorizontalLine(drawing) {
        const price = drawing.start.price;
        const line = this.chart.addLineSeries({
            color: drawing.style.color,
            lineWidth: drawing.style.lineWidth,
            lineStyle: 2, // Dashed
            lastValueVisible: false,
            title: `Support/Resistance @ ${price.toFixed(2)}`
        });
        
        // Get chart visible range
        const visibleRange = this.chart.timeScale().getVisibleLogicalRange();
        
        line.setData([
            { time: visibleRange.from, value: price },
            { time: visibleRange.to, value: price }
        ]);
        
        drawing.series = line;
    }
    
    renderFibonacci(drawing) {
        const startPrice = drawing.start.price;
        const endPrice = drawing.end.price;
        const diff = endPrice - startPrice;
        
        const levels = [0, 0.236, 0.382, 0.5, 0.618, 0.786, 1];
        const colors = ['#ef5350', '#ff9800', '#ffeb3b', '#4caf50', '#2196f3', '#9c27b0', '#ef5350'];
        
        levels.forEach((level, i) => {
            const price = startPrice + (diff * level);
            const line = this.chart.addLineSeries({
                color: colors[i],
                lineWidth: 1,
                lineStyle: 2,
                lastValueVisible: false,
                title: `${(level * 100).toFixed(1)}%`
            });
            
            // Extend across chart
            line.setData([
                { time: drawing.start.time, value: price },
                { time: drawing.end.time, value: price }
            ]);
        });
        
        // Add Fib labels
        drawing.fibLevels = levels;
    }
    
    getDefaultStyle() {
        return {
            color: '#667eea',
            lineWidth: 2,
            lineStyle: 0, // Solid
            fillColor: 'rgba(102, 126, 234, 0.1)'
        };
    }
    
    setStyle(drawingId, style) {
        const drawing = this.drawings.find(d => d.id === drawingId);
        if (drawing) {
            drawing.style = { ...drawing.style, ...style };
            this.updateDrawing(drawing);
        }
    }
    
    updateDrawing(drawing) {
        // Remove and re-render
        if (drawing.series) {
            this.chart.removeSeries(drawing.series);
        }
        this.renderDrawing(drawing);
    }
    
    deleteDrawing(drawingId) {
        const index = this.drawings.findIndex(d => d.id === drawingId);
        if (index > -1) {
            const drawing = this.drawings[index];
            if (drawing.series) {
                this.chart.removeSeries(drawing.series);
            }
            this.drawings.splice(index, 1);
            this.saveDrawings();
        }
    }
    
    clearAllDrawings() {
        this.drawings.forEach(d => {
            if (d.series) {
                this.chart.removeSeries(d.series);
            }
        });
        this.drawings = [];
        this.saveDrawings();
    }
    
    saveDrawings() {
        // Save to localStorage
        const data = JSON.stringify(this.drawings);
        localStorage.setItem('chart_drawings', data);
    }
    
    loadDrawings() {
        // Load from localStorage
        const data = localStorage.getItem('chart_drawings');
        if (data) {
            this.drawings = JSON.parse(data);
            this.drawings.forEach(d => this.renderDrawing(d));
        }
    }
    
    exportDrawings() {
        return JSON.stringify(this.drawings, null, 2);
    }
    
    importDrawings(json) {
        try {
            const drawings = JSON.parse(json);
            drawings.forEach(d => {
                this.drawings.push(d);
                this.renderDrawing(d);
            });
            this.saveDrawings();
            return true;
        } catch (e) {
            console.error('Failed to import drawings:', e);
            return false;
        }
    }
    
    cancelDrawing() {
        this.isDrawing = false;
        this.startPoint = null;
        this.activeTool = null;
    }
    
    drawPreview(point) {
        // Preview line implementation would go here
        // Requires overlay canvas for smooth preview
    }
    
    // Pattern recognition
    detectPatterns(candles) {
        const patterns = [];
        
        // Check for common patterns
        if (this.isDoji(candles[candles.length - 1])) {
            patterns.push({ type: 'doji', index: candles.length - 1 });
        }
        
        if (this.isHammer(candles[candles.length - 1])) {
            patterns.push({ type: 'hammer', index: candles.length - 1 });
        }
        
        if (this.isEngulfing(candles[candles.length - 2], candles[candles.length - 1])) {
            patterns.push({ type: 'engulfing', index: candles.length - 1 });
        }
        
        return patterns;
    }
    
    isDoji(candle) {
        const bodySize = Math.abs(candle.close - candle.open);
        const range = candle.high - candle.low;
        return bodySize < (range * 0.1); // Body less than 10% of range
    }
    
    isHammer(candle) {
        const bodySize = Math.abs(candle.close - candle.open);
        const lowerShadow = Math.min(candle.open, candle.close) - candle.low;
        const upperShadow = candle.high - Math.max(candle.open, candle.close);
        
        return lowerShadow > (bodySize * 2) && upperShadow < bodySize;
    }
    
    isEngulfing(prev, curr) {
        const prevBody = Math.abs(prev.close - prev.open);
        const currBody = Math.abs(curr.close - curr.open);
        
        return currBody > prevBody && 
               ((prev.close > prev.open && curr.close < curr.open) || // Bullish engulfing
                (prev.close < prev.open && curr.close > curr.open));  // Bearish engulfing
    }
}

// Export for use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ChartDrawingTools;
}
