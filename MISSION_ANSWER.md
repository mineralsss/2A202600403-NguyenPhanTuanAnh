
# Day 12 Lab - Mission Answers

## Part 1: Localhost vs Production

### Exercise 1.1: Anti-patterns found
1. API key hardcode trong code. Nếu push lên GitHub → key bị lộ ngay lập tức
2. Không có config management
3. Không có health check endpoint
Nếu agent crash, platform không biết để restart
4. Port cố định — không đọc từ environment
Trên Railway/Render, PORT được inject qua env var

...

### Exercise 1.3: Comparison table
| Feature | Develop | Production | Why Important? |
|---------|---------|------------|----------------|
| Config | Hardcode | Env vars | Trên Railway/Render, PORT được inject qua env var |
| Health check | Không | Có | Phải có để check nếu agent dead thì biết để restart |
| Logging | print() | JSON | dễ parse trong log aggregator (Datadog, Loki...) |
| Shutdown | Đột ngột | Graceful | Đợi process hoàn thành, tránh cắt ngang mất dữ liệu |


## Part 2: Docker

### Exercise 2.1: Dockerfile questions
1. Base image: Base image là là một khuôn mẫu (template) chỉ đọc (read-only) chứa mã nguồn, thư viện, phụ thuộc và các cấu hình cần thiết để chạy ứng dụng
2. Working directory: Là root folder, là thư mục mặc định nơi các câu lệnh RUN, CMD, ENTRYPOINT, COPY và ADD sẽ thực thi hoặc sao chép tệp tin vào bên trong container
...

### Exercise 2.3: Image size comparison
- Develop: 1660 MB
- Production: 236 MB
- Difference: ~85.78%

## Part 3: Cloud Deployment

### Exercise 3.1: Railway deployment
- URL: https://luminous-enthusiasm-production.up.railway.app
- Screenshot: [Link to screenshot in repo](evidence\evidence.png)

## Part 4: API Security

### Exercise 4.1-4.3: Test results
## 4.1
without key: 
```bash
{"detail":[{"type":"missing","loc":["query","question"],"msg":"Field required","input":null}]}
``` 
with key:
```python 
{"detail":[{"type":"missing","loc":["query","question"],"msg":"Field required","input":null}]}
```
## 4.2
# 2. Get token
```bash
curl http://localhost:8000/token -X POST \
  -H "Content-Type: application/json" \
  -d '{"username": "teacher", "password": "teach456"}'
```
returns
```bash
{"access_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZWFjaGVyIiwicm9sZSI6ImFkbWluIiwiaWF0IjoxNzc2NDE4MDk3LCJleHAiOjE3NzY0MjE2OTd9.a4r0lzL65YtVQxwcYjG5Ubz85d25y8YdZbmRtIwswSY","token_type":"bearer","expires_in_minutes":60,"hint":"Include in header: Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."}
```
# 3. Calling API with token
```bash
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZWFjaGVyIiwicm9sZSI6ImFkbWluIiwiaWF0IjoxNzc2NDE4MDk3LCJleHAiOjE3NzY0MjE2OTd9.a4r0lzL65YtVQxwcYjG5Ubz85d25y8YdZbmRtIwswSY"

curl http://localhost:8000/ask -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question": "Explain JWT"}'
```
returns
```bash
{"question":"Explain JWT","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":99,"budget_remaining_usd":2.1e-05}}
```
## 4.3 Rate limiting
Kỹ thuật đang được dùng là `In-Memory Sliding Window rate limiter`
Max request là 10 req/min
Nếu muốn bypass admin thì đăng nhập bằng account admin, limit sẽ lên 100 req/min

