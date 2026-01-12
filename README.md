# Stateful Mystery DM

A constrained, tool-driven LLM "Dungeon Master" running inside a deterministic simulation engine. The LLM narrates; the engine owns truth.

## Screenshots

<p align="center">
  <img src="docs/screenshots/landing.png" alt="Landing page" width="800" />
</p>

<p align="center">
  <img src="docs/screenshots/interaction_1.png" alt="Gameplay interaction" width="800" />
</p>

<p align="center">
  <img src="docs/screenshots/interaction_2.png" alt="Story progression" width="800" />
</p>

<p align="center">
  <img src="docs/screenshots/clues.png" alt="Inspector clues panel" width="800" />
</p>

## Overview

Stateful Mystery DM is a playable narrative mystery game where:

- A **deterministic rules engine** owns all truth (world state, clue graph, timeline)
- The **LLM acts as a constrained writer**, not a world-builder
- All outcomes are validated before narration occurs
- An **inspector UI** exposes every decision for debugging and transparency

The system prevents common LLM game problems: hallucinated items, inconsistent NPCs, impossible actions, and narrative drift.

## Architecture

```mermaid
flowchart LR
    subgraph frontend [Frontend]
        UI[Nuxt 3 UI]
        Inspector[Inspector Panel]
    end

    subgraph backend [Backend]
        API[FastAPI]
        Planner[Planner LLM]
        Engine[Rules Engine]
        Narrator[Narrator LLM]
        ClueGraph[Clue Graph]
        Pacing[Pacing Controller]
    end

    subgraph storage [Storage]
        DB[(SQLite/PostgreSQL)]
    end

    UI -->|Player Input| API
    API -->|1. Parse Intent| Planner
    Planner -->|Structured JSON| Engine
    Engine -->|Validate| ClueGraph
    Engine -->|Check Tension| Pacing
    Engine -->|2. Resolve| Narrator
    Narrator -->|3. Narrate| API
    API -->|Response| UI
    API -->|State| Inspector
    Engine <-->|Persist| DB
```

**Two-Phase LLM Design:**

1. **Planner Call** - LLM interprets player input and outputs structured JSON describing the intended action
2. **Engine Resolution** - Deterministic rules validate the action, compute outcomes, and update state
3. **Narrator Call** - LLM writes prose grounded only in validated facts and events

## Tech Stack

### Backend
- **Python 3.12** with type hints throughout
- **FastAPI** for async API endpoints
- **Pydantic v2** for schema validation and LLM contracts
- **SQLModel** with async SQLite (dev) or PostgreSQL (prod)
- **structlog** for structured logging

### Frontend
- **Nuxt 3** (Vue 3 + TypeScript)
- **TailwindCSS** with custom color palette
- **Playwright** for E2E testing

### LLM Providers
- **OpenAI** (GPT-4o) - native structured outputs
- **Groq** (Llama 3.1) - JSON mode with schema in prompt
- **Mock** - for testing without API keys

## Prerequisites

- Python 3.12+
- Node.js 20+
- An API key for OpenAI or Groq (or use mock mode)

## Getting Started

### 1. Clone and Install

```bash
git clone https://github.com/yourusername/deterministic-dm.git
cd deterministic-dm

# Create Python virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install Python dependencies
pip install -e ".[dev]"

# Install frontend dependencies
cd apps/web
npm install
cd ../..
```

### 2. Configure Environment

```bash
cp env.example .env
```

Edit `.env` with your configuration:

```bash
# Choose your LLM provider: openai, groq, or mock
LLM_PROVIDER=groq

# If using OpenAI
OPENAI_API_KEY=sk-your-key-here

# If using Groq (free tier available at console.groq.com)
GROQ_API_KEY=gsk_your-key-here
```

### 3. Run the Application

**Terminal 1 - Backend:**

```bash
cd apps/api
uvicorn main:app --reload --port 8000
```

**Terminal 2 - Frontend:**

```bash
cd apps/web
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) to play.

## Project Structure

```
/
├── apps/
│   ├── api/                 # FastAPI backend
│   │   ├── campaigns/       # Campaign data (locations, NPCs, clues)
│   │   ├── db/              # Database models and connection
│   │   ├── llm/             # LLM client, prompts, schemas
│   │   └── routes/          # API endpoints
│   └── web/                 # Nuxt 3 frontend
│       ├── components/      # Vue components
│       ├── composables/     # Shared reactive state
│       ├── pages/           # Route pages
│       └── types/           # TypeScript definitions
├── packages/
│   ├── engine/              # Deterministic rules engine
│   │   ├── resolver.py      # Action resolution
│   │   ├── rules.py         # Validation logic
│   │   ├── pacing.py        # Tension/reveal controller
│   │   └── world_state.py   # State management
│   └── clues/               # Clue graph system
│       ├── graph.py         # Triple store implementation
│       └── validation.py    # Contradiction detection
├── docs/                    # Documentation and screenshots
└── infra/                   # Docker configuration
```

## Campaign: Isle of Echoes

The included demo campaign features:

- **3 Locations:** Beach Wreck, Inland Hatch, Radio Tower
- **4 NPCs:** Mara (medic), Len (engineer), Kite (silent kid), The Voice (radio)
- **10 Discoverable Clues** organized into tiers
- **Core Mystery:** Radio transmissions that shouldn't exist

Playtime: 30-60 minutes

## Development

### Running Tests

```bash
# Python tests
pytest

# Frontend E2E tests
cd apps/web
npx playwright test
```

### Code Quality

```bash
# Python linting and formatting
ruff check .
ruff format .

# Type checking
mypy packages apps
```

## Docker Deployment

```bash
cd infra
docker-compose up --build
```

## License

MIT
