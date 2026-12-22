FROM python:3.12-slim
WORKDIR /desk
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m analyst
COPY --chown=analyst:analyst . .
USER analyst
CMD ["python","-m","uvicorn","app.api:app","--host","0.0.0.0","--port","8000"]
