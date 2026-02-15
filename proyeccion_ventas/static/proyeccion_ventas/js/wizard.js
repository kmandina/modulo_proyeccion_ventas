document.addEventListener('DOMContentLoaded', function() {
    const previewThead = document.getElementById('preview-thead');
    const previewTbody = document.getElementById('preview-tbody');
    const previewInfo = document.getElementById('preview-info');
    const featuresContainer = document.getElementById('features-container');
    const targetContainer = document.getElementById('target-container');
    const btnSave = document.getElementById('btnSaveColumns');
    const statusDiv = document.getElementById('column-status');

    let columnData = {};
    let savedFeatures = [];
    let savedTarget = '';

    // Load data preview
    async function loadPreview() {
        try {
            const resp = await fetch(API_PREVIEW);
            const data = await resp.json();

            if (!resp.ok) {
                featuresContainer.innerHTML = '<p class="text-danger">' + (data.error || 'Error') + '</p>';
                return;
            }

            columnData = data.column_metadata || {};
            savedFeatures = data.feature_columns || [];
            savedTarget = data.target_column || '';

            // Render table
            const columns = data.columns || [];
            let thead = '<tr>';
            columns.forEach(col => { thead += '<th>' + col + '</th>'; });
            thead += '</tr>';
            previewThead.innerHTML = thead;

            let tbody = '';
            (data.rows || []).forEach(row => {
                tbody += '<tr>';
                columns.forEach(col => {
                    tbody += '<td>' + (row[col] !== null ? row[col] : '') + '</td>';
                });
                tbody += '</tr>';
            });
            previewTbody.innerHTML = tbody;
            previewInfo.textContent = `Mostrando ${data.rows.length} de ${data.total_rows} filas`;

            // Render column selectors
            renderColumnSelectors(columns);
        } catch (err) {
            featuresContainer.innerHTML = '<p class="text-danger">Error al cargar datos: ' + err.message + '</p>';
        }
    }

    function renderColumnSelectors(columns) {
        let featuresHtml = '';
        let targetHtml = '';

        columns.forEach(col => {
            const meta = columnData[col] || {};
            const isNumeric = meta.is_numeric;
            const badge = isNumeric
                ? '<span class="badge bg-success ms-1">numerico</span>'
                : '<span class="badge bg-warning text-dark ms-1">texto</span>';

            const featureChecked = savedFeatures.includes(col) ? 'checked' : '';
            featuresHtml += `
                <div class="form-check mb-2">
                    <input class="form-check-input feature-check" type="checkbox"
                           value="${col}" id="feat-${col}" ${featureChecked}
                           ${!isNumeric ? 'disabled' : ''}>
                    <label class="form-check-label" for="feat-${col}">
                        ${col} ${badge}
                    </label>
                </div>`;

            const targetChecked = savedTarget === col ? 'checked' : '';
            targetHtml += `
                <div class="form-check mb-2">
                    <input class="form-check-input target-radio" type="radio" name="target"
                           value="${col}" id="target-${col}" ${targetChecked}
                           ${!isNumeric ? 'disabled' : ''}>
                    <label class="form-check-label" for="target-${col}">
                        ${col} ${badge}
                    </label>
                </div>`;
        });

        featuresContainer.innerHTML = featuresHtml || '<p class="text-muted">No hay columnas</p>';
        targetContainer.innerHTML = targetHtml || '<p class="text-muted">No hay columnas</p>';
    }

    function showStatus(msg, type) {
        statusDiv.className = 'mt-2 alert alert-' + type;
        statusDiv.textContent = msg;
        statusDiv.classList.remove('d-none');
    }

    // Save columns
    btnSave.addEventListener('click', async () => {
        const featureChecks = document.querySelectorAll('.feature-check:checked');
        const targetRadio = document.querySelector('.target-radio:checked');

        const featureCols = Array.from(featureChecks).map(c => c.value);
        const targetCol = targetRadio ? targetRadio.value : '';

        if (featureCols.length === 0) {
            showStatus('Selecciona al menos una columna de features', 'warning');
            return;
        }
        if (!targetCol) {
            showStatus('Selecciona la columna target', 'warning');
            return;
        }
        if (featureCols.includes(targetCol)) {
            showStatus('La columna target no puede ser tambien un feature', 'warning');
            return;
        }

        btnSave.disabled = true;

        try {
            const resp = await fetch(API_SAVE_COLUMNS, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': CSRF_TOKEN,
                },
                body: JSON.stringify({
                    feature_columns: featureCols,
                    target_column: targetCol,
                }),
            });
            const data = await resp.json();

            if (resp.ok) {
                window.location.href = NEXT_URL;
            } else {
                showStatus(data.error || 'Error al guardar', 'danger');
                btnSave.disabled = false;
            }
        } catch (err) {
            showStatus('Error de conexion: ' + err.message, 'danger');
            btnSave.disabled = false;
        }
    });

    loadPreview();
});
