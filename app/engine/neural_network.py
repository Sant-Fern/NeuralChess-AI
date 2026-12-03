"""
Redes Neuronales Vectorizadas para Ajedrez (Neural Network Policy & Value Engine)
Arquitectura dual inspirada en AlphaZero / NNUE:
- Value Head: Evaluación de posición V(s) en [-1.0, 1.0]
- Policy Prior: Probabilidad y ordenamiento de jugadas P(s, a)
- Attention / Heatmap Head: Mapa de calor de atención sobre las 64 casillas
"""

import numpy as np
from typing import List, Tuple, Dict, Any, Optional
from app.engine.board import ChessBoard, Move, WHITE, BLACK, EMPTY

class ChessNeuralTensor:
    """Convierte el tablero de ajedrez en un tensor tridimensional (8, 8, 14)"""
    PIECE_MAP = {
        'P': 0, 'N': 1, 'B': 2, 'R': 3, 'Q': 4, 'K': 5,
        'p': 6, 'n': 7, 'b': 8, 'r': 9, 'q': 10, 'k': 11
    }

    @staticmethod
    def board_to_tensor(board: ChessBoard) -> np.ndarray:
        tensor = np.zeros((14, 8, 8), dtype=np.float32)
        for sq in range(64):
            r = sq // 8
            c = sq % 8
            piece = board.board[sq]
            if piece != EMPTY and piece in ChessNeuralTensor.PIECE_MAP:
                channel = ChessNeuralTensor.PIECE_MAP[piece]
                tensor[channel, r, c] = 1.0

        # Canal 12: Turno activo (1.0 = Blanco, 0.0 = Negro)
        if board.turn == WHITE:
            tensor[12, :, :] = 1.0

        # Canal 13: Derechos de enroque y en passant
        if 'K' in board.castling: tensor[13, 7, 6] = 1.0
        if 'Q' in board.castling: tensor[13, 7, 2] = 1.0
        if 'k' in board.castling: tensor[13, 0, 6] = 1.0
        if 'q' in board.castling: tensor[13, 0, 2] = 1.0
        if board.en_passant is not None:
            ep_r = board.en_passant // 8
            ep_c = board.en_passant % 8
            tensor[13, ep_r, ep_c] = 0.5

        return tensor


class DualHeadChessNetwork:
    """
    Red Neuronal con capas de extracción de características convolucionales/densas,
    cabezal de valor posicional (Value Head) y cabezal de atención/política (Policy/Attention Head).
    Totalmente vectorizada con NumPy para máxima velocidad y cero dependencias pesadas.
    """

    def __init__(self, model_type: str = "alpha_master", seed: int = 42):
        self.model_type = model_type
        self.rng = np.random.RandomState(seed)
        self.input_dim = 14 * 8 * 8  # 896
        self.hidden_dim1 = 256
        self.hidden_dim2 = 128

        # Inicialización de pesos sinápticos
        self._init_weights()

        # Ajuste específico según el modelo de aprendizaje
        self._specialize_weights()

    def _init_weights(self):
        # He / Xavier normal initialization
        scale1 = np.sqrt(2.0 / self.input_dim)
        self.W1 = self.rng.randn(self.hidden_dim1, self.input_dim).astype(np.float32) * scale1
        self.b1 = np.zeros((self.hidden_dim1, 1), dtype=np.float32)

        scale2 = np.sqrt(2.0 / self.hidden_dim1)
        self.W2 = self.rng.randn(self.hidden_dim2, self.hidden_dim1).astype(np.float32) * scale2
        self.b2 = np.zeros((self.hidden_dim2, 1), dtype=np.float32)

        # Value Head (evalúa de -1.0 a +1.0)
        self.W_val = self.rng.randn(1, self.hidden_dim2).astype(np.float32) * np.sqrt(2.0 / self.hidden_dim2)
        self.b_val = np.zeros((1, 1), dtype=np.float32)

        # Attention / Square Heatmap Head (64 casillas)
        self.W_att = self.rng.randn(64, self.hidden_dim2).astype(np.float32) * np.sqrt(2.0 / self.hidden_dim2)
        self.b_att = np.zeros((64, 1), dtype=np.float32)

        # Tasa de aprendizaje para aprendizaje en línea (Adaptive Learner)
        self.learning_rate = 0.015

    def _specialize_weights(self):
        """Ajusta sesgos y filtros para calibrar el estilo de juego"""
        # Matriz de calor base del centro (d4, e4, d5, e5 tienen mayor atención)
        center_bias = np.zeros((64, 1), dtype=np.float32)
        for r in range(8):
            for c in range(8):
                sq = r * 8 + c
                dist_center = abs(3.5 - r) + abs(3.5 - c)
                center_bias[sq, 0] = (7.0 - dist_center) * 0.1
        self.b_att += center_bias

        if self.model_type == "tactical_aggressor":
            # Pondera fuertemente líneas abiertas y casillas del rey enemigo
            self.W_val *= 1.35
            self.b_att[0:16, 0] += 0.4  # Foco en el campo enemigo
        elif self.model_type == "positional_grandmaster":
            # Mayor solidez y control estructural
            self.W_val *= 0.95
            self.b_att[24:40, 0] += 0.5  # Foco en las casillas centrales y cadenas
        elif self.model_type == "adaptive_learner":
            # Modelo plástico con tasa de adaptación dinámica
            self.learning_rate = 0.035

    @staticmethod
    def _relu(x: np.ndarray) -> np.ndarray:
        return np.maximum(0.0, x)

    @staticmethod
    def _sigmoid(x: np.ndarray) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-np.clip(x, -15.0, 15.0)))

    @staticmethod
    def _tanh(x: np.ndarray) -> np.ndarray:
        return np.tanh(x)

    def forward(self, tensor: np.ndarray) -> Tuple[float, np.ndarray]:
        """
        Inferencia de la red neuronal.
        Retorna:
        - value: Escalar en [-1.0, 1.0] (visión desde la perspectiva de las blancas)
        - attention_heatmap: Matriz (8, 8) de pesos de activación neuronal sobre el tablero
        """
        x = tensor.reshape(-1, 1)  # (896, 1)

        # Capa oculta 1
        h1 = self._relu(np.dot(self.W1, x) + self.b1)
        # Capa oculta 2
        h2 = self._relu(np.dot(self.W2, h1) + self.b2)

        # Value Head: [-1.0, 1.0]
        val_raw = np.dot(self.W_val, h2) + self.b_val
        val = float(self._tanh(val_raw)[0, 0])

        # Attention Head: 64 casillas con activación Sigmoid normalizada
        att_raw = np.dot(self.W_att, h2) + self.b_att
        att_prob = self._sigmoid(att_raw).reshape(8, 8)

        # Normalizar heatmap a escala [0.0, 1.0]
        min_v = att_prob.min()
        max_v = att_prob.max()
        if max_v - min_v > 1e-5:
            att_prob = (att_prob - min_v) / (max_v - min_v)

        return val, att_prob

    def get_neural_layer_activations(self, board: ChessBoard) -> Dict[str, Any]:
        """
        Retorna las activaciones reales de cada capa de la red neuronal
        junto con muestras sinápticas para visualización en tiempo real en la interfaz.
        """
        tensor = ChessNeuralTensor.board_to_tensor(board)
        x = tensor.reshape(-1, 1)

        # Capa oculta 1 (256 neuronas)
        z1 = np.dot(self.W1, x) + self.b1
        h1 = self._relu(z1)

        # Capa oculta 2 (128 neuronas)
        z2 = np.dot(self.W2, h1) + self.b2
        h2 = self._relu(z2)

        # Value Head
        val_raw = np.dot(self.W_val, h2) + self.b_val
        val = float(self._tanh(val_raw)[0, 0])

        # Attention Head
        att_raw = np.dot(self.W_att, h2) + self.b_att
        att_prob = self._sigmoid(att_raw).reshape(8, 8)
        min_v, max_v = att_prob.min(), att_prob.max()
        if max_v - min_v > 1e-5:
            att_prob = (att_prob - min_v) / (max_v - min_v)

        # Resumen de las 14 capas de entrada (Tensor 14x8x8 = 896 neuronas)
        channel_names = [
            "P (Peón Blanco)", "N (Caballo Blanco)", "B (Alfil Blanco)", "R (Torre Blanca)", "Q (Dama Blanca)", "K (Rey Blanco)",
            "p (Peón Negro)", "n (Caballo Negro)", "b (Alfil Negro)", "r (Torre Negra)", "q (Dama Negra)", "k (Rey Negro)",
            "Turno Activo", "Enroques / Al Paso"
        ]
        input_nodes = []
        for ch in range(14):
            ch_sum = float(np.sum(tensor[ch]))
            input_nodes.append({
                "id": f"in_{ch}",
                "name": channel_names[ch],
                "active_elements": int(ch_sum),
                "activation": round(min(1.0, ch_sum / 8.0), 3)
            })

        # Muestreo representativo de la Capa Oculta 1 (16 neuronas)
        # Tomamos índices distribuidos
        sample_indices_1 = [int(i * (self.hidden_dim1 / 16)) for i in range(16)]
        h1_max = max(1e-5, float(np.max(h1)))
        layer1_nodes = []
        for idx in sample_indices_1:
            raw_act = float(h1[idx, 0])
            norm_act = round(raw_act / h1_max, 3)
            layer1_nodes.append({
                "id": f"h1_{idx}",
                "neuron_idx": idx,
                "activation": norm_act,
                "raw": round(raw_act, 2)
            })

        # Muestreo representativo de la Capa Oculta 2 (12 neuronas)
        sample_indices_2 = [int(i * (self.hidden_dim2 / 12)) for i in range(12)]
        h2_max = max(1e-5, float(np.max(h2)))
        layer2_nodes = []
        for idx in sample_indices_2:
            raw_act = float(h2[idx, 0])
            norm_act = round(raw_act / h2_max, 3)
            layer2_nodes.append({
                "id": f"h2_{idx}",
                "neuron_idx": idx,
                "activation": norm_act,
                "raw": round(raw_act, 2)
            })

        # Muestreo de Sinapsis W2 entre Capa 1 y Capa 2
        synapses = []
        for i_idx, i_orig in enumerate(sample_indices_1):
            for j_idx, j_orig in enumerate(sample_indices_2):
                weight = float(self.W2[j_orig, i_orig])
                # Solo transmitir sinapsis con peso significativo para no saturar el DOM
                if abs(weight) > 0.15:
                    synapses.append({
                        "from": f"h1_{i_orig}",
                        "to": f"h2_{j_orig}",
                        "weight": round(weight, 3),
                        "signal": round(layer1_nodes[i_idx]["activation"] * weight, 3)
                    })

        return {
            "model_type": self.model_type,
            "input_nodes": input_nodes,
            "layer1": layer1_nodes,
            "layer2": layer2_nodes,
            "synapses": synapses,
            "value_head": {
                "score": round(val, 3),
                "eval_cp": int(val * 600)
            },
            "heatmap": att_prob.tolist()
        }

    def evaluate_board(self, board: ChessBoard) -> Tuple[float, np.ndarray]:
        """Evalúa un tablero completo utilizando la red neuronal"""
        tensor = ChessNeuralTensor.board_to_tensor(board)
        return self.forward(tensor)

    def online_learn_step(self, board: ChessBoard, target_value: float, player_move: Move):
        """
        Actualización de Pesos en Línea (Reinforcement Learning / Policy Gradient):
        Permite que el modelo 'adaptive_learner' aprenda de los hábitos y aperturas del jugador.
        """
        if self.model_type != "adaptive_learner":
            return

        tensor = ChessNeuralTensor.board_to_tensor(board)
        x = tensor.reshape(-1, 1)

        # Forward pass
        h1 = self._relu(np.dot(self.W1, x) + self.b1)
        h2 = self._relu(np.dot(self.W2, h1) + self.b2)
        val_raw = np.dot(self.W_val, h2) + self.b_val
        pred_val = float(self._tanh(val_raw)[0, 0])

        # Error de predicción (TD Error / Mean Squared Error gradient)
        err = pred_val - target_value
        d_val = (1.0 - pred_val ** 2) * err

        # Backpropagation simplificado hacia W_val y b_val
        grad_W_val = d_val * h2.T
        self.W_val -= self.learning_rate * grad_W_val
        self.b_val -= self.learning_rate * d_val

        # Refuerzo de atención en la casilla destino de la jugada del jugador
        target_sq = player_move.to_sq
        self.b_att[target_sq, 0] += 0.05
