import os
import sys
from flask import Flask
from prometheus_flask_exporter import PrometheusMetrics

sys.path.append("/libs")

app = Flask(__name__)
metrics = PrometheusMetrics(app)


@app.route("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "9100")))
