FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create entrypoint script
COPY scripts/entrypoint.sh /entrypoint.sh

# Create non-root user for security and set permissions
RUN useradd --create-home --shell /bin/bash app \
    && chown -R app:app /app \
    && chmod +x /entrypoint.sh
USER app

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Run the application with proper initialization
ENTRYPOINT ["/entrypoint.sh"]
CMD ["python", "app.py"]
