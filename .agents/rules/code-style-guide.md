---
trigger: always_on
---

# Agent Directives & Code Style Guide

## 0. Prime Directives
- **Explicit over Implicit:** Do not use magic variables or hidden state. 
- **Deterministic Output:** Write code that is predictable and strictly typed.
- **No Hallucinations:** Only import libraries that are explicitly defined in `pyproject.toml` or the standard library. Do not invent packages.

## 1. Project Structure & Configuration
- **Separation of Concerns:** Keep routing, business logic, and database access strictly separated into different layers (e.g., `routers/`, `services/`, `repositories/`).
- **Configuration Management:**
  - **Secrets:** MUST use `.env` files loaded via `pydantic-settings`. Never hardcode API keys, database URLs, or passwords. Any app setting should be validated via Pydantic. 
    - Example: 
      ```python
      from pydantic_settings import BaseSettings, SettingsConfigDict
      from pydantic import Field

      class PostgresSQLSettings(BaseSettings):
          POSTGRES_USER: str = Field(..., description="Database username")
          POSTGRES_PASSWORD: str = Field(..., description="Database password")
          POSTGRES_DB: str = Field(..., description="Database name")
          POSTGRES_HOST: str = Field("localhost", description="Database host")
          POSTGRES_PORT: int = Field(5432, description="Database port")

          model_config = SettingsConfigDict(env_file=".env", extra="ignore")

          @property
          def database_url(self) -> str:
              return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
      
      db_settings = PostgresSQLSettings()
      ```
  - **Environment Variables:** Use `.yml` files for non-sensitive, environment-specific configurations (e.g., model parameters, timeout limits).
  - **Constants:** Use a dedicated `src/constants/` directory (e.g., `db_constants.py`, `app_constants.py`). Do not use magic numbers or raw strings in the business logic.

## 2. Python Coding Standards
- **Typing (Strict):** - 100% Type Hint coverage is mandatory for all function signatures (arguments and return types).
  - Use modern Python typing (`list[str]`, `dict[str, Any]`, `str | None`).
- **Naming Conventions:**
  - Variables, functions, and methods: `snake_case`
  - Classes and Exceptions: `PascalCase`
  - Constants: `UPPER_SNAKE_CASE`
- **Imports:**
  - Absolute imports only. Avoid relative imports (`from . import X`).
  - **NEVER use in-line imports** inside functions or methods (prevents circular dependencies and performance hits).
  - Group imports at the top of the file: Standard Library first, Third-Party second, Local Modules third.
- **Functions:**
  - Avoid nested functions (closures) unless strictly necessary for decorators. They make unit testing impossible.
  - Functions should do exactly one thing. If a function exceeds 50 lines, evaluate if it should be refactored into helper functions.

## 3. FastAPI & API Design
- **Async vs Sync:** - Use `async def` for all I/O bound operations (database queries, external API calls).
  - Use `def` (synchronous) for purely CPU-bound tasks (e.g., heavy math, DeepFace processing) and run them in a thread pool if called from an async route.
- **Data Validation:** - Use `pydantic` models for all request and response payloads. Do not accept or return raw dictionaries from endpoints.
- **Error Handling:**
  - NEVER use bare `except:` blocks. Always catch specific exceptions (e.g., `except sqlalchemy.exc.IntegrityError:`).
  - Do not expose internal server errors or stack traces to the client. Map internal exceptions to standard HTTP error codes using FastAPI's `HTTPException`.

## 4. Database (PostgreSQL & SQLAlchemy)
- **Connections:** Use SQLAlchemy 2.0+ syntax (async sessions preferred if supported by the driver).
- **Queries:** Use explicit `select()` statements. Avoid legacy `session.query()`.
- **Transactions:** Keep database transactions as short as possible. Do not perform heavy AI processing (like embedding generation) *while* holding a database lock.

## 5. Logging & Print Statements
- **No Print Statements:** NEVER use `print()` in production code. 
- **Logging Engine:** Use Python's built-in `logging` module or a structured logger like `loguru`. 
- Include context in logs (e.g., `logger.info(f"Processing image {image_id} for user {user_id}")`).

## 6. Documentation & Comments
- These are not required for **MOST** functions and should generally be avoided. The code itself should be able to explain what it does.
- But for cases where we still do need add comments/docstrings, follow the standards given below:
  - **Docstrings:** Use Google-style docstrings for all classes and public functions. Briefly explain *what* it does, the arguments, and the return value.
  - **Inline Comments:** Only use inline comments to explain *why* a piece of code is written a certain way, not *what* it is doing (the code itself should explain the 'what').