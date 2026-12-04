/**
 * Interfaz de Usuario y Renderizado del Tablero de Ajedrez
 * Incluye piezas vectoriales SVG integradas, sintetizador de audio Web Audio API
 * y visualizador dinámico del mapa de calor de la red neuronal.
 */

class SoundEffects {
  constructor() {
    this.ctx = null;
    this.enabled = true;
  }

  init() {
    if (!this.ctx) {
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      if (AudioContext) this.ctx = new AudioContext();
    }
  }

  playMove() {
    if (!this.enabled) return;
    this.init();
    if (!this.ctx) return;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(320, this.ctx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(120, this.ctx.currentTime + 0.08);
    gain.gain.setValueAtTime(0.3, this.ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.01, this.ctx.currentTime + 0.08);
    osc.connect(gain);
    gain.connect(this.ctx.destination);
    osc.start();
    osc.stop(this.ctx.currentTime + 0.08);
  }

  playCapture() {
    if (!this.enabled) return;
    this.init();
    if (!this.ctx) return;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(500, this.ctx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(180, this.ctx.currentTime + 0.12);
    gain.gain.setValueAtTime(0.5, this.ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.01, this.ctx.currentTime + 0.12);
    osc.connect(gain);
    gain.connect(this.ctx.destination);
    osc.start();
    osc.stop(this.ctx.currentTime + 0.12);
  }

  playCheck() {
    if (!this.enabled) return;
    this.init();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    [440, 660].forEach((freq, i) => {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, now + i * 0.08);
      gain.gain.setValueAtTime(0.35, now + i * 0.08);
      gain.gain.exponentialRampToValueAtTime(0.01, now + i * 0.08 + 0.15);
      osc.connect(gain);
      gain.connect(this.ctx.destination);
      osc.start(now + i * 0.08);
      osc.stop(now + i * 0.08 + 0.15);
    });
  }

  playVictory() {
    if (!this.enabled) return;
    this.init();
    if (!this.ctx) return;
    const chords = [523.25, 659.25, 783.99, 1046.50];
    const now = this.ctx.currentTime;
    chords.forEach((freq, idx) => {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(freq, now + idx * 0.12);
      gain.gain.setValueAtTime(0.3, now + idx * 0.12);
      gain.gain.exponentialRampToValueAtTime(0.01, now + idx * 0.12 + 0.35);
      osc.connect(gain);
      gain.connect(this.ctx.destination);
      osc.start(now + idx * 0.12);
      osc.stop(now + idx * 0.12 + 0.35);
    });
  }
}

// Vectores SVG limpios para piezas de ajedrez
const PIECE_SVGS = {
  P: `<svg viewBox="0 0 45 45"><path d="m 22.5,9 c -2.21,0 -4,1.79 -4,4 0,0.89 0.29,1.71 0.78,2.38 C 17.33,16.5 16,18.59 16,21 c 0,2.03 0.94,3.84 2.41,5.03 C 15.41,27.09 11,31.58 11,39.5 l 23,0 c 0,-7.92 -4.41,-12.41 -7.41,-13.47 C 28.06,24.84 29,23.03 29,21 29,18.59 27.67,16.5 25.72,15.38 26.21,14.71 26.5,13.89 26.5,13 c 0,-2.21 -1.79,-4 -4,-4 z" fill="#fff" stroke="#1e293b" stroke-width="1.5"/></svg>`,
  N: `<svg viewBox="0 0 45 45"><path d="m 22,10 c 10.5,1 16.5,8 16,29 L 15,39 C 15,30 13,26 8.5,25.5 8,24 8.5,21.5 9,20 c 3.5,0.5 6,0.5 8,0 0.5,-1.5 1,-3 1.5,-4.5 C 14.5,13.5 12,12 12,12 c 3,-3 7,-3.5 10,-2 z" fill="#fff" stroke="#1e293b" stroke-width="1.5"/><circle cx="15" cy="18" r="1.5" fill="#1e293b"/></svg>`,
  B: `<svg viewBox="0 0 45 45"><g fill="#fff" stroke="#1e293b" stroke-width="1.5"><path d="M 9,36 C 12.39,35.03 19.11,36.43 22.5,34 C 25.89,36.43 32.61,35.03 36,36 c -4.5,-4.5 -4,-10.5 -4,-16.5 0,-6 -4,-10.5 -9.5,-10.5 -5.5,0 -9.5,4.5 -9.5,10.5 0,6 0.5,12 -4,16.5 z"/><circle cx="22.5" cy="8" r="2.5"/><path d="M 17.5,26 L 27.5,26 M 22.5,21 L 22.5,31"/></g></svg>`,
  R: `<svg viewBox="0 0 45 45"><g fill="#fff" stroke="#1e293b" stroke-width="1.5"><path d="M 9,39 L 36,39 L 36,36 L 9,36 z"/><path d="M 12,36 L 12,32 L 33,32 L 33,36 z"/><path d="M 11,14 L 11,9 L 15,9 L 15,11 L 20,11 L 20,9 L 25,9 L 25,11 L 30,11 L 30,9 L 34,9 L 34,14 z"/><path d="M 12,14 L 33,14 L 31,32 L 14,32 z"/></g></svg>`,
  Q: `<svg viewBox="0 0 45 45"><g fill="#fff" stroke="#1e293b" stroke-width="1.5"><path d="M 9,26 C 17.5,24.5 30,24.5 36,26 L 38,14 L 31,25 L 22.5,10 L 14,25 L 7,14 z"/><path d="M 9,26 L 9,36 L 36,36 L 36,26 z"/><circle cx="6" cy="12" r="2"/><circle cx="14" cy="9" r="2"/><circle cx="22.5" cy="8" r="2"/><circle cx="31" cy="9" r="2"/><circle cx="39" cy="12" r="2"/></g></svg>`,
  K: `<svg viewBox="0 0 45 45"><g fill="#fff" stroke="#1e293b" stroke-width="1.5"><path d="M 22.5,11.63 L 22.5,6 M 20,8 L 25,8"/><path d="M 22.5,25 C 22.5,25 27,17.5 25.5,14.5 C 24,11.5 21,11.5 19.5,14.5 C 18,17.5 22.5,25 22.5,25 z"/><path d="M 11.5,37 C 17,40.5 28,40.5 33.5,37 C 36.5,30 33,24 22.5,24 C 12,24 8.5,30 11.5,37 z"/></g></svg>`,
  p: `<svg viewBox="0 0 45 45"><path d="m 22.5,9 c -2.21,0 -4,1.79 -4,4 0,0.89 0.29,1.71 0.78,2.38 C 17.33,16.5 16,18.59 16,21 c 0,2.03 0.94,3.84 2.41,5.03 C 15.41,27.09 11,31.58 11,39.5 l 23,0 c 0,-7.92 -4.41,-12.41 -7.41,-13.47 C 28.06,24.84 29,23.03 29,21 29,18.59 27.67,16.5 25.72,15.38 26.21,14.71 26.5,13.89 26.5,13 c 0,-2.21 -1.79,-4 -4,-4 z" fill="#1e293b" stroke="#e2e8f0" stroke-width="1.5"/></svg>`,
  n: `<svg viewBox="0 0 45 45"><path d="m 22,10 c 10.5,1 16.5,8 16,29 L 15,39 C 15,30 13,26 8.5,25.5 8,24 8.5,21.5 9,20 c 3.5,0.5 6,0.5 8,0 0.5,-1.5 1,-3 1.5,-4.5 C 14.5,13.5 12,12 12,12 c 3,-3 7,-3.5 10,-2 z" fill="#1e293b" stroke="#e2e8f0" stroke-width="1.5"/><circle cx="15" cy="18" r="1.5" fill="#e2e8f0"/></svg>`,
  b: `<svg viewBox="0 0 45 45"><g fill="#1e293b" stroke="#e2e8f0" stroke-width="1.5"><path d="M 9,36 C 12.39,35.03 19.11,36.43 22.5,34 C 25.89,36.43 32.61,35.03 36,36 c -4.5,-4.5 -4,-10.5 -4,-16.5 0,-6 -4,-10.5 -9.5,-10.5 -5.5,0 -9.5,4.5 -9.5,10.5 0,6 0.5,12 -4,16.5 z"/><circle cx="22.5" cy="8" r="2.5"/><path d="M 17.5,26 L 27.5,26 M 22.5,21 L 22.5,31"/></g></svg>`,
  r: `<svg viewBox="0 0 45 45"><g fill="#1e293b" stroke="#e2e8f0" stroke-width="1.5"><path d="M 9,39 L 36,39 L 36,36 L 9,36 z"/><path d="M 12,36 L 12,32 L 33,32 L 33,36 z"/><path d="M 11,14 L 11,9 L 15,9 L 15,11 L 20,11 L 20,9 L 25,9 L 25,11 L 30,11 L 30,9 L 34,9 L 34,14 z"/><path d="M 12,14 L 33,14 L 31,32 L 14,32 z"/></g></svg>`,
  q: `<svg viewBox="0 0 45 45"><g fill="#1e293b" stroke="#e2e8f0" stroke-width="1.5"><path d="M 9,26 C 17.5,24.5 30,24.5 36,26 L 38,14 L 31,25 L 22.5,10 L 14,25 L 7,14 z"/><path d="M 9,26 L 9,36 L 36,36 L 36,26 z"/><circle cx="6" cy="12" r="2"/><circle cx="14" cy="9" r="2"/><circle cx="22.5" cy="8" r="2"/><circle cx="31" cy="9" r="2"/><circle cx="39" cy="12" r="2"/></g></svg>`,
  k: `<svg viewBox="0 0 45 45"><g fill="#1e293b" stroke="#e2e8f0" stroke-width="1.5"><path d="M 22.5,11.63 L 22.5,6 M 20,8 L 25,8"/><path d="M 22.5,25 C 22.5,25 27,17.5 25.5,14.5 C 24,11.5 21,11.5 19.5,14.5 C 18,17.5 22.5,25 22.5,25 z"/><path d="M 11.5,37 C 17,40.5 28,40.5 33.5,37 C 36.5,30 33,24 22.5,24 C 12,24 8.5,30 11.5,37 z"/></g></svg>`
};

class ChessUI {
  constructor(boardEl, heatmapEl, onMoveCallback) {
    this.boardEl = boardEl;
    this.heatmapEl = heatmapEl;
    this.onMoveCallback = onMoveCallback;
    this.sounds = new SoundEffects();
    this.flipped = false;
    this.selectedSq = null;
    this.legalDestinations = [];
    this.lastMove = null;
    this.hintSquares = [];
    this.checkSquare = null;
    this.inputLocked = false;
    this.currentFen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    this.boardArray = new Array(64).fill('.');

    this.initDOM();
  }

