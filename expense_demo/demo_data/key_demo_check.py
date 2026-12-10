"""有 Key 模式自检：把演示素材逐项送入后端，打印「输入 → 输出」对照。

用途：配置 DASHSCOPE_API_KEY 并重启服务后，一键验证文字记账 / 小票 OCR /
语音 ASR / 自然语言查账 / 统计五条链路是否真正走通模型，并留下可当场展示的
输入输出结果。

前置条件：
  1. 项目根目录 .env 里已填入有效的 DASHSCOPE_API_KEY（sk- 开头）；
  2. 后端已用「带 Key 的环境」重启（run_all.py 或 Docker compose 均可）；
  3. 依赖已安装（requests 或 urllib，本脚本只用标准库 urllib，无需额外安装）。

用法：
    python expense_demo/demo_data/key_demo_check.py
    BACKEND_BASE_URL=http://127.0.0.1:8001 python expense_demo/demo_data/key_demo_check.py
    python expense_demo/demo_data/key_demo_check.py --import-demo   # 顺带导入 31 笔 CSV

无 Key 时脚本仍可运行：OCR / 语音接口会返回 NO_KEY，脚本会明确告诉你
需要先配置 Key，而不会报错退出。
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = os.getenv("BACKEND_BASE_URL", "http://127.0.0.1:8001").rstrip("/")

# 演示素材（与《演示数据使用说明.md》一致）
RECEIPTS = ["receipt_coffee.png", "receipt_market.png", "receipt_payment.png"]
VOICES = [
    ("voice_demo.wav", "今天午饭二十五元"),
    ("voice_taxi.wav", "昨天打车三十二块五，滴滴出行"),
    ("voice_coffee.wav", "今天下午在星巴克喝咖啡，花了二十八块"),
]
QUERIES = [
    "这个月吃饭花了多少",
    "这个月哪类花得最多",
    "上个月交通支出总共多少",
]
TEXTS = ["今天午饭25，和同事AA", "昨天打车32.5元"]


def _post_json(path: str, payload: dict, params: dict | None = None):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _post_file(path: str, file: Path):
    boundary = "----demo boundary 7f3a"
    ctype = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
    if file.suffix.lower() == ".wav":
        ctype = "audio/wav"
    body = bytearray()
    body += f"--{boundary}\r\n".encode()
    body += (
        f'Content-Disposition: form-data; name="file"; filename="{file.name}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n"
    ).encode()
    body += file.read_bytes()
    body += f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        BASE + path,
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get(path: str, params: dict | None = None):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fmt(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)


def check_health():
    print("== 0. 服务健康检查 ==")
    try:
        with urllib.request.urlopen(BASE + "/", timeout=10) as resp:
            print(f"   GET / -> HTTP {resp.status}  后端 {BASE}")
        return True
    except Exception as exc:
        print(f"   ✗ 无法连接后端 {BASE}: {exc}")
        print("   请先启动：python run_all.py 或 docker compose up -d")
        return False


def check_key_mode():
    """用一次 OCR 探测当前是否处于有 Key 模式。"""
    print("\n== 1. 当前模式探测（小票 OCR）==")
    sample = HERE / RECEIPTS[0]
    try:
        result = _post_file("/ocr/recognize", sample)
    except urllib.error.HTTPError as exc:
        print(f"   HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')}")
        return False
    code = (result.get("error") or {}).get("code")
    if code == "NO_KEY":
        print("   ⚠ 当前为【无 Key 模式】：服务端未配置有效 DASHSCOPE_API_KEY")
        print(f"   输入：{sample.name}  →  输出：{_fmt(result)}")
        print("   → 请按《有Key测试与演示指南.md》配置 Key 并重启服务后重跑本脚本。")
        return False
    if result.get("ok"):
        print("   ✓ 当前为【有 Key 模式】，模型识别链路可用。")
        print(f"   输入：{sample.name}")
        print(f"   输出：{_fmt(result)}")
        return True
    print(f"   识别返回异常：{_fmt(result)}")
    return False


def check_ocr():
    print("\n== 2. 小票 / 支付截图 OCR（输入图片 → 输出结构化草稿）==")
    for name in RECEIPTS:
        f = HERE / name
        if not f.is_file():
            print(f"   - 跳过 {name}（文件不存在）")
            continue
        try:
            r = _post_file("/ocr/recognize", f)
            if r.get("ok"):
                print(f"   输入：{name}")
                print(
                    f"   输出：金额={r.get('amount')} 商户={r.get('merchant')} "
                    f"类别={r.get('category')} 日期={r.get('occurred_on')} "
                    f"置信度={r.get('confidence')}"
                )
            else:
                print(f"   输入：{name}  →  输出：{_fmt(r)}")
        except Exception as exc:
            print(f"   ✗ {name}: {exc}")


def check_asr():
    print("\n== 3. 语音 ASR（输入录音 → 输出转写 + 结构化草稿）==")
    for name, expect in VOICES:
        f = HERE / name
        if not f.is_file():
            print(f"   - 跳过 {name}（文件不存在）")
            continue
        try:
            r = _post_file("/ocr/transcribe", f)
            if r.get("ok"):
                print(f"   输入：{name}（预期话术：{expect}）")
                print(
                    f"   输出：转写={r.get('raw')} 金额={r.get('amount')} "
                    f"类别={r.get('category')} 日期={r.get('occurred_on')}"
                )
            else:
                print(f"   输入：{name}  →  输出：{_fmt(r)}")
        except Exception as exc:
            print(f"   ✗ {name}: {exc}")


def check_text():
    print("\n== 4. 自然语言记账（输入一句话 /llm/recognize → 输出结构化条件）==")
    for text in TEXTS:
        try:
            r = _post_json("/llm/recognize", {"text": text})
            data = r.get("data", r)
            bill = data.get("bill", data)
            print(f"   输入：{text}")
            print(f"   输出：{_fmt(bill)}")
        except Exception as exc:
            print(f"   ✗ {text}: {exc}")


def check_query():
    print("\n== 5. 自然语言查账（输入问题 → 输出查账条件 + 本地计算答复）==")
    for q in QUERIES:
        try:
            r = _post_json("/llm/query", {"text": q})
            data = r.get("data", r)
            print(f"   输入：{q}")
            print(f"   输出：{_fmt(data)}")
        except Exception as exc:
            print(f"   ✗ {q}: {exc}")


def check_stats():
    print("\n== 6. 统计输出（/api/stats → 本地聚合结果）==")
    try:
        r = _get("/api/stats", {"period": "month"})
        print(
            f"   period={r.get('range_label')} 总额={r.get('total')} "
            f"笔数={r.get('count')} 主要类别={r.get('top_category')} "
            f"类别分布={_fmt([c.get('label') for c in r.get('categories', [])])}"
        )
    except Exception as exc:
        print(f"   ✗ /api/stats: {exc}")


def import_demo():
    print("\n== 附：导入 31 笔演示数据 ==")
    script = HERE / "import_demo_csv.py"
    rc = os.system(f'"{sys.executable}" "{script}"')
    print(f"   导入脚本退出码：{rc}")


def main():
    parser = argparse.ArgumentParser(description="有 Key 模式演示自检")
    parser.add_argument("--import-demo", action="store_true", help="顺便导入 31 笔 CSV 演示数据")
    args = parser.parse_args()

    print(f"后端地址：{BASE}")
    if not check_health():
        sys.exit(1)
    has_key = check_key_mode()
    if args.import_demo:
        import_demo()
    check_ocr()
    check_asr()
    check_text()
    check_query()
    check_stats()
    print("\n== 小结 ==")
    if has_key:
        print("   有 Key 链路已跑通。上面每一步的「输入 → 输出」即可用于现场演示。")
        print("   提示：识别草稿需在页面弹窗里点「确认」才真正入库（本脚本只验证识别，不入库）。")
    else:
        print("   当前为无 Key 模式，OCR / ASR 返回 NO_KEY；文字记账与查账走本地规则。")
        print("   配置有效 Key 并重启服务后重跑，即可看到模型识别的真实输出。")


if __name__ == "__main__":
    main()
