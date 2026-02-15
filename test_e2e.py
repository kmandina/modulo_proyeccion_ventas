"""
Test end-to-end del modulo de proyeccion de ventas.
Simula el flujo completo: crear proyecto → subir CSV → configurar columnas
→ hiperparametros → entrenar → predecir.
"""
import os
import sys
import json
import time
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client
from proyeccion_ventas.models import Project, Dataset, HyperParameters, TrainedModel, PredictionLog

client = Client()
PASS = 0
FAIL = 0


def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  [OK] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name} — {detail}")


def main():
    global PASS, FAIL

    print("=" * 60)
    print("TEST END-TO-END: Modulo Proyeccion de Ventas")
    print("=" * 60)

    # ─── 1. Dashboard ────────────────────────────────────
    print("\n--- Paso 0: Dashboard ---")
    resp = client.get('/')
    check("Dashboard carga correctamente", resp.status_code == 200)

    # ─── 2. Crear proyecto ───────────────────────────────
    print("\n--- Paso 1: Crear Proyecto ---")
    resp = client.post('/proyecto/crear/', {
        'name': 'Test E2E Ventas',
        'description': 'Test automatizado end-to-end',
        'task_type': 'regression',
    })
    check("Crear proyecto redirige (302)", resp.status_code == 302)

    project = Project.objects.first()
    check("Proyecto creado en BD", project is not None)
    check("Nombre correcto", project.name == 'Test E2E Ventas')
    check("Status = created", project.status == 'created')
    project_id = str(project.id)
    print(f"  Project ID: {project_id}")

    # ─── 3. Step 1: Subir CSV ────────────────────────────
    print("\n--- Paso 2: Subir CSV ---")
    resp = client.get(f'/proyecto/{project_id}/paso-1/')
    check("Pagina step1 carga", resp.status_code == 200)

    csv_path = os.path.join(os.path.dirname(__file__), 'sample_data', 'sample_sales.csv')
    with open(csv_path, 'rb') as f:
        resp = client.post(
            f'/api/project/{project_id}/upload-file/',
            {'file': f},
        )
    data = resp.json()
    check("Upload exitoso", resp.status_code == 200 and data.get('success'))
    check(f"30 filas detectadas", data.get('rows') == 30, f"got {data.get('rows')}")
    check(f"5 columnas detectadas", len(data.get('columns', [])) == 5, f"got {data.get('columns')}")

    project.refresh_from_db()
    check("Status = data_uploaded", project.status == 'data_uploaded')

    dataset = Dataset.objects.get(project=project)
    check("Dataset creado en BD", dataset is not None)
    check("column_metadata tiene 5 cols", len(dataset.column_metadata) == 5)
    print(f"  Columnas: {list(dataset.column_metadata.keys())}")

    # ─── 4. Step 2: Preview y seleccion de columnas ──────
    print("\n--- Paso 3: Configurar Columnas ---")
    resp = client.get(f'/api/project/{project_id}/preview-data/')
    data = resp.json()
    check("Preview de datos OK", resp.status_code == 200)
    check("Preview tiene columnas", len(data.get('columns', [])) == 5)
    check("Preview tiene filas", len(data.get('rows', [])) > 0)
    check("Todas las cols son numericas",
          all(m['is_numeric'] for m in data['column_metadata'].values()))

    # Guardar columnas: features = publicidad, precio, descuento | target = ventas
    resp = client.post(
        f'/api/project/{project_id}/save-columns/',
        json.dumps({
            'feature_columns': ['publicidad', 'precio', 'descuento'],
            'target_column': 'ventas',
        }),
        content_type='application/json',
    )
    data = resp.json()
    check("Guardar columnas OK", resp.status_code == 200 and data.get('success'))

    dataset.refresh_from_db()
    check("Features guardados", dataset.feature_columns == ['publicidad', 'precio', 'descuento'])
    check("Target guardado", dataset.target_column == 'ventas')

    # ─── 5. Step 3: Hiperparametros ─────────────────────
    print("\n--- Paso 4: Configurar Hiperparametros ---")
    resp = client.get(f'/proyecto/{project_id}/paso-3/')
    check("Pagina step3 carga", resp.status_code == 200)

    resp = client.post(f'/proyecto/{project_id}/paso-3/', {
        'hidden_layer_width': 32,
        'epochs': 1500,
        'learning_rate': 0.001,
        'train_test_split': 0.8,
        'normalize_features': True,
    })
    check("Guardar hiperparametros redirige (302)", resp.status_code == 302)

    hp = HyperParameters.objects.get(project=project)
    check("Hiperparametros en BD", hp is not None)
    check("Epochs = 1500", hp.epochs == 1500)
    check("Hidden = 32", hp.hidden_layer_width == 32)
    check("LR = 0.001", hp.learning_rate == 0.001)

    project.refresh_from_db()
    check("Status = configured", project.status == 'configured')

    # ─── 6. Step 4: Entrenar ─────────────────────────────
    print("\n--- Paso 5: Entrenar Modelo ---")
    resp = client.post(
        f'/api/project/{project_id}/start-training/',
        HTTP_X_CSRFTOKEN='test',
    )
    data = resp.json()
    check("Entrenamiento iniciado", resp.status_code == 200 and data.get('success'))

    # Polling hasta completar (max 30s)
    print("  Esperando entrenamiento", end="", flush=True)
    max_wait = 30
    elapsed = 0
    training_result = None
    while elapsed < max_wait:
        time.sleep(1)
        elapsed += 1
        print(".", end="", flush=True)

        resp = client.get(f'/api/project/{project_id}/training-status/')
        status = resp.json()

        if status.get('is_complete'):
            training_result = status
            break

    print()
    check("Entrenamiento completo", training_result is not None and training_result.get('is_complete'))

    if training_result:
        check("Sin errores", 'error' not in training_result)
        check("Train loss history presente", len(training_result.get('train_loss_history', [])) > 0)
        check("Test loss history presente", len(training_result.get('test_loss_history', [])) > 0)
        check("1500 epochs ejecutadas", len(training_result.get('train_loss_history', [])) == 1500,
              f"got {len(training_result.get('train_loss_history', []))}")

        final_train = training_result.get('final_train_loss')
        final_test = training_result.get('final_test_loss')
        r2 = training_result.get('r2_score')
        train_time = training_result.get('training_time')

        check("Final train loss es numerico", isinstance(final_train, (int, float)))
        check("Final test loss es numerico", isinstance(final_test, (int, float)))
        check("R2 score presente (regresion)", r2 is not None)
        check("Predictions vs actual presente", len(training_result.get('predictions_vs_actual', [])) > 0)

        print(f"  Final Train Loss: {final_train}")
        print(f"  Final Test Loss:  {final_test}")
        print(f"  R2 Score:         {r2}")
        print(f"  Tiempo:           {train_time}s")
        print(f"  Pred vs Actual:   {len(training_result.get('predictions_vs_actual', []))} muestras")

    # Verificar modelo guardado en BD
    project.refresh_from_db()
    check("Status = trained", project.status == 'trained')

    tm = TrainedModel.objects.get(project=project)
    check("TrainedModel en BD", tm is not None)
    check("model_file existe", bool(tm.model_file))
    check("scaler_params guardados", bool(tm.scaler_params))
    check("input_size = 3", tm.input_size == 3, f"got {tm.input_size}")

    model_path = os.path.join('media', str(tm.model_file))
    check("Archivo .pth existe en disco", os.path.exists(model_path), model_path)

    # ─── 7. Step 5: Predicciones ─────────────────────────
    print("\n--- Paso 6: Hacer Predicciones ---")

    # Prediccion 1: valores medios
    resp = client.post(
        f'/api/project/{project_id}/make-prediction/',
        json.dumps({
            'input_values': {
                'publicidad': 7000,
                'precio': 26.99,
                'descuento': 10,
            }
        }),
        content_type='application/json',
    )
    pred1 = resp.json()
    check("Prediccion 1 OK", resp.status_code == 200)
    check("predicted_value presente", 'predicted_value' in pred1)
    print(f"  Input: publicidad=7000, precio=26.99, descuento=10")
    print(f"  Prediccion: {pred1.get('predicted_value')}")

    # Prediccion 2: publicidad alta
    resp = client.post(
        f'/api/project/{project_id}/make-prediction/',
        json.dumps({
            'input_values': {
                'publicidad': 12000,
                'precio': 22.99,
                'descuento': 25,
            }
        }),
        content_type='application/json',
    )
    pred2 = resp.json()
    check("Prediccion 2 OK", resp.status_code == 200)
    print(f"  Input: publicidad=12000, precio=22.99, descuento=25")
    print(f"  Prediccion: {pred2.get('predicted_value')}")

    # Prediccion 3: publicidad baja
    resp = client.post(
        f'/api/project/{project_id}/make-prediction/',
        json.dumps({
            'input_values': {
                'publicidad': 3000,
                'precio': 32.99,
                'descuento': 0,
            }
        }),
        content_type='application/json',
    )
    pred3 = resp.json()
    check("Prediccion 3 OK", resp.status_code == 200)
    print(f"  Input: publicidad=3000, precio=32.99, descuento=0")
    print(f"  Prediccion: {pred3.get('predicted_value')}")

    # Verificar coherencia: mas publicidad + mas descuento → mas ventas
    v1 = pred1.get('predicted_value', 0)
    v2 = pred2.get('predicted_value', 0)
    v3 = pred3.get('predicted_value', 0)
    check("Coherencia: alta pub > media pub", v2 > v1,
          f"{v2} > {v1}")
    check("Coherencia: media pub > baja pub", v1 > v3,
          f"{v1} > {v3}")

    # Verificar PredictionLog
    logs = PredictionLog.objects.filter(project=project)
    check("3 predicciones guardadas en log", logs.count() == 3, f"got {logs.count()}")

    # Verificar pagina step5
    resp = client.get(f'/proyecto/{project_id}/paso-5/')
    check("Pagina step5 (predecir) carga", resp.status_code == 200)

    # ─── 8. Verificar status despues de entrenado ────────
    print("\n--- Paso 7: Verificaciones Finales ---")
    resp = client.get(f'/api/project/{project_id}/training-status/')
    status = resp.json()
    check("Training status retorna datos guardados", status.get('is_complete'))
    check("Status retorna loss history desde BD", len(status.get('train_loss_history', [])) == 1500)

    # Verificar que el dashboard muestra el proyecto entrenado
    resp = client.get('/')
    check("Dashboard muestra proyecto", resp.status_code == 200)
    check("Nombre del proyecto en dashboard", b'Test E2E Ventas' in resp.content)

    # ─── Resumen ─────────────────────────────────────────
    print("\n" + "=" * 60)
    total = PASS + FAIL
    print(f"RESULTADO: {PASS}/{total} tests pasaron")
    if FAIL > 0:
        print(f"           {FAIL} tests fallaron")
    else:
        print("           TODOS LOS TESTS PASARON")
    print("=" * 60)

    return 0 if FAIL == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
