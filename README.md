# ♟️ NeuralChess AI — Videojuego de Ajedrez Autónomo con Redes Neuronales

**NeuralChess AI** es un videojuego de ajedrez inteligente y completo desarrollado como una aplicación web moderna de alto rendimiento, impulsado por redes neuronales artificiales duales (Policy & Value Network), múltiples modelos de aprendizaje y personalidades reactivas autónomas. El sistema está totalmente empaquetado en contenedores Docker y configurado con manifiestos de producción para Kubernetes.

---

## 🌟 Características Principales

### 1. 🧠 Agente Autónomo con Redes Neuronales y Aprendizaje Continuo
- **Arquitectura Dual (AlphaZero / NNUE Inspired)**:
  - **Value Head**: Evalúa el equilibrio posicional y material $V(s) \in [-1.0, 1.0]$.
  - **Policy Head & Move Ordering**: Predice y ordena jugadas candidatas según su probabilidad heurística y red neuronal.
  - **Square Attention Head**: Genera una matriz tridimensional de pesos de activación que se proyecta en un mapa de calor visual sobre el tablero en tiempo real.
- **4 Modelos de Aprendizaje Seleccionables**:
  1. **AlphaMaster (Equilibrado & Profundo)**: Red neuronal balanceada con evaluación armónica entre táctica, estructura y cálculo a largo plazo.
  2. **Phoenix Striker (Táctico & Agresivo)**: Red hiper-ofensiva que prioriza líneas abiertas, presión implacable sobre el rey rival y sacrificios dinámicos.
  3. **Aegis Sentinel (Gran Maestro Posicional)**: Red profiláctica enfocada en la integridad de peones, ventajas microscópicas y finales técnicos.
  4. **Neural Nexus (Aprendizaje Adaptativo en Vivo)**: Modelo plástico con aprendizaje por refuerzo en línea (*Online Policy Update*) que ajusta sus pesos durante la partida para castigar los hábitos y debilidades del usuario.
- **4 Estilos de Reacción e Interactividad**:
  - ♟️ **Gran Maestro Analítico**: Explicaciones técnicas y evaluación posicional formal.
  - 🔥 **Atacante Feroz**: Actitud provocadora, psicológica y apasionada.
  - 🥋 **Maestro Sabio / Sensei**: Lecciones formativas basadas en leyendas clásicas (Capablanca, Tal, Fischer).
  - 🤖 **IA Cyber-Neural**: Telemetría probabilística y cálculo frío sintético.

### 2. 💻 Aplicación Web Interactiva & Moderna
- **Interfaz Gráfica Cyber-Luxury**: Modo oscuro con efectos de iluminación, glassmorphism y diseño responsivo para móviles y escritorio.
- **Piezas Vectoriales SVG Nativas**: Gráficos ultranítidos sin dependencias externas ni tiempos de carga lentos.
- **Mapa de Calor Neuronal en Vivo**: Capa visual interactiva que muestra dónde está enfocando la atención la red neuronal en cada turno.
- **Barra de Evaluación y Probabilidad de Victoria**: Cálculo dinámico en centipeones y tasa de éxito estimada en tiempo real.
- **Audio Sintetizado con Web Audio API**: Efectos sonoros mecánicos generados en el navegador (movimientos, capturas, avisos de jaque y victoria) sin descargar archivos de audio pesados.
- **Modo Auto-Play (IA vs IA)**: Capacidad de presenciar partidas autónomas entre dos redes neuronales con velocidad configurable (Normal, Rápida, Blitz).
- **Herramientas de Asistencia**: Sugerencias de jugada (*Hint*), deshacer jugada (*Undo*), voltear tablero, promociones personalizadas y registro algebraico PGN.

### 3. 🐳 Contenerización y Despliegue en Kubernetes
- **Dockerfile Multi-Stage**: Optimizado en dos fases, basado en `python:3.11-slim`, con usuario no privilegiado (`chessuser`, UID 10001) para máxima seguridad en entornos corporativos.
- **Verificación de Salud Integrada**: Endpoints `/health` y `/api/health` para sondas de liveness y readiness.
- **Manifiestos Kubernetes de Producción (`k8s/`)**:
  - `namespace.yaml`: Aislamiento en el namespace `neural-chess`.
  - `deployment.yaml`: 2 réplicas con estrategia `RollingUpdate` (cero tiempo de inactividad), límites de CPU/RAM y probes.
  - `service.yaml`: Servicio ClusterIP interno de alto rendimiento.
  - `ingress.yaml`: Configurado con NGINX Ingress, terminación TLS y soporte para WebSockets.
  - `hpa.yaml`: Horizontal Pod Autoscaler (HPA) que escala automáticamente de 2 a 10 réplicas según carga de CPU/Memoria.
  - `kustomization.yaml`: Despliegue unificado con un solo comando.

