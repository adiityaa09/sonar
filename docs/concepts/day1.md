# Day 1 foundations

FastAPI maps an HTTP method and path to a Python function. A GET request to
/health returns a small JSON response. This tells you the API can respond
even when Postgres is offline. The unit test sends a request directly to the
application in memory, so it needs no server or network.

Docker Compose starts Postgres with pgvector available. A bind mount keeps
database files on D even if the container is replaced. The host port can
change while the container continues listening on 5432.

Pydantic Settings reads the root .env and checks types before the app connects.
SQLAlchemy's engine manages connections. A session groups changes into a
transaction. You can commit to keep changes or roll back to discard them.

Each Track maps to a row in tracks. The primary key identifies that row.
A unique source_id prevents duplicate catalog IDs, and a check constraint
limits split to train or test. The database enforces these rules for every writer.

The initialization script enables vector support and creates missing tables.
Running it again is safe. Changing an existing column later requires a schema
change because create_all only creates missing tables.

Integration tests use a real database to exercise these rules. The test session
closes without committing, so its sample track disappears.
