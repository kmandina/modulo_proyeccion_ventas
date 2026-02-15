from django.contrib import admin
from .models import Project, Dataset, HyperParameters, TrainedModel, PredictionLog


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'task_type', 'status', 'created_at']
    list_filter = ['task_type', 'status']
    search_fields = ['name']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ['project', 'source_type', 'rows_count', 'target_column', 'created_at']
    list_filter = ['source_type']


@admin.register(HyperParameters)
class HyperParametersAdmin(admin.ModelAdmin):
    list_display = ['project', 'hidden_layer_width', 'epochs', 'learning_rate', 'train_test_split']


@admin.register(TrainedModel)
class TrainedModelAdmin(admin.ModelAdmin):
    list_display = ['project', 'final_train_loss', 'final_test_loss', 'r2_score', 'accuracy', 'training_time_seconds']


@admin.register(PredictionLog)
class PredictionLogAdmin(admin.ModelAdmin):
    list_display = ['project', 'predicted_value', 'predicted_label', 'created_at']
    list_filter = ['project']