  initDOM() {
    this.boardEl.innerHTML = '';
    this.heatmapEl.innerHTML = '';

    for (let i = 0; i < 64; i++) {
      const sqDiv = document.createElement('div');
      sqDiv.className = 'square';
      sqDiv.dataset.index = i;
      sqDiv.addEventListener('click', (e) => this.handleSquareClick(i));
      this.boardEl.appendChild(sqDiv);

      const heatCell = document.createElement('div');
      heatCell.className = 'heat-cell';
      heatCell.dataset.index = i;
      this.heatmapEl.appendChild(heatCell);
    }
  }

  parseFen(fen) {
    this.currentFen = fen;
    this.boardArray = new Array(64).fill('.');
    const parts = fen.split(' ');
    const rows = parts[0].split('/');
    for (let r = 0; r < 8; r++) {
      let c = 0;
      for (const char of rows[r]) {
        if (!isNaN(char)) {
          c += parseInt(char);
        } else {
          this.boardArray[r * 8 + c] = char;
          c++;
        }
      }
    }
  }

  render(fen, lastMoveUci = null, isCheck = null, turn = 'w') {
    if (fen) this.parseFen(fen);

    if (lastMoveUci && lastMoveUci.length >= 4) {
      const fromSq = this.strToSquare(lastMoveUci.substring(0, 2));
      const toSq = this.strToSquare(lastMoveUci.substring(2, 4));
      this.lastMove = { from: fromSq, to: toSq };
    }

    // Ubicar rey para jaque
    if (isCheck !== null) {
      const kingChar = turn === 'w' ? 'K' : 'k';
      this.checkSquare = isCheck ? this.boardArray.indexOf(kingChar) : null;
    }

    const squares = this.boardEl.querySelectorAll('.square');

    for (let visualIdx = 0; visualIdx < 64; visualIdx++) {
      const actualIdx = this.flipped ? 63 - visualIdx : visualIdx;
      const sqDiv = squares[visualIdx];
      sqDiv.dataset.squareIndex = actualIdx;

      const r = Math.floor(actualIdx / 8);
      const c = actualIdx % 8;
      const isLight = (r + c) % 2 === 0;

      sqDiv.className = `square ${isLight ? 'light' : 'dark'}`;
      sqDiv.innerHTML = '';

      // Resaltado de última jugada
      if (this.lastMove && (this.lastMove.from === actualIdx || this.lastMove.to === actualIdx)) {
        sqDiv.classList.add('highlight');
      }

      // Resaltado de jaque
      if (this.checkSquare === actualIdx) {
        sqDiv.classList.add('check');
      }

      // Resaltado de pista
      if (this.hintSquares.includes(actualIdx)) {
        sqDiv.classList.add('hint');
      }

      // Coordenadas
      const fileChar = String.fromCharCode(97 + c);
      const rankNum = 8 - r;
      if ((!this.flipped && c === 0) || (this.flipped && c === 7)) {
        const rankSpan = document.createElement('span');
        rankSpan.className = 'square-coord rank';
        rankSpan.textContent = rankNum;
        sqDiv.appendChild(rankSpan);
      }
      if ((!this.flipped && r === 7) || (this.flipped && r === 0)) {
        const fileSpan = document.createElement('span');
        fileSpan.className = 'square-coord file';
        fileSpan.textContent = fileChar;
        sqDiv.appendChild(fileSpan);
      }

      // Pieza
      const piece = this.boardArray[actualIdx];
      if (piece !== '.') {
        const pieceDiv = document.createElement('div');
        pieceDiv.className = 'piece';
        pieceDiv.innerHTML = PIECE_SVGS[piece] || '';
        sqDiv.appendChild(pieceDiv);
      }

      // Indicadores de movimiento legal
      if (this.selectedSq !== null && this.legalDestinations.includes(actualIdx)) {
        if (piece !== '.') {
          const captureRing = document.createElement('div');
          captureRing.className = 'capture-ring';
          sqDiv.appendChild(captureRing);
        } else {
          const destDot = document.createElement('div');
          destDot.className = 'move-dest-dot';
          sqDiv.appendChild(destDot);
        }
      }
    }
  }

