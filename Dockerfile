# --- Builder Stage ---
FROM python:3.12-slim AS builder

# install uv
RUN pip install uv

WORKDIR /app

# Copy dependency file
COPY pyproject.toml .

# Create the venv
RUN uv venv /opt/venv

# Compile and install dependencies
RUN uv pip compile pyproject.toml -o requirements.txt && \
    . /opt/venv/bin/activate && \
    uv pip install -r requirements.txt

# --- Runner Stage ---
FROM python:3.12-slim

WORKDIR /app

# Copy venv from builder
COPY --from=builder /opt/venv /opt/venv

# Copy app code
COPY . .

# Set PATH 
ENV PATH="/opt/venv/bin:$PATH"

# Expose port
EXPOSE 8050

# Run app
CMD ["gunicorn", "app:server", "--bind", "0.0.0.0:8050"]