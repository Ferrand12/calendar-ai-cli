# calendar-ai-cli

CLI para agendar eventos en Google Calendar usando lenguaje natural en español.

## Requisitos previos

- Python 3.11+
- Una API key de [Google AI Studio](https://aistudio.google.com/apikey) (Gemini)
- Un proyecto en [Google Cloud Console](https://console.cloud.google.com/) con:
  - Calendar API habilitada
  - Credenciales OAuth 2.0 de tipo "Desktop app"

## Instalación

```bash
git clone <repo-url>
cd calendar-ai-cli
git checkout feat/mvp-cli

# Crear entorno virtual
python3 -m venv .venv
source .venv/bin/activate

# Instalar dependencias
pip install -e .
```

## Configuración

```bash
cp .env.example .env
```

Edita `.env` con tus credenciales:

```
GEMINI_API_KEY=tu-api-key-de-gemini
GOOGLE_CLIENT_ID=tu-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=tu-client-secret
```

### Obtener credenciales de Google OAuth

1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un proyecto (o usa uno existente)
3. Habilita la **Google Calendar API**
4. Ve a **Credenciales** > **Crear credenciales** > **ID de cliente de OAuth**
5. Tipo de aplicación: **App de escritorio**
6. Copia el **Client ID** y **Client Secret** a tu `.env`

La primera vez que ejecutes `calai`, se abrirá el navegador para autorizar la app. El token se guarda localmente en `token.json`.

## Uso

```bash
calai "Reunión con juan@empresa.com mañana a las 3pm sobre presupuesto"
```

### Ejemplos

```bash
# Evento simple
calai "Almuerzo con María el viernes a las 12:30"

# Con participantes
calai "Call con pedro@startup.co y ana@empresa.com el lunes a las 10am"

# Duración específica
calai "Workshop de diseño el 15/03 a las 2pm por 2 horas con equipo@firma.com"
```

### Salida

```
Agendé Reunión presupuesto, el 14/02 a las 15:00 (Bogotá) con: juan@empresa.com. Link: https://calendar.google.com/...
```

Si hay conflicto, el CLI sugiere 3 horarios alternativos:

```
El horario 14/02 a las 15:00 está ocupado.
Horarios alternativos disponibles:

  1) 14/02 a las 15:15
  2) 14/02 a las 15:30
  3) 14/02 a las 15:45

Elige una opción (1-3) o 'c' para cancelar:
```

## Tests y lint

```bash
# Instalar dependencias de test
pip install -e ".[test]"

# Ejecutar tests
pytest -q

# Lint
pip install ruff
ruff check .
```

## CI

GitHub Actions corre automáticamente en push y PRs a `main`:
- **test** — `pytest -q` en Python 3.12 y 3.13
- **lint** — `ruff check .`

## Defaults

| Configuración      | Valor            |
|--------------------|------------------|
| Zona horaria       | America/Bogota   |
| Duración default   | 45 minutos       |
| Incremento alterno | 15 minutos       |
| Alternativas       | 3 opciones       |

## Estructura del proyecto

```
src/calai/
├── cli.py            # Entrypoint (comando calai)
├── config.py         # Variables de entorno y defaults
├── gemini.py         # Gemini → JSON estricto
├── datetime_utils.py # Timezone y formato de fechas
├── google_auth.py    # OAuth local flow
├── calendar_api.py   # FreeBusy + crear evento
└── scheduler.py      # Conflictos y alternativas
```

## Próximos pasos

- `fix/` branches para bugs encontrados en testing
- `test/` branch para suite de pytest
- Soporte de eventos recurrentes
- Soporte de múltiples calendarios
