# Script para iniciar el backend del Asistente Operativo
# Ejecutar desde la carpeta backend: .\start-backend.ps1

Write-Host "🚀 Iniciando Backend del Asistente Operativo..." -ForegroundColor Cyan

# Verificar si existe el entorno virtual
if (-not (Test-Path ".venv")) {
    Write-Host "❌ No se encontró el entorno virtual (.venv)" -ForegroundColor Red
    Write-Host "Creando entorno virtual..." -ForegroundColor Yellow
    python -m venv .venv
}

# Activar entorno virtual
Write-Host "📦 Activando entorno virtual..." -ForegroundColor Yellow
& .\.venv\Scripts\Activate.ps1

# Verificar si están instaladas las dependencias
Write-Host "📚 Verificando dependencias..." -ForegroundColor Yellow
$uvicornInstalled = pip list | Select-String "uvicorn"
if (-not $uvicornInstalled) {
    Write-Host "Instalando dependencias..." -ForegroundColor Yellow
    pip install -r requirements.txt
}

# Iniciar servidor
Write-Host "✨ Iniciando servidor en http://localhost:8000" -ForegroundColor Green
Write-Host "Presiona Ctrl+C para detener el servidor" -ForegroundColor Gray
Write-Host ""
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
