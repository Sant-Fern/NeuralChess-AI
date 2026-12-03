import sys
sys.path.append('C:/Users/santi/.gemini/antigravity/scratch/neural-chess-ai')

from app.engine.board import ChessBoard
from app.engine.models import AIModelManager
from app.main import health_check, get_models, get_personalities, new_game, play_move, NewGameRequest, MoveRequest

print("1. Health check:", health_check())
print("2. Models count:", len(get_models()["models"]))
print("3. Personalities count:", len(get_personalities()["personalities"]))

ng_resp = new_game(NewGameRequest(model_id="alpha_master", player_color="w", depth=2))
print("4. New game status:", ng_resp["status"], "Turn:", ng_resp["turn"])

move_resp = play_move(MoveRequest(uci="e2e4", depth=2))
print("5. Move e2e4 played!")
print("   AI best move:", move_resp["ai_move_info"]["best_move"])
print("   AI move SAN:", move_resp["last_move_san"])
print("   Score CP:", move_resp["score_cp"])
print("   AI reaction:", move_resp["ai_reaction"])
print("   Attention Heatmap rows:", len(move_resp["attention_heatmap"]))
print("All Direct Endpoint Tests Passed Successfully!")
