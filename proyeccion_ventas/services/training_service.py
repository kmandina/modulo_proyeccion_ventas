import os
import threading
import torch
from django.conf import settings

from ..nn.trainer import ModelTrainer
from ..services.data_service import prepare_training_data

# Almacen global de trainers activos (por project_id)
_active_trainers = {}
_lock = threading.Lock()


def start_training(project):
    """
    Inicia el entrenamiento en un thread separado.
    Retorna el trainer para polling de status.
    """
    dataset = project.dataset
    hp = project.hyperparameters

    X, y = prepare_training_data(
        dataset.data_json,
        dataset.feature_columns,
        dataset.target_column,
    )

    trainer = ModelTrainer(
        task_type=project.task_type,
        hidden_size=hp.hidden_layer_width,
        epochs=hp.epochs,
        learning_rate=hp.learning_rate,
        split_ratio=hp.train_test_split,
        normalize=hp.normalize_features,
    )

    project_id = str(project.id)

    with _lock:
        _active_trainers[project_id] = trainer

    def _train_and_save():
        try:
            project.status = 'training'
            project.save(update_fields=['status'])

            result = trainer.train(X, y)

            # Guardar modelo en disco
            model_dir = os.path.join(settings.MEDIA_ROOT, 'models')
            os.makedirs(model_dir, exist_ok=True)
            model_path = os.path.join(model_dir, f'{project_id}.pth')
            torch.save(result.model.state_dict(), model_path)

            # Guardar en la BD
            from ..models import TrainedModel
            trained, _ = TrainedModel.objects.update_or_create(
                project=project,
                defaults={
                    'model_file': f'models/{project_id}.pth',
                    'scaler_params': {
                        'feature': result.scaler.get_params(),
                        'target': result.target_scaler.get_params(),
                    },
                    'input_size': result.input_size,
                    'train_loss_history': result.train_loss_history,
                    'test_loss_history': result.test_loss_history,
                    'final_train_loss': result.final_train_loss,
                    'final_test_loss': result.final_test_loss,
                    'r2_score': result.r2,
                    'accuracy': result.accuracy,
                    'predictions_vs_actual': result.predictions_vs_actual,
                    'training_time_seconds': result.training_time,
                }
            )

            project.status = 'trained'
            project.save(update_fields=['status'])

        except Exception as e:
            project.status = 'error'
            project.save(update_fields=['status'])
            raise

    thread = threading.Thread(target=_train_and_save, daemon=True)
    thread.start()

    return trainer


def get_trainer(project_id):
    """Obtiene el trainer activo para un proyecto."""
    with _lock:
        return _active_trainers.get(str(project_id))


def cleanup_trainer(project_id):
    """Limpia el trainer del almacen."""
    with _lock:
        _active_trainers.pop(str(project_id), None)
