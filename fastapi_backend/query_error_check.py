
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

URL = "http://127.0.0.1:8001/llm/query"

test_cases = [
    ("空字符串", {"text": ""}, 400),
    ("纯空格", {"text": "   "}, 400),
    ("缺少字段", {"other": "测试"}, 422),
    ("数字输入", {"text": 123}, 422),
    ("null输入", {"text": None}, 422),
]

passed = 0

print("========== 异常输入自动化测试 ==========")

for name, payload, expected_status in test_cases:
    try:
        request = Request(
            URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urlopen(request, timeout=15) as response:
            status = response.status
            result = json.loads(response.read())

    except HTTPError as e:
        status = e.code
        result = json.loads(e.read())

    except Exception as e:
        print(f"[异常] {name}: {e}")
        continue

    if (
        status == expected_status
        and result.get("success") is False
    ):
        print(f"[通过] {name}，HTTP {status}")
        passed += 1
    else:
        print(f"[失败] {name}")
        print("实际状态码：", status)
        print("实际返回：", result)

print("======================================")
print(f"测试总数：{len(test_cases)}")
print(f"通过数量：{passed}")
print(f"失败数量：{len(test_cases) - passed}")
print(f"通过率：{passed / len(test_cases):.0%}")

if passed != len(test_cases):
    raise SystemExit(1)
