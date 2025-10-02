# Using a more recent stable version that handles virtual environments better
FROM apache/superset:latest-dev

USER root

# Set environment variable for Playwright
ENV PLAYWRIGHT_BROWSERS_PATH=/usr/local/share/playwright-browsers

# Install postgresql-client for pg_isready command
RUN apt-get update && apt-get install -y postgresql-client && rm -rf /var/lib/apt/lists/*

# Install essential packages for PostgreSQL support
RUN pip install --user psycopg2-binary pymssql Authlib openpyxl Pillow

# Copy custom configuration
COPY --chown=superset:superset superset_config.py /app/pythonpath/

# Create initialization script as root
RUN echo '#!/bin/bash\n\
echo "Waiting for metadata database to be ready..."\n\
while ! pg_isready -h metadata -p 5432 -U superset; do\n\
  sleep 1\n\
done\n\
\n\
echo "Initializing Superset database..."\n\
superset db upgrade\n\
\n\
echo "Creating admin user (if not exists)..."\n\
superset fab create-admin --username admin --firstname Admin --lastname User --email admin@superset.com --password admin || true\n\
\n\
echo "Loading examples (if not loaded)..."\n\
superset load_examples || true\n\
\n\
echo "Initializing roles and permissions..."\n\
superset init || true\n\
\n\
echo "Starting Superset..."\n\
exec superset run -p 8088 --with-threads --reload --debugger --host 0.0.0.0' > /app/init-superset.sh && \
    chmod +x /app/init-superset.sh && \
    chown superset:superset /app/init-superset.sh

# Switch back to the superset user
USER superset

# Set environment variable to use custom config
ENV SUPERSET_CONFIG_PATH=/app/pythonpath/superset_config.py

# Start Superset with initialization
CMD ["/app/init-superset.sh"]