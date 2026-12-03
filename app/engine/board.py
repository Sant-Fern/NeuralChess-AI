"""
Motor de Ajedrez Completo y Autónomo (Pure Python Chess Engine)
Soporta FEN, generación de movimientos legales, enroques, al paso,
promociones, detección de jaque, jaque mate, tablas por ahogado y 50 movimientos.
"""

from typing import List, Dict, Tuple, Optional, Set
import copy

# Constantes de piezas
EMPTY = '.'
WHITE = 'w'
BLACK = 'b'

PIECE_NAMES = {
    'P': 'Peón Blanco', 'N': 'Caballo Blanco', 'B': 'Alfil Blanco', 'R': 'Torre Blanca', 'Q': 'Dama Blanca', 'K': 'Rey Blanco',
    'p': 'Peón Negro', 'n': 'Caballo Negro', 'b': 'Alfil Negro', 'r': 'Torre Negra', 'q': 'Dama Negra', 'k': 'Rey Negro'
}

PIECE_VALUES = {
    'P': 100, 'N': 320, 'B': 330, 'R': 500, 'Q': 900, 'K': 20000,
    'p': -100, 'n': -320, 'b': -330, 'r': -500, 'q': -900, 'k': -20000,
    '.': 0
}

class Move:
    def __init__(self, from_sq: int, to_sq: int, promotion: Optional[str] = None):
        self.from_sq = from_sq
        self.to_sq = to_sq
        self.promotion = promotion

    @property
    def uci(self) -> str:
        f = square_to_str(self.from_sq)
        t = square_to_str(self.to_sq)
        prom = self.promotion.lower() if self.promotion else ""
        return f"{f}{t}{prom}"

    def __eq__(self, other):
        if not isinstance(other, Move):
            return False
        return self.from_sq == other.from_sq and self.to_sq == other.to_sq and self.promotion == other.promotion

    def __hash__(self):
        return hash((self.from_sq, self.to_sq, self.promotion))

    def __repr__(self):
        return self.uci


