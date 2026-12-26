/**
 * VARSA Shield AI — Real-Time Analysis Stage Monitor
 * Seamlessly tracks the 7-stage forensic pipeline via REST telemetry.
 */

function initAnalysisTracker(analysisId, isRunning) {
    const progressBar = document.getElementById('pipelineProgressBar');
    const stageStatusText = document.getElementById('stageStatusText');
    const progressPercentText = document.getElementById('progressPercentText');
    const statusBadge = document.getElementById('jobStatusBadge');
    const actionButtons = document.getElementById('analysisActionControls');

    let pollInterval = null;

    function pollStatus() {
        fetch(`/analysis/api/status/${analysisId}`)
            .then(res => res.json())
            .then(data => {
                if (!data.success) return;

                // Update Progress Bar
                const pct = data.progress || 0;
                if (progressBar) progressBar.style.width = `${pct}%`;
                if (progressPercentText) progressPercentText.textContent = `${pct.toFixed(0)}%`;
                if (stageStatusText) stageStatusText.textContent = data.stage_name || 'Processing...';

                // Update Status Badge
                if (statusBadge) {
                    statusBadge.textContent = data.status.toUpperCase();
                    if (data.status === 'completed') {
                        statusBadge.className = 'badge badge-success';
                    } else if (data.status === 'failed') {
                        statusBadge.className = 'badge badge-danger';
                    } else if (data.status === 'processing') {
                        statusBadge.className = 'badge badge-info';
                    }
                }

                // Update Stage Circle Indicators (1 to 7)
                for (let i = 1; i <= 7; i++) {
                    const stageItem = document.getElementById(`stage-item-${i}`);
                    if (!stageItem) continue;

                    if (i < data.current_stage) {
                        stageItem.className = 'stage-item completed';
                        const circle = stageItem.querySelector('.stage-circle');
                        if (circle) circle.innerHTML = '✓';
                    } else if (i === data.current_stage) {
                        stageItem.className = 'stage-item active';
                        const circle = stageItem.querySelector('.stage-circle');
                        if (circle) circle.innerHTML = i;
                    } else {
                        stageItem.className = 'stage-item';
                        const circle = stageItem.querySelector('.stage-circle');
                        if (circle) circle.innerHTML = i;
                    }
                }

                // If completed, redirect to results view
                if (data.status === 'completed') {
                    clearInterval(pollInterval);
                    if (stageStatusText) stageStatusText.textContent = 'Analysis Completed! Redirecting to results...';
                    setTimeout(() => {
                        window.location.href = `/results/${data.detection_id}`;
                    }, 1200);
                } else if (data.status === 'failed') {
                    clearInterval(pollInterval);
                    if (stageStatusText) {
                        stageStatusText.textContent = `Analysis failed: ${data.error_message || 'Unknown error'}`;
                        stageStatusText.style.color = '#ef4444';
                    }
                }
            })
            .catch(err => console.error("Telemetry poll error:", err));
    }

    if (isRunning) {
        pollInterval = setInterval(pollStatus, 700);
        pollStatus(); // initial immediate check
    }
}
