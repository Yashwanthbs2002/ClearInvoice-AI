# The whole app in one image: the API and the dashboard.
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv/clearinvoice

# Packages come first. Docker keeps this slow part until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# The app runs as a normal user, not as root.
RUN useradd --create-home appuser
USER appuser

# Save the small search model in the image, so the app does not download it at every start.
RUN python -c "from chromadb.utils.embedding_functions import DefaultEmbeddingFunction as Model; Model()(['hello'])"

COPY . .

# Only the dashboard is open to the outside. The API stays inside the container.
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0 STREAMLIT_SERVER_PORT=8510 STREAMLIT_SERVER_HEADLESS=true
EXPOSE 8510
CMD ["python", "scripts/start_container.py"]
