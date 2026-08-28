#!/bin/bash
BASE_URL="http://localhost:8000"

echo "=== 1. CREATE Todo ==="
curl -X POST "$BASE_URL/todos" -H "Content-Type: application/json" -d '{"title": "Hoc FastAPI", "description": "Lam homework"}'
echo -e "\n"

echo "=== 2. CREATE Todo with completed=True ==="
curl -X POST "$BASE_URL/todos" -H "Content-Type: application/json" -d '{"title": "Di cho", "description": "Mua rau", "completed": true}'
echo -e "\n"

echo "=== 3. GET LIST ==="
curl -X GET "$BASE_URL/todos"
echo -e "\n"

echo "=== 4. GET DETAIL id=1 ==="
curl -X GET "$BASE_URL/todos/1"
echo -e "\n"

echo "=== 5. UPDATE id=1 ==="
curl -X PUT "$BASE_URL/todos/1" -H "Content-Type: application/json" -d '{"completed": true}'
echo -e "\n"

echo "=== 6. DELETE id=2 ==="
curl -X DELETE "$BASE_URL/todos/2"
echo -e "\n"

echo "=== 7. GET LIST after delete ==="
curl -X GET "$BASE_URL/todos"
echo -e "\n"

echo "=== 8. HEALTH CHECKS ==="
curl -X GET "$BASE_URL/health/live"
echo -e "\n"
curl -X GET "$BASE_URL/health/ready"
echo -e "\n"
