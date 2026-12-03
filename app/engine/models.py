"""
Gestor de Modelos de Aprendizaje y Agentes Neuronales Autónomos.
Administra los 4 modelos de redes neuronales y sus configuraciones.
"""

from typing import Dict, Any, List
from app.engine.neural_network import DualHeadChessNetwork
from app.engine.search import ChessSearchEngine
from app.engine.board import ChessBoard, Move

class AIModelManager:
    MODELS_METADATA = {
        "alpha_master": {
            "id": "alpha_master",
            "name": "AlphaMaster (Equilibrado & Profundo)",
            "style": "Inspirado en AlphaZero",
            "description": "Red neuronal dual con evaluación equilibrada, equilibrio armónico entre táctica y estrategia a largo plazo.",
            "search_depth": 3,
            "aggression": 0.5,
            "prophylaxis": 0.8
        },
        "tactical_aggressor": {
            "id": "tactical_aggressor",
            "name": "Phoenix Striker (Táctico & Agresivo)",
            "style": "Ataque Dinámico",
            "description": "Red neuronal hiper-ofensiva entrenada para buscar sacrificios, cazar el rey adversario y abrir columnas rápidamente.",
            "search_depth": 3,
            "aggression": 0.95,
            "prophylaxis": 0.2
        },
        "positional_grandmaster": {
            "id": "positional_grandmaster",
            "name": "Aegis Sentinel (Gran Maestro Posicional)",
            "style": "Profilaxis & Estructura",
            "description": "Red centrada en el dominio de casillas clave, solidez en cadenas de peones y dominación técnica de finales.",
            "search_depth": 4,
            "aggression": 0.3,
            "prophylaxis": 0.95
        },
        "adaptive_learner": {
            "id": "adaptive_learner",
            "name": "Neural Nexus (Aprendizaje Adaptativo en Vivo)",
            "style": "Reinforcement Learning Online",
            "description": "Agente plástico con aprendizaje por refuerzo en línea que ajusta sus pesos neuronales durante la partida para contrarrestar tus patrones.",
            "search_depth": 3,
            "aggression": 0.6,
            "prophylaxis": 0.6
        }
    }

    def __init__(self):
        self.networks: Dict[str, DualHeadChessNetwork] = {
            m_id: DualHeadChessNetwork(model_type=m_id) for m_id in self.MODELS_METADATA
        }
        self.search_engines: Dict[str, ChessSearchEngine] = {
            m_id: ChessSearchEngine(self.networks[m_id]) for m_id in self.MODELS_METADATA
        }
        self.current_model_id = "alpha_master"
        self.active_personality = "analyst"

    def get_available_models(self) -> List[Dict[str, Any]]:
        return list(self.MODELS_METADATA.values())

    def set_model(self, model_id: str) -> bool:
        if model_id in self.MODELS_METADATA:
            self.current_model_id = model_id
            return True
        return False

    def get_current_engine(self) -> ChessSearchEngine:
        return self.search_engines[self.current_model_id]

    def get_current_network(self) -> DualHeadChessNetwork:
        return self.networks[self.current_model_id]

    def trigger_online_learning(self, board: ChessBoard, last_player_move: Move, game_outcome_val: float):
        """Ejecuta actualización de pesos si el modelo activo es adaptive_learner"""
        if self.current_model_id == "adaptive_learner":
            adaptive_net = self.networks["adaptive_learner"]
            adaptive_net.online_learn_step(board, target_value=game_outcome_val, player_move=last_player_move)
