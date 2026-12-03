"""
Servidor Principal FastAPI - NeuralChess AI
Proporciona API REST, WebSockets en tiempo real y sirve la aplicación web interactiva.
Listo para Kubernetes con probes de salud (/health, /api/health).
"""

import os
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.engine.board import ChessBoard, Move, WHITE, BLACK, EMPTY, square_to_str, str_to_square
from app.engine.models import AIModelManager
from app.engine.reactions import ReactionEngine

app = FastAPI(
    title="NeuralChess AI - Autonomous Deep Learning Chess Engine",
    description="Juego de ajedrez inteligente con redes neuronales autónomas, múltiples modelos de aprendizaje y personalidades reactivas.",
    version="1.0.0"
)

# CORS para integración flexible
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Estado global de la partida (soporta múltiples sesiones o modo individual)
class GameSession:
    def __init__(self):
        self.board = ChessBoard()
        self.model_manager = AIModelManager()
        self.active_personality = "analyst"
        self.search_depth = 3
        self.last_eval_cp = 0
        self.player_color = WHITE
        self.ai_color = BLACK

    def reset(self, fen: Optional[str] = None, model_id: str = "alpha_master", personality: str = "analyst", depth: int = 3, player_color: str = WHITE):
        self.board = ChessBoard(fen) if fen else ChessBoard()
        self.model_manager.set_model(model_id)
        self.active_personality = personality
        self.search_depth = depth
        self.player_color = player_color
        self.ai_color = BLACK if player_color == WHITE else WHITE
        self.last_eval_cp = 0

    def get_captured_pieces(self) -> Dict[str, List[str]]:
        initial_counts = {'P': 8, 'N': 2, 'B': 2, 'R': 2, 'Q': 1, 'p': 8, 'n': 2, 'b': 2, 'r': 2, 'q': 1}
        current_counts = {}
        for sq in range(64):
            p = self.board.board[sq]
            if p != EMPTY and p.upper() != 'K':
                current_counts[p] = current_counts.get(p, 0) + 1

        captured_by_white = []
        captured_by_black = []

        # Piezas negras capturadas por las blancas
        for p in ['p', 'n', 'b', 'r', 'q']:
            missing = initial_counts[p] - current_counts.get(p, 0)
            if missing > 0:
                captured_by_white.extend([p] * missing)

        # Piezas blancas capturadas por las negras
        for p in ['P', 'N', 'B', 'R', 'Q']:
            missing = initial_counts[p] - current_counts.get(p, 0)
            if missing > 0:
                captured_by_black.extend([p] * missing)

        return {
            "white": captured_by_white,
            "black": captured_by_black
        }


session = GameSession()

# ----------------- Modelos Pydantic -----------------

class MoveRequest(BaseModel):
    uci: Optional[str] = None
    from_sq: Optional[str] = None
    to_sq: Optional[str] = None
    promotion: Optional[str] = None
    depth: Optional[int] = None
    model_id: Optional[str] = None
    personality: Optional[str] = None

class NewGameRequest(BaseModel):
    fen: Optional[str] = None
    model_id: Optional[str] = "alpha_master"
    personality: Optional[str] = "analyst"
    depth: Optional[int] = 3
    player_color: Optional[str] = "w"

class AIMoveRequest(BaseModel):
    depth: Optional[int] = None
    model_id: Optional[str] = None
    personality: Optional[str] = None

# ----------------- Rutas de Salud para Kubernetes -----------------

@app.get("/health")
@app.get("/api/health")
def health_check():
    """Endpoint de verificación para Kubernetes Liveness/Readiness Probes"""
    return {
        "status": "healthy",
        "service": "neural-chess-ai",
        "models_loaded": len(session.model_manager.networks),
        "active_model": session.model_manager.current_model_id
    }

# ----------------- Rutas de Configuración y Modelos -----------------

@app.get("/api/models")
def get_models():
    """Devuelve los modelos de redes neuronales disponibles con su arquitectura y estilo"""
    return {
        "models": session.model_manager.get_available_models(),
        "active_model": session.model_manager.current_model_id
    }

@app.get("/api/neural_state")
def get_neural_state():
    """Devuelve el estado sináptico y las activaciones en tiempo real de la red neuronal"""
    net = session.model_manager.get_current_network()
    activations = net.get_neural_layer_activations(session.board)
    return activations

@app.get("/api/personalities")
def get_personalities():
    """Devuelve los perfiles de reacción e interactividad del agente"""
    return {
        "personalities": ReactionEngine.get_personalities(),
        "active_personality": session.active_personality
    }

