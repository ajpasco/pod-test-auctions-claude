# The deliberately broken release of the rollback proof: the API of the commit under test, with a
# migration that adds a column and every bid failing with a 500. Its health checks still pass, as a
# real broken release's can. For the proof setup only.
ARG BASE
FROM ${BASE}
COPY add_column.py broken.py.in /tmp/
RUN head=$(python -c "from alembic.config import Config; from alembic.script import ScriptDirectory; print(ScriptDirectory.from_config(Config('alembic.ini')).get_revision('app@head').revision)") \
    && sed "s/@APP_HEAD@/$head/" /tmp/add_column.py >alembic/versions/9000_proof_release_column.py \
    && cat /tmp/broken.py.in >>app/main.py