Test account teacher:
```bash
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZWFjaGVyIiwicm9sZSI6ImFkbWluIiwiaWF0IjoxNzc2NDE4MDk3LCJleHAiOjE3NzY0MjE2OTd9.a4r0lzL65YtVQxwcYjG5Ubz85d25y8YdZbmRtIwswSY"
for i in {1..20}; do
  curl http://localhost:8000/ask -X POST \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"question": "Test '$i'"}'
  echo ""
done
```
returns:
```bash
{"question":"Test 1","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận.","usage":{"requests_remaining":99,"budget_remaining_usd":4e-05}}
{"question":"Test 2","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận.","usage":{"requests_remaining":98,"budget_remaining_usd":5.8e-05}}
{"question":"Test 3","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":97,"budget_remaining_usd":7.9e-05}}
{"question":"Test 4","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":96,"budget_remaining_usd":0.0001}}
{"question":"Test 5","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":95,"budget_remaining_usd":0.000116}}
{"question":"Test 6","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận.","usage":{"requests_remaining":94,"budget_remaining_usd":0.000135}}
{"question":"Test 7","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":93,"budget_remaining_usd":0.000156}}
{"question":"Test 8","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":92,"budget_remaining_usd":0.000177}}
{"question":"Test 9","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":91,"budget_remaining_usd":0.000198}}
{"question":"Test 10","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":90,"budget_remaining_usd":0.000214}}
{"question":"Test 11","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":89,"budget_remaining_usd":0.00023}}
{"question":"Test 12","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận.","usage":{"requests_remaining":88,"budget_remaining_usd":0.000249}}
{"question":"Test 13","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":87,"budget_remaining_usd":0.00027}}
{"question":"Test 14","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":86,"budget_remaining_usd":0.000286}}
{"question":"Test 15","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":85,"budget_remaining_usd":0.000307}}
{"question":"Test 16","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":84,"budget_remaining_usd":0.000328}}
{"question":"Test 17","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận.","usage":{"requests_remaining":83,"budget_remaining_usd":0.000347}}
{"question":"Test 18","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":82,"budget_remaining_usd":0.000368}}
{"question":"Test 19","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":81,"budget_remaining_usd":0.000389}}
{"question":"Test 20","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận.","usage":{"requests_remaining":80,"budget_remaining_usd":0.000407}}
```
Test bằng account tự thêm `limited_user`, `daily_limit` là 5:
```bash
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJsaW1pdGVkX3VzZXIiLCJyb2xlIjoidXNlciIsImlhdCI6MTc3NjQxOTYyMywiZXhwIjoxNzc2NDIzMjIzfQ.mOOlOmseCqe6NrnA08M6WfEa0iwRQnUtzmT7BqTaX5E"

for i in {1..20}; do
  curl http://localhost:8000/ask -X POST \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"question": "Test '$i'"}'
  echo ""
done
```
returns:
```bash
{"question":"Test 1","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận.","usage":{"requests_remaining":8,"budget_remaining_usd":4e-05}}
{"question":"Test 2","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":7,"budget_remaining_usd":6.1e-05}}
{"question":"Test 3","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận.","usage":{"requests_remaining":6,"budget_remaining_usd":7.9e-05}}
{"question":"Test 4","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":5,"budget_remaining_usd":9.5e-05}}
{"question":"Test 5","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":4,"budget_remaining_usd":0.000116}}
{"question":"Test 6","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":3,"budget_remaining_usd":0.000133}}
{"question":"Test 7","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":2,"budget_remaining_usd":0.000149}}
{"question":"Test 8","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":1,"budget_remaining_usd":0.000165}}
{"question":"Test 9","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":0,"budget_remaining_usd":0.000181}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}
{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":46}}

```
### Exercise 4.4: Cost guard implementation
```python
import os
import redis
from datetime import datetime, timezone

REDIS_URL = os.getenv("REDIS_URL")
if REDIS_URL:
  r = redis.from_url(REDIS_URL, decode_responses=True)
else:
  r = redis.Redis(
      host=os.getenv("REDIS_HOST", "localhost"),
      port=int(os.getenv("REDIS_PORT", "6379")),
      password=os.getenv("REDIS_PASSWORD"),
      decode_responses=True,
  )


def check_budget(user_id: str, estimated_cost: float) -> bool:
  """
    Return True nếu còn budget, False nếu vượt.
    
    Logic:
    - Mỗi user có budget $10/tháng
    - Track spending trong Redis
    - Reset đầu tháng
  """
  monthly_budget_usd = 10.0
  now = datetime.now(timezone.utc)
  month_key = now.strftime("%Y-%m")
  key = f"budget:{user_id}:{month_key}"

  current_spend = float(r.get(key) or 0.0)
  if current_spend + estimated_cost > monthly_budget_usd:
    return False

  r.incrbyfloat(key, estimated_cost)

  return True
```

## Part 5: Scaling & Reliability

### Exercise 5.1-5.5: Implementation notes
[Your explanations and test results]

## 5.1: Health checks

