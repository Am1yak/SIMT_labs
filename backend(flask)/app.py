import os
from flask import Flask
import redis

app = Flask(__name__)

redis_host = os.getenv("REDIS_HOST", 'redis')
redis_db = redis.Redis(host=redis_host, port=6379, decode_responses=True)

@app.route('/')
@app.route('/ping')
def ping():
    hits= redis_db.incr('hits')
    return {'status': 'pong',
            'hits': hits}

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=8000)