  previewMove(uci) {
    const from = this.strToSquare(uci.slice(0, 2));
    const to = this.strToSquare(uci.slice(2, 4));
    const piece = this.boardArray[from];
    const isWhite = piece === piece.toUpperCase();
    const enPassant = this.currentFen.split(' ')[3];
    const capturesEnPassant = piece.toLowerCase() === 'p' && uci.slice(2, 4) === enPassant;
    const isCapture = this.boardArray[to] !== '.' || capturesEnPassant;

    // La posición oficial llega en la respuesta del servidor.
    this.boardArray[from] = '.';
    this.boardArray[to] = uci[4] ? (isWhite ? uci[4].toUpperCase() : uci[4]) : piece;
    if (capturesEnPassant) this.boardArray[to + (isWhite ? 8 : -8)] = '.';

    const rook = this.castlingRookMove(from, to, piece);
    if (rook) {
      this.boardArray[rook.to] = this.boardArray[rook.from];
      this.boardArray[rook.from] = '.';
    }

    this.hintSquares = [];
    this.render(null, uci, false);
    if (isCapture) this.sounds.playCapture();
    else this.sounds.playMove();
    return this.animateMove(uci);
  }

  castlingRookMove(from, to, piece) {
    if ((piece === 'K' && from === 60) || (piece === 'k' && from === 4)) {
      if (to === from + 2) return { from: from + 3, to: from + 1 };
      if (to === from - 2) return { from: from - 4, to: from - 1 };
    }
    return null;
  }

  animateMove(uci) {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    const from = this.strToSquare(uci.slice(0, 2));
    const to = this.strToSquare(uci.slice(2, 4));
    const moves = [{ from, to }];
    const rook = this.castlingRookMove(from, to, this.boardArray[to]);
    if (rook) moves.push(rook);

    const squares = this.boardEl.children;
    const animations = moves.map(move => {
      const origin = squares[this.flipped ? 63 - move.from : move.from];
      const destination = squares[this.flipped ? 63 - move.to : move.to];
      const piece = destination.querySelector('.piece');
      if (!piece?.animate) return;

      const start = origin.getBoundingClientRect();
      const end = destination.getBoundingClientRect();
      const animation = piece.animate([
        { transform: `translate(${start.left - end.left}px, ${start.top - end.top}px)`, zIndex: 9 },
        { transform: 'translate(0, 0)', zIndex: 9 }
      ], { duration: 190, easing: 'ease-out' });
      return animation.finished.catch(() => {});
    });
    return Promise.all(animations);
  }

  renderHeatmap(heatmapMatrix) {
    if (!heatmapMatrix || !heatmapMatrix.length) return;
    const cells = this.heatmapEl.querySelectorAll('.heat-cell');

    for (let visualIdx = 0; visualIdx < 64; visualIdx++) {
      const actualIdx = this.flipped ? 63 - visualIdx : visualIdx;
      const r = Math.floor(actualIdx / 8);
      const c = actualIdx % 8;
      const val = heatmapMatrix[r][c]; // 0.0 a 1.0

      const cell = cells[visualIdx];
      if (val > 0.05) {
        // De cian frío a magenta/rojo brillante
        const alpha = Math.min(val * 0.75, 0.7);
        const red = Math.floor(val * 255);
        const green = Math.floor((1 - val) * 220);
        const blue = 255;
        cell.style.backgroundColor = `rgba(${red}, ${green}, ${blue}, ${alpha})`;
      } else {
        cell.style.backgroundColor = 'transparent';
      }
    }
  }

