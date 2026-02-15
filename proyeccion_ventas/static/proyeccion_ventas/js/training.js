document.addEventListener('DOMContentLoaded', function() {
    const btnStart = document.getElementById('btnStartTraining');
    const progressDiv = document.getElementById('training-progress');
    const progressBar = document.getElementById('progress-bar');
    const progressText = document.getElementById('progress-text');
    const epochText = document.getElementById('epoch-text');
    const resultsDiv = document.getElementById('training-results');
    const trainControls = document.getElementById('train-controls');
    const metricsContainer = document.getElementById('metrics-container');

    let lossChart = null;
    let predChart = null;
    let pollInterval = null;

    // If already trained, load results immediately
    if (PROJECT_STATUS === 'trained') {
        checkStatus();
    }

    btnStart.addEventListener('click', startTraining);

    async function startTraining() {
        btnStart.disabled = true;
        progressDiv.classList.remove('d-none');

        try {
            const resp = await fetch(API_START_TRAINING, {
                method: 'POST',
                headers: { 'X-CSRFToken': CSRF_TOKEN },
            });
            const data = await resp.json();

            if (!resp.ok) {
                alert(data.error || 'Error al iniciar entrenamiento');
                btnStart.disabled = false;
                progressDiv.classList.add('d-none');
                return;
            }

            // Start polling
            pollInterval = setInterval(checkStatus, 2000);
        } catch (err) {
            alert('Error de conexion: ' + err.message);
            btnStart.disabled = false;
            progressDiv.classList.add('d-none');
        }
    }

    async function checkStatus() {
        try {
            const resp = await fetch(API_TRAINING_STATUS);
            const data = await resp.json();

            if (data.is_training) {
                progressDiv.classList.remove('d-none');
                const pct = data.progress || 0;
                progressBar.style.width = pct + '%';
                progressText.textContent = pct + '%';
                epochText.textContent = `Epoch ${data.current_epoch} / ${data.total_epochs}`;
            }

            if (data.is_complete) {
                if (pollInterval) clearInterval(pollInterval);
                progressDiv.classList.add('d-none');
                trainControls.classList.add('d-none');

                if (data.error) {
                    alert('Error: ' + data.error);
                    btnStart.disabled = false;
                    trainControls.classList.remove('d-none');
                    return;
                }

                showResults(data);
            }
        } catch (err) {
            console.error('Error polling status:', err);
        }
    }

    function showResults(data) {
        resultsDiv.classList.remove('d-none');

        // Loss Chart
        const lossCtx = document.getElementById('lossChart').getContext('2d');
        if (lossChart) lossChart.destroy();

        const epochs = data.train_loss_history.map((_, i) => i + 1);
        lossChart = new Chart(lossCtx, {
            type: 'line',
            data: {
                labels: epochs,
                datasets: [
                    {
                        label: 'Train Loss',
                        data: data.train_loss_history,
                        borderColor: '#0d6efd',
                        backgroundColor: 'rgba(13, 110, 253, 0.1)',
                        borderWidth: 2,
                        pointRadius: 0,
                        fill: true,
                    },
                    {
                        label: 'Test Loss',
                        data: data.test_loss_history,
                        borderColor: '#dc3545',
                        backgroundColor: 'rgba(220, 53, 69, 0.1)',
                        borderWidth: 2,
                        pointRadius: 0,
                        fill: true,
                    }
                ]
            },
            options: {
                responsive: true,
                plugins: { legend: { position: 'top' } },
                scales: {
                    x: { title: { display: true, text: 'Epoch' } },
                    y: { title: { display: true, text: 'Loss' } },
                }
            }
        });

        // Predictions vs Actual Chart
        if (data.predictions_vs_actual && data.predictions_vs_actual.length > 0) {
            const predCtx = document.getElementById('predChart').getContext('2d');
            if (predChart) predChart.destroy();

            const actuals = data.predictions_vs_actual.map(p => p.actual);
            const preds = data.predictions_vs_actual.map(p => p.predicted);
            const indices = actuals.map((_, i) => i + 1);

            predChart = new Chart(predCtx, {
                type: 'scatter',
                data: {
                    datasets: [
                        {
                            label: 'Prediccion vs Actual',
                            data: actuals.map((a, i) => ({ x: a, y: preds[i] })),
                            backgroundColor: 'rgba(13, 110, 253, 0.6)',
                            pointRadius: 5,
                        }
                    ]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { position: 'top' },
                    },
                    scales: {
                        x: { title: { display: true, text: 'Valor Actual' } },
                        y: { title: { display: true, text: 'Valor Predicho' } },
                    }
                }
            });

            // Add perfect prediction line
            const minVal = Math.min(...actuals, ...preds);
            const maxVal = Math.max(...actuals, ...preds);
            predChart.data.datasets.push({
                label: 'Linea Perfecta',
                data: [{ x: minVal, y: minVal }, { x: maxVal, y: maxVal }],
                type: 'line',
                borderColor: '#198754',
                borderDash: [5, 5],
                borderWidth: 2,
                pointRadius: 0,
                fill: false,
            });
            predChart.update();
        }

        // Metrics
        let metricsHtml = '';
        metricsHtml += metricCard('Train Loss', data.final_train_loss);
        metricsHtml += metricCard('Test Loss', data.final_test_loss);

        if (data.r2_score !== null && data.r2_score !== undefined) {
            metricsHtml += metricCard('R2 Score', data.r2_score);
        }
        if (data.accuracy !== null && data.accuracy !== undefined) {
            metricsHtml += metricCard('Accuracy', (data.accuracy * 100).toFixed(1) + '%');
        }
        if (data.training_time) {
            metricsHtml += metricCard('Tiempo', data.training_time + 's');
        }

        metricsContainer.innerHTML = metricsHtml;
    }

    function metricCard(label, value) {
        return `
            <div class="col metric-card">
                <div class="metric-value">${value}</div>
                <div class="metric-label">${label}</div>
            </div>`;
    }
});
