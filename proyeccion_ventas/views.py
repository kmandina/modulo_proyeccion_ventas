import json
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET

from .models import Project, Dataset, HyperParameters, PredictionLog
from .forms import ProjectForm, HyperParameterForm
from .services import data_service, training_service, prediction_service


# ─── Page Views ───────────────────────────────────────────────

def dashboard(request):
    projects = Project.objects.all()
    form = ProjectForm()
    return render(request, 'proyeccion_ventas/dashboard.html', {
        'projects': projects,
        'form': form,
    })


def create_project(request):
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save()
            return redirect('proyeccion_ventas:step1_upload', project_id=project.id)
    return redirect('proyeccion_ventas:dashboard')


def delete_project(request, project_id):
    if request.method == 'POST':
        project = get_object_or_404(Project, id=project_id)
        project.delete()
    return redirect('proyeccion_ventas:dashboard')


def step1_upload(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    return render(request, 'proyeccion_ventas/wizard/step1_upload.html', {
        'project': project,
        'wizard_step': 1,
    })


def step2_configure(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if not hasattr(project, 'dataset'):
        return redirect('proyeccion_ventas:step1_upload', project_id=project.id)
    return render(request, 'proyeccion_ventas/wizard/step2_configure.html', {
        'project': project,
        'wizard_step': 2,
    })


def step3_hyperparams(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if not hasattr(project, 'dataset') or not project.dataset.feature_columns:
        return redirect('proyeccion_ventas:step2_configure', project_id=project.id)

    hp, _ = HyperParameters.objects.get_or_create(project=project)
    if request.method == 'POST':
        form = HyperParameterForm(request.POST, instance=hp)
        if form.is_valid():
            form.save()
            project.status = 'configured'
            project.save(update_fields=['status'])
            return redirect('proyeccion_ventas:step4_training', project_id=project.id)
    else:
        form = HyperParameterForm(instance=hp)

    return render(request, 'proyeccion_ventas/wizard/step3_hyperparams.html', {
        'project': project,
        'form': form,
        'wizard_step': 3,
    })


def step4_training(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if not hasattr(project, 'hyperparameters'):
        return redirect('proyeccion_ventas:step3_hyperparams', project_id=project.id)
    return render(request, 'proyeccion_ventas/wizard/step4_training.html', {
        'project': project,
        'wizard_step': 4,
    })


def step5_predict(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if project.status != 'trained':
        return redirect('proyeccion_ventas:step4_training', project_id=project.id)
    predictions = project.predictions.all()[:20]
    return render(request, 'proyeccion_ventas/wizard/step5_predict.html', {
        'project': project,
        'predictions': predictions,
        'wizard_step': 5,
    })


# ─── AJAX Endpoints ──────────────────────────────────────────

@require_POST
def api_upload_file(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    uploaded_file = request.FILES.get('file')
    if not uploaded_file:
        return JsonResponse({'error': 'No se envio ningun archivo'}, status=400)

    try:
        df = data_service.parse_uploaded_file(uploaded_file)
    except Exception as e:
        return JsonResponse({'error': f'Error al leer archivo: {str(e)}'}, status=400)

    if len(df) < 5:
        return JsonResponse({'error': 'El archivo debe tener al menos 5 filas'}, status=400)

    column_metadata = data_service.detect_columns(df)
    data_json = data_service.dataframe_to_json(df)

    dataset, _ = Dataset.objects.update_or_create(
        project=project,
        defaults={
            'file': uploaded_file,
            'source_type': 'file',
            'column_metadata': column_metadata,
            'data_json': data_json,
            'rows_count': len(df),
        }
    )

    project.status = 'data_uploaded'
    project.save(update_fields=['status'])

    return JsonResponse({
        'success': True,
        'rows': len(df),
        'columns': list(df.columns),
    })


@require_POST
def api_upload_manual(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    try:
        body = json.loads(request.body)
        data = body.get('data', [])
    except (json.JSONDecodeError, KeyError):
        return JsonResponse({'error': 'Datos invalidos'}, status=400)

    if not data or len(data) < 5:
        return JsonResponse({'error': 'Ingresa al menos 5 filas de datos'}, status=400)

    import pandas as pd
    df = pd.DataFrame(data)
    column_metadata = data_service.detect_columns(df)
    data_json = data_service.dataframe_to_json(df)

    dataset, _ = Dataset.objects.update_or_create(
        project=project,
        defaults={
            'source_type': 'manual',
            'column_metadata': column_metadata,
            'data_json': data_json,
            'rows_count': len(df),
        }
    )

    project.status = 'data_uploaded'
    project.save(update_fields=['status'])

    return JsonResponse({
        'success': True,
        'rows': len(df),
        'columns': list(df.columns),
    })


@require_GET
def api_preview_data(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if not hasattr(project, 'dataset'):
        return JsonResponse({'error': 'No hay datos cargados'}, status=404)

    dataset = project.dataset
    preview = data_service.get_preview(dataset.data_json)
    preview['column_metadata'] = dataset.column_metadata
    preview['feature_columns'] = dataset.feature_columns
    preview['target_column'] = dataset.target_column

    return JsonResponse(preview)


@require_POST
def api_save_columns(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if not hasattr(project, 'dataset'):
        return JsonResponse({'error': 'No hay datos cargados'}, status=404)

    try:
        body = json.loads(request.body)
        feature_columns = body.get('feature_columns', [])
        target_column = body.get('target_column', '')
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Datos invalidos'}, status=400)

    if not feature_columns:
        return JsonResponse({'error': 'Selecciona al menos una columna de features'}, status=400)
    if not target_column:
        return JsonResponse({'error': 'Selecciona la columna target'}, status=400)

    dataset = project.dataset
    dataset.feature_columns = feature_columns
    dataset.target_column = target_column
    dataset.save(update_fields=['feature_columns', 'target_column'])

    return JsonResponse({'success': True})


@require_POST
def api_start_training(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if not hasattr(project, 'dataset') or not hasattr(project, 'hyperparameters'):
        return JsonResponse({'error': 'Proyecto no configurado completamente'}, status=400)

    if project.status == 'training':
        return JsonResponse({'error': 'Ya hay un entrenamiento en curso'}, status=400)

    try:
        training_service.start_training(project)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

    return JsonResponse({'success': True, 'message': 'Entrenamiento iniciado'})


@require_GET
def api_training_status(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    # Buscar trainer activo
    trainer = training_service.get_trainer(project_id)

    if trainer:
        status = trainer.get_status()
        if status['is_complete']:
            training_service.cleanup_trainer(project_id)
        return JsonResponse(status)

    # Si no hay trainer activo, revisar si ya hay modelo guardado
    project.refresh_from_db()
    if project.status == 'trained' and hasattr(project, 'trained_model'):
        tm = project.trained_model
        return JsonResponse({
            'is_training': False,
            'is_complete': True,
            'current_epoch': 0,
            'total_epochs': 0,
            'progress': 100,
            'train_loss_history': tm.train_loss_history,
            'test_loss_history': tm.test_loss_history,
            'final_train_loss': tm.final_train_loss,
            'final_test_loss': tm.final_test_loss,
            'r2_score': tm.r2_score,
            'accuracy': tm.accuracy,
            'predictions_vs_actual': tm.predictions_vs_actual,
            'training_time': tm.training_time_seconds,
        })

    if project.status == 'error':
        return JsonResponse({
            'is_training': False,
            'is_complete': True,
            'error': 'Error durante el entrenamiento',
        })

    return JsonResponse({
        'is_training': False,
        'is_complete': False,
        'current_epoch': 0,
        'total_epochs': 0,
        'progress': 0,
    })


@require_POST
def api_make_prediction(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if project.status != 'trained':
        return JsonResponse({'error': 'El modelo no esta entrenado'}, status=400)

    try:
        body = json.loads(request.body)
        input_values = body.get('input_values', {})
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Datos invalidos'}, status=400)

    if not input_values:
        return JsonResponse({'error': 'No se enviaron valores de entrada'}, status=400)

    try:
        result = prediction_service.make_prediction(project, input_values)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

    # Guardar en log
    PredictionLog.objects.create(
        project=project,
        input_data=input_values,
        predicted_value=result.get('predicted_value'),
        predicted_label=result.get('predicted_label', ''),
    )

    return JsonResponse(result)
