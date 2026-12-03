"""
Motor de Búsqueda Inteligente: Alpha-Beta Minimax + Búsqueda de Reposo (Quiescence)
+ Ponderación Neuronal + Ordenamiento de Jugadas (MVV-LVA y Atención de Red).
"""

from typing import List, Tuple, Dict, Any, Optional
import time
import numpy as np
from app.engine.board import ChessBoard, Move, WHITE, BLACK, EMPTY, PIECE_VALUES, square_to_str
from app.engine.neural_network import DualHeadChessNetwork

# Tablas de Valor Posicional (Piece-Square Tables)
PST_PAWN_WHITE = [
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0
]

PST_KNIGHT_WHITE = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]

PST_BISHOP_WHITE = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]

PST_ROOK_WHITE = [
      0,  0,  0,  0,  0,  0,  0,  0,
      5, 10, 10, 10, 10, 10, 10,  5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
      0,  0,  0,  5,  5,  0,  0,  0
]

PST_QUEEN_WHITE = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
     -5,  0,  5,  5,  5,  5,  0, -5,
      0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20
]

PST_KING_MID_WHITE = [
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
     20, 20,  0,  0,  0,  0, 20, 20,
     20, 30, 10,  0,  0, 10, 30, 20
]


class ChessSearchEngine:
    def __init__(self, neural_net: DualHeadChessNetwork):
        self.net = neural_net
        self.nodes_count = 0
        self.transposition_table: Dict[str, Tuple[int, int, Optional[Move]]] = {} # key -> (depth, score, best_move)

    def evaluate_static(self, board: ChessBoard) -> int:
        """
        Evaluación híbrida: combina balance de piezas, control territorial (PST)
        y la inferencia de la Red Neuronal (Value Head).
        Retorna puntuación en centipeones relativa al jugador con turno activo.
        """
        material_score = 0
        pst_score = 0

        for sq in range(64):
            piece = board.board[sq]
            if piece == EMPTY:
                continue

            val = PIECE_VALUES[piece]
            material_score += val

            p_upper = piece.upper()
            # Invertir índice de fila para piezas negras
            pst_idx = sq if piece.isupper() else (7 - (sq // 8)) * 8 + (sq % 8)

            table_val = 0
            if p_upper == 'P': table_val = PST_PAWN_WHITE[pst_idx]
            elif p_upper == 'N': table_val = PST_KNIGHT_WHITE[pst_idx]
            elif p_upper == 'B': table_val = PST_BISHOP_WHITE[pst_idx]
            elif p_upper == 'R': table_val = PST_ROOK_WHITE[pst_idx]
            elif p_upper == 'Q': table_val = PST_QUEEN_WHITE[pst_idx]
            elif p_upper == 'K': table_val = PST_KING_MID_WHITE[pst_idx]

            pst_score += table_val if piece.isupper() else -table_val

        # Red Neuronal Value Head (-1.0 a 1.0 -> escalado a -800 a +800 centipeones)
        nn_val, _ = self.net.evaluate_board(board)
        nn_score = int(nn_val * 600)

        total_white = material_score + pst_score + nn_score
        return total_white if board.turn == WHITE else -total_white

    def score_move(self, board: ChessBoard, move: Move) -> int:
        """Ordenamiento heurístico de jugadas (MVV-LVA y ataques prioritarios)"""
        score = 0
        moving_piece = board.board[move.from_sq]
        target_piece = board.board[move.to_sq]

        # Capturas ordenadas por valor de la víctima menos valor del atacante
        if target_piece != EMPTY:
            victim_val = abs(PIECE_VALUES[target_piece])
            attacker_val = abs(PIECE_VALUES[moving_piece])
            score += 10000 + (victim_val - attacker_val // 10)

        # Captura al paso
        if moving_piece.upper() == 'P' and move.to_sq == board.en_passant:
            score += 10000 + 100

        # Promoción de peón
        if move.promotion:
            score += 9000

        # Control del centro (e4, d4, e5, d5)
        if move.to_sq in [27, 28, 35, 36]:
            score += 40

        return score

    def quiescence_search(self, board: ChessBoard, alpha: int, beta: int, max_q_depth: int = 3) -> int:
        """Búsqueda de reposo para estabilizar posiciones tácticas dinámicas"""
        self.nodes_count += 1
        stand_pat = self.evaluate_static(board)

        if stand_pat >= beta or max_q_depth <= 0:
            return beta
        if alpha < stand_pat:
            alpha = stand_pat

        # Solo generar jugadas de captura
        all_moves = board.generate_legal_moves()
        capture_moves = [m for m in all_moves if board.board[m.to_sq] != EMPTY or m.promotion or m.to_sq == board.en_passant]
        capture_moves.sort(key=lambda m: self.score_move(board, m), reverse=True)

        for move in capture_moves:
            board.push(move)
            score = -self.quiescence_search(board, -beta, -alpha, max_q_depth - 1)
            board.pop()

            if score >= beta:
                return beta
            if score > alpha:
                alpha = score

        return alpha

    def alpha_beta(self, board: ChessBoard, depth: int, alpha: int, beta: int) -> Tuple[int, Optional[Move]]:
        """Búsqueda Minimax Alpha-Beta principal"""
        self.nodes_count += 1

        is_over, _ = board.is_game_over()
        if is_over:
            if board.in_check():
                return -30000 + (10 - depth), None  # Prefiere mates más rápidos
            return 0, None  # Tablas

        if depth <= 0:
            return self.quiescence_search(board, alpha, beta), None

        legal_moves = board.generate_legal_moves()
        if not legal_moves:
            if board.in_check():
                return -30000 + (10 - depth), None
            return 0, None

        # Ordenar movimientos para maximizar podas beta
        legal_moves.sort(key=lambda m: self.score_move(board, m), reverse=True)

        best_move = legal_moves[0]
        best_score = -999999

        for move in legal_moves:
            board.push(move)
            score, _ = self.alpha_beta(board, depth - 1, -beta, -alpha)
            score = -score
            board.pop()

            if score > best_score:
                best_score = score
                best_move = move

            if best_score > alpha:
                alpha = best_score

            if alpha >= beta:
                break  # Poda Beta

        return best_score, best_move

    def search_best_move(self, board: ChessBoard, max_depth: int = 3, time_limit: float = 2.5) -> Dict[str, Any]:
        """
        Ejecuta la búsqueda completa para encontrar la mejor jugada,
        calcula la distribución de probabilidad de la política y el mapa de calor de atención.
        """
        start_time = time.time()
        self.nodes_count = 0

        legal_moves = board.generate_legal_moves()
        if not legal_moves:
            return {"game_over": True, "message": "No hay movimientos legales disponibles"}

        # Evaluación directa de la red neuronal sobre el estado actual
        nn_raw_val, attention_matrix = self.net.evaluate_board(board)

        # Evaluar cada jugada candidata en la raíz
        candidate_moves_info = []
        best_move = legal_moves[0]
        best_score = -999999

        # Orden previo
        legal_moves.sort(key=lambda m: self.score_move(board, m), reverse=True)

        alpha = -999999
        beta = 999999

        for move in legal_moves:
            board.push(move)
            score, _ = self.alpha_beta(board, max_depth - 1, -beta, -alpha)
            score = -score
            board.pop()

            candidate_moves_info.append({
                "uci": move.uci,
                "san": board._generate_san(move),
                "from": square_to_str(move.from_sq),
                "to": square_to_str(move.to_sq),
                "score": score
            })

            if score > best_score:
                best_score = score
                best_move = move
                alpha = max(alpha, best_score)

            if time.time() - start_time > time_limit:
                break

        elapsed = time.time() - start_time

        # Calcular softmax sobre las puntuaciones de las mejores jugadas para política
        scores_arr = np.array([c["score"] for c in candidate_moves_info], dtype=np.float64)
        # Escalar para estabilidad numérica
        exp_scores = np.exp(np.clip((scores_arr - np.max(scores_arr)) / 120.0, -20.0, 0.0))
        probs = exp_scores / np.sum(exp_scores)

        for idx, c in enumerate(candidate_moves_info):
            c["probability"] = round(float(probs[idx]), 3)

        # Ordenar candidatos por puntuación descendente
        candidate_moves_info.sort(key=lambda x: x["score"], reverse=True)

        # Puntuación normalizada en centipeones y probabilidad de victoria estimada
        # Si el turno es blanco, la puntuación es directa; si es negro, es invertida
        eval_cp = best_score if board.turn == WHITE else -best_score
        win_probability = round(1.0 / (1.0 + 10 ** (-eval_cp / 400.0)), 3)

        return {
            "best_move": best_move.uci,
            "best_move_san": board._generate_san(best_move),
            "score_cp": eval_cp,
            "win_probability": win_probability,
            "depth": max_depth,
            "nodes_visited": self.nodes_count,
            "time_elapsed": round(elapsed, 3),
            "nps": int(self.nodes_count / max(elapsed, 0.001)),
            "candidates": candidate_moves_info[:5],
            "attention_heatmap": attention_matrix.tolist()
        }
