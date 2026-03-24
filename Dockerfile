FROM python:3.12-slim
RUN apt-get update && apt-get install -y gcc
WORKDIR /app
COPY . .
RUN pip install ccxt pandas matplotlib praw tweepy joblib scikit-learn
CMD ["python3", "enhanced_aether.py"]
