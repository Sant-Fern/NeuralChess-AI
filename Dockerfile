# ==========================================
# Etapa 1: Builder y dependencias
# ==========================================
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# ==========================================
# Etapa 2: Imagen Final para Producción
# ==========================================
FROM python:3.11-slim

LABEL maintainer="NeuralChess AI Team"
LABEL description="Contenedor de producción para Ajedrez con Redes Neuronales y Kubernetes"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    PATH="/home/chessuser/.local/bin:$PATH"

# Crear usuario sin privilegios para seguridad en Kubernetes
RUN useradd -u 10001 -m -s /bin/bash chessuser

WORKDIR /app

# Copiar dependencias pre-instaladas desde el builder
COPY --from=builder /root/.local /home/chessuser/.local

# Copiar código fuente y estáticos con permisos adecuados
COPY --chown=chessuser:chessuser app/ /app/app/
COPY --chown=chessuser:chessuser static/ /app/static/

USER chessuser

EXPOSE 8000

# Verificación de salud integrada en Docker
HEALTHCHECK --interval=20s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Comando de inicio del servidor ASGI con workers optimizados
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
