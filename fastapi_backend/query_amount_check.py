
import json
import math
from datetime import date, timedelta
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:8001"

# 获取实际账单
with urlopen(BASE_URL + "/records", timeout=15) as response:
    records = json.loads(response.read())["records"]

today = date.today()
yesterday = today - timedelta(days=1)
month_start = today.replace(day=1)

test_cases = [
    ("今天花了多少钱？", today, today, None, "total"),
    ("昨天花了多少钱？", yesterday, yesterday, None, "total"),
    ("本月花了多少钱？", month_start, today, None, "total"),
    ("本月餐饮花了多少钱？", month_start, today, "餐饮", "total"),
    ("本月交通花了多少钱？", month_start, today, "交通", "total"),
    ("本月消费了几笔？", month_start, today, None, "count"),
    ("本月平均每笔消费多少钱？", month_start, today, None, "average"),
]

passed = 0

print("========== 金额准确性测试 ==========")

for question, start, end, category, metric in test_cases:

    # 根据原始账单独立筛选
    matched = [
        r for r in records
        if start.isoformat() <= r["date"] <= end.isoformat()
        and (category is None or r["category"] == category)
    ]

    count = len(matched)
    total = sum(float(r["money"]) for r in matched)

    if metric == "count":
        expected = count
    elif metric == "average":
        expected = round(total / count, 2) if count else 0
    else:
        expected = round(total, 2)

    try:
        request = Request(
            BASE_URL + "/llm/query",
            data=json.dumps({"text": question}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urlopen(request, timeout=15) as response:
            result = json.loads(response.read())

        actual = result.get("result")

        if (
            result.get("success") is True
            and result.get("count") == count
            and isinstance(actual, (int, float))
            and math.isclose(actual, expected, abs_tol=0.000001)
        ):
            print(f"[通过] {question}")
            print(f"预期：{expected}，实际：{actual}")
            passed += 1
        else:
            print(f"[失败] {question}")
            print(f"预期：{expected}，实际：{actual}")

    except Exception as e:
        print(f"[异常] {question}: {e}")

print("==================================")
print(f"测试总数：{len(test_cases)}")
print(f"通过数量：{passed}")
print(f"失败数量：{len(test_cases) - passed}")
print(f"通过率：{passed / len(test_cases):.0%}")

if passed != len(test_cases):
    raise SystemExit(1)
