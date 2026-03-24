// Chart zoom and resize controls

function zoomIn() {
    const timeScale = chart.timeScale();
    const visibleRange = timeScale.getVisibleLogicalRange();
    if (visibleRange) {
        const newRange = {
            from: visibleRange.from + (visibleRange.to - visibleRange.from) * 0.1,
            to: visibleRange.to - (visibleRange.to - visibleRange.from) * 0.1
        };
        timeScale.setVisibleLogicalRange(newRange);
    }
}

function zoomOut() {
    const timeScale = chart.timeScale();
    const visibleRange = timeScale.getVisibleLogicalRange();
    if (visibleRange) {
        const newRange = {
            from: visibleRange.from - (visibleRange.to - visibleRange.from) * 0.1,
            to: visibleRange.to + (visibleRange.to - visibleRange.from) * 0.1
        };
        timeScale.setVisibleLogicalRange(newRange);
    }
}

function resetZoom() {
    chart.timeScale().fitContent();
}

function toggleFullscreen() {
    const chartContainer = document.getElementById('chart-container');
    if (!document.fullscreenElement) {
        chartContainer.requestFullscreen();
    } else {
        document.exitFullscreen();
    }
}
