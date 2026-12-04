/**
 * Controlador Principal de la Aplicación NeuralChess AI
 * Conecta el frontend con la API REST y WebSockets del servidor,
 * gestiona la telemetría neuronal, los modelos y el modo autónomo Auto-Play.
 */

document.addEventListener('DOMContentLoaded', () => {
  const boardEl = document.getElementById('chess-board');
  const heatmapEl = document.getElementById('heatmap-overlay');

  // Elementos de la interfaz
  const evalBarFill = document.getElementById('eval-bar-fill');
  const evalBarLabel = document.getElementById('eval-bar-label');
  const winProbEl = document.getElementById('win-prob-val');
  const agentQuoteEl = document.getElementById('agent-quote');
  const agentNameEl = document.getElementById('agent-name');
  const agentAvatarEl = document.getElementById('agent-avatar');
  const candidateListEl = document.getElementById('candidate-list');
  const historyBoxEl = document.getElementById('history-moves-box');
  const nodesValEl = document.getElementById('nodes-val');
  const npsValEl = document.getElementById('nps-val');
  const depthValEl = document.getElementById('depth-val');
  const timeValEl = document.getElementById('time-val');
  const capturedWhiteEl = document.getElementById('captured-white');
  const capturedBlackEl = document.getElementById('captured-black');
  const scoreDiffEl = document.getElementById('score-diff');

  // Selectores y Botones
  const modelSelect = document.getElementById('model-select');
  const personalitySelect = document.getElementById('personality-select');
  const depthRange = document.getElementById('depth-range');
  const depthDisplay = document.getElementById('depth-display');
  const toggleHeatmapBtn = document.getElementById('btn-heatmap');
  const btnHint = document.getElementById('btn-hint');
  const btnUndo = document.getElementById('btn-undo');
  const btnNewGame = document.getElementById('btn-new-game');
  const btnFlip = document.getElementById('btn-flip');
  const btnSound = document.getElementById('btn-sound');
  const btnAutoPlay = document.getElementById('btn-autoplay');
  const autoPlaySpeedSelect = document.getElementById('autoplay-speed');
  const btnFirePulse = document.getElementById('btn-fire-pulse');
  const neuralModelBadge = document.getElementById('neural-model-badge');

  let isAutoPlaying = false;
  let autoPlayTimer = null;
  let heatmapActive = false;
  let isAiThinking = false;
  let gameReady = false;

  // Instancia de UI del tablero y del Visualizador de la Red Neuronal
  const chessUI = new ChessUI(boardEl, heatmapEl, handlePlayerMove);
  const neuralViz = new NeuralNetworkVisualizer('neural-canvas');

  // Inicializar estado del juego
  init();

  async function init() {
    loadModelsAndPersonalities();
    startNewGame();
    setupEventListeners();
  }

  function setupEventListeners() {
    depthRange.addEventListener('input', (e) => {
      depthDisplay.textContent = e.target.value;
    });

    toggleHeatmapBtn.addEventListener('click', () => {
      heatmapActive = !heatmapActive;
      heatmapEl.classList.toggle('active', heatmapActive);
      toggleHeatmapBtn.classList.toggle('btn-active', heatmapActive);
    });

    btnFlip.addEventListener('click', () => {
      chessUI.flipped = !chessUI.flipped;
      chessUI.render();
      if (heatmapActive && chessUI.lastHeatmap) {
        chessUI.renderHeatmap(chessUI.lastHeatmap);
      }
    });

    btnSound.addEventListener('click', () => {
      chessUI.sounds.enabled = !chessUI.sounds.enabled;
      btnSound.classList.toggle('btn-active', chessUI.sounds.enabled);
      btnSound.innerHTML = chessUI.sounds.enabled ? '🔊 Audio: On' : '🔇 Audio: Off';
    });

    btnHint.addEventListener('click', handleRequestHint);
    btnUndo.addEventListener('click', handleUndo);
    btnNewGame.addEventListener('click', () => startNewGame());

    btnAutoPlay.addEventListener('click', toggleAutoPlay);

    if (btnFirePulse) {
      btnFirePulse.addEventListener('click', () => {
        neuralViz.spawnForwardPropagationParticles();
        fetch('/api/neural_state')
          .then(r => r.json())
          .then(data => neuralViz.updateActivations(data));
      });
    }

    modelSelect.addEventListener('change', () => {
      const selectedText = modelSelect.options[modelSelect.selectedIndex].text.split('(')[0].trim();
      if (neuralModelBadge) neuralModelBadge.textContent = selectedText;
      fetch('/api/neural_state')
        .then(r => r.json())
        .then(data => neuralViz.updateActivations(data));
    });
  }

  async function loadModelsAndPersonalities() {
    try {
      const [modelsRes, persRes] = await Promise.all([
        fetch('/api/models').then(r => r.json()),
        fetch('/api/personalities').then(r => r.json())
      ]);

      modelSelect.innerHTML = '';
      modelsRes.models.forEach(m => {
        const opt = document.createElement('option');
        opt.value = m.id;
        opt.textContent = `${m.name} (${m.style})`;
        modelSelect.appendChild(opt);
      });

      personalitySelect.innerHTML = '';
      Object.entries(persRes.personalities).forEach(([k, v]) => {
        const opt = document.createElement('option');
        opt.value = k;
        opt.textContent = `${v.avatar} ${v.name}`;
        personalitySelect.appendChild(opt);
      });
    } catch (e) {
      console.warn("Modo offline o error al cargar modelos:", e);
    }
  }

  async function startNewGame() {
    if (isAiThinking) return;
    stopAutoPlay();
    setThinking(true);
    try {
      const res = await fetch('/api/new_game', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model_id: modelSelect.value || "alpha_master",
          personality: personalitySelect.value || "analyst",
          depth: parseInt(depthRange.value) || 3,
          player_color: "w"
        })
      });
      if (!res.ok) throw new Error('No se pudo iniciar la partida.');
      const data = await res.json();
      gameReady = true;
      chessUI.selectedSq = null;
      chessUI.legalDestinations = [];
      chessUI.hintSquares = [];
      chessUI.lastMove = null;
      chessUI.render(data.fen, null, false, data.turn);
      updateEvaluation(0, 0.5);
      agentQuoteEl.textContent = "Partida iniciada. Las redes neuronales están calibradas y listas. ¡Que gane el mejor!";
      updateTelemetry({ depth: depthRange.value, nodes_visited: 0, nps: 0, time_elapsed: 0 });
      renderCandidateMoves([]);
      historyBoxEl.innerHTML = '';
      updateCapturedPieces({ white: [], black: [] });

      const selectedText = modelSelect.options[modelSelect.selectedIndex]?.text.split('(')[0].trim() || 'AlphaMaster';
      if (neuralModelBadge) neuralModelBadge.textContent = selectedText;

      fetch('/api/neural_state')
        .then(r => r.json())
        .then(st => neuralViz.updateActivations(st));
    } catch (e) {
      gameReady = false;
      agentQuoteEl.textContent = 'No se pudo iniciar la partida. Pulsa «Nueva Partida» para reintentar.';
      console.error("Error al iniciar juego:", e);
    } finally {
      setThinking(false);
    }
  }

  async function handlePlayerMove(uci, fromStr, toStr, promChoice) {
    if (isAiThinking || isAutoPlaying || !gameReady) return;
    const { currentFen, lastMove, checkSquare, hintSquares } = chessUI;
    let rejectionMessage = '';
    setThinking(true);

    try {
      agentQuoteEl.textContent = 'El bot está pensando…';
      const playerAnimation = chessUI.previewMove(uci);
      const res = await fetch('/api/move', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          uci: uci,
          from_sq: fromStr,
          to_sq: toStr,
          promotion: promChoice,
          depth: parseInt(depthRange.value),
          model_id: modelSelect.value,
          personality: personalitySelect.value
        })
      });

      if (!res.ok) {
        if (res.status === 400 || res.status === 422) {
          const err = await res.json().catch(() => ({}));
          rejectionMessage = typeof err.detail === 'string' ? err.detail : 'Movimiento inválido.';
        }
        throw new Error(rejectionMessage || `HTTP ${res.status}`);
      }

      const data = await res.json();
      await playerAnimation;
      await processServerResponse(data, uci);
    } catch (e) {
      chessUI.lastMove = lastMove;
      chessUI.hintSquares = hintSquares;
      chessUI.render(currentFen, null, checkSquare !== null, currentFen.split(' ')[1]);
      gameReady = Boolean(rejectionMessage);
      agentQuoteEl.textContent = rejectionMessage ||
        'No se pudo confirmar la jugada. Pulsa «Nueva Partida» para volver a jugar.';
      console.error("Error al procesar movimiento:", e);
    } finally {
      setThinking(false);
    }
  }

  function processServerResponse(data, playerUci = null) {
    chessUI.hintSquares = [];
    const lastMoveUci = data.ai_move_info ? data.ai_move_info.best_move : playerUci;

    // Reproducir sonidos correspondientes
    if (data.is_game_over) {
      chessUI.sounds.playVictory();
    } else if (data.is_check) {
      chessUI.sounds.playCheck();
    } else if ((!playerUci || data.ai_move_info) && data.last_move_san?.includes('x')) {
      chessUI.sounds.playCapture();
    } else if (!playerUci || data.ai_move_info) {
      chessUI.sounds.playMove();
    }

    chessUI.render(data.fen, lastMoveUci, data.is_check, data.turn);
    const animation = data.ai_move_info && lastMoveUci ? chessUI.animateMove(lastMoveUci) : null;

    // Actualizar evaluación y telemetría
    updateEvaluation(data.score_cp, data.win_probability);
    if (data.ai_move_info) {
      updateTelemetry(data.ai_move_info);
      renderCandidateMoves(data.ai_move_info.candidates || []);
      if (data.ai_move_info.attention_heatmap) {
        chessUI.lastHeatmap = data.ai_move_info.attention_heatmap;
        chessUI.renderHeatmap(data.ai_move_info.attention_heatmap);
      }
    }

    // Comentario del agente
    if (data.ai_reaction) {
      agentQuoteEl.textContent = data.ai_reaction;
    } else if (playerUci) {
      agentQuoteEl.textContent = 'Tu turno.';
    }

    // Actualizar visualizador de la red neuronal en tiempo real
    if (data.neural_activations) {
      neuralViz.updateActivations(data.neural_activations);
    } else {
      fetch('/api/neural_state')
        .then(r => r.json())
        .then(st => neuralViz.updateActivations(st));
    }

    // Historial y capturas
    renderHistory(data.move_history || []);
    updateCapturedPieces(data.captured_pieces || { white: [], black: [] });

    if (data.is_game_over) {
      stopAutoPlay();
      agentQuoteEl.textContent = `🏁 Fin de la partida. ${data.game_over_reason}`;
    }
    return animation;
  }

  async function handleRequestHint() {
    if (isAiThinking || isAutoPlaying || !gameReady) return;
    setThinking(true);
    try {
      const res = await fetch(`/api/hint?depth=${depthRange.value}`, { method: 'POST' });
      const data = await res.json();
      if (data.best_move) {
        const fromSq = chessUI.strToSquare(data.best_move.substring(0, 2));
        const toSq = chessUI.strToSquare(data.best_move.substring(2, 4));
        chessUI.hintSquares = [fromSq, toSq];
        chessUI.render();
        agentQuoteEl.textContent = `💡 Sugerencia de la red: ${data.best_move_san} (${data.best_move}) con evaluación de ${data.score_cp / 100} cp.`;
      }
    } catch (e) {
      console.error("Error al obtener pista:", e);
    } finally {
      setThinking(false);
    }
  }

  async function handleUndo() {
    if (isAiThinking || isAutoPlaying || !gameReady) return;
    setThinking(true);
    try {
      const res = await fetch('/api/undo', { method: 'POST' });
      const data = await res.json();
      chessUI.hintSquares = [];
      chessUI.lastMove = null;
      chessUI.render(data.fen, null, data.is_check, data.turn);
      updateEvaluation(data.score_cp, data.win_probability);
      renderHistory(data.move_history || []);
      updateCapturedPieces(data.captured_pieces || { white: [], black: [] });
      if (data.ai_reaction) agentQuoteEl.textContent = data.ai_reaction;
    } catch (e) {
      console.error("Error al deshacer:", e);
    } finally {
      setThinking(false);
    }
  }

  function toggleAutoPlay() {
    if (!isAutoPlaying && (isAiThinking || !gameReady)) return;
    isAutoPlaying = !isAutoPlaying;
    if (isAutoPlaying) {
      chessUI.selectedSq = null;
      chessUI.legalDestinations = [];
      chessUI.render();
      btnAutoPlay.textContent = "⏸️ Pausar Auto-Play";
      btnAutoPlay.classList.add('btn-danger');
      runAutoPlayStep();
    } else {
      stopAutoPlay();
    }
  }

  function stopAutoPlay() {
    isAutoPlaying = false;
    if (autoPlayTimer) clearTimeout(autoPlayTimer);
    btnAutoPlay.textContent = "🤖 Auto-Play (IA vs IA)";
    btnAutoPlay.classList.remove('btn-danger');
    setThinking(isAiThinking);
  }

  async function runAutoPlayStep() {
    if (!isAutoPlaying) return;
    setThinking(true);
    try {
      const res = await fetch('/api/ai_move', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          depth: Math.min(parseInt(depthRange.value), 3),
          model_id: modelSelect.value,
          personality: personalitySelect.value
        })
      });
      if (res.ok) {
        const data = await res.json();
        await processServerResponse(data);
        if (data.is_game_over) {
          stopAutoPlay();
          return;
        }
      }
    } catch (e) {
      console.error("Error en autoplay:", e);
    } finally {
      setThinking(false);
    }

    if (!isAutoPlaying) return;
    const delay = parseInt(autoPlaySpeedSelect.value) || 1200;
    autoPlayTimer = setTimeout(() => {
      if (isAutoPlaying) runAutoPlayStep();
    }, delay);
  }

  function updateEvaluation(scoreCp, winProb) {
    const clampedScore = Math.max(-1000, Math.min(1000, scoreCp));
    // Normalizar a porcentaje de 0% a 100% (50% es tablas)
    const fillPercent = 50 + (clampedScore / 1000) * 45;
    evalBarFill.style.height = `${fillPercent}%`;
    evalBarLabel.textContent = `${(scoreCp / 100).toFixed(1)}`;
    winProbEl.textContent = `${Math.round(winProb * 100)}%`;
  }

  function updateTelemetry(info) {
    nodesValEl.textContent = (info.nodes_visited || 0).toLocaleString();
    npsValEl.textContent = (info.nps || 0).toLocaleString();
    depthValEl.textContent = info.depth || depthRange.value;
    timeValEl.textContent = `${info.time_elapsed || 0}s`;
  }

  function renderCandidateMoves(candidates) {
    candidateListEl.innerHTML = '';
    if (!candidates || !candidates.length) {
      candidateListEl.innerHTML = '<div style="font-size:12px;color:var(--text-muted);text-align:center;padding:8px;">Calculando árbol de variantes...</div>';
      return;
    }

    candidates.slice(0, 4).forEach((c, i) => {
      const row = document.createElement('div');
      row.className = 'candidate-row';
      const pct = Math.round(c.probability * 100);
      row.innerHTML = `
        <span class="candidate-move">${i + 1}. ${c.san || c.uci}</span>
        <div class="candidate-prob-bar">
          <div class="candidate-prob-fill" style="width: ${pct}%"></div>
        </div>
        <span class="candidate-prob-num">${pct}% (${(c.score / 100).toFixed(1)})</span>
      `;
      candidateListEl.appendChild(row);
    });
  }

  function renderHistory(moves) {
    historyBoxEl.innerHTML = '';
    for (let i = 0; i < moves.length; i += 2) {
      const turnSpan = document.createElement('span');
      turnSpan.className = 'history-turn';
      const whiteMove = moves[i] || '';
      const blackMove = moves[i + 1] || '';
      turnSpan.innerHTML = `<span class="history-turn-num">${Math.floor(i / 2) + 1}.</span>${whiteMove} ${blackMove}`;
      historyBoxEl.appendChild(turnSpan);
    }
    historyBoxEl.scrollTop = historyBoxEl.scrollHeight;
  }

  function updateCapturedPieces(captured) {
    const pieceCharMap = {
      'P': '♟', 'N': '♞', 'B': '♝', 'R': '♜', 'Q': '♛',
      'p': '♙', 'n': '♘', 'b': '♗', 'r': '♖', 'q': '♕'
    };

    capturedWhiteEl.textContent = (captured.white || []).map(p => pieceCharMap[p] || p).join(' ');
    capturedBlackEl.textContent = (captured.black || []).map(p => pieceCharMap[p] || p).join(' ');

    const valMap = { 'P': 1, 'N': 3, 'B': 3, 'R': 5, 'Q': 9, 'p': 1, 'n': 3, 'b': 3, 'r': 5, 'q': 9 };
    const wScore = (captured.white || []).reduce((a, b) => a + (valMap[b] || 0), 0);
    const bScore = (captured.black || []).reduce((a, b) => a + (valMap[b] || 0), 0);
    const diff = wScore - bScore;
    scoreDiffEl.textContent = diff !== 0 ? (diff > 0 ? `+${diff}` : `${diff}`) : '';
  }

  function setThinking(thinking) {
    isAiThinking = thinking;
    const manualTurnLocked = thinking || isAutoPlaying || !gameReady;
    chessUI.inputLocked = manualTurnLocked;
    boardEl.setAttribute('aria-busy', String(thinking));
    btnHint.disabled = manualTurnLocked;
    btnUndo.disabled = manualTurnLocked;
    btnNewGame.disabled = thinking;
    btnAutoPlay.disabled = !isAutoPlaying && (thinking || !gameReady);
    agentAvatarEl.classList.toggle('thinking', thinking);
  }
});