```python 
@app.get("/health")
def health():
    """
    LIVENESS PROBE — "Agent có còn sống không?"

    Cloud platform (Railway, Render, K8s) gọi endpoint này định kỳ.
    Nếu trả về non-200 hoặc timeout → platform restart container.

    Nên trả về:
    - status: "ok" hoặc "degraded"
    - uptime: seconds
    - version: để biết đang chạy version nào
    """
    uptime = round(time.time() - START_TIME, 1)

    # Kiểm tra dependencies quan trọng
    checks = {}

    # Check memory (ví dụ đơn giản)
    try:
        import psutil
        mem = psutil.virtual_memory()
        checks["memory"] = {
            "status": "ok" if mem.percent < 90 else "degraded",
            "used_percent": mem.percent,
        }
    except ImportError:
        checks["memory"] = {"status": "ok", "note": "psutil not installed"}

    overall_status = "ok" if all(
        v.get("status") == "ok" for v in checks.values()
    ) else "degraded"

    return {
        "status": overall_status,
        "uptime_seconds": uptime,
        "version": "1.0.0",
        "environment": os.getenv("ENVIRONMENT", "development"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
    }
```
## 5.2: Graceful shutdown
```python
import signal
import sys

def shutdown_handler(signum, frame):
  """Handle SIGTERM from container orchestrator"""
  # TODO:
  # 1. Stop accepting new requests
  # 2. Finish current requests
  # 3. Close connections
  # 4. Exit
  global shutdown_requested
  print(f"Received signal {signum}, initiating graceful shutdown...")
  shutdown_requested = True  # Signal main loop to stop


signal.signal(signal.SIGTERM, shutdown_handler)
```
test:
```bash
python app.py &
APP_PID=$!

curl -X POST "http://localhost:8000/ask?question=Long%20task" &
kill -TERM "$APP_PID"
```
returns:
```bash
[1] 647
```
## 5.3
Log
```bash
(test) C:\Users\tuana\Documents\day12_ha-tang-cloud_va_deployment\05-scaling-reliability\production>python app.py
✅ Connected to Redis
INFO:     Will watch for changes in these directories: ['C:\\Users\\tuana\\Documents\\day12_ha-tang-cloud_va_deployment\\05-scaling-reliability\\production']
INFO:     Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
INFO:     Started reloader process [25648] using WatchFiles
✅ Connected to Redis
✅ Connected to Redis
INFO:     Started server process [17372]
INFO:     Waiting for application startup.
INFO:app:Starting instance instance-907c55
INFO:app:Storage: Redis ✅
INFO:     Application startup complete.
```

## 5.4
```bash
PS C:\Users\tuanadocker compose up --scale agent=3_deployment\05-scaling-reliability\production> 
[+] up 5/5
 ✔ Container production-redis-1 Running                                                                                       0.0s
 ✔ Container production-agent-1 Running                                                                                       0.0s
 ✔ Container production-agent-2 Running                                                                                       0.0s
 ✔ Container production-agent-3 Running                                                                                       0.0s
 ✔ Container production-nginx-1 Running                                                                                       0.0s
Attaching to agent-1, agent-2, agent-3, nginx-1, redis-1
Container production-redis-1 Waiting 
Container production-redis-1 Healthy 
agent-2  | INFO:     127.0.0.1:58972 - "GET /health HTTP/1.1" 200 OK
agent-1  | INFO:     127.0.0.1:58976 - "GET /health HTTP/1.1" 200 OK
agent-3  | INFO:     127.0.0.1:58992 - "GET /health HTTP/1.1" 200 OK
```
[logs](05-scaling-reliability\production\logs.txt)

## 5.5
```bash
============================================================
Stateless Scaling Demo
============================================================

Session ID: d4981be3-a238-4ee4-834a-be9bd1137799

Request 1: [instance-f56d52]
  Q: What is Docker?
  A: Container là cách đóng gói app để chạy ở mọi nơi. Build once, run anywhere!...

Request 2: [instance-c074e6]
  Q: Why do we need containers?
  A: Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ O...

Request 3: [instance-409741]
  Q: What is Kubernetes?
  A: Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé....

Request 4: [instance-f56d52]
  Q: How does load balancing work?
  A: Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận....

Request 5: [instance-c074e6]
  Q: What is Redis used for?
  A: Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ O...

------------------------------------------------------------
Total requests: 5
Instances used: {'instance-f56d52', 'instance-c074e6', 'instance-409741'}
✅ All requests served despite different instances!

--- Conversation History ---
Total messages: 10
  [user]: What is Docker?...
  [assistant]: Container là cách đóng gói app để chạy ở mọi nơi. Build once...
  [user]: Why do we need containers?...
  [assistant]: Đây là câu trả lời từ AI agent (mock). Trong production, đây...
  [user]: What is Kubernetes?...
  [assistant]: Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đ...
  [user]: How does load balancing work?...
  [assistant]: Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã đư...
  [user]: What is Redis used for?...
  [assistant]: Đây là câu trả lời từ AI agent (mock). Trong production, đây...

✅ Session history preserved across all instances via Redis!
```
## Part 6: Final Project
Public Link: `https://chic-renewal-production-48c8.up.railway.app/`

These are all the endpoints
```bash
GET /health — Health check (no auth needed)
GET /ready — Readiness check
POST /ask — Main API endpoint (requires API key)
```
You can use this key to test it
```bash
AGENT_API_KEY=sk-agent-7f2d9c8e4a1b6f3e9d2c5a8b1f4e7d9c
```
---