  handleSquareClick(visualIdx) {
    if (this.inputLocked) return;

    const actualIdx = this.flipped ? 63 - visualIdx : visualIdx;
    const piece = this.boardArray[actualIdx];

    // Si ya seleccionó una casilla de origen
    if (this.selectedSq !== null) {
      if (this.selectedSq === actualIdx) {
        // Deseleccionar
        this.selectedSq = null;
        this.legalDestinations = [];
        this.render();
        return;
      }

      const fromStr = this.squareToStr(this.selectedSq);
      const toStr = this.squareToStr(actualIdx);

      // Chequear si es promoción de peón
      const movingPiece = this.boardArray[this.selectedSq];
      const isPawn = movingPiece.toUpperCase() === 'P';
      const destRank = Math.floor(actualIdx / 8);
      const isProm = isPawn && (destRank === 0 || destRank === 7);

      this.selectedSq = null;
      this.legalDestinations = [];

      if (isProm) {
        this.render();
        this.showPromotionDialog((choice) => {
          this.executeMove(fromStr, toStr, choice);
        });
      } else {
        this.executeMove(fromStr, toStr, null);
      }

      return;
    }

    // Seleccionar casilla de origen si tiene pieza
    if (piece !== '.') {
      this.selectedSq = actualIdx;
      // Generar destinos estimados para feedback visual inmediato
      this.legalDestinations = this.getPseudoDestinations(actualIdx);
      this.render();
    }
  }

  executeMove(fromStr, toStr, promChoice) {
    const uci = `${fromStr}${toStr}${promChoice ? promChoice.toLowerCase() : ''}`;
    if (this.onMoveCallback) {
      this.onMoveCallback(uci, fromStr, toStr, promChoice);
    }
  }

  showPromotionDialog(callback) {
    const modal = document.getElementById('promotion-modal');
    if (!modal) {
      callback('q');
      return;
    }
    modal.classList.add('active');

    const handleChoice = (e) => {
      const btn = e.target.closest('.prom-btn');
      if (btn) {
        const piece = btn.dataset.piece;
        modal.classList.remove('active');
        modal.removeEventListener('click', handleChoice);
        callback(piece);
      }
    };
    modal.addEventListener('click', handleChoice);
  }

  getPseudoDestinations(sq) {
    // Estimación rápida de destinos para resaltado táctil
    const dests = [];
    for (let i = 0; i < 64; i++) {
      if (i !== sq) dests.push(i);
    }
    return dests;
  }

  squareToStr(sq) {
    const col = sq % 8;
    const row = 7 - Math.floor(sq / 8);
    return `${String.fromCharCode(97 + col)}${row + 1}`;
  }

  strToSquare(s) {
    const col = s.charCodeAt(0) - 97;
    const row = parseInt(s[1]) - 1;
    return (7 - row) * 8 + col;
  }
}