@app.post("/api/new_game")
def new_game(req: NewGameRequest):
    """Inicia una nueva partida con el modelo y personalidad seleccionados"""
    session.reset(
        fen=req.fen,
        model_id=req.model_id or "alpha_master",
        personality=req.personality or "analyst",
        depth=req.depth or 3,
        player_color=req.player_color or WHITE
    )
    is_over, reason = session.board.is_game_over()

    return {
        "status": "ok",
        "fen": session.board.get_fen(),
        "turn": session.board.turn,
        "model": session.model_manager.MODELS_METADATA[session.model_manager.current_model_id],
        "personality": session.active_personality,
        "is_game_over": is_over,
        "game_over_reason": reason,
        "player_color": session.player_color,
        "ai_color": session.ai_color
    }

# ----------------- Jugadas del Agente y del Jugador -----------------

def _build_game_state_response(last_move_san: str = "",
                                ai_move_info: Optional[Dict[str, Any]] = None,
                                commentary: str = "") -> Dict[str, Any]:
    is_over, reason = session.board.is_game_over()
    is_check = session.board.in_check()

    history_moves = [h[7] for h in session.board.history]
    captured = session.get_captured_pieces()

    # Si no hay búsqueda del agente (ej. solo jugada humana), generar mapa de calor actual
    attention_heatmap = []
    score_cp = session.last_eval_cp
    win_prob = round(1.0 / (1.0 + 10 ** (-score_cp / 400.0)), 3)
    candidates = []

    if ai_move_info:
        attention_heatmap = ai_move_info.get("attention_heatmap", [])
        score_cp = ai_move_info.get("score_cp", score_cp)
        win_prob = ai_move_info.get("win_probability", win_prob)
        candidates = ai_move_info.get("candidates", [])

    neural_activations = session.model_manager.get_current_network().get_neural_layer_activations(session.board)

    return {
        "fen": session.board.get_fen(),
        "turn": session.board.turn,
        "last_move_san": last_move_san,
        "is_check": is_check,
        "is_game_over": is_over,
        "game_over_reason": reason,
        "score_cp": score_cp,
        "win_probability": win_prob,
        "ai_reaction": commentary,
        "candidates": candidates,
        "attention_heatmap": attention_heatmap,
        "neural_activations": neural_activations,
        "move_history": history_moves,
        "captured_pieces": captured,
        "ai_move_info": ai_move_info
    }


@app.post("/api/move")
def play_move(req: MoveRequest):
    """
    Procesa el movimiento del usuario, evalúa el estado,
    y ejecuta automáticamente el contra-movimiento del agente neuronal.
    """
    # 1. Determinar movimiento UCI
    uci_str = req.uci
    if not uci_str and req.from_sq and req.to_sq:
        prom = (req.promotion or "").lower()
        uci_str = f"{req.from_sq}{req.to_sq}{prom}"

    if not uci_str:
        raise HTTPException(status_code=400, detail="Debe proporcionar 'uci' o 'from_sq' y 'to_sq'")

    # Configurar modelo o personalidad si vienen en la petición
    if req.model_id:
        session.model_manager.set_model(req.model_id)
    if req.personality:
        session.active_personality = req.personality
    depth = req.depth or session.search_depth

    # 2. Validar y ejecutar movimiento del jugador
    move = session.board.parse_uci(uci_str)
    if not move:
        raise HTTPException(status_code=400, detail=f"Movimiento ilegal: {uci_str}")

    player_san = session.board.push(move)

    # Actualizar modelo adaptativo si corresponde
    session.model_manager.trigger_online_learning(session.board, move, game_outcome_val=0.0)

    is_over, reason = session.board.is_game_over()
    if is_over:
        comment = ReactionEngine.generate_reaction(
            personality=session.active_personality,
            board=session.board,
            last_move_san=player_san,
            score_cp=session.last_eval_cp,
            delta_eval=-500,
            is_check=session.board.in_check(),
            is_game_over=True,
            game_over_reason=reason,
            model_name=session.model_manager.current_model_id
        )
        return _build_game_state_response(last_move_san=player_san, commentary=comment)

    # 3. Respuesta autónoma del Agente Neuronal
    engine = session.model_manager.get_current_engine()
    ai_result = engine.search_best_move(session.board, max_depth=depth)

    if "best_move" in ai_result:
        ai_move = session.board.parse_uci(ai_result["best_move"])
        if ai_move:
            ai_san = session.board.push(ai_move)
            delta_eval = ai_result["score_cp"] - session.last_eval_cp
            session.last_eval_cp = ai_result["score_cp"]

            # Comentario reactivo e inteligente
            comment = ReactionEngine.generate_reaction(
                personality=session.active_personality,
                board=session.board,
                last_move_san=ai_san,
                score_cp=ai_result["score_cp"],
                delta_eval=delta_eval,
                is_check=session.board.in_check(),
                is_game_over=session.board.is_game_over()[0],
                game_over_reason=session.board.is_game_over()[1],
                model_name=session.model_manager.current_model_id
            )

            ai_result["ai_san"] = ai_san
            return _build_game_state_response(
                last_move_san=ai_san,
                ai_move_info=ai_result,
                commentary=comment
            )

    return _build_game_state_response(last_move_san=player_san)


