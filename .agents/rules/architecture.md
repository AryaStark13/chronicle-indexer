# Indexer Architecture & Data Flow

## Overview
This repository (`chronicle-indexer`) hosts the high-performance, asynchronous Python ingestion engine for the Chronicle project. Its sole responsibility is to stream raw DSLR photography from the file system, execute robust AI algorithms (CLIP mapping and RetinaFace bounding), and permanently embed the geometric matrices directly into the Postgres infrastructural layer.

This document serves as the absolute blueprint for how the Python systems are structurally partitioned in this repository. 

## Directory Structure

```text
chronicle-indexer/
├── pyproject.toml              # Poetry dependencies (DeepFace, pgvector, SQLAlchemy, pydantic-settings)
├── .env                        # Central Configuration File mapping all hyper-parameters
└── src/
    ├── settings/               # Explicit Configurations Sub-Module
    │   ├── settings.py         # Umbrella Cache mapping `get_settings()` recursively
    │   ├── clip_settings.py    # Schema: CLIP model topology
    │   ├── deepface_settings.py# Schema: RetinaFace constraints + Facenet toggles
    │   ├── app_settings.py     # Schema: HuggingFace logic
    │   ├── indexer_settings.py # Schema: Physical absolute path definitions
    │   └── postgressql_settings.py 
    │
    ├── database/               # Asynchronous PostgreSQL Component
    │   ├── core.py             # Instantiates AsyncSessionLocal
    │   ├── image.py            # Image Entity + Global Extracted Metadata
    │   ├── face.py             # Explicit Many-To-Many face mapping vectors (Nullable User)
    │   └── user.py             # Blank target entity for clustering resolution
    │
    ├── utils/
    │   ├── embeddings/         # AI Decoupling Engine
    │   │   ├── clip_embeddings.py # Caches model context; yields semantic strings
    │   │   └── face_embeddings.py # Caches detector backends; returns bounding boxes & identities
    │   └── image_utils.py      # Diagnostic CLI strictly parsing BBoxes graphically onto Mac OS Context
    │
    └── indexer/
        └── indexer.py          # Primary entrypoint loop executing concurrency limitations
```

## Internal Data Flow Pipeline

When `poetry run python -m src.indexer.indexer --limit X` is executed, the following pipeline sequence is strictly adhered to:

### 1. Pre-Processing & Validation
- **Discovery**: Generates an exhaustive file-stream recursively searching for valid image extensions inside the configured `BASE_IMAGE_DIR`.
- **Database Checking**: Checks the SQL connection pool upfront. It completely skips images that natively exist in the DB, preventing duplicate UUID generation or redundant Tensor computation.

### 2. Synchronization Hand-Off
- Because machine learning matrix calculations natively block Python loops, the indexer dispatches the `extract_metadata` and `extract_ai_embeddings` routines concurrently into **ThreadPoolExecutors** (`asyncio.to_thread`). This strictly prevents the `AsyncSessionLocal` locking context from stalling out globally!

### 3. EXIF Rotational Mapping
- DeepFace heavily hallucinates if it reads portraits sideways. The extraction scripts manually capture `EXIF 6/8` rotation metadata internally via `PIL.ImageOps.exif_transpose()` physically manipulating the Numpy matrix upright. *This validates that the cropped Face coordinates generated match human intuition!*

### 4. Machine Learning Distribution
- **Image Context**: Generates a massive generic semantic vector representation of the photograph mapping the full scene (CLIP-ViT).
- **Identity Context**: Bootstraps the `RetinaFace` Backend to isolate cropped human faces. Sequentially bounds them and calculates dense `Facenet512` identity vectors natively.

### 5. Asynchronous Writing Execution
- Acquires `asyncpg` bindings. Overwrites data via two sequential SQL transactions ensuring atomic integrity (If faces fail to bind, the entire image rolls back instantly). The `user_id` is forcefully mapped to `Null` mapping pure unsupervised clustering!
