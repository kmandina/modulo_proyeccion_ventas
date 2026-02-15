document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('prediction-form');
    const resultDiv = document.getElementById('prediction-result');
    const resultValue = document.getElementById('result-value');
    const resultLabel = document.getElementById('result-label');
    const historyTbody = document.getElementById('history-tbody');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        const inputs = form.querySelectorAll('.feature-input');
        const inputValues = {};
        inputs.forEach(input => {
            inputValues[input.dataset.column] = parseFloat(input.value);
        });

        const submitBtn = form.querySelector('button[type="submit"]');
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Prediciendo...';

        try {
            const resp = await fetch(API_PREDICT, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': CSRF_TOKEN,
                },
                body: JSON.stringify({ input_values: inputValues }),
            });
            const data = await resp.json();

            if (resp.ok) {
                // Show result
                resultDiv.classList.remove('d-none');

                if (TASK_TYPE === 'classification') {
                    resultValue.textContent = data.predicted_label;
                    resultLabel.textContent = `Probabilidad: ${(data.predicted_value * 100).toFixed(1)}%`;
                } else {
                    resultValue.textContent = data.predicted_value;
                    resultLabel.textContent = 'Valor predicho';
                }

                // Add to history
                addToHistory(inputValues, data);
            } else {
                alert(data.error || 'Error al hacer prediccion');
            }
        } catch (err) {
            alert('Error de conexion: ' + err.message);
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="bi bi-lightning-fill"></i> Predecir';
        }
    });

    function addToHistory(inputValues, result) {
        // Remove "no predictions" row
        const noRow = document.getElementById('no-predictions-row');
        if (noRow) noRow.remove();

        const inputStr = Object.entries(inputValues)
            .map(([k, v]) => `${k}: ${v}`)
            .join(', ');

        const predStr = result.predicted_label
            ? `${result.predicted_value} (${result.predicted_label})`
            : `${result.predicted_value}`;

        const now = new Date();
        const dateStr = `${now.getDate()}/${now.getMonth() + 1} ${now.getHours()}:${String(now.getMinutes()).padStart(2, '0')}`;

        const row = document.createElement('tr');
        row.innerHTML = `
            <td>-</td>
            <td><small>${inputStr}</small></td>
            <td><strong>${predStr}</strong></td>
            <td><small>${dateStr}</small></td>
        `;

        historyTbody.insertBefore(row, historyTbody.firstChild);
    }
});