@app.post("/api/ai_move")
def trigger_ai_move(req: AIMoveRequest):
    """Ejecuta una jugada autónoma del agente neuronal (para inicio con negras o modo auto-play)"""
    if req.model_id:
        session.model_manager.set_model(req.model_id)
    if req.personality:
        session.active_personality = req.personality
    depth = req.depth or session.search_depth

    is_over, reason = session.board.is_game_over()
    if is_over:
        return _build_game_state_response(commentary=f"La partida ha concluido: {reason}")

    engine = session.model_manager.get_current_engine()
    ai_result = engine.search_best_move(session.board, max_depth=depth)

    if "best_move" in ai_result:
        ai_move = session.board.parse_uci(ai_result["best_move"])
        if ai_move:
            ai_san = session.board.push(ai_move)
            delta_eval = ai_result["score_cp"] - session.last_eval_cp
            session.last_eval_cp = ai_result["score_cp"]

            comment = ReactionEngine.generate_reaction(
                personality=session.active_personality,
                board=session.board,
                last_move_san=ai_san,
                score_cp=ai_result["score_cp"],
                delta_eval=delta_eval,
                is_check=session.board.in_check(),
                is_game_over=session.board.is_game_over()[0],
                game_over_reason=session.board.is_game_over()[1],
                model_name=session.model_manager.current_model_id
            )
            ai_result["ai_san"] = ai_san
            return _build_game_state_response(
                last_move_san=ai_san,
                ai_move_info=ai_result,
                commentary=comment
            )

    raise HTTPException(status_code=500, detail="El motor no pudo calcular una jugada legal")


@app.post("/api/hint")
def get_hint(depth: int = 3):
    """Pide una recomendación táctica a la Red Neuronal sin mover en el tablero"""
    engine = session.model_manager.get_current_engine()
    hint_result = engine.search_best_move(session.board, max_depth=depth)
    return hint_result


@app.post("/api/undo")
def undo_move():
    """Deshace el último par de jugadas (jugada del agente + jugada del usuario)"""
    # Deshacer 2 jugadas si es posible para mantener el turno del jugador
    if len(session.board.history) >= 2:
        session.board.pop()
        session.board.pop()
    elif len(session.board.history) == 1:
        session.board.pop()

    return _build_game_state_response(commentary="Jugadas deshechas. Tu turno nuevamente.")


# ----------------- WebSockets para Comunicación Interactiva -----------------

@app.websocket("/ws/game")
async def websocket_game_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        await websocket.send_json({
            "type": "connected",
            "message": "Enlace neuronal en tiempo real establecido.",
            "fen": session.board.get_fen()
        })
        while True:
            data = await websocket.receive_json()
            action = data.get("action")

            if action == "ping":
                await websocket.send_json({"type": "pong"})
            elif action == "ai_step":
                # Realiza un paso de auto-play y envía la actualización
                engine = session.model_manager.get_current_engine()
                ai_res = engine.search_best_move(session.board, max_depth=data.get("depth", 2))
                if "best_move" in ai_res:
                    m = session.board.parse_uci(ai_res["best_move"])
                    if m:
                        san = session.board.push(m)
                        ai_res["ai_san"] = san
                        resp = _build_game_state_response(last_move_san=san, ai_move_info=ai_res)
                        resp["type"] = "ai_step_completed"
                        await websocket.send_json(resp)
    except WebSocketDisconnect:
        pass


# ----------------- Servidor de Archivos Estáticos -----------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "static")

if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
def serve_index():
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "NeuralChess AI Server Activo. Frontend en /static/index.html"}