def square_to_str(sq: int) -> str:
    col = sq % 8
    row = 7 - (sq // 8)
    return f"{chr(ord('a') + col)}{row + 1}"

def str_to_square(s: str) -> int:
    col = ord(s[0].lower()) - ord('a')
    row = int(s[1]) - 1
    return (7 - row) * 8 + col


class ChessBoard:
    INITIAL_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

    def __init__(self, fen: str = INITIAL_FEN):
        self.board: List[str] = [EMPTY] * 64
        self.turn: str = WHITE
        self.castling: Set[str] = set()
        self.en_passant: Optional[int] = None
        self.halfmove_clock: int = 0
        self.fullmove_number: int = 1
        self.history: List[Tuple[List[str], str, Set[str], Optional[int], int, int, Move, str]] = []
        self.position_history: Dict[str, int] = {}
        self.set_fen(fen)

    def set_fen(self, fen: str):
        parts = fen.strip().split()
        board_str = parts[0]
        self.board = [EMPTY] * 64
        row = 0
        col = 0
        for char in board_str:
            if char == '/':
                row += 1
                col = 0
            elif char.isdigit():
                col += int(char)
            else:
                self.board[row * 8 + col] = char
                col += 1

        self.turn = parts[1] if len(parts) > 1 else WHITE
        self.castling = set(parts[2]) if len(parts) > 2 and parts[2] != '-' else set()
        self.en_passant = str_to_square(parts[3]) if len(parts) > 3 and parts[3] != '-' else None
        self.halfmove_clock = int(parts[4]) if len(parts) > 4 else 0
        self.fullmove_number = int(parts[5]) if len(parts) > 5 else 1
        self.history = []
        self.position_history = {self.fen_key(): 1}

    def fen_key(self) -> str:
        """Clave de posición para regla de repetición triple"""
        return f"{''.join(self.board)} {self.turn} {''.join(sorted(self.castling))} {self.en_passant}"

    def get_fen(self) -> str:
        rows = []
        for r in range(8):
            row_str = ""
            empty_count = 0
            for c in range(8):
                piece = self.board[r * 8 + c]
                if piece == EMPTY:
                    empty_count += 1
                else:
                    if empty_count > 0:
                        row_str += str(empty_count)
                        empty_count = 0
                    row_str += piece
            if empty_count > 0:
                row_str += str(empty_count)
            rows.append(row_str)
        b_str = "/".join(rows)
        castling_str = "".join([c for c in ['K', 'Q', 'k', 'q'] if c in self.castling]) or '-'
        ep_str = square_to_str(self.en_passant) if self.en_passant is not None else '-'
        return f"{b_str} {self.turn} {castling_str} {ep_str} {self.halfmove_clock} {self.fullmove_number}"

    def is_color(self, sq: int, color: str) -> bool:
        p = self.board[sq]
        if p == EMPTY:
            return False
        return (color == WHITE and p.isupper()) or (color == BLACK and p.islower())

    def get_king_square(self, color: str) -> int:
        target = 'K' if color == WHITE else 'k'
        for i in range(64):
            if self.board[i] == target:
                return i
        return -1

    def is_square_attacked(self, sq: int, attacker_color: str) -> bool:
        # Ataques de Peón
        if attacker_color == WHITE:
            # Los peones blancos atacan hacia arriba (menor fila)
            row = sq // 8
            col = sq % 8
            for dc in [-1, 1]:
                if 0 <= col + dc < 8 and row < 7:
                    p_sq = (row + 1) * 8 + (col + dc)
                    if self.board[p_sq] == 'P':
                        return True
        else:
            row = sq // 8
            col = sq % 8
            for dc in [-1, 1]:
                if 0 <= col + dc < 8 and row > 0:
                    p_sq = (row - 1) * 8 + (col + dc)
                    if self.board[p_sq] == 'p':
                        return True

        # Ataques de Caballo
        knight = 'N' if attacker_color == WHITE else 'n'
        r, c = sq // 8, sq % 8
        knight_offsets = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
        for dr, dc in knight_offsets:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 8 and 0 <= nc < 8:
                if self.board[nr * 8 + nc] == knight:
                    return True

        # Ataques de Rey
        king = 'K' if attacker_color == WHITE else 'k'
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < 8 and 0 <= nc < 8:
                    if self.board[nr * 8 + nc] == king:
                        return True

        # Ataques de Rayos (Alfil, Torre, Dama)
        bishop = 'B' if attacker_color == WHITE else 'b'
        rook = 'R' if attacker_color == WHITE else 'r'
        queen = 'Q' if attacker_color == WHITE else 'q'

        # Diagonales (Alfil / Dama)
        diag_dirs = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        for dr, dc in diag_dirs:
            cur_r, cur_c = r + dr, c + dc
            while 0 <= cur_r < 8 and 0 <= cur_c < 8:
                target_piece = self.board[cur_r * 8 + cur_c]
                if target_piece != EMPTY:
                    if target_piece == bishop or target_piece == queen:
                        return True
                    break
                cur_r += dr
                cur_c += dc

        # Ortogonales (Torre / Dama)
        ortho_dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        for dr, dc in ortho_dirs:
            cur_r, cur_c = r + dr, c + dc
            while 0 <= cur_r < 8 and 0 <= cur_c < 8:
                target_piece = self.board[cur_r * 8 + cur_c]
                if target_piece != EMPTY:
                    if target_piece == rook or target_piece == queen:
                        return True
                    break
                cur_r += dr
                cur_c += dc

        return False

    def in_check(self, color: Optional[str] = None) -> bool:
        c = color or self.turn
        ksq = self.get_king_square(c)
        if ksq == -1:
            return False
        opponent = BLACK if c == WHITE else WHITE
        return self.is_square_attacked(ksq, opponent)

    def generate_pseudo_legal_moves(self) -> List[Move]:
        moves = []
        color = self.turn
        opponent = BLACK if color == WHITE else WHITE

        for sq in range(64):
            piece = self.board[sq]
            if piece == EMPTY or not self.is_color(sq, color):
                continue

            r, c = sq // 8, sq % 8
            p_type = piece.upper()

            # PEÓN
            if p_type == 'P':
                fwd = -1 if color == WHITE else 1
                start_row = 6 if color == WHITE else 1
                prom_row = 0 if color == WHITE else 7

                # Avance 1 casilla
                nr = r + fwd
                if 0 <= nr < 8 and self.board[nr * 8 + c] == EMPTY:
                    to_sq = nr * 8 + c
                    if nr == prom_row:
                        for prom in ['Q', 'R', 'B', 'N']:
                            moves.append(Move(sq, to_sq, prom if color == WHITE else prom.lower()))
                    else:
                        moves.append(Move(sq, to_sq))

                    # Avance 2 casillas desde fila inicial
                    if r == start_row:
                        nr2 = r + 2 * fwd
                        if self.board[nr2 * 8 + c] == EMPTY:
                            moves.append(Move(sq, nr2 * 8 + c))

                # Capturas diagonales
                for dc in [-1, 1]:
                    nc = c + dc
                    if 0 <= nc < 8 and 0 <= nr < 8:
                        to_sq = nr * 8 + nc
                        target = self.board[to_sq]
                        if target != EMPTY and self.is_color(to_sq, opponent):
                            if nr == prom_row:
                                for prom in ['Q', 'R', 'B', 'N']:
                                    moves.append(Move(sq, to_sq, prom if color == WHITE else prom.lower()))
                            else:
                                moves.append(Move(sq, to_sq))
                        # Al paso
                        elif self.en_passant == to_sq:
                            moves.append(Move(sq, to_sq))

            # CABALLO
            elif p_type == 'N':
                for dr, dc in [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 8 and 0 <= nc < 8:
                        to_sq = nr * 8 + nc
                        if not self.is_color(to_sq, color):
                            moves.append(Move(sq, to_sq))

            # ALFIL
            elif p_type == 'B':
                for dr, dc in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                    nr, nc = r + dr, c + dc
                    while 0 <= nr < 8 and 0 <= nc < 8:
                        to_sq = nr * 8 + nc
                        if self.board[to_sq] == EMPTY:
                            moves.append(Move(sq, to_sq))
                        else:
                            if self.is_color(to_sq, opponent):
                                moves.append(Move(sq, to_sq))
                            break
                        nr += dr
                        nc += dc

            # TORRE
            elif p_type == 'R':
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nr, nc = r + dr, c + dc
                    while 0 <= nr < 8 and 0 <= nc < 8:
                        to_sq = nr * 8 + nc
                        if self.board[to_sq] == EMPTY:
                            moves.append(Move(sq, to_sq))
                        else:
                            if self.is_color(to_sq, opponent):
                                moves.append(Move(sq, to_sq))
                            break
                        nr += dr
                        nc += dc

            # DAMA
            elif p_type == 'Q':
                for dr, dc in [(-1, -1), (-1, 1), (1, -1), (1, 1), (-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nr, nc = r + dr, c + dc
                    while 0 <= nr < 8 and 0 <= nc < 8:
                        to_sq = nr * 8 + nc
                        if self.board[to_sq] == EMPTY:
                            moves.append(Move(sq, to_sq))
                        else:
                            if self.is_color(to_sq, opponent):
                                moves.append(Move(sq, to_sq))
                            break
                        nr += dr
                        nc += dc

            # REY
            elif p_type == 'K':
                for dr in [-1, 0, 1]:
                    for dc in [-1, 0, 1]:
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < 8 and 0 <= nc < 8:
                            to_sq = nr * 8 + nc
                            if not self.is_color(to_sq, color):
                                moves.append(Move(sq, to_sq))

                # Enroques
                if not self.in_check(color):
                    if color == WHITE:
                        # Corto (O-O) e1 (60) -> g1 (62), f1 (61) libre, h1 (63) torre
                        if 'K' in self.castling and self.board[61] == EMPTY and self.board[62] == EMPTY:
                            if not self.is_square_attacked(61, BLACK) and not self.is_square_attacked(62, BLACK):
                                moves.append(Move(60, 62))
                        # Largo (O-O-O) e1 (60) -> c1 (58), d1 (59), b1 (57) libres
                        if 'Q' in self.castling and self.board[59] == EMPTY and self.board[58] == EMPTY and self.board[57] == EMPTY:
                            if not self.is_square_attacked(59, BLACK) and not self.is_square_attacked(58, BLACK):
                                moves.append(Move(60, 58))
                    else:
                        # Negro Corto (O-O) e8 (4) -> g8 (6)
                        if 'k' in self.castling and self.board[5] == EMPTY and self.board[6] == EMPTY:
                            if not self.is_square_attacked(5, WHITE) and not self.is_square_attacked(6, WHITE):
                                moves.append(Move(4, 6))
                        # Negro Largo (O-O-O) e8 (4) -> c8 (2)
                        if 'q' in self.castling and self.board[3] == EMPTY and self.board[2] == EMPTY and self.board[1] == EMPTY:
                            if not self.is_square_attacked(3, WHITE) and not self.is_square_attacked(2, WHITE):
                                moves.append(Move(4, 2))

        return moves

    def generate_legal_moves(self) -> List[Move]:
        legal = []
        for m in self.generate_pseudo_legal_moves():
            self.push(m)
            # Si el jugador que acaba de mover dejó a su rey en jaque, el movimiento es ilegal
            if not self.in_check(BLACK if self.turn == WHITE else WHITE):
                legal.append(m)
            self.pop()
        return legal

    def push(self, move: Move) -> str:
        """Aplica un movimiento y guarda el estado anterior para pop(). Devuelve notación algebraica simplificada."""
        piece = self.board[move.from_sq]
        captured = self.board[move.to_sq]
        san = self._generate_san(move)

        # Snapshot
        self.history.append((
            list(self.board),
            self.turn,
            set(self.castling),
            self.en_passant,
            self.halfmove_clock,
            self.fullmove_number,
            move,
            san
        ))

        # En passant capture
        is_ep = (piece.upper() == 'P' and move.to_sq == self.en_passant)
        if is_ep:
            ep_capture_sq = move.to_sq + (8 if self.turn == WHITE else -8)
            captured = self.board[ep_capture_sq]
            self.board[ep_capture_sq] = EMPTY

        # Mover pieza
        self.board[move.to_sq] = move.promotion if move.promotion else piece
        self.board[move.from_sq] = EMPTY

        # Manejo de Enroques (mover la torre correspondiente)
        if piece == 'K':
            self.castling.discard('K')
            self.castling.discard('Q')
            if move.from_sq == 60 and move.to_sq == 62: # Blanco O-O
                self.board[61] = 'R'
                self.board[63] = EMPTY
            elif move.from_sq == 60 and move.to_sq == 58: # Blanco O-O-O
                self.board[59] = 'R'
                self.board[56] = EMPTY
        elif piece == 'k':
            self.castling.discard('k')
            self.castling.discard('q')
            if move.from_sq == 4 and move.to_sq == 6: # Negro O-O
                self.board[5] = 'r'
                self.board[7] = EMPTY
            elif move.from_sq == 4 and move.to_sq == 2: # Negro O-O-O
                self.board[3] = 'r'
                self.board[0] = EMPTY

        # Si se mueve una torre de su esquina, pierde ese enroque
        if move.from_sq == 63: self.castling.discard('K')
        elif move.from_sq == 56: self.castling.discard('Q')
        elif move.from_sq == 7: self.castling.discard('k')
        elif move.from_sq == 0: self.castling.discard('q')

        # Si se captura una torre en su esquina
        if move.to_sq == 63: self.castling.discard('K')
        elif move.to_sq == 56: self.castling.discard('Q')
        elif move.to_sq == 7: self.castling.discard('k')
        elif move.to_sq == 0: self.castling.discard('q')

        # Nuevo en_passant si el peón avanza 2 casillas
        if piece.upper() == 'P' and abs(move.from_sq - move.to_sq) == 16:
            self.en_passant = (move.from_sq + move.to_sq) // 2
        else:
            self.en_passant = None

        # Reloj de 50 movimientos
        if piece.upper() == 'P' or captured != EMPTY or is_ep:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        if self.turn == BLACK:
            self.fullmove_number += 1

        self.turn = BLACK if self.turn == WHITE else WHITE
        k = self.fen_key()
        self.position_history[k] = self.position_history.get(k, 0) + 1

        return san

    def pop(self):
        if not self.history:
            return
        b, t, c, ep, hc, fn, m, s = self.history.pop()
        k = self.fen_key()
        if k in self.position_history:
            self.position_history[k] -= 1
            if self.position_history[k] <= 0:
                del self.position_history[k]

        self.board = b
        self.turn = t
        self.castling = c
        self.en_passant = ep
        self.halfmove_clock = hc
        self.fullmove_number = fn

    def _generate_san(self, move: Move) -> str:
        piece = self.board[move.from_sq]
        p_type = piece.upper()
        # Enroques
        if p_type == 'K' and abs(move.from_sq - move.to_sq) == 2:
            return "O-O" if move.to_sq > move.from_sq else "O-O-O"

        target_piece = self.board[move.to_sq]
        is_capture = target_piece != EMPTY or (p_type == 'P' and move.to_sq == self.en_passant)

        from_str = square_to_str(move.from_sq)
        to_str = square_to_str(move.to_sq)

        if p_type == 'P':
            san = f"{from_str[0]}x{to_str}" if is_capture else to_str
            if move.promotion:
                san += f"={move.promotion.upper()}"
            return san

        san = p_type + ('x' if is_capture else '') + to_str
        return san

    def is_game_over(self) -> Tuple[bool, str]:
        legal = self.generate_legal_moves()
        if not legal:
            if self.in_check():
                winner = "Negras" if self.turn == WHITE else "Blancas"
                return True, f"Jaque mate. Ganan las {winner}."
            else:
                return True, "Tablas por rey ahogado."

        # Regla de 50 movimientos
        if self.halfmove_clock >= 100:
            return True, "Tablas por regla de 50 movimientos."

        # Triple repetición
        if self.position_history.get(self.fen_key(), 0) >= 3:
            return True, "Tablas por triple repetición."

        # Insuficiencia de material (K vs K, K+N vs K, K+B vs K)
        pieces = [p for p in self.board if p != EMPTY]
        if len(pieces) == 2: # Solo reyes
            return True, "Tablas por material insuficiente."
        if len(pieces) == 3 and any(p.upper() in ['N', 'B'] for p in pieces):
            return True, "Tablas por material insuficiente."

        return False, "En juego"

    def parse_uci(self, uci_str: str) -> Optional[Move]:
        if len(uci_str) < 4:
            return None
        from_sq = str_to_square(uci_str[0:2])
        to_sq = str_to_square(uci_str[2:4])
        prom = uci_str[4].upper() if len(uci_str) > 4 else None
        if prom and self.turn == BLACK:
            prom = prom.lower()
        m = Move(from_sq, to_sq, prom)
        for legal_m in self.generate_legal_moves():
            if legal_m == m:
                return legal_m
        return None
