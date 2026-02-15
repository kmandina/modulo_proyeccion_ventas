import pandas as pd
import numpy as np
import io
import json


def parse_uploaded_file(uploaded_file):
    """Parsea un archivo CSV o Excel subido y retorna DataFrame."""
    filename = uploaded_file.name.lower()
    if filename.endswith('.csv'):
        df = pd.read_csv(uploaded_file)
    elif filename.endswith(('.xlsx', '.xls')):
        df = pd.read_excel(uploaded_file)
    else:
        raise ValueError("Formato no soportado. Usa CSV o Excel (.xlsx/.xls)")
    return df


def detect_columns(df):
    """
    Detecta metadata de columnas: nombre, tipo, valores unicos, etc.
    Retorna dict con info de cada columna.
    """
    metadata = {}
    for col in df.columns:
        dtype = str(df[col].dtype)
        is_numeric = np.issubdtype(df[col].dtype, np.number)
        metadata[col] = {
            'name': col,
            'dtype': dtype,
            'is_numeric': is_numeric,
            'null_count': int(df[col].isnull().sum()),
            'unique_count': int(df[col].nunique()),
            'sample_values': df[col].dropna().head(5).tolist(),
        }
    return metadata


def dataframe_to_json(df):
    """Convierte DataFrame a lista de dicts (JSON serializable)."""
    df_clean = df.where(pd.notnull(df), None)
    return json.loads(df_clean.to_json(orient='records'))


def get_preview(data_json, max_rows=10):
    """Retorna preview de los datos (primeras N filas)."""
    data = data_json[:max_rows]
    columns = list(data[0].keys()) if data else []
    return {'columns': columns, 'rows': data, 'total_rows': len(data_json)}


def prepare_training_data(data_json, feature_columns, target_column):
    """
    Prepara datos para entrenamiento: extrae features y target como arrays numericos.
    Descarta filas con valores faltantes.
    """
    df = pd.DataFrame(data_json)

    # Seleccionar columnas
    cols = feature_columns + [target_column]
    df = df[cols].dropna()

    # Convertir a numerico
    for col in cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    df = df.dropna()

    X = df[feature_columns].values.astype(np.float64)
    y = df[target_column].values.astype(np.float64)

    return X, y
