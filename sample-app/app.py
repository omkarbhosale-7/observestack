import time
import random
import logging
from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from prometheus_flask_exporter import PrometheusMetrics

# ---------------- Logging setup ----------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger("observestack")

app = Flask(__name__)
metrics = PrometheusMetrics(app)
metrics.info('app_info', 'ObserveStack production sample app', version='2.0.0')

# ---------------- Custom Prometheus metrics ----------------
REQUEST_COUNT = Counter(
    'app_requests_total', 'Total requests received', ['endpoint', 'method', 'status']
)
REQUEST_LATENCY = Histogram(
    'app_request_latency_seconds', 'Request latency in seconds', ['endpoint'],
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10)
)
ACTIVE_REQUESTS = Gauge(
    'app_active_requests', 'Number of requests currently being processed'
)
ORDERS_PROCESSED = Counter(
    'business_orders_processed_total', 'Total number of orders processed', ['status']
)
QUEUE_DEPTH = Gauge(
    'business_queue_depth', 'Simulated background job queue depth'
)
ERROR_COUNT = Counter(
    'app_errors_total', 'Total application errors', ['endpoint', 'error_type']
)

# fake queue depth that fluctuates (simulates a real backlog)
_current_queue_depth = 5


def track_request(endpoint):
    """Decorator to track latency, active requests, and counts for any route."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            ACTIVE_REQUESTS.inc()
            start = time.time()
            status = "200"
            try:
                result = func(*args, **kwargs)
                if isinstance(result, tuple):
                    status = str(result[1])
                return result
            except Exception as e:
                status = "500"
                ERROR_COUNT.labels(endpoint=endpoint, error_type=type(e).__name__).inc()
                logger.exception(f"Error in {endpoint}: {e}")
                raise
            finally:
                duration = time.time() - start
                REQUEST_LATENCY.labels(endpoint=endpoint).observe(duration)
                REQUEST_COUNT.labels(endpoint=endpoint, method=request.method, status=status).inc()
                ACTIVE_REQUESTS.dec()
        wrapper.__name__ = func.__name__
        return wrapper
    return decorator


@app.route('/')
def home():
    logger.info("Home endpoint hit")
    return jsonify(message="ObserveStack production app running", status="ok")


@app.route('/health')
def health():
    return jsonify(status="healthy", timestamp=time.time()), 200


@app.route('/ready')
def ready():
    # simulate a readiness check that depends on a "dependency"
    dependency_ok = random.random() > 0.05  # 5% chance dependency is down
    if dependency_ok:
        return jsonify(status="ready"), 200
    return jsonify(status="not_ready", reason="dependency_unavailable"), 503


@app.route('/work')
@track_request('/work')
def work():
    # simulate variable-latency workload (e.g. DB query / external API)
    delay = random.expovariate(1 / 0.4)  # avg ~0.4s, occasional long tail
    delay = min(delay, 4.0)
    time.sleep(delay)
    logger.info(f"/work completed in {delay:.3f}s")
    return jsonify(message="work complete", duration=round(delay, 3))


@app.route('/orders', methods=['POST'])
@track_request('/orders')
def create_order():
    global _current_queue_depth
    # simulate order processing with occasional failures
    success = random.random() > 0.1  # 10% failure rate
    _current_queue_depth = max(0, _current_queue_depth + random.choice([-1, 0, 1, 2]))
    QUEUE_DEPTH.set(_current_queue_depth)

    if success:
        ORDERS_PROCESSED.labels(status="success").inc()
        logger.info("Order processed successfully")
        return jsonify(message="order created", status="success"), 201
    else:
        ORDERS_PROCESSED.labels(status="failed").inc()
        logger.warning("Order processing failed")
        return jsonify(message="order failed", status="failed"), 500


@app.route('/error')
@track_request('/error')
def error():
    # deliberately raises an exception for alert-testing purposes
    logger.error("Simulated error endpoint triggered")
    raise ValueError("Simulated failure for alert testing")


@app.route('/load')
@track_request('/load')
def load():
    # CPU-bound simulated load (useful for testing CPU alerts)
    n = int(request.args.get('n', 1_000_000))
    total = sum(i * i for i in range(n))
    return jsonify(message="load complete", result_sample=total % 1000)


@app.errorhandler(500)
def handle_500(e):
    return jsonify(error="internal_server_error", detail=str(e)), 500


if __name__ == '__main__':
    logger.info("Starting ObserveStack sample app on port 5000")
    app.run(host='0.0.0.0', port=5000, threaded=True)