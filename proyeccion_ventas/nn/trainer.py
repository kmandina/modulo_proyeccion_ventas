import time
import numpy as np
import torch
import torch.nn as nn
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, accuracy_score

from .network import DynamicSalesNet
from .preprocessing import FeatureScaler


class TrainingResult:
    """Resultado del entrenamiento."""

    def __init__(self):
        self.model = None
        self.scaler = None
        self.target_scaler = None
        self.train_loss_history = []
        self.test_loss_history = []
        self.final_train_loss = None
        self.final_test_loss = None
        self.r2 = None
        self.accuracy = None
        self.predictions_vs_actual = []
        self.training_time = 0.0
        self.input_size = 0


class ModelTrainer:
    """Pipeline de entrenamiento para la red neuronal."""

    def __init__(self, task_type='regression', hidden_size=10, epochs=300,
                 learning_rate=0.001, split_ratio=0.8, normalize=True):
        self.task_type = task_type
        self.hidden_size = hidden_size
        self.epochs = epochs
        self.learning_rate = learning_rate
        self.split_ratio = split_ratio
        self.normalize = normalize

        # Estado para polling
        self.current_epoch = 0
        self.is_training = False
        self.is_complete = False
        self.result = TrainingResult()

    def train(self, X, y):
        """Ejecuta el pipeline completo de entrenamiento."""
        self.is_training = True
        self.is_complete = False
        start_time = time.time()

        try:
            X = np.array(X, dtype=np.float64)
            y = np.array(y, dtype=np.float64).reshape(-1, 1)

            # Normalizar features
            scaler = FeatureScaler()
            if self.normalize:
                X = scaler.fit_transform(X)
            else:
                scaler.fit(X)

            # Normalizar target (para regresion)
            target_scaler = FeatureScaler()
            if self.normalize and self.task_type == 'regression':
                y_norm = target_scaler.fit_transform(y)
            else:
                target_scaler.fit(y)
                y_norm = y

            # Train/test split
            X_train, X_test, y_train, y_test = train_test_split(
                X, y_norm, train_size=self.split_ratio, random_state=42
            )

            # Convertir a tensores
            X_train_t = torch.FloatTensor(X_train)
            y_train_t = torch.FloatTensor(y_train)
            X_test_t = torch.FloatTensor(X_test)
            y_test_t = torch.FloatTensor(y_test)

            # Crear modelo
            input_size = X.shape[1]
            model = DynamicSalesNet(input_size, self.hidden_size, self.task_type)

            # Loss y optimizer
            if self.task_type == 'classification':
                criterion = nn.BCEWithLogitsLoss()
            else:
                criterion = nn.MSELoss()

            optimizer = torch.optim.Adam(model.parameters(), lr=self.learning_rate)

            # Entrenamiento
            train_losses = []
            test_losses = []

            model.train()
            for epoch in range(self.epochs):
                self.current_epoch = epoch + 1

                # Forward pass
                optimizer.zero_grad()
                outputs = model(X_train_t)
                loss = criterion(outputs, y_train_t)

                # Backward pass
                loss.backward()
                optimizer.step()

                train_loss = loss.item()
                train_losses.append(round(train_loss, 6))

                # Evaluar en test
                model.eval()
                with torch.no_grad():
                    test_outputs = model(X_test_t)
                    test_loss = criterion(test_outputs, y_test_t).item()
                    test_losses.append(round(test_loss, 6))
                model.train()

            # Evaluacion final
            model.eval()
            with torch.no_grad():
                test_preds_norm = model(X_test_t).numpy()

                # Denormalizar para metricas y visualizacion
                if self.normalize and self.task_type == 'regression':
                    test_preds = test_preds_norm * target_scaler.stds + target_scaler.means
                    y_test_orig = y_test * target_scaler.stds + target_scaler.means
                else:
                    test_preds = test_preds_norm
                    y_test_orig = y_test

                if self.task_type == 'classification':
                    pred_labels = (1 / (1 + np.exp(-test_preds))).flatten() > 0.5
                    acc = accuracy_score(y_test_orig.flatten(), pred_labels.astype(float))
                    self.result.accuracy = round(float(acc), 4)
                else:
                    r2 = r2_score(y_test_orig.flatten(), test_preds.flatten())
                    self.result.r2 = round(float(r2), 4)

                # Predictions vs actual (en escala original)
                preds_list = test_preds.flatten().tolist()
                actual_list = y_test_orig.flatten().tolist()
                self.result.predictions_vs_actual = [
                    {'actual': round(a, 4), 'predicted': round(p, 4)}
                    for a, p in zip(actual_list, preds_list)
                ]

            # Guardar resultados
            self.result.model = model
            self.result.scaler = scaler
            self.result.target_scaler = target_scaler
            self.result.train_loss_history = train_losses
            self.result.test_loss_history = test_losses
            self.result.final_train_loss = round(train_losses[-1], 6)
            self.result.final_test_loss = round(test_losses[-1], 6)
            self.result.training_time = round(time.time() - start_time, 2)
            self.result.input_size = input_size

        except Exception as e:
            self.result.error = str(e)
            raise
        finally:
            self.is_training = False
            self.is_complete = True

        return self.result

    def get_status(self):
        """Retorna el estado actual del entrenamiento para polling."""
        status = {
            'is_training': self.is_training,
            'is_complete': self.is_complete,
            'current_epoch': self.current_epoch,
            'total_epochs': self.epochs,
            'progress': round((self.current_epoch / self.epochs) * 100, 1) if self.epochs > 0 else 0,
        }

        if self.is_complete:
            status['train_loss_history'] = self.result.train_loss_history
            status['test_loss_history'] = self.result.test_loss_history
            status['final_train_loss'] = self.result.final_train_loss
            status['final_test_loss'] = self.result.final_test_loss
            status['r2_score'] = self.result.r2
            status['accuracy'] = self.result.accuracy
            status['predictions_vs_actual'] = self.result.predictions_vs_actual
            status['training_time'] = self.result.training_time

        return status
