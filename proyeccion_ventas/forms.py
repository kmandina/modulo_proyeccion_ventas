from django import forms
from .models import Project, HyperParameters


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['name', 'description', 'task_type']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Proyeccion Ventas Q1 2026',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripcion opcional del proyecto...',
            }),
            'task_type': forms.Select(attrs={'class': 'form-select'}),
        }


class DataUploadForm(forms.Form):
    file = forms.FileField(
        label='Archivo CSV o Excel',
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.csv,.xlsx,.xls',
        }),
    )


class HyperParameterForm(forms.ModelForm):
    class Meta:
        model = HyperParameters
        fields = ['hidden_layer_width', 'epochs', 'learning_rate', 'train_test_split', 'normalize_features']
        widgets = {
            'hidden_layer_width': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 256,
            }),
            'epochs': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 10,
                'max': 10000,
            }),
            'learning_rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.0001',
                'min': '0.0001',
                'max': '1.0',
            }),
            'train_test_split': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.05',
                'min': '0.5',
                'max': '0.95',
            }),
            'normalize_features': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }
