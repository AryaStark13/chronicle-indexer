# 📸 Chronicle Indexer

Chronicle is a Python-based ingestion engine that processes directories of images, extracts metadata, detects faces, and generates vector embeddings for semantic search and facial recognition.

---

## 🚀 High-Level Flow (What We're Doing)

1. **Settings / Config**: We use `pydantic-settings` to load application configurations from a `.env` file (e.g., database URLs, base image directories).
2. **Indexing Images**: The pipeline traverses a base directory of images. It extracts EXIF data, strictly formats and aligns the images, and generates a CLIP vector embedding to represent the image semantically.
3. **Face Detection**: Using `DeepFace`, it detects any faces within the image, extracts bounding box coordinates, and generates face-specific embeddings.
4. **PostgreSQL / SQLAlchemy**: We use SQLAlchemy 2.0 (with `asyncpg` and `pgvector`) to insert the parsed metadata, bounds, and generated vector embeddings into a PostgreSQL database in short asynchronous transactions.
5. **Utils**: We have built-in utilities (like `image_utils.py`) to visually verify the mathematical bounding boxes on the original images.

---

## 📁 Key Files & Structure

- `src/indexer/indexer.py`: The main entry point script handling the core indexing traversal loop.
- `src/database.py`: SQLAlchemy database session providers and ORM models (`User`, `Image`, `Face`) mapped to PostgreSQL.
- `src/settings/`: Contains Pydantic configuration definitions.
- `src/utils/image_utils.py`: Utility to view diagnostic bounding boxes of detected faces directly from the database or a standalone image.

---

## 💻 Getting Started

### 1. Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/chronicle-indexer.git
cd chronicle-indexer

# Install dependencies
poetry install
```

### 2. Environment Configuration

```bash
cp .env.example .env
```
Update `.env` with your Postgres credentials, base image directory path, and required tokens. Note: This requires a running PostgreSQL database configured with the `pgvector` extension.

### 3. Usage

**Run the Indexer:**
```bash
# Process all images
poetry run python -m src.indexer.indexer

# Process only a subset (useful for testing)
poetry run python -m src.indexer.indexer --limit 100
```

**Run the Diagnostic Visualizer:**
```bash
# View the latest processed image mapped from the database
poetry run python -m src.utils.image_utils

# View a specific database image by UUID
poetry run python -m src.utils.image_utils --image_id <uuid>

# Dynamically process and view a local ad-hoc image
poetry run python -m src.utils.image_utils --image_path unindexed_portrait.jpg
```
