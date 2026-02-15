import numpy as np


class FeatureScaler:
    """StandardScaler (z-score normalization) para features."""

    def __init__(self):
        self.means = None
        self.stds = None
        self.is_fitted = False

    def fit(self, X):
        """Calcula media y desviacion estandar de cada feature."""
        X = np.array(X, dtype=np.float64)
        self.means = X.mean(axis=0)
        self.stds = X.std(axis=0)
        # Evitar division por zero
        self.stds[self.stds == 0] = 1.0
        self.is_fitted = True
        return self

    def transform(self, X):
        """Aplica z-score normalization."""
        if not self.is_fitted:
            raise RuntimeError("FeatureScaler no ha sido ajustado. Llama fit() primero.")
        X = np.array(X, dtype=np.float64)
        return (X - self.means) / self.stds

    def fit_transform(self, X):
        """Fit y transform en un solo paso."""
        self.fit(X)
        return self.transform(X)

    def get_params(self):
        """Retorna parametros para serializar."""
        return {
            'means': self.means.tolist() if self.means is not None else [],
            'stds': self.stds.tolist() if self.stds is not None else [],
        }

    @classmethod
    def from_params(cls, params):
        """Reconstruye scaler desde parametros serializados."""
        scaler = cls()
        scaler.means = np.array(params['means'], dtype=np.float64)
        scaler.stds = np.array(params['stds'], dtype=np.float64)
        scaler.is_fitted = True
        return scaler
