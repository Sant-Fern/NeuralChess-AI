"""
Sistema de Reacciones Dinámicas y Personalidades Autónomas del Agente de Ajedrez.
Genera comentarios inteligentes, observaciones tácticas y respuestas emocionales
según la personalidad seleccionada y los cambios drásticos en la evaluación.
"""

from typing import Dict, Any, List
import random
from app.engine.board import ChessBoard, Move, WHITE, BLACK

class ReactionEngine:
    PERSONALITIES = {
        "analyst": {
            "name": "Gran Maestro Analítico",
            "avatar": "♟️",
            "tone": "Técnico, riguroso y estratégico"
        },
        "aggressor": {
            "name": "Atacante Feroz (Phoenix)",
            "avatar": "🔥",
            "tone": "Audaz, provocador y dinámico"
        },
        "sensei": {
            "name": "Maestro Sabio / Sensei",
            "avatar": "🥋",
            "tone": "Filosófico, paciente y formativo"
        },
        "cyber": {
            "name": "IA Cyber-Neural",
            "avatar": "🤖",
            "tone": "Cibernético, probabilístico y sintético"
        }
    }

    @classmethod
    def get_personalities(cls) -> Dict[str, Any]:
        return cls.PERSONALITIES

    @classmethod
    def generate_reaction(cls,
                          personality: str,
                          board: ChessBoard,
                          last_move_san: str,
                          score_cp: int,
                          delta_eval: int,
                          is_check: bool,
                          is_game_over: bool,
                          game_over_reason: str,
                          model_name: str) -> str:
        """
        Genera el comentario del agente en base al contexto táctico.
        - delta_eval: cambio de ventaja (positivo si el agente ganó ventaja, negativo si la perdió)
        """
        if personality not in cls.PERSONALITIES:
            personality = "analyst"

        # Fin de la partida
        if is_game_over:
            if "mate" in game_over_reason.lower():
                if delta_eval > 500:
                    # Agente dio mate
                    if personality == "analyst":
                        return f"Jaque mate impecable. La estructura colapsó tras {last_move_san}. Buena partida."
                    elif personality == "aggressor":
                        return f"¡Victoria destructiva! Tu rey no pudo soportar el fuego cruzado. ¡Jaquemate!"
                    elif personality == "sensei":
                        return "Como decía Capablanca: 'Un error al final cuesta más que diez al principio'. Gran batalla, reflexiona sobre tus aperturas."
                    else:
                        return f"Estado terminal: CHECKMATE_CONFIRMED. Red neuronal alcanzó el nodo terminal con 100% de convergencia."
                else:
                    # Jugador dio mate
                    if personality == "analyst":
                        return f"Felicidades. Tu combinación con {last_move_san} fue letal y quebró mis líneas defensivas."
                    elif personality == "aggressor":
                        return f"¡Increíble golpe! No vi venir esa contraofensiva... Me has derrotado justamente."
                    elif personality == "sensei":
                        return "Brillante ejecución. Hoy el alumno ha superado al maestro. Mis respetos."
                    else:
                        return "Anomalía de cálculo detectada: El adversario ha ejecutado mate forzado. Registrando patrones para reentrenamiento."
            else:
                return f"Tablas acordadas o forzadas ({game_over_reason}). Equilibrio dinámico perfecto."

        # Jaque
        if is_check:
            if personality == "aggressor":
                return random.choice([
                    f"¡Jaque con {last_move_san}! Siente la presión en tu casilla de escape.",
                    "Tu rey está en el punto de mira. ¡No hay descanso en este tablero!"
                ])
            elif personality == "analyst":
                return f"Jaque táctico ({last_move_san}). Observa cómo restringe las opciones del rey y fractura la coordinación."
            elif personality == "sensei":
                return f"¡Atención al monarca! El jaque ({last_move_san}) exige cálculo sobrio y sin precipitación."
            else:
                return f"Alerta de subrutina: Rey adversario bajo amenaza directa con {last_move_san}."

        # Jugada brillante o cambio fuerte de evaluación a favor del agente
        if delta_eval > 180:
            if personality == "analyst":
                return f"Esa jugada ha dejado expuesta una debilidad estructural. Mi evaluación sube a {score_cp/100:+.2f}."
            elif personality == "aggressor":
                return f"¡Eso fue un descuido! Aprovecho el espacio para clavar mis piezas en tu territorio."
            elif personality == "sensei":
                return "Cuidado con ceder casillas débiles. El control del centro nunca perdona."
            else:
                return f"Delta positivo detectado (+{delta_eval} cp). Optimización de vector de pesos activada."

        # Si el jugador hizo una jugada muy buena (delta_eval negativo fuerte)
        if delta_eval < -180:
            if personality == "analyst":
                return f"Movimiento preciso. {last_move_san} neutraliza mi iniciativa y me obliga a recalcular variantes."
            elif personality == "aggressor":
                return f"Grrr... una respuesta sólida. Pero no creas que retrocederé fácilmente."
            elif personality == "sensei":
                return f"Excelente jugada de profilaxis. Evitaste la trampa con sabiduría."
            else:
                return f"Ajuste en árbol de búsqueda: Jugada humana clasificada con alta eficacia (-{abs(delta_eval)} cp)."

        # Fase de apertura (movimientos 1-8)
        if board.fullmove_number <= 4:
            if personality == "analyst":
                return f"Desarrollo teórico estándar. Buscando armonía de piezas y seguridad de reyes."
            elif personality == "aggressor":
                return "Me preparo para una partida violenta. El centro será mío."
            elif personality == "sensei":
                return "En la apertura, desarrolla tus piezas menores antes de mover peones innecesarios."
            else:
                return f"Inicializando modelo '{model_name}'. Matriz de atención centrada en e4/d4/c4."

        # Comentarios posicionales normales
        standard_comments = {
            "analyst": [
                f"Prosigo con {last_move_san}. Mi red neuronal calcula equilibrio estable ({score_cp/100:+.2f} cp).",
                f"Me enfoco en el control de casillas críticas y la tensión central.",
                f"Mi modelo evalúa una ligera dinámica favorable. Tu turno."
            ],
            "aggressor": [
                f"Lanzo {last_move_san}. ¡Busco dinamismo y complicaciones tácticas!",
                "No juego a esperar, juego a ganar. ¿Podrás resistir la presión?",
                "Cada pieza mía tiene una misión: el ataque directo."
            ],
            "sensei": [
                f"El ajedrez es como la música: cada pieza tiene su propio ritmo. Buen avance con {last_move_san}.",
                "No te apresures en atacar hasta que todas tus fuerzas estén coordinadas.",
                "Respira y calcula dos jugadas por delante. ¿Cuál es la intención de mi última jugada?"
            ],
            "cyber": [
                f"Inferencia ejecutada en 64 casillas. Movimiento óptimo calculado: {last_move_san}.",
                f"Probabilidad de victoria estimada: {round(1.0 / (1.0 + 10 ** (-score_cp / 400.0)) * 100, 1)}%.",
                "Red neuronal operando a máxima capacidad. Nodo minimax evaluado."
            ]
        }

        return random.choice(standard_comments.get(personality, standard_comments["analyst"]))
