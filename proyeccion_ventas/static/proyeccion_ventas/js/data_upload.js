document.addEventListener('DOMContentLoaded', function() {
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('fileInput');
    const btnUpload = document.getElementById('btnUploadFile');
    const btnManual = document.getElementById('btnUploadManual');
    const fileInfo = document.getElementById('file-info');
    const statusDiv = document.getElementById('upload-status');
    const progressDiv = document.getElementById('upload-progress');
    const nextStep = document.getElementById('next-step');

    let selectedFile = null;

    // Dropzone click
    dropzone.addEventListener('click', () => fileInput.click());

    // Drag & Drop
    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.classList.add('dragover');
    });

    dropzone.addEventListener('dragleave', () => {
        dropzone.classList.remove('dragover');
    });

    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            handleFile(e.dataTransfer.files[0]);
        }
    });

    // File input change
    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            handleFile(fileInput.files[0]);
        }
    });

    function handleFile(file) {
        selectedFile = file;
        document.getElementById('file-name').textContent = file.name;
        document.getElementById('file-size').textContent = formatSize(file.size);
        fileInfo.classList.remove('d-none');
        btnUpload.classList.remove('d-none');
    }

    function formatSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / 1048576).toFixed(1) + ' MB';
    }

    function showStatus(msg, type) {
        statusDiv.className = 'mt-3 alert alert-' + type;
        statusDiv.textContent = msg;
        statusDiv.classList.remove('d-none');
    }

    // Upload file
    btnUpload.addEventListener('click', async () => {
        if (!selectedFile) return;

        progressDiv.classList.remove('d-none');
        btnUpload.disabled = true;
        statusDiv.classList.add('d-none');

        const formData = new FormData();
        formData.append('file', selectedFile);

        try {
            const resp = await fetch(API_UPLOAD_FILE, {
                method: 'POST',
                headers: { 'X-CSRFToken': CSRF_TOKEN },
                body: formData,
            });
            const data = await resp.json();

            progressDiv.classList.add('d-none');

            if (resp.ok) {
                showStatus(`Archivo cargado: ${data.rows} filas, ${data.columns.length} columnas`, 'success');
                nextStep.classList.remove('d-none');
            } else {
                showStatus(data.error || 'Error al subir archivo', 'danger');
                btnUpload.disabled = false;
            }
        } catch (err) {
            progressDiv.classList.add('d-none');
            showStatus('Error de conexion: ' + err.message, 'danger');
            btnUpload.disabled = false;
        }
    });

    // Manual upload
    btnManual.addEventListener('click', async () => {
        const columnsInput = document.getElementById('manualColumns').value.trim();
        const dataInput = document.getElementById('manualData').value.trim();

        if (!columnsInput || !dataInput) {
            showStatus('Ingresa nombres de columnas y datos', 'warning');
            return;
        }

        const columns = columnsInput.split(',').map(c => c.trim());
        const rows = dataInput.split('\n').filter(r => r.trim());
        const data = rows.map(row => {
            const values = row.split(',').map(v => v.trim());
            const obj = {};
            columns.forEach((col, i) => {
                const num = parseFloat(values[i]);
                obj[col] = isNaN(num) ? values[i] : num;
            });
            return obj;
        });

        progressDiv.classList.remove('d-none');
        btnManual.disabled = true;

        try {
            const resp = await fetch(API_UPLOAD_MANUAL, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': CSRF_TOKEN,
                },
                body: JSON.stringify({ data: data }),
            });
            const result = await resp.json();

            progressDiv.classList.add('d-none');

            if (resp.ok) {
                showStatus(`Datos cargados: ${result.rows} filas, ${result.columns.length} columnas`, 'success');
                nextStep.classList.remove('d-none');
            } else {
                showStatus(result.error || 'Error al cargar datos', 'danger');
                btnManual.disabled = false;
            }
        } catch (err) {
            progressDiv.classList.add('d-none');
            showStatus('Error de conexion: ' + err.message, 'danger');
            btnManual.disabled = false;
        }
    });
});
