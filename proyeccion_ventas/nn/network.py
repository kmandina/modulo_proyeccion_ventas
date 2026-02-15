import torch
import torch.nn as nn


class DynamicSalesNet(nn.Module):
    """
    Red neuronal dinamica para proyeccion de ventas.
    Arquitectura: Input(n) -> Linear -> ReLU -> Dropout(0.1) -> Linear -> Output(1)
    Soporta regresion y clasificacion binaria.
    """

    def __init__(self, input_size, hidden_size=10, task_type='regression'):
        super().__init__()
        self.task_type = task_type
        self.input_size = input_size
        self.hidden_size = hidden_size

        self.layer1 = nn.Linear(input_size, hidden_size)
        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(0.1)
        self.layer2 = nn.Linear(hidden_size, 1)

        self._init_weights()

    def _init_weights(self):
        nn.init.xavier_uniform_(self.layer1.weight)
        nn.init.zeros_(self.layer1.bias)
        nn.init.xavier_uniform_(self.layer2.weight)
        nn.init.zeros_(self.layer2.bias)

    def forward(self, x):
        x = self.layer1(x)
        x = self.relu(x)
        x = self.dropout(x)
        x = self.layer2(x)
        return x
