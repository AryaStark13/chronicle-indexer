# Indexer Rules & Documentation

This directory manages the core asynchronous AI extraction pipelines. 

## 1. Prime Coding Directives
The following guidelines are non-negotiable standards for all Python contributions to this repository.

- **Explicit over Implicit:** Do not use magic variables or hidden state. 
- **Typing (Strict):** 100% Type Hint coverage is mandatory for all function signatures (arguments and return types). Implement standard generic typings (`list[str]`, `dict[str, Any]`, `str | None`).
- **No Hallucinations:** Only import libraries that are explicitly defined in `pyproject.toml` or the standard library.
- **Imports:** Absolute imports only. NEVER use in-line local scope imports inside functions.
- **Error Handling:** NEVER use bare `except:` blocks when managing PostgreSQL. Always catch specific exceptions (e.g., `except SQLAlchemyError`).

## 2. Tech Stack Ecosystem
- **AI Analytics**: HuggingFace `sentence-transformers`, `deepface` (Default Backend: `RetinaFace`).
- **Data Engine**: `SQLAlchemy 2.0 (asyncpg)`.
- **Package Manager**: Poetry Python 3.12+

## 3. Global Architecture Patterns
The ingestion architecture utilizes a strictly layered directory system.
### `/settings/` (Configuration Isolation)
All environment variables are parsed securely from `.env` utilizing explicit `pydantic-settings`. 
*How to add a setting:*
1. Create a segregated Settings validation schema natively subclassing `BaseSettings` (e.g., `clip_settings.py`).
2. Add all dynamic validation logic via `pydantic.Field`.
3. Inject the finalized configuration class explicitly into the master dictionary inside `settings.py`. Pydantic automatically sweeps it globally securely. DO NOT instantiate isolated settings inside random utility chunks. 

### `/utils/embeddings/` (Utility Component Mapping)
Massive memory constraints dictate neural networks are natively scoped into independent abstraction wrappers here.
*How to add a new AI Model:*
1. Create an isolated generator python wrapper file. 
2. Ensure the heavy network weights (e.g. `.pt` weights) are structurally captured via a Global Variable check (`_model = None`) initialized explicitly on the very first function invocation to prevent RAM bloat or duplicated loading sequences.
3. Dynamically request the `get_settings()` umbrella object specifically to retrieve model names/threshold parameters.

### `/database/` (Data Persistency)
The Object Relational Mapper components strictly adhere to standard SQLAlchemy 2.0+ implementations natively backed by async drivers (`AsyncSessionLocal`).
- Do NOT perform massively blocking tasks (Face detection / EXIF conversion) locally *while* actively holding down a Database lock! Always thread out the calculation logic fully *before* invoking `session.add(...)`!

### `/indexer/indexer.py` (The Entry Loop)
This script recursively parses directory structures strictly generating yielding loops natively. 
- To prevent failed AI embeddings offloading bad loop parameters, the limit chunking logic exclusively tracks *Successful* commits implicitly. If a deepface engine fails, it organically ignores it and steps entirely forward without altering the `args.limit`.
- Use `asyncio.to_thread` implicitly when launching legacy synchronous models (like DeepFace's raw matrix parsing) so the AsyncIO Event loop natively remains unrestricted for the DB transactions concurrently matching.
