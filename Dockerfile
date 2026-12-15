FROM python:3.11-slim
WORKDIR /app

COPY 20_AI_Agent_Deployment/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY 20_AI_Agent_Deployment /app/20_AI_Agent_Deployment

WORKDIR /app/20_AI_Agent_Deployment

EXPOSE 8001
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]