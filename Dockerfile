FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY support_agent/ support_agent/
COPY mcp_server/ mcp_server/
COPY webapp/ webapp/

# Cloud Run sets PORT; webapp/server.py reads it and binds 0.0.0.0 accordingly.
CMD ["python3", "webapp/server.py"]
