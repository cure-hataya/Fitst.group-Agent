
import json
from datetime import date, timedelta
from urllib.request import Request, urlopen

URL = "http://127.0.0.1:8001/llm/query"

today = date.today()
yesterday = today - timedelta(days=1)
week_start = today - timedelta(days=today.weekday())
month_start = today.replace(day=1)
last_month_end = month_start - timedelta(days=1)
last_month_start = last_month_end.replace(day=1)

test_cases = [
    ("今天花了多少钱？", today, today, "total"),
    ("昨天花了多少钱？", yesterday, yesterday, "total"),
    ("本周一共花了多少钱？", week_start, today, "total"),
    ("本月花了多少钱？", month_start, today, "total"),
    ("上个月花了多少钱？", last_month_start, last_month_end, "total"),
    ("本周一花了多少钱？", week_start, week_start, "total"),
    ("本周一到周二花了多少钱？", week_start,
     week_start + timedelta(days=1), "total"),
    ("昨天消费了几笔？", yesterday, yesterday, "count"),
    ("昨天平均每笔消费多少钱？", yesterday, yesterday, "average"),
    ("本月哪类消费最多？", month_start, today, "top_category"),
]

passed = 0

print("========== 自动化查询测试 ==========")

for question, start, end, metric in test_cases:
    try:
        request = Request(
            URL,
            data=json.dumps({"text": question}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urlopen(request, timeout=15) as response:
            result = json.loads(response.read())

        query = result.get("query", {})

        if (
            result.get("success") is True
            and query.get("start_date") == start.isoformat()
            and query.get("end_date") == end.isoformat()
            and query.get("metric") == metric
            and result.get("source") == "local-rule"
        ):
            print(f"[通过] {question}")
            passed += 1
        else:
            print(f"[失败] {question}")
            print("实际返回：", result)

    except Exception as e:
        print(f"[异常] {question}: {e}")

print("===================================")
print(f"测试总数：{len(test_cases)}")
print(f"通过数量：{passed}")
print(f"失败数量：{len(test_cases) - passed}")
print(f"通过率：{passed / len(test_cases):.0%}")
if passed != len(test_cases):
    raise SystemExit(1)