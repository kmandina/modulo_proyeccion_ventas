from django.urls import path
from . import views

app_name = 'proyeccion_ventas'

urlpatterns = [
    # Pages
    path('', views.dashboard, name='dashboard'),
    path('proyecto/crear/', views.create_project, name='create_project'),
    path('proyecto/<uuid:project_id>/eliminar/', views.delete_project, name='delete_project'),
    path('proyecto/<uuid:project_id>/paso-1/', views.step1_upload, name='step1_upload'),
    path('proyecto/<uuid:project_id>/paso-2/', views.step2_configure, name='step2_configure'),
    path('proyecto/<uuid:project_id>/paso-3/', views.step3_hyperparams, name='step3_hyperparams'),
    path('proyecto/<uuid:project_id>/paso-4/', views.step4_training, name='step4_training'),
    path('proyecto/<uuid:project_id>/paso-5/', views.step5_predict, name='step5_predict'),

    # API endpoints
    path('api/project/<uuid:project_id>/upload-file/', views.api_upload_file, name='api_upload_file'),
    path('api/project/<uuid:project_id>/upload-manual/', views.api_upload_manual, name='api_upload_manual'),
    path('api/project/<uuid:project_id>/preview-data/', views.api_preview_data, name='api_preview_data'),
    path('api/project/<uuid:project_id>/save-columns/', views.api_save_columns, name='api_save_columns'),
    path('api/project/<uuid:project_id>/start-training/', views.api_start_training, name='api_start_training'),
    path('api/project/<uuid:project_id>/training-status/', views.api_training_status, name='api_training_status'),
    path('api/project/<uuid:project_id>/make-prediction/', views.api_make_prediction, name='api_make_prediction'),
]
