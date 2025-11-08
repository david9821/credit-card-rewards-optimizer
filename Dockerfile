# --- Builder Stage ---
# This stage installs dependencies
FROM python:3.12-slim AS builder

# Install uv
RUN pip install uv

WORKDIR /app

# Copy only the dependency file
COPY pyproject.toml .

# Create the venv
RUN uv venv /opt/venv

# 1. Compile pyproject.toml into a requirements.txt lock file
# 2. Activate the venv and sync dependencies from the lock file
RUN uv pip compile pyproject.toml -o requirements.txt && \
    . /opt/venv/bin/activate && \
    uv pip sync requirements.txt

# --- Runner Stage ---
# This stage builds the final, lightweight image
FROM python:3.12-slim

WORKDIR /app

# Copy the virtual environment from the builder
COPY --from=builder /opt/venv /opt/venv

# Copy your application code (app.py, pages/, assets/, etc.)
COPY . .

# Set the PATH to use the venv's Python/Gunicorn
ENV PATH="/opt/venv/bin:$PATH"

# Expose the port Dash runs on
EXPOSE 8050

# The command to run your app
# Assumes your main file is app.py and the server variable is 'server'
CMD ["gunicorn", "app:server", "--bind", "0.0.0.0:8050"]