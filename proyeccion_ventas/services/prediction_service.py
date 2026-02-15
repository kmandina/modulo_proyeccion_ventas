import os
import numpy as np
import torch
from django.conf import settings

from ..nn.network import DynamicSalesNet
from ..nn.preprocessing import FeatureScaler


def make_prediction(project, input_values):
    """
    Carga el modelo entrenado y hace una prediccion.
    input_values: dict {feature_name: value}
    Retorna dict con prediccion.
    """
    trained_model = project.trained_model
    dataset = project.dataset

    # Ordenar valores segun feature_columns
    feature_columns = dataset.feature_columns
    X = np.array([[float(input_values[col]) for col in feature_columns]], dtype=np.float64)

    # Reconstruir scalers
    scaler_params = trained_model.scaler_params
    feature_scaler = FeatureScaler.from_params(scaler_params['feature'])
    target_scaler = FeatureScaler.from_params(scaler_params['target'])

    hp = project.hyperparameters
    if hp.normalize_features:
        X = feature_scaler.transform(X)

    # Reconstruir modelo
    model = DynamicSalesNet(
        input_size=trained_model.input_size,
        hidden_size=hp.hidden_layer_width,
        task_type=project.task_type,
    )

    model_path = os.path.join(settings.MEDIA_ROOT, str(trained_model.model_file))
    model.load_state_dict(torch.load(model_path, weights_only=True))
    model.eval()

    # Prediccion
    X_tensor = torch.FloatTensor(X)
    with torch.no_grad():
        output = model(X_tensor)

    result = {'input': input_values}

    if project.task_type == 'classification':
        prob = torch.sigmoid(output).item()
        label = 'Positivo' if prob > 0.5 else 'Negativo'
        result['predicted_value'] = round(prob, 4)
        result['predicted_label'] = label
    else:
        # Denormalizar la prediccion
        value = output.item()
        if hp.normalize_features:
            value = value * target_scaler.stds[0] + target_scaler.means[0]
        result['predicted_value'] = round(value, 4)
        result['predicted_label'] = ''

    return result
