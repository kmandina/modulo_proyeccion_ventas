import uuid
from django.db import models


class Project(models.Model):
    TASK_CHOICES = [
        ('regression', 'Regresion'),
        ('classification', 'Clasificacion Binaria'),
    ]
    STATUS_CHOICES = [
        ('created', 'Creado'),
        ('data_uploaded', 'Datos Subidos'),
        ('configured', 'Configurado'),
        ('training', 'Entrenando'),
        ('trained', 'Entrenado'),
        ('error', 'Error'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField('Nombre del proyecto', max_length=200)
    description = models.TextField('Descripcion', blank=True)
    task_type = models.CharField('Tipo de tarea', max_length=20, choices=TASK_CHOICES, default='regression')
    status = models.CharField('Estado', max_length=20, choices=STATUS_CHOICES, default='created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Proyecto'
        verbose_name_plural = 'Proyectos'

    def __str__(self):
        return self.name


class Dataset(models.Model):
    SOURCE_CHOICES = [
        ('file', 'Archivo CSV/Excel'),
        ('manual', 'Entrada Manual'),
    ]

    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name='dataset')
    file = models.FileField('Archivo', upload_to='datasets/', blank=True, null=True)
    source_type = models.CharField('Origen', max_length=10, choices=SOURCE_CHOICES, default='file')
    column_metadata = models.JSONField('Metadata de columnas', default=dict, blank=True)
    feature_columns = models.JSONField('Columnas de features', default=list, blank=True)
    target_column = models.CharField('Columna target', max_length=200, blank=True)
    data_json = models.JSONField('Datos', default=list, blank=True)
    rows_count = models.IntegerField('Filas', default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Dataset'
        verbose_name_plural = 'Datasets'

    def __str__(self):
        return f"Dataset de {self.project.name}"


class HyperParameters(models.Model):
    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name='hyperparameters')
    hidden_layer_width = models.IntegerField('Neuronas capa oculta', default=10)
    epochs = models.IntegerField('Epochs', default=300)
    learning_rate = models.FloatField('Learning rate', default=0.001)
    train_test_split = models.FloatField('Train/test split', default=0.8)
    normalize_features = models.BooleanField('Normalizar features', default=True)

    class Meta:
        verbose_name = 'Hiperparametros'
        verbose_name_plural = 'Hiperparametros'

    def __str__(self):
        return f"Hiperparametros de {self.project.name}"


class TrainedModel(models.Model):
    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name='trained_model')
    model_file = models.FileField('Archivo del modelo', upload_to='models/', blank=True)
    scaler_params = models.JSONField('Parametros del scaler', default=dict, blank=True)
    input_size = models.IntegerField('Tamano de entrada', default=0)
    train_loss_history = models.JSONField('Historial loss entrenamiento', default=list, blank=True)
    test_loss_history = models.JSONField('Historial loss prueba', default=list, blank=True)
    final_train_loss = models.FloatField('Loss final entrenamiento', null=True, blank=True)
    final_test_loss = models.FloatField('Loss final prueba', null=True, blank=True)
    accuracy = models.FloatField('Accuracy (clasificacion)', null=True, blank=True)
    r2_score = models.FloatField('R2 Score (regresion)', null=True, blank=True)
    predictions_vs_actual = models.JSONField('Predicciones vs actual', default=list, blank=True)
    training_time_seconds = models.FloatField('Tiempo de entrenamiento (s)', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Modelo Entrenado'
        verbose_name_plural = 'Modelos Entrenados'

    def __str__(self):
        return f"Modelo de {self.project.name}"


class PredictionLog(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='predictions')
    input_data = models.JSONField('Datos de entrada')
    predicted_value = models.FloatField('Valor predicho', null=True, blank=True)
    predicted_label = models.CharField('Etiqueta predicha', max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Prediccion'
        verbose_name_plural = 'Predicciones'

    def __str__(self):
        return f"Prediccion #{self.pk} - {self.project.name}"