---

## 📂 Estructura del Proyecto

```
neural-chess-ai/
├── app/
│   ├── __init__.py
│   ├── main.py                  # API REST FastAPI, WebSockets y servidor web
│   └── engine/
│       ├── __init__.py
│       ├── board.py             # Motor completo de reglas de ajedrez (FEN, PGN, jaques, enroques)
│       ├── neural_network.py    # Red neuronal dual vectorizada (Value + Policy + Attention)
│       ├── search.py            # Búsqueda Alpha-Beta Minimax + Quiescence + Transposition
│       ├── models.py            # Gestor de los 4 modelos de aprendizaje neuronal
│       └── reactions.py         # Motor de personalidades reactivas y comentarios
├── static/
│   ├── index.html               # Frontend moderno e interactivo
│   ├── css/
│   │   └── style.css            # Estilos dark/cyber-luxury responsivos
│   └── js/
│       ├── chess_ui.js          # Renderizado del tablero, piezas SVG, audio y heatmap
│       └── app.js               # Conexión con backend, telemetría y modo autónomo
├── k8s/
│   ├── namespace.yaml           # Namespace de Kubernetes
│   ├── configmap.yaml           # Configuración de entorno
│   ├── deployment.yaml          # Despliegue con RollingUpdate y SecurityContext
│   ├── service.yaml             # Servicio de red
│   ├── ingress.yaml             # Enrutamiento NGINX con TLS
│   ├── hpa.yaml                 # Autoescalado horizontal de Pods
│   └── kustomization.yaml       # Kustomize para despliegue directo
├── Dockerfile                   # Imagen multi-stage no-root de producción
├── docker-compose.yml           # Orquestación rápida para desarrollo local
├── requirements.txt             # Dependencias Python
└── README.md                    # Documentación completa
```

---

## 🚀 Guía de Ejecución Local

### Prerrequisitos
- Python 3.10+
- Dependencias listadas en `requirements.txt`

### Instalación y Puesta en Marcha
```bash
# 1. Navegar al directorio
cd neural-chess-ai

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Iniciar el servidor
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Abre tu navegador en: **`http://localhost:8000`**

---

## 🐳 Empaquetado en Contenedores (Docker)

### Construir la Imagen
```bash
docker build -t neural-chess-ai:v1.0.0 .
```

### Ejecutar el Contenedor
```bash
docker run -d -p 8000:8000 --name neural-chess-app neural-chess-ai:v1.0.0
```

### Usar Docker Compose
```bash
docker-compose up -d
```

Verificar la salud del contenedor:
```bash
curl http://localhost:8000/health
```

---

## ☸️ Despliegue en Producción con Kubernetes

Todos los manifiestos listos para producción se encuentran en la carpeta `k8s/`.

### Despliegue con Kustomize (Recomendado)
```bash
kubectl apply -k k8s/
```

### Despliegue Paso a Paso
```bash
# 1. Crear el namespace
kubectl apply -f k8s/namespace.yaml

# 2. Aplicar ConfigMap
kubectl apply -f k8s/configmap.yaml

# 3. Desplegar la aplicación
kubectl apply -f k8s/deployment.yaml

# 4. Exponer el servicio
kubectl apply -f k8s/service.yaml

# 5. Configurar el Ingress con TLS
kubectl apply -f k8s/ingress.yaml

# 6. Activar el Autoescalador Horizontal (HPA)
kubectl apply -f k8s/hpa.yaml
```

### Verificar el Despliegue
```bash
# Comprobar pods en ejecución
kubectl get pods -n neural-chess

# Comprobar el servicio y el Ingress
kubectl get svc,ingress -n neural-chess

# Monitorear el autoescalado
kubectl get hpa -n neural-chess
```

---

## 🧪 Pruebas Unitarias y de Integración

Puedes ejecutar el script de validación directa:
```bash
python test_endpoints.py
```
Validará automáticamente la inicialización de los 4 modelos neuronales, las respuestas a los movimientos y la telemetría del mapa de calor.
