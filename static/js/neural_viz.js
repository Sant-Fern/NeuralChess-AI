/**
 * Visualizador Interactivo de la Red Neuronal en Tiempo Real (Neural Network Visualizer)
 * Renderiza la topología sináptica multicapa, las activaciones de neuronas
 * y las partículas de transmisión de impulsos (Forward-Pass Spikes).
 */

class NeuralNetworkVisualizer {
  constructor(canvasId) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) return;
    this.ctx = this.canvas.getContext('2d');
    this.activationsData = null;
    this.particles = [];
    this.hoveredNeuron = null;
    this.animationFrameId = null;

    this.layers = [
      { name: "Entrada\n896 valores", nodes: [], count: 14, color: "#38bdf8", type: "input" },
      { name: "Capa oculta 1\n256 neuronas", nodes: [], count: 16, color: "#818cf8", type: "hidden1" },
      { name: "Capa oculta 2\n128 neuronas", nodes: [], count: 12, color: "#c084fc", type: "hidden2" },
      { name: "Salidas\nValor y política", nodes: [], count: 2, color: "#00f0ff", type: "output_val" },
      { nodes: [], count: 6, color: "#f43f5e", type: "output_pol" }
    ];

    this.initCanvasSize();
    const resizeObserver = new ResizeObserver(() => this.initCanvasSize());
    resizeObserver.observe(this.canvas.parentElement);
    window.addEventListener('resize', () => this.initCanvasSize());

    this.setupInteractivity();
    this.startAnimationLoop();
  }

  initCanvasSize() {
    const width = this.canvas.clientWidth;
    const height = this.canvas.clientHeight;
    const dpr = window.devicePixelRatio || 1;
    if (!width || !height || (width === this.displayWidth && height === this.displayHeight && dpr === this.dpr)) return;

    this.displayWidth = width;
    this.displayHeight = height;
    this.dpr = dpr;
    this.canvas.width = Math.round(width * dpr);
    this.canvas.height = Math.round(height * dpr);
    this.ctx.setTransform(this.canvas.width / width, 0, 0, this.canvas.height / height, 0, 0);
    this.calculateNodePositions();
    this.hoveredNeuron = null;
  }

  calculateNodePositions() {
    const w = this.displayWidth;
    const h = this.displayHeight;
    const paddingX = Math.min(80, w * 0.13);
    const paddingTop = 48;
    const nodeAreaHeight = h - paddingTop - 20;
    const columnGap = (w - paddingX * 2) / 3;

    this.labelWidth = Math.min(columnGap - 6, paddingX * 2 - 8);

    this.layers.forEach((layer, lIdx) => {
      const x = paddingX + columnGap * Math.min(lIdx, 3);
      const count = layer.count;
      let startY = paddingTop;
      let availableH = nodeAreaHeight;

      if (layer.type === "output_val") {
        availableH = nodeAreaHeight * 0.25;
      } else if (layer.type === "output_pol") {
        availableH = nodeAreaHeight * 0.55;
        startY += nodeAreaHeight * 0.45;
      }

      const stepY = availableH / (count - 1);
      const radius = Math.min(layer.type.startsWith('output') ? 9 : 7, stepY * 0.38);

      for (let i = 0; i < count; i++) {
        // Conservar las activaciones y las referencias usadas por las partículas.
        const node = layer.nodes[i] ??= { activation: 0.1, details: null };
        node.x = x;
        node.y = startY + i * stepY;
        node.radius = radius;
      }
    });
  }

  updateActivations(data) {
    if (!data) return;
    this.activationsData = data;

    // Actualizar capa de entrada (14 canales)
    if (data.input_nodes && data.input_nodes.length) {
      data.input_nodes.forEach((inp, idx) => {
        if (this.layers[0].nodes[idx]) {
          this.layers[0].nodes[idx].activation = inp.activation;
          this.layers[0].nodes[idx].details = `${inp.name}: ${inp.active_elements} piezas activas`;
        }
      });
    }

    // Actualizar Capa Oculta 1 (16 neuronas muestreadas)
    if (data.layer1 && data.layer1.length) {
      data.layer1.forEach((nodeData, idx) => {
        if (this.layers[1].nodes[idx]) {
          this.layers[1].nodes[idx].activation = nodeData.activation;
          this.layers[1].nodes[idx].details = `Neurona H1 #${nodeData.neuron_idx}: Act=${nodeData.activation} (Raw=${nodeData.raw})`;
        }
      });
    }

    // Actualizar Capa Oculta 2 (12 neuronas muestreadas)
    if (data.layer2 && data.layer2.length) {
      data.layer2.forEach((nodeData, idx) => {
        if (this.layers[2].nodes[idx]) {
          this.layers[2].nodes[idx].activation = nodeData.activation;
          this.layers[2].nodes[idx].details = `Neurona H2 #${nodeData.neuron_idx}: Act=${nodeData.activation} (Raw=${nodeData.raw})`;
        }
      });
    }

    // Actualizar Cabezal de Valor
    if (data.value_head) {
      const v = data.value_head.score; // -1.0 a 1.0
      const whiteAdvantage = Math.max(0, v);
      const blackAdvantage = Math.max(0, -v);

      if (this.layers[3].nodes[0]) {
        this.layers[3].nodes[0].activation = whiteAdvantage;
        this.layers[3].nodes[0].details = `Ventaja Blancas: +${(whiteAdvantage * 100).toFixed(1)}% (${data.value_head.eval_cp} cp)`;
      }
      if (this.layers[3].nodes[1]) {
        this.layers[3].nodes[1].activation = blackAdvantage;
        this.layers[3].nodes[1].details = `Ventaja Negras: +${(blackAdvantage * 100).toFixed(1)}%`;
      }
    }

    // Disparar oleada de partículas de impulso sináptico
    this.spawnForwardPropagationParticles();
  }

  spawnForwardPropagationParticles() {
    const l1 = this.layers[0].nodes;
    const l2 = this.layers[1].nodes;
    const l3 = this.layers[2].nodes;
    const l4 = this.layers[3].nodes;

    if (!l1.length) return;

    // Partículas de Entrada -> Oculta 1
    for (let i = 0; i < 18; i++) {
      const fromNode = l1[Math.floor(Math.random() * l1.length)];
      const toNode = l2[Math.floor(Math.random() * l2.length)];
      if (fromNode.activation > 0.05) {
        this.particles.push(new SynapticParticle(fromNode, toNode, '#00f0ff', 0.035 + Math.random() * 0.02));
      }
    }

    // Partículas Oculta 1 -> Oculta 2
    for (let i = 0; i < 22; i++) {
      const fromNode = l2[Math.floor(Math.random() * l2.length)];
      const toNode = l3[Math.floor(Math.random() * l3.length)];
      if (fromNode.activation > 0.1) {
        this.particles.push(new SynapticParticle(fromNode, toNode, '#a855f7', 0.03 + Math.random() * 0.025));
      }
    }

    // Partículas Oculta 2 -> Salidas
    for (let i = 0; i < 12; i++) {
      const fromNode = l3[Math.floor(Math.random() * l3.length)];
      const toNode = l4[Math.floor(Math.random() * l4.length)];
      this.particles.push(new SynapticParticle(fromNode, toNode, '#ff007f', 0.04 + Math.random() * 0.02));
    }
  }

  startAnimationLoop() {
    const loop = () => {
      this.updateParticles();
      this.draw();
      this.animationFrameId = requestAnimationFrame(loop);
    };
    loop();
  }

  updateParticles() {
    for (let i = this.particles.length - 1; i >= 0; i--) {
      const p = this.particles[i];
      p.progress += p.speed;
      if (p.progress >= 1.0) {
        this.particles.splice(i, 1);
      }
    }
  }

  draw() {
    if (!this.displayWidth) return;

    const ctx = this.ctx;
    const w = this.displayWidth;
    const h = this.displayHeight;

    ctx.clearRect(0, 0, w, h);

    // 1. Dibujar etiquetas de las capas
    ctx.textAlign = 'center';
    ctx.font = '11px sans-serif';
    this.layers.forEach((layer, idx) => {
      if (idx === 4) return; // Compartir columna con cabezal de valor
      const x = layer.nodes[0] ? layer.nodes[0].x : 0;
      ctx.fillStyle = '#94a3b8';
      const lines = layer.name.split('\n');
      lines.forEach((l, lIdx) => {
        ctx.fillText(l, x, 18 + lIdx * 13, this.labelWidth);
      });
    });

    // 2. Dibujar conexiones sinápticas (Axones / Sinapsis)
    this.drawSynapses();

    // 3. Dibujar partículas de transmisión (Forward-Pass)
    this.drawParticles();

    // 4. Dibujar neuronas (Nodos)
    this.drawNeurons();

    // 5. Dibujar tooltip interactivo si hay hover
    if (this.hoveredNeuron) {
      this.drawTooltip(this.hoveredNeuron);
    }
  }

  drawSynapses() {
    const ctx = this.ctx;

    // Sinapsis Capa 0 -> Capa 1
    const l0 = this.layers[0].nodes;
    const l1 = this.layers[1].nodes;
    ctx.lineWidth = 0.6;
    for (let i = 0; i < l0.length; i += 2) {
      for (let j = 0; j < l1.length; j += 3) {
        ctx.strokeStyle = 'rgba(56, 189, 248, 0.08)';
        ctx.beginPath();
        ctx.moveTo(l0[i].x, l0[i].y);
        ctx.lineTo(l1[j].x, l1[j].y);
        ctx.stroke();
      }
    }

    // Sinapsis Capa 1 -> Capa 2
    const l2 = this.layers[2].nodes;
    ctx.lineWidth = 0.8;
    for (let i = 0; i < l1.length; i += 2) {
      for (let j = 0; j < l2.length; j += 2) {
        const act = (l1[i].activation + l2[j].activation) / 2;
        ctx.strokeStyle = `rgba(168, 85, 247, ${0.05 + act * 0.25})`;
        ctx.beginPath();
        ctx.moveTo(l1[i].x, l1[i].y);
        ctx.lineTo(l2[j].x, l2[j].y);
        ctx.stroke();
      }
    }

    // Sinapsis Capa 2 -> Salidas
    const l3 = this.layers[3].nodes;
    const l4 = this.layers[4].nodes;
    const outputs = [...l3, ...l4];
    ctx.lineWidth = 1.0;
    for (let i = 0; i < l2.length; i += 2) {
      for (let j = 0; j < outputs.length; j++) {
        const act = (l2[i].activation + outputs[j].activation) / 2;
        ctx.strokeStyle = `rgba(244, 63, 94, ${0.06 + act * 0.35})`;
        ctx.beginPath();
        ctx.moveTo(l2[i].x, l2[i].y);
        ctx.lineTo(outputs[j].x, outputs[j].y);
        ctx.stroke();
      }
    }
  }

  drawParticles() {
    const ctx = this.ctx;
    this.particles.forEach(p => {
      const curX = p.from.x + (p.to.x - p.from.x) * p.progress;
      const curY = p.from.y + (p.to.y - p.from.y) * p.progress;

      ctx.fillStyle = p.color;
      ctx.shadowColor = p.color;
      ctx.shadowBlur = 8;
      ctx.beginPath();
      ctx.arc(curX, curY, 2.5, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.shadowBlur = 0;
  }

  drawNeurons() {
    const ctx = this.ctx;

    this.layers.forEach((layer) => {
      layer.nodes.forEach(node => {
        const act = Math.max(0.05, Math.min(1.0, node.activation || 0.1));

        // Resplandor exterior (Glow)
        ctx.shadowColor = layer.color;
        ctx.shadowBlur = 4 + act * 14;

        // Círculo base de la neurona
        ctx.fillStyle = this.getNeuronColor(layer.color, act);
        ctx.beginPath();
        ctx.arc(node.x, node.y, node.radius, 0, Math.PI * 2);
        ctx.fill();

        // Borde
        ctx.shadowBlur = 0;
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = act > 0.5 ? 1.5 : 0.8;
        ctx.stroke();

        // Núcleo brillante
        if (act > 0.3) {
          ctx.fillStyle = '#ffffff';
          ctx.beginPath();
          ctx.arc(node.x, node.y, node.radius * 0.35, 0, Math.PI * 2);
          ctx.fill();
        }
      });
    });
  }

  getNeuronColor(baseHex, activation) {
    if (activation < 0.2) return 'rgba(30, 41, 59, 0.8)';
    if (activation < 0.5) return baseHex;
    return '#ffffff';
  }

  drawTooltip(neuron) {
    const ctx = this.ctx;
    const text = neuron.details || `Activación: ${Math.round(neuron.activation * 100)}%`;
    ctx.font = '12px sans-serif';
    const textWidth = Math.min(ctx.measureText(text).width, this.displayWidth - 24);

    let x = neuron.x + 14;
    let y = neuron.y - 10;

    if (x + textWidth + 16 > this.displayWidth) {
      x = neuron.x - textWidth - 24;
    }
    x = Math.max(4, Math.min(x, this.displayWidth - textWidth - 20));

    ctx.fillStyle = 'rgba(15, 23, 42, 0.95)';
    ctx.strokeStyle = '#00f0ff';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(x, y - 16, textWidth + 16, 26, 6);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#f8fafc';
    ctx.textAlign = 'left';
    ctx.fillText(text, x + 8, y + 2, textWidth);
  }

  setupInteractivity() {
    this.canvas.addEventListener('mousemove', (e) => {
      const rect = this.canvas.getBoundingClientRect();
      const mouseX = e.clientX - rect.left;
      const mouseY = e.clientY - rect.top;

      this.hoveredNeuron = null;
      for (const layer of this.layers) {
        for (const node of layer.nodes) {
          const dist = Math.hypot(node.x - mouseX, node.y - mouseY);
          if (dist <= node.radius + 2) {
            this.hoveredNeuron = node;
            this.canvas.style.cursor = 'pointer';
            return;
          }
        }
      }
      this.canvas.style.cursor = 'default';
    });

    this.canvas.addEventListener('mouseleave', () => {
      this.hoveredNeuron = null;
    });

    this.canvas.addEventListener('click', () => {
      this.spawnForwardPropagationParticles();
    });
  }
}

class SynapticParticle {
  constructor(from, to, color, speed) {
    this.from = from;
    this.to = to;
    this.color = color;
    this.speed = speed;
    this.progress = 0;
  }
}
