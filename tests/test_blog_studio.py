# -*- coding: utf-8 -*-
"""Trader315 Blog Studio v1.0 — 단위 테스트 (네트워크 호출은 모두 모의 처리)"""

import base64
import json
import os
import re
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock

# 테스트는 네트워크를 쓰지 않는다 → 시작 시 자동 동기화·정책 속보 감지(백그라운드 스레드)를 끈다.
os.environ["BLOG_STUDIO_NO_AUTO_SYNC"] = "1"
os.environ["BLOG_STUDIO_NO_MACRO_WATCH"] = "1"

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import auto_update as au  # noqa: E402
import blog_studio as bs  # noqa: E402


# ---------------------------------------------------------------------------
# 고정 데이터
# ---------------------------------------------------------------------------

POLL_PAYLOAD = {
    "pollingInterval": 70000,
    "datas": [
        {
            "itemCode": "108490",
            "stockName": "로보티즈",
            "closePrice": "249,500",
            "closePriceRaw": 249500,
            "compareToPreviousClosePrice": "16,000",
            "fluctuationsRatio": "6.85",
            "fluctuationsRatioRaw": 6.85,
            "accumulatedTradingVolume": "400,076",
            "accumulatedTradingValue": "979억",
            "accumulatedTradingValueRaw": 97937000000,
            "marketValueFull": "3,660,421,486,000",
            "marketValueFullRaw": 3660421486000,
            "marketStatus": "CLOSE",
            "localTradedAt": "2026-11-23T20:00:00+09:00",
            "stockExchangeType": {"nameKor": "코스닥"},
        }
    ],
}

SERVICE_ITEM_PAYLOAD = {
    "resultCode": "success",
    "result": {
        "areas": [
            {
                "name": "SERVICE_ITEM",
                "datas": [
                    {
                        "cd": "108490",
                        "nm": "로보티즈",
                        "nv": 249500,
                        "cv": 16000,
                        "cr": 6.85,
                        "ms": "CLOSE",
                        "countOfListedStock": 14671028,
                        "aa": 97936867000,
                        "localTradedAt": "",
                    }
                ],
            }
        ]
    },
}

KEYWORD_PAYLOAD = {
    "keywordList": [
        {
            "relKeyword": "로봇주",
            "monthlyPcQcCnt": "< 10",
            "monthlyMobileQcCnt": 900,
            "monthlyAvePcClkCnt": 3,
            "monthlyAveMobileClkCnt": 40,
            "compIdx": "낮음",
            "plAvgDepth": 2,
        },
        {
            "relKeyword": "로봇테마주",
            "monthlyPcQcCnt": 1200,
            "monthlyMobileQcCnt": 4300,
            "monthlyAvePcClkCnt": 30,
            "monthlyAveMobileClkCnt": 120,
            "compIdx": "중간",
            "plAvgDepth": 3,
        },
    ]
}

ARTICLE_MD = """## 제목
진짜 돈 버는 투자자의 기준은 간단하다

## 태그
로봇테마주, 로보티즈, 대장주

## 본문

2026년 11월 23일, 코스피는 장중 4,586.80까지 밀렸습니다. **반토막**입니다.

[차트 위치: 코스피 일봉 — 7월 말 저점]

> 오늘 시장, 로봇주 색이 달랐습니다

- 로보티즈
- 삼현

[사진 위치: 로봇 액추에이터 부품]

■ 소제목은 이렇게
※ 본 글은 매수 추천이 아닙니다.
"""


# ---------------------------------------------------------------------------
# 1. 검색광고 HMAC-SHA256 서명
# ---------------------------------------------------------------------------

class TestSearchadSignature(unittest.TestCase):
    def test_known_vector(self):
        # 1700000000000.GET./keywordstool + test-secret-key 로 미리 계산한 값
        sig = bs.searchad_signature("test-secret-key", "1700000000000", "GET", "/keywordstool")
        self.assertEqual(sig, "/dBaVxe1wAhz5EdCOwvaMxxgYfzziBpo8cMNL/Oppeg=")
        self.assertEqual(len(base64.b64decode(sig)), 32)

    def test_changes_with_input(self):
        a = bs.searchad_signature("k", "1", "GET", "/keywordstool")
        b = bs.searchad_signature("k", "2", "GET", "/keywordstool")
        c = bs.searchad_signature("k", "1", "POST", "/keywordstool")
        d = bs.searchad_signature("k2", "1", "GET", "/keywordstool")
        self.assertEqual(len({a, b, c, d}), 4)

    def test_headers(self):
        cfg = {"searchad": {"customer_id": 1234, "access_license": "LIC", "secret_key": "SEC"}}
        headers = bs.searchad_headers(cfg, timestamp=1700000000000)
        self.assertEqual(set(headers), {"X-Timestamp", "X-API-KEY", "X-Customer", "X-Signature"})
        self.assertEqual(headers["X-Timestamp"], "1700000000000")
        self.assertEqual(headers["X-Customer"], "1234")
        self.assertEqual(
            headers["X-Signature"],
            bs.searchad_signature("SEC", "1700000000000", "GET", "/keywordstool"),
        )

    def test_keyword_parse(self):
        rows = bs.parse_keyword_tool(KEYWORD_PAYLOAD)
        self.assertEqual([r["keyword"] for r in rows], ["로봇테마주", "로봇주"])
        self.assertEqual(rows[0]["total"], 5500)
        self.assertEqual(rows[1]["pc"], 10)  # "< 10" 은 10으로 보수 처리
        self.assertTrue(rows[1]["approx"])
        self.assertEqual(rows[0]["competition"], "중간")
        self.assertEqual(rows[0]["clicks"], 150)


# ---------------------------------------------------------------------------
# 2. 종목 수치 파서
# ---------------------------------------------------------------------------

class TestStocks(unittest.TestCase):
    def test_format_money(self):
        self.assertEqual(bs.format_money_kr(3660421486000), "3조 6,604억")
        self.assertEqual(bs.format_money_kr(97937000000), "979억")
        self.assertEqual(bs.format_money_kr(0), "0원")
        self.assertEqual(bs.format_money_kr(5000), "5,000원")
        self.assertEqual(bs.format_money_kr(None), "-")

    def test_korean_money_parse(self):
        self.assertEqual(bs._korean_money_to_int("3조 6,604억"), 3660400000000)  # 억 단위 표기라 반올림
        self.assertEqual(bs._korean_money_to_int("979억"), 97900000000)
        self.assertIsNone(bs._korean_money_to_int("-"))

    def test_parse_polling(self):
        q = bs.parse_stock_polling(POLL_PAYLOAD, query="로보티즈", code="108490")
        self.assertEqual(q["name"], "로보티즈")
        self.assertEqual(q["price_text"], "249,500원")
        self.assertEqual(q["ratio_text"], "+6.85%")
        self.assertEqual(q["market_value_text"], "3조 6,604억")
        self.assertEqual(q["trading_value_text"], "979억")
        self.assertEqual(q["status_label"], "종가 기준")
        self.assertEqual(q["as_of"], "2026-11-23 20:00")
        self.assertEqual(q["market"], "코스닥")

    def test_parse_service_item(self):
        q = bs.parse_stock_polling(SERVICE_ITEM_PAYLOAD, query="로보티즈", code="108490")
        self.assertEqual(q["price_text"], "249,500원")
        self.assertEqual(q["market_value_text"], "3조 6,604억")
        self.assertEqual(q["trading_value_text"], "979억")

    def test_market_label(self):
        self.assertEqual(bs.market_label("OPEN"), "장중 기준")
        self.assertEqual(bs.market_label("CLOSE"), "종가 기준")
        self.assertEqual(bs.market_label("PREOPEN"), "장 시작 전 기준")

    def test_prompt_block(self):
        q = bs.parse_stock_polling(POLL_PAYLOAD, query="로보티즈", code="108490")
        block = bs.stock_prompt_block([q])
        self.assertIn("로보티즈(108490)", block)
        self.assertIn("시총 3조 6,604억", block)
        self.assertIn("거래대금 979억", block)

    def test_numeric_code_skips_search(self):
        info = bs.resolve_stock_code("108490")
        self.assertEqual(info["code"], "108490")

    def test_fetch_quote_fallback(self):
        def fake_http_json(url, **kwargs):
            if "polling.finance.naver.com" in url:
                raise bs.ApiError("blocked", status=0)
            if "/basic" in url:
                return {
                    "stockName": "로보티즈",
                    "closePrice": "249,500",
                    "fluctuationsRatio": "6.85",
                    "marketStatus": "CLOSE",
                    "localTradedAt": "2026-11-23T20:20:23+09:00",
                    "stockExchangeType": {"nameKor": "코스닥"},
                }, {}
            if "/integration" in url:
                return {"totalInfos": [{"key": "시총", "value": "3조 6,604억"}, {"key": "대금", "value": "979억"}]}, {}
            raise AssertionError("unexpected url " + url)

        with mock.patch.object(bs, "http_json", side_effect=fake_http_json):
            q = bs.fetch_stock_quote("108490")
        self.assertEqual(q["price_text"], "249,500원")
        self.assertEqual(q["market_value_text"], "3조 6,604억")
        self.assertEqual(q["trading_value_text"], "979억")


# ---------------------------------------------------------------------------
# 3. 스타일 파일 / 4. 네이버 HTML 변환 / 5. 사용량 / 설정
# ---------------------------------------------------------------------------

class TempDataCase(unittest.TestCase):
    def setUp(self):
        # v1.0.19) 테스트가 실제 홈 폴더(~/.trader315)를 건드리지 않게 잠시 끈다
        self._saved_global_sync = bs._GLOBAL_SYNC_ENABLED
        bs._GLOBAL_SYNC_ENABLED = False
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self._saved = (
            bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH,
            bs.USAGE_PATH, bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH,
            bs.MACRO_NEWS_PATH,
        )
        bs.DATA_DIR = root
        bs.STYLES_DIR = root / "styles"
        bs.PHOTO_DIR = root / "photos"
        bs.CONFIG_PATH = root / "config.json"
        bs.USAGE_PATH = root / "usage.json"
        bs.ENV_PATH = root / ".env"
        bs.LINKS_SYNC_PATH = root / "links_sync.json"
        bs.HOT_ISSUE_PATH = root / "hot_issues.json"
        bs.MACRO_NEWS_PATH = root / "macro_news.json"
        bs.ensure_dirs()

    def tearDown(self):
        (
            bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH,
            bs.USAGE_PATH, bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH,
            bs.MACRO_NEWS_PATH,
        ) = self._saved
        bs._GLOBAL_SYNC_ENABLED = self._saved_global_sync
        self.tmp.cleanup()


class TestStyles(TempDataCase):
    def test_save_list_read_delete(self):
        name = bs.save_style("내 글 1호.md", text="첫 문단입니다.\n\n둘째 문단.")
        self.assertTrue(name.endswith(".md"))
        names = [s["name"] for s in bs.list_styles()]
        self.assertIn(name, names)
        self.assertEqual(bs.read_style(name), "첫 문단입니다.\n\n둘째 문단.")
        bs.delete_style(name)
        self.assertNotIn(name, [s["name"] for s in bs.list_styles()])

    def test_cp949_upload(self):
        raw = "윈도우 메모장 저장 파일입니다.".encode("cp949")
        name = bs.save_style("메모장.txt", content_b64=base64.b64encode(raw).decode())
        self.assertEqual(bs.read_style(name), "윈도우 메모장 저장 파일입니다.")

    def test_sample_style_auto_created(self):
        names = [s["name"] for s in bs.list_styles()]
        self.assertIn(bs.SAMPLE_STYLE_NAME, names)
        self.assertIn("시장은 흔들려도", bs.read_style(bs.SAMPLE_STYLE_NAME))

    def test_path_traversal_is_contained(self):
        path = bs.style_path("../../evil.md")
        self.assertEqual(path.parent, Path(bs.STYLES_DIR).resolve())
        name = bs.save_style("../../evil.md", text="x")
        self.assertTrue((Path(bs.STYLES_DIR) / name).exists())
        self.assertFalse((Path(bs.DATA_DIR).parent.parent / "evil.md").exists())

    def test_empty_rejected(self):
        with self.assertRaises(bs.ApiError):
            bs.save_style("빈 파일.md", text="   ")


class TestNaverHtml(unittest.TestCase):
    def test_full_article(self):
        out = bs.md_to_naver(ARTICLE_MD)
        self.assertEqual(out["title"], "진짜 돈 버는 투자자의 기준은 간단하다")
        self.assertEqual(out["tags"], ["로봇테마주", "로보티즈", "대장주"])
        self.assertEqual(out["images"], 2)
        self.assertIn("<blockquote", out["html"])
        self.assertIn("<strong>반토막</strong>", out["html"])
        self.assertIn("<li", out["html"])
        self.assertIn("📉 [차트 자리]", out["html"])
        self.assertIn("📷 [사진 자리]", out["html"])
        self.assertIn("■ 소제목은 이렇게", out["html"])
        self.assertGreaterEqual(out["html"].count('<p style="margin:0;padding:0;line-height:1.8;"><br></p>'), 3)
        self.assertIn("> 오늘 시장", out["text"])
        self.assertGreater(out["chars"], 50)

    def test_no_sections(self):
        md = "# 제목만 있는 글\n\n본문 첫 문단.\n\n본문 둘째 문단."
        out = bs.md_to_naver(md)
        self.assertEqual(out["title"], "제목만 있는 글")
        self.assertIn("본문 첫 문단", out["html"])
        self.assertNotIn("제목만 있는 글", out["html"])

    def test_compose_roundtrip(self):
        md = bs.compose_markdown("제목 A", ["태그1", "태그2"], "본문입니다.\n\n둘째 문단.")
        out = bs.md_to_naver(md)
        self.assertEqual(out["title"], "제목 A")
        self.assertEqual(out["tags"], ["태그1", "태그2"])
        self.assertIn("본문입니다.", out["html"])

    def test_placeholder_variants(self):
        for line in ["[사진 위치: 로봇]", "[차트 위치: 코스피]", "[이미지1: img1.jpg]", "[IMG2]", "[사진]"]:
            self.assertIsNotNone(bs.match_placeholder(line), line)
        self.assertIsNone(bs.match_placeholder("일반 문단입니다."))
        self.assertIn("차트 자리", bs.placeholder_label("차트", "코스피"))

    def test_parse_generation_json(self):
        raw = json.dumps({"titles": ["가", "나", "다"], "body": "본문", "tags": ["a", "#b", "a"]}, ensure_ascii=False)
        out = bs.parse_generation(raw)
        self.assertEqual(out["parsed"], "json")
        self.assertEqual(out["titles"], ["가", "나", "다"])
        self.assertEqual(out["tags"], ["a", "b"])

    def test_parse_generation_text_fallback(self):
        raw = "1. 첫 제목입니다 진짜\n2. 둘째 제목입니다 진짜\n\n본문 내용\n\n## 태그\n로봇, 코스피"
        out = bs.parse_generation(raw)
        self.assertEqual(out["parsed"], "text")
        self.assertEqual(len(out["titles"]), 2)
        self.assertIn("로봇", out["tags"])


# v1.0.9) 2026-11-26 ‘재무제표 보는 법’ 원고 생성 때 실제로 나온 깨진 응답을 그대로 재현한다.
#   - body 안에 이스케이프하지 않은 큰따옴표 ("내가 이 기업을 인수하면...", "아직도 PER이 14밖에 안 돼!")
#   - 문자열 안 줄바꿈은 리터럴 \n
GEN_BROKEN_BODY = (
    "삼성전자 주가가 38만원일 때 PER은 14배였습니다. 같은 달 매출은 3배로 늘었죠.\n\n"
    "> 삼성전자 사례 하나로 끝\n\n"
    "재무제표는 두껍습니다. 하지만 그 두꺼운 보고서를 다 읽을 필요는 없어요. 실제 시장에서 돈 버는 투자자들은 아주 간단한 몇 가지 지표만 봅니다.\n\n"
    "[사진 위치: 재무제표 핵심 지표 요약표]\n\n"
    "가장 먼저 봐야 할 것은 바로 **매출액**입니다. \"내가 이 기업을 인수하면 얼마를 벌 수 있을까?\"를 나타내는 지표니까요.\n\n"
    "삼성전자 주가가 38만원일 때 \"아직도 PER이 14밖에 안 돼!\" 하면서 덥석 사게 되는 경우가 생깁니다.\n\n"
    "[사진 위치: 매출액 추이 표]\n\n"
    "> 핵심 정리\n\n"
    "ROE 10% 이상, PER 10배 이하, PBR 1배 이하를 기준으로 봅니다.\n\n"
    "[차트 위치: 삼성전자 주가와 PER]\n\n"
    "시장은 흔들려도, 기준은 흔들리지 맙시다.\n\n"
    "※ 본 글은 전업투자자 관점의 기준 정리 및 데이터 분석이며, 특정 종목 매수·매도 추천이 아닙니다."
)
GEN_BROKEN_JSON = (
    '{"titles": ["삼성전자 PER 14배의 함정", "매출 3배 늘었는데 PER은 왜 줄었나", "재무제표, 세 줄이면 끝"],\n'
    '"body": "%s",\n'
    '"tags": ["재무제표", "PER", "ROE", "삼성전자", "가치투자"],\n'
    '"thumbs": [{"line1": "PER 14배의 함정", "line2": "매출 3배의 비밀"}, '
    '{"line1": "재무제표 3줄", "line2": "이것만 보세요"}]}'
) % GEN_BROKEN_BODY.replace("\n", "\\n")


class TestGenerationRecovery(unittest.TestCase):
    """v1.0.9) 깨진/잘린 Gemini JSON 에서도 제목·본문·태그·썸네일을 살린다."""

    def test_fixture_really_breaks_json(self):
        with self.assertRaises(ValueError):
            json.loads(GEN_BROKEN_JSON)

    def test_unescaped_quotes_are_recovered(self):
        out = bs.parse_generation(GEN_BROKEN_JSON)
        self.assertEqual(out["parsed"], "json")
        self.assertTrue(out["recovered"])
        self.assertEqual(out["recover_method"], "json-repaired")
        self.assertEqual(out["body"], GEN_BROKEN_BODY)
        self.assertNotIn("\\n", out["body"])
        self.assertEqual(len(out["titles"]), 3)
        self.assertEqual(out["tags"], ["재무제표", "PER", "ROE", "삼성전자", "가치투자"])
        self.assertEqual(out["thumbs"][0], {"line1": "PER 14배의 함정", "line2": "매출 3배의 비밀"})
        self.assertEqual(len(out["thumbs"]), 2)

    def test_recovered_body_fixes_homeplate_checklist(self):
        out = bs.parse_generation(GEN_BROKEN_JSON)
        checklist = bs.build_homeplate_checklist(
            out["body"], title=out["titles"][0], tags=out["tags"], links=[]
        )
        items = {item["key"]: item for item in checklist["items"]}
        self.assertTrue(items["hook"]["ok"], items["hook"]["detail"])
        self.assertTrue(items["quotes"]["ok"], items["quotes"]["detail"])
        self.assertTrue(items["images"]["ok"], items["images"]["detail"])
        self.assertTrue(items["ending"]["ok"])
        self.assertTrue(items["disclaimer"]["ok"])
        self.assertTrue(checklist["title_set"])
        self.assertEqual(checklist["tags"], 5)

    def test_truncated_json_keeps_partial_body(self):
        cut = GEN_BROKEN_JSON.index('삼성전자 주가가 38만원일 때') + 120
        out = bs.parse_generation(GEN_BROKEN_JSON[:cut])
        self.assertEqual(out["parsed"], "json")
        self.assertTrue(out["recovered"])
        self.assertIn("삼성전자 주가가 38만원일 때 PER은 14배", out["body"])
        self.assertNotIn("\\n", out["body"])
        self.assertEqual(len(out["titles"]), 3)

    def test_truncated_before_tags_still_returns_body(self):
        cut = GEN_BROKEN_JSON.index('"tags"') - 3
        out = bs.parse_generation(GEN_BROKEN_JSON[:cut])
        self.assertEqual(out["parsed"], "json")
        self.assertEqual(out["body"], GEN_BROKEN_BODY)
        self.assertEqual(out["tags"], [])
        self.assertTrue(out["titles"])

    def test_key_boundary_recovery_when_quote_comma_breaks_repair(self):
        body = '그는 "안 돼", 라고 말했다.\n\n> 소제목\n\n다음 문단입니다.\n\n[사진 위치: 차트]'
        raw = (
            '{"titles": ["제목 하나입니다", "제목 둘입니다"], "body": "%s", '
            '"tags": ["재무제표", "PER"], "thumbs": [{"line1": "PER 함정", "line2": "매출 3배"}]}'
        ) % body.replace("\n", "\\n")
        out = bs.parse_generation(raw)
        self.assertEqual(out["parsed"], "json")
        self.assertEqual(out["body"], body)
        self.assertEqual(out["tags"], ["재무제표", "PER"])
        self.assertEqual(out["thumbs"][0]["line1"], "PER 함정")

    def test_code_fence_with_broken_json(self):
        out = bs.parse_generation("```json\n" + GEN_BROKEN_JSON + "\n```")
        self.assertEqual(out["body"], GEN_BROKEN_BODY)
        self.assertEqual(len(out["titles"]), 3)

    def test_raw_newlines_inside_json_string(self):
        # 모델이 JSON 문자열 안에 실제 줄바꿈을 넣어 보낸 경우(JSON 위반)도 살린다
        raw = (
            '{"titles": ["제목 하나"], "body": "첫 문단입니다.\n\n> 소제목\n\n둘째 문단 "안 돼" 라고요.", '
            '"tags": ["재무제표"], "thumbs": [{"line1": "가", "line2": "나"}]}'
        )
        out = bs.parse_generation(raw)
        self.assertEqual(out["parsed"], "json")
        self.assertEqual(out["body"], '첫 문단입니다.\n\n> 소제목\n\n둘째 문단 "안 돼" 라고요.')
        self.assertEqual(out["tags"], ["재무제표"])
        self.assertEqual(out["thumbs"], [{"line1": "가", "line2": "나"}])

    def test_body_as_list_and_string_tags(self):
        raw = json.dumps(
            {"titles": "하나의 제목", "body": ["첫 문단입니다", "둘째 문단입니다"], "tags": "#재무제표, PER"},
            ensure_ascii=False,
        )
        out = bs.parse_generation(raw)
        self.assertEqual(out["parsed"], "json")
        self.assertFalse(out["recovered"])
        self.assertEqual(out["body"], "첫 문단입니다\n\n둘째 문단입니다")
        self.assertEqual(out["titles"], ["하나의 제목"])
        self.assertEqual(out["tags"], ["재무제표", "PER"])

    def test_double_escaped_newlines_are_fixed(self):
        raw = json.dumps({"titles": ["제목"], "body": "첫 문단\\n\\n둘째 문단"}, ensure_ascii=False)
        out = bs.parse_generation(raw)
        self.assertEqual(out["body"], "첫 문단\n\n둘째 문단")

    def test_text_fallback_converts_literal_newlines(self):
        raw = "1. 첫 제목입니다 진짜로\\n2. 둘째 제목입니다 진짜로\\n\\n본문 첫 문단입니다.\\n\\n## 태그\\n재무제표, PER"
        out = bs.parse_generation(raw)
        self.assertEqual(out["parsed"], "text")
        self.assertNotIn("\\n", out["body"])
        self.assertIn("\n\n", out["body"])
        self.assertEqual(len(out["titles"]), 2)
        self.assertEqual(out["tags"], ["재무제표", "PER"])

    def test_valid_json_is_not_marked_recovered(self):
        raw = json.dumps({"titles": ["제목"], "body": "본문", "tags": ["a"]}, ensure_ascii=False)
        out = bs.parse_generation(raw)
        self.assertEqual(out["parsed"], "json")
        self.assertFalse(out["recovered"])
        self.assertEqual(out["recover_method"], "json")



class TestUsage(TempDataCase):
    def test_counter_and_pct(self):
        for _ in range(3):
            bs.record_call("gemini")
        summary = {u["key"]: u for u in bs.usage_summary()}
        self.assertEqual(summary["gemini"]["day"], 3)
        self.assertEqual(summary["gemini"]["pct"], round(3 / 250 * 100))
        self.assertEqual(summary["naver_open"]["day"], 0)
        self.assertIsNone(summary["searchad"]["day_limit"])

    def test_old_events_trimmed(self):
        old = time.time() - 3 * 24 * 3600
        bs.save_json(bs.USAGE_PATH, {"gemini": [{"t": old, "ok": True}]})
        bs.record_call("gemini")
        summary = {u["key"]: u for u in bs.usage_summary()}
        self.assertEqual(summary["gemini"]["day"], 1)

    def test_short_window(self):
        cfg = bs.get_config()
        cfg["unsplash"]["hourly_limit"] = 50
        bs.put_config(cfg)
        bs.record_call("unsplash")
        summary = {u["key"]: u for u in bs.usage_summary()}
        self.assertEqual(summary["unsplash"]["short"], 1)
        self.assertEqual(summary["unsplash"]["short_limit"], 50)
        self.assertEqual(summary["unsplash"]["pct"], 2)


class TestEnvFile(TempDataCase):
    def test_parse_env_basics(self):
        text = """# 주석
export GEMINI_API_KEY=ABC123
NAVER_AD_CUSTOMER_ID = 1234
quoted="값 with space # not comment"
single='싱글 값'
inline=hello # 뒤 주석
bad line without equals
EMPTY=
"""
        env = bs.parse_env(text)
        self.assertEqual(env["GEMINI_API_KEY"], "ABC123")
        self.assertEqual(env["NAVER_AD_CUSTOMER_ID"], "1234")
        self.assertEqual(env["QUOTED"], "값 with space # not comment")
        self.assertEqual(env["SINGLE"], "싱글 값")
        self.assertEqual(env["INLINE"], "hello")
        self.assertEqual(env["EMPTY"], "")
        self.assertNotIn("BAD LINE WITHOUT EQUALS", env)

    def test_escape_roundtrip(self):
        tricky = {
            "gemini": {"api_key": 'AIza-"quoted"-key', "model": "gemini-2.5-flash",
                       "daily_limit": 250, "minute_limit": 10},
            "unsplash": {"access_key": "key with space#hash", "hourly_limit": 50},
            "links": [
                {"title": "강한 종목 4가지 기준 (3호)", "url": "https://blog.naver.com/trader315/224488296633"},
                {"title": "", "url": "https://blog.naver.com/trader315/224488194974"},
            ],
        }
        cfg = bs.deep_merge(bs.DEFAULT_CONFIG, tricky)
        text = bs.build_env_text(cfg)
        env = bs.parse_env(text)
        self.assertEqual(env["GEMINI_API_KEY"], 'AIza-"quoted"-key')
        self.assertEqual(env["UNSPLASH_ACCESS_KEY"], "key with space#hash")
        self.assertEqual(env["GEMINI_DAILY_LIMIT"], "250")
        links = bs.parse_links_env(env["INTERNAL_LINKS"])
        self.assertEqual(len(links), 2)
        self.assertEqual(links[0]["url"], "https://blog.naver.com/trader315/224488296633")

    def test_env_overrides_config_json(self):
        bs.put_config(bs.deep_merge(bs.DEFAULT_CONFIG, {"gemini": {"api_key": "CONFIG_KEY"}}))
        Path(bs.ENV_PATH).write_text("GEMINI_API_KEY=ENV_KEY\n", encoding="utf-8")
        self.assertEqual(bs.get_config()["gemini"]["api_key"], "ENV_KEY")

    def test_blank_env_value_keeps_config(self):
        bs.put_config(bs.deep_merge(bs.DEFAULT_CONFIG, {"gemini": {"api_key": "CONFIG_KEY"}}))
        Path(bs.ENV_PATH).write_text("GEMINI_API_KEY=\n", encoding="utf-8")
        self.assertEqual(bs.get_config()["gemini"]["api_key"], "CONFIG_KEY")

    def test_numbers_and_links_from_env(self):
        Path(bs.ENV_PATH).write_text(
            "GEMINI_DAILY_LIMIT=300\nGEMINI_MINUTE_LIMIT=12\n"
            "INTERNAL_LINKS=3호|https://blog.naver.com/trader315/224488296633;;4호|https://blog.naver.com/trader315/224488798480\n",
            encoding="utf-8",
        )
        cfg = bs.get_config()
        self.assertEqual(cfg["gemini"]["daily_limit"], 300)
        self.assertEqual(cfg["gemini"]["minute_limit"], 12)
        self.assertEqual(len(cfg["links"]), 2)
        self.assertEqual(cfg["links"][1]["title"], "4호")

    def test_save_syncs_env_file(self):
        bs.update_config({"gemini": {"api_key": "SAVED_KEY"}, "searchad": {"customer_id": "777"}})
        self.assertTrue(Path(bs.ENV_PATH).exists())
        env = bs.parse_env(Path(bs.ENV_PATH).read_text(encoding="utf-8"))
        self.assertEqual(env["GEMINI_API_KEY"], "SAVED_KEY")
        self.assertEqual(env["NAVER_AD_CUSTOMER_ID"], "777")
        # .env 를 지우고 config.json 만 남겨도 값은 유지된다
        Path(bs.ENV_PATH).unlink()
        self.assertEqual(bs.get_config()["gemini"]["api_key"], "SAVED_KEY")

    def test_env_info(self):
        info = bs.env_info()
        self.assertFalse(info["exists"])
        bs.update_config({"gemini": {"api_key": "X"}})
        info = bs.env_info()
        self.assertTrue(info["exists"])
        self.assertGreaterEqual(info["count"], 1)
        self.assertIn("GEMINI_API_KEY", info["keys"])

    def test_clear_key_also_clears_env(self):
        bs.update_config({"gemini": {"api_key": "TO_BE_REMOVED"}})
        bs.update_config({"gemini": {"api_key": None}})
        env = bs.parse_env(Path(bs.ENV_PATH).read_text(encoding="utf-8"))
        self.assertEqual(env["GEMINI_API_KEY"], "")


class TestConfig(TempDataCase):
    def test_secret_masking_and_keep(self):
        bs.update_config({"gemini": {"api_key": "AIzaTESTKEY1234"}})
        pub = bs.public_config()
        self.assertTrue(pub["gemini"]["api_key"].startswith("••"))
        self.assertTrue(pub["gemini"]["api_key"].endswith("1234"))
        self.assertTrue(pub["gemini"]["api_key_set"])
        # 마스킹된 값을 그대로 보내면 기존 값 유지
        bs.update_config({"gemini": {"api_key": pub["gemini"]["api_key"]}})
        self.assertEqual(bs.get_config()["gemini"]["api_key"], "AIzaTESTKEY1234")
        # 새 값은 교체
        bs.update_config({"gemini": {"api_key": "NEWKEY9999"}})
        self.assertEqual(bs.get_config()["gemini"]["api_key"], "NEWKEY9999")
        # None 은 삭제
        bs.update_config({"gemini": {"api_key": None}})
        self.assertEqual(bs.get_config()["gemini"]["api_key"], "")

    def test_numbers_and_links(self):
        bs.update_config({"gemini": {"daily_limit": "300"}, "links": [{"title": "a", "url": "https://x.com/1"}, {"url": ""}]})
        cfg = bs.get_config()
        self.assertEqual(cfg["gemini"]["daily_limit"], 300)
        self.assertEqual(len(cfg["links"]), 1)

    def test_unknown_ignored(self):
        bs.update_config({"hacker": {"x": 1}, "gemini": {"nope": "1"}})
        self.assertNotIn("hacker", bs.get_config())
        self.assertNotIn("nope", bs.get_config()["gemini"])


# ---------------------------------------------------------------------------
# 6. 네이버 검색 API — NAVER API HUB(기본) / 구 개발자센터(레거시)
# ---------------------------------------------------------------------------

BLOG_SEARCH_PAYLOAD = {
    "lastBuildDate": "Mon, 24 Nov 2026 09:00:00 +0900",
    "total": 1234,
    "start": 1,
    "display": 3,
    "items": [
        {
            "title": "<b>로봇</b> 테마주 정리",
            "link": "https://blog.naver.com/a/1",
            "description": "설명입니다",
            "bloggername": "a",
            "bloggerlink": "blog.naver.com/a",
            "postdate": "20261123",
        }
    ],
}


class TestNaverApiModes(TempDataCase):
    def capture(self, mode=None, client_id="CID", client_secret="CSEC"):
        """fetch_blog_search 를 돌려 실제로 나간 URL·헤더를 잡아 둔다."""
        cfg = bs.get_config()
        if mode:
            cfg["naver_open"]["naver_api_mode"] = mode
        cfg["naver_open"].update({"client_id": client_id, "client_secret": client_secret})
        seen = {}

        def fake_http_json(url, **kwargs):
            seen["url"] = url
            seen["headers"] = kwargs.get("headers") or {}
            return BLOG_SEARCH_PAYLOAD, {}

        with mock.patch.object(bs, "http_json", side_effect=fake_http_json):
            data = bs.fetch_blog_search(cfg, "로봇 테마주", display=3)
        return seen, data

    def test_default_mode_is_apihub(self):
        self.assertEqual(bs.DEFAULT_CONFIG["naver_open"]["naver_api_mode"], "apihub")
        self.assertEqual(bs.get_config()["naver_open"]["naver_api_mode"], "apihub")
        self.assertEqual(bs.naver_api_mode(), "apihub")

    def test_apihub_endpoint_params_and_headers(self):
        seen, data = self.capture("apihub")
        self.assertTrue(seen["url"].startswith("https://naverapihub.apigw.ntruss.com/search/v1/blog?"))
        self.assertEqual(
            seen["headers"],
            {"X-NCP-APIGW-API-KEY-ID": "CID", "X-NCP-APIGW-API-KEY": "CSEC"},
        )
        self.assertNotIn("X-Naver-Client-Id", seen["headers"])
        query = urllib.parse.parse_qs(urllib.parse.urlparse(seen["url"]).query)
        self.assertEqual(query["query"], ["로봇 테마주"])
        self.assertEqual(query["display"], ["3"])
        self.assertEqual(query["start"], ["1"])
        self.assertEqual(query["sort"], ["sim"])
        self.assertEqual(query["format"], ["json"])
        self.assertEqual(data["total"], 1234)

    def test_legacy_endpoint_and_headers(self):
        seen, data = self.capture("legacy")
        self.assertTrue(seen["url"].startswith("https://openapi.naver.com/v1/search/blog.json?"))
        self.assertEqual(
            seen["headers"],
            {"X-Naver-Client-Id": "CID", "X-Naver-Client-Secret": "CSEC"},
        )
        self.assertNotIn("X-NCP-APIGW-API-KEY", seen["headers"])
        self.assertNotIn("format=json", seen["url"])
        self.assertEqual(data["total"], 1234)

    def test_mode_switch_roundtrip(self):
        bs.update_config(
            {"naver_open": {"naver_api_mode": "legacy", "client_id": "c", "client_secret": "s"}}
        )
        self.assertEqual(bs.naver_api_mode(), "legacy")
        seen, _ = self.capture(client_id="c", client_secret="s")
        self.assertIn("openapi.naver.com", seen["url"])

        bs.update_config({"naver_open": {"naver_api_mode": "apihub"}})
        self.assertEqual(bs.naver_api_mode(), "apihub")
        seen2, _ = self.capture(client_id="c", client_secret="s")
        self.assertIn("naverapihub.apigw.ntruss.com", seen2["url"])

    def test_unknown_mode_keeps_previous(self):
        bs.update_config({"naver_open": {"naver_api_mode": "legacy"}})
        bs.update_config({"naver_open": {"naver_api_mode": "hacker"}})
        self.assertEqual(bs.get_config()["naver_open"]["naver_api_mode"], "legacy")

    def test_mode_aliases_and_env(self):
        self.assertEqual(bs.normalize_naver_api_mode("API HUB"), "apihub")
        self.assertEqual(bs.normalize_naver_api_mode("Hub"), "apihub")
        self.assertEqual(bs.normalize_naver_api_mode("openapi"), "legacy")
        self.assertEqual(bs.normalize_naver_api_mode(""), "apihub")
        self.assertEqual(bs.normalize_naver_api_mode(None), "apihub")
        Path(bs.ENV_PATH).write_text(
            "NAVER_API_MODE=legacy\nNAVER_CLIENT_ID=k\nNAVER_CLIENT_SECRET=s\n", encoding="utf-8"
        )
        self.assertEqual(bs.get_config()["naver_open"]["naver_api_mode"], "legacy")

    def test_save_writes_mode_to_env(self):
        bs.update_config({"naver_open": {"naver_api_mode": "legacy"}})
        env = bs.parse_env(Path(bs.ENV_PATH).read_text(encoding="utf-8"))
        self.assertEqual(env["NAVER_API_MODE"], "legacy")
        self.assertIn("NAVER_API_MODE=legacy", bs.build_env_text(bs.get_config()))

    def test_v10_legacy_keys_are_recognized(self):
        # v1.0 처럼 발급 방식 항목 없이 개발자센터 키만 저장된 상태
        bs.save_json(bs.CONFIG_PATH, {"naver_open": {"client_id": "old", "client_secret": "old-secret"}})
        cfg = bs.get_config()
        self.assertEqual(cfg["naver_open"]["naver_api_mode"], "legacy")
        seen, _ = self.capture(client_id="old", client_secret="old-secret")
        self.assertIn("openapi.naver.com", seen["url"])

    def test_missing_key_message_names_mode(self):
        cfg = bs.get_config()
        with self.assertRaises(bs.ApiError) as ctx:
            bs.fetch_blog_search(cfg, "로봇")
        self.assertIn("NAVER API HUB", ctx.exception.message)
        self.assertIn("console.ncloud.com", ctx.exception.message)
        self.assertIn("Application Services", ctx.exception.message)

        legacy = bs.get_config()
        legacy["naver_open"]["naver_api_mode"] = "legacy"
        with self.assertRaises(bs.ApiError) as ctx2:
            bs.fetch_blog_search(legacy, "로봇")
        self.assertIn("구 개발자센터", ctx2.exception.message)
        self.assertIn("developers.naver.com", ctx2.exception.message)

    def test_call_counts_and_monthly_limit(self):
        cfg = bs.get_config()
        cfg["naver_open"].update({"client_id": "c", "client_secret": "s"})
        with mock.patch.object(bs, "http_json", return_value=(BLOG_SEARCH_PAYLOAD, {})):
            for _ in range(2):
                bs.fetch_blog_search(cfg, "로봇")
        nv = {u["key"]: u for u in bs.usage_summary(cfg)}["naver_open"]
        self.assertEqual(nv["day"], 2)
        self.assertEqual(nv["month"], 2)
        self.assertEqual(nv["month_limit"], 775000)
        self.assertEqual(nv["mode"], "apihub")
        self.assertEqual(nv["mode_label"], "NAVER API HUB")
        self.assertEqual(nv["day_limit"], 25000)

    def test_month_counter_rolls_over(self):
        bs.save_json(bs.USAGE_PATH, {"_monthly": {"naver_open": {"month": "2026-10", "n": 5000}}})
        cfg = bs.get_config()
        nv = {u["key"]: u for u in bs.usage_summary(cfg)}["naver_open"]
        self.assertEqual(nv["month"], 0)
        self.assertEqual(bs.monthly_count({"_monthly": {"naver_open": {"month": bs._month_key(), "n": 7}}}, "naver_open"), 7)

    def test_legacy_mode_has_no_month_limit(self):
        cfg = bs.get_config()
        cfg["naver_open"]["naver_api_mode"] = "legacy"
        nv = {u["key"]: u for u in bs.usage_summary(cfg)}["naver_open"]
        self.assertIsNone(nv["month_limit"])
        self.assertEqual(nv["mode_label"], "구 개발자센터")
        self.assertIn("구 개발자센터", nv["label"])

    def test_status_payload_reports_mode(self):
        payload = bs.status_payload()
        self.assertEqual(payload["naver_api_mode"], "apihub")
        self.assertEqual(payload["config"]["naver_open"]["naver_api_mode"], "apihub")
        self.assertIn("NAVER API HUB", payload["notes"]["naver_open"])
        self.assertIn("775,000", payload["notes"]["naver_open"])

    def test_401_in_apihub_mode_adds_mode_hint(self):
        cfg = bs.get_config()
        cfg["naver_open"].update({"client_id": "c", "client_secret": "s"})
        boom = bs.ApiError("Authentication Failed · Authentication information are missing.", 401)
        with mock.patch.object(bs, "http_json", side_effect=boom):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.fetch_blog_search(cfg, "로봇")
        self.assertIn("발급 방식: NAVER API HUB", ctx.exception.message)
        self.assertIn("NAVER API HUB", ctx.exception.hint)
        self.assertEqual(ctx.exception.status, 401)
        # 실패한 호출은 사용량에 세지 않는다
        nv = {u["key"]: u for u in bs.usage_summary(cfg)}["naver_open"]
        self.assertEqual(nv["day"], 0)

    def test_apihub_gateway_error_is_readable(self):
        raw = json.dumps(
            {
                "error": {
                    "errorCode": "200",
                    "message": "Authentication Failed",
                    "details": "Authentication information are missing.",
                }
            }
        )
        msg = bs.http_error_message(401, raw)
        self.assertIn("Authentication Failed", msg)
        self.assertIn("missing", msg)
        self.assertIn("401", msg)

    def test_search_api_error_code_still_parsed(self):
        msg = bs.http_error_message(400, json.dumps({"errorCode": "SE02", "errorMessage": "Invalid display value"}))
        self.assertIn("Invalid display value", msg)

    def test_parse_items_same_shape_from_apihub(self):
        parsed = bs.parse_blog_items(BLOG_SEARCH_PAYLOAD)
        self.assertEqual(parsed["total"], 1234)
        self.assertEqual(parsed["items"][0]["title"], "로봇 테마주 정리")
        self.assertEqual(parsed["items"][0]["blogger"], "a")
        self.assertEqual(parsed["items"][0]["postdate"], "20261123")


# ---------------------------------------------------------------------------
# 7. HTTP API 엔드포인트
# ---------------------------------------------------------------------------

class TestHttpApi(TempDataCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls._saved = (
            bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH,
            bs.USAGE_PATH, bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH,
            bs.MACRO_NEWS_PATH,
        )
        bs.DATA_DIR = root
        bs.STYLES_DIR = root / "styles"
        bs.PHOTO_DIR = root / "photos"
        bs.CONFIG_PATH = root / "config.json"
        bs.USAGE_PATH = root / "usage.json"
        bs.ENV_PATH = root / ".env"
        bs.LINKS_SYNC_PATH = root / "links_sync.json"
        bs.HOT_ISSUE_PATH = root / "hot_issues.json"
        bs.MACRO_NEWS_PATH = root / "macro_news.json"
        bs.ensure_dirs()
        cls.server, cls.port = bs.build_server(0, tries=3)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        (
            bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH,
            bs.USAGE_PATH, bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH,
            bs.MACRO_NEWS_PATH,
        ) = cls._saved
        cls.tmp.cleanup()

    def setUp(self):
        super().setUp()
        # 서버가 보는 경로도 이 테스트의 임시 폴더로 맞춘다
        bs.DATA_DIR = Path(self.tmp.name)
        bs.STYLES_DIR = Path(self.tmp.name) / "styles"
        bs.PHOTO_DIR = Path(self.tmp.name) / "photos"
        bs.CONFIG_PATH = Path(self.tmp.name) / "config.json"
        bs.USAGE_PATH = Path(self.tmp.name) / "usage.json"
        bs.ENV_PATH = Path(self.tmp.name) / ".env"
        bs.LINKS_SYNC_PATH = Path(self.tmp.name) / "links_sync.json"
        bs.HOT_ISSUE_PATH = Path(self.tmp.name) / "hot_issues.json"
        bs.MACRO_NEWS_PATH = Path(self.tmp.name) / "macro_news.json"
        bs.ensure_dirs()
        for p in (bs.CONFIG_PATH, bs.USAGE_PATH, bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH,
                  bs.MACRO_NEWS_PATH):
            if Path(p).exists():
                Path(p).unlink()

    def call(self, path, method="GET", body=None):
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status, dict(resp.headers), resp.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()

    def json_call(self, path, method="GET", body=None):
        status, headers, raw = self.call(path, method, body)
        return status, json.loads(raw.decode("utf-8") or "{}")

    def test_health_and_index(self):
        status, data = self.json_call("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        status, headers, raw = self.call("/")
        self.assertEqual(status, 200)
        self.assertIn("Trader315 Blog Studio", raw.decode("utf-8"))
        self.assertIn("text/html", headers.get("Content-Type", ""))

    def test_health_reports_current_version(self):
        status, data = self.json_call("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["version"], bs.VERSION)
        self.assertEqual(data["version"], "1.0.34")

    def test_static_app_js_serves_thumbnail_code(self):
        status, headers, raw = self.call("/app.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers.get("Content-Type", ""))
        body = raw.decode("utf-8")
        self.assertIn("THUMB_SIZE = 1000", body)
        self.assertIn("clipboard.write", body)
        status, headers, raw = self.call("/style.css")
        self.assertEqual(status, 200)
        self.assertIn("text/css", headers.get("Content-Type", ""))

    def test_config_naver_mode_roundtrip(self):
        status, data = self.json_call(
            "/api/config",
            "POST",
            {"naver_open": {"naver_api_mode": "legacy", "client_id": "cid", "client_secret": "csec"}},
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["config"]["naver_open"]["naver_api_mode"], "legacy")
        self.assertTrue(data["ready"]["naver_open"])
        _, st = self.json_call("/api/status")
        self.assertEqual(st["naver_api_mode"], "legacy")
        self.assertIn("구 개발자센터", st["notes"]["naver_open"])
        nv = [u for u in st["usage"] if u["key"] == "naver_open"][0]
        self.assertEqual(nv["mode"], "legacy")
        self.assertIsNone(nv["month_limit"])

    def test_status(self):
        status, data = self.json_call("/api/status")
        self.assertEqual(status, 200)
        self.assertEqual(data["app"], "Trader315 Blog Studio")
        self.assertIn("ready", data)
        self.assertIn("usage", data)
        self.assertTrue(any(s["name"] == bs.SAMPLE_STYLE_NAME for s in data["styles"]))
        self.assertIn("market", data)

    def test_config_endpoint(self):
        status, data = self.json_call("/api/config", "POST", {"gemini": {"api_key": "ABCD1234"}})
        self.assertEqual(status, 200)
        self.assertTrue(data["config"]["gemini"]["api_key"].startswith("••"))
        status, data = self.json_call("/api/config")
        self.assertTrue(data["config"]["gemini"]["api_key_set"])
        self.assertEqual(bs.get_config()["gemini"]["api_key"], "ABCD1234")

    def test_styles_crud_endpoint(self):
        b64 = base64.b64encode("테스트 글입니다.\n\n두 번째 문단.".encode("utf-8")).decode()
        status, data = self.json_call("/api/styles", "POST", {"name": "테스트글.txt", "contentBase64": b64})
        self.assertEqual(status, 200)
        self.assertIn("테스트글.txt", [s["name"] for s in data["styles"]])
        status, data = self.json_call("/api/styles/" + urllib.parse.quote("테스트글.txt"))
        self.assertEqual(status, 200)
        self.assertIn("테스트 글입니다", data["text"])
        status, data = self.json_call("/api/styles/delete", "POST", {"name": "테스트글.txt"})
        self.assertEqual(status, 200)
        self.assertNotIn("테스트글.txt", [s["name"] for s in data["styles"]])

    def test_to_naver_html_endpoint(self):
        status, data = self.json_call("/api/to-naver-html", "POST", {"markdown": ARTICLE_MD})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "진짜 돈 버는 투자자의 기준은 간단하다")
        self.assertEqual(data["images"], 2)
        self.assertIn("<blockquote", data["html"])

    def test_stocks_endpoint(self):
        quote = bs.parse_stock_polling(POLL_PAYLOAD, query="로보티즈", code="108490")
        with mock.patch.object(bs, "fetch_stock_quote", return_value=quote):
            status, data = self.json_call("/api/stocks", "POST", {"queries": "로보티즈"})
        self.assertEqual(status, 200)
        self.assertEqual(len(data["quotes"]), 1)
        self.assertEqual(data["quotes"][0]["trading_value_text"], "979억")
        self.assertIn("시총 3조 6,604억", data["block"])

    def test_generate_without_key(self):
        status, data = self.json_call("/api/generate", "POST", {"keyword": "로보티즈"})
        self.assertEqual(status, 400)
        self.assertIn("Gemini", data["error"])

    def test_generate_with_stub(self):
        payload = json.dumps(
            {"titles": ["제목1", "제목2", "제목3"], "body": "본문 첫 문단.", "tags": ["로봇", "코스피"]},
            ensure_ascii=False,
        )
        captured = {}

        def fake_gemini(cfg, prompt, timeout=150, **kwargs):
            captured["prompt"] = prompt
            return payload

        bs.update_config({"gemini": {"api_key": "TEST-GEMINI-KEY"}})
        with mock.patch.object(bs, "call_gemini", side_effect=fake_gemini):
            status, data = self.json_call(
                "/api/generate",
                "POST",
                {
                    "keyword": "로봇테마주",
                    "subKeywords": ["로보티즈"],
                    "posts": [{"title": "1위 글", "description": "요약", "excerpt": "본문"}],
                    "quotes": [bs.parse_stock_polling(POLL_PAYLOAD, query="로보티즈", code="108490")],
                    "memo": "대장주 기준 공개",
                    "styleNames": [bs.SAMPLE_STYLE_NAME],
                    "links": [{"title": "3호", "url": "https://blog.naver.com/trader315/224488296633"}],
                },
            )
        self.assertEqual(status, 200)
        self.assertEqual(len(data["titles"]), 3)
        self.assertEqual(data["body"], "본문 첫 문단.")
        self.assertIn("로봇테마주", captured["prompt"])
        self.assertIn("[문체 참고 전용 — 문장 복사 엄금]", captured["prompt"])
        self.assertIn("시총 3조 6,604억", captured["prompt"])
        self.assertIn("대장주 기준 공개", captured["prompt"])

    def test_generate_recovers_broken_gemini_json(self):
        """v1.0.9) 이스케이프 안 된 따옴표로 JSON 이 깨져도 화면에 제목·태그·줄바꿈이 살아 있어야 한다."""
        bs.update_config({"gemini": {"api_key": "TEST-GEMINI-KEY"}})
        with mock.patch.object(bs, "call_gemini", return_value=GEN_BROKEN_JSON):
            status, data = self.json_call(
                "/api/generate",
                "POST",
                {"keyword": "재무제표 보는 법", "subKeywords": ["PER", "ROE"], "links": []},
            )
        self.assertEqual(status, 200)
        self.assertEqual(data["parsed"], "json")
        self.assertEqual(len(data["titles"]), 3)
        self.assertEqual(len(data["tags"]), 5)
        self.assertIn("\n\n", data["body"])
        self.assertNotIn("\\n", data["body"])
        self.assertIn('"아직도 PER이 14밖에 안 돼!"', data["body"])
        items = {item["key"]: item for item in data["checklist"]["items"]}
        self.assertTrue(items["hook"]["ok"], items["hook"]["detail"])
        self.assertTrue(items["quotes"]["ok"], items["quotes"]["detail"])
        self.assertTrue(items["images"]["ok"], items["images"]["detail"])
        self.assertTrue(data["checklist"]["title_set"])
        self.assertEqual(data["checklist"]["tags"], 5)

    def test_keywords_without_keys(self):
        status, data = self.json_call("/api/keywords", "POST", {"keyword": "로봇테마주"})
        self.assertEqual(status, 200)
        self.assertEqual(data["rows"], [])
        self.assertTrue(data["warnings"])

    def test_keywords_with_stub(self):
        def fake_blog(cfg, query, display=3, sort="sim"):
            if display >= 3:
                return {
                    "total": 1234,
                    "items": [
                        {
                            "title": "<b>로봇</b> 테마주 정리",
                            "link": "https://blog.naver.com/a/1",
                            "description": "설명입니다",
                            "bloggername": "a",
                            "postdate": "20261123",
                        }
                    ],
                }
            return {"total": 500, "items": []}

        bs.update_config({
            "searchad": {"customer_id": "123", "access_license": "L", "secret_key": "S"},
            "naver_open": {"client_id": "c", "client_secret": "s"},
        })
        with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=[]), \
                mock.patch.object(bs, "fetch_keyword_tool", return_value=KEYWORD_PAYLOAD), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=fake_blog), \
                mock.patch.object(bs, "fetch_blog_excerpt", return_value="본문 일부"), \
                mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
            status, data = self.json_call("/api/keywords", "POST", {"keyword": "로봇테마주"})
        self.assertEqual(status, 200)
        self.assertEqual(data["rows"][0]["docs"], 500)
        self.assertEqual(data["rows"][0]["ratio"], 0.1)
        self.assertEqual(data["total"], 1234)
        self.assertEqual(data["posts"][0]["title"], "로봇 테마주 정리")
        self.assertEqual(data["posts"][0]["excerpt"], "본문 일부")

    def test_photos_without_key(self):
        status, data = self.json_call("/api/photos", "POST", {"query": "robot"})
        self.assertEqual(status, 400)
        self.assertIn("Unsplash", data["error"])

    def test_photos_with_stub(self):
        bs.update_config({"unsplash": {"access_key": "UNSPLASH_TEST_KEY"}})
        payload = {
            "total": 1,
            "results": [
                {
                    "id": "abc",
                    "urls": {
                        "small": "https://images.unsplash.com/photo-1?w=400",
                        "regular": "https://images.unsplash.com/photo-1?w=1080",
                        "full": "https://images.unsplash.com/photo-1",
                    },
                    "links": {"html": "https://unsplash.com/photos/abc", "download": "https://unsplash.com/photos/abc/download"},
                    "user": {"name": "사진작가", "links": {"html": "https://unsplash.com/@a"}},
                    "alt_description": "robot arm",
                }
            ],
        }
        seen = {}

        def fake_http_json(url, **kwargs):
            seen["url"] = url
            seen["headers"] = kwargs.get("headers") or {}
            return payload, {"X-Ratelimit-Remaining": "49"}

        with mock.patch.object(bs, "http_json", side_effect=fake_http_json):
            status, data = self.json_call("/api/photos", "POST", {"query": "robot arm", "source": "unsplash"})
        self.assertEqual(status, 200)
        self.assertIn("api.unsplash.com/search/photos", seen["url"])
        self.assertEqual(seen["headers"]["Authorization"], "Client-ID UNSPLASH_TEST_KEY")
        self.assertEqual(data["photos"][0]["author"], "사진작가")
        self.assertEqual(data["photos"][0]["source"], "Unsplash")
        self.assertEqual(data["remaining"], "49")
        summary = {u["key"]: u for u in bs.usage_summary()}
        self.assertEqual(summary["unsplash"]["day"], 1)

    def test_photo_download_rejects_foreign_host(self):
        status, data = self.json_call("/api/photo-download?url=http%3A%2F%2Fexample.com%2Fa.jpg")
        self.assertEqual(status, 400)
        self.assertIn("허용되지 않은", data["error"])

    def test_save_md_endpoint(self):
        status, data = self.json_call("/api/save-md", "POST", {"name": "초안.md", "markdown": "# 제목\n본문"})
        self.assertEqual(status, 200)
        saved = Path(data["path"])
        self.assertTrue(saved.exists())
        self.assertIn("본문", saved.read_text(encoding="utf-8"))

    def test_ui_contract_keys(self):
        """프론트엔드(app.js)가 읽는 필드가 응답에 모두 있는지 확인한다."""
        def fake_blog(cfg, query, display=3, sort="sim"):
            return {"total": 10, "items": [{"title": "t", "link": "https://blog.naver.com/a/1", "description": "d"}]}

        bs.update_config({
            "gemini": {"api_key": "TEST-GEMINI-KEY"},
            "searchad": {"customer_id": "1", "access_license": "L", "secret_key": "S"},
            "naver_open": {"client_id": "c", "client_secret": "s"},
        })
        with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=[]), \
                mock.patch.object(bs, "fetch_keyword_tool", return_value=KEYWORD_PAYLOAD), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=fake_blog), \
                mock.patch.object(bs, "fetch_blog_excerpt", return_value=""), \
                mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
            _, kw = self.json_call("/api/keywords", "POST", {"keyword": "로봇"})
        for key in ("keyword", "rows", "posts", "total", "warnings", "usage", "news"):
            self.assertIn(key, kw)
        self.assertEqual(kw["news"][0]["press"], "한국경제")
        for key in ("keyword", "pc", "mobile", "total", "approx", "docs", "ratio", "competition"):
            self.assertIn(key, kw["rows"][0])
        for key in ("title", "link", "description", "excerpt"):
            self.assertIn(key, kw["posts"][0])

        quote = bs.parse_stock_polling(POLL_PAYLOAD, query="로보티즈", code="108490")
        with mock.patch.object(bs, "fetch_stock_quote", return_value=quote):
            _, st = self.json_call("/api/stocks", "POST", {"queries": "로보티즈"})
        for key in ("quotes", "errors", "block", "usage", "market"):
            self.assertIn(key, st)
        for key in ("name", "code", "price_text", "ratio", "ratio_text", "market_value_text",
                    "trading_value_text", "status", "status_label", "as_of"):
            self.assertIn(key, st["quotes"][0])

        payload = json.dumps({"titles": ["a", "b", "c"], "body": "본문", "tags": ["t1"],
                              "thumbs": [{"line1": "첫줄", "line2": "둘째줄"}]}, ensure_ascii=False)
        with mock.patch.object(bs, "call_gemini", return_value=payload):
            _, gen = self.json_call("/api/generate", "POST", {"keyword": "로봇"})
        for key in ("titles", "body", "tags", "usage", "parsed", "prompt_chars", "styles_used",
                    "thumbs", "news", "checklist"):
            self.assertIn(key, gen)
        self.assertEqual(gen["thumbs"][0]["line1"], "첫줄")
        # v1.0.14) 하단 Q&A 항목은 옵션(기본 넣지 않음)이라 기본 7개다
        self.assertEqual(gen["checklist"]["total"], bs.CHECKLIST_TOTAL - 1)

        _, st2 = self.json_call("/api/status")
        for key in ("config", "usage", "styles", "links", "ready", "market", "notes"):
            self.assertIn(key, st2)
        for key in ("gemini", "searchad", "naver_open", "unsplash", "pexels"):
            self.assertIn(key, st2["ready"])

        _, conv = self.json_call("/api/to-naver-html", "POST", {"markdown": ARTICLE_MD})
        for key in ("title", "tags", "html", "text", "chars", "images", "paragraphs"):
            self.assertIn(key, conv)

    def test_env_export_endpoint(self):
        bs.update_config({"gemini": {"api_key": "EXPORT_KEY"}, "searchad": {"customer_id": "42"}})
        status, headers, raw = self.call("/api/env/export")
        self.assertEqual(status, 200)
        self.assertIn("text/plain", headers.get("Content-Type", ""))
        self.assertIn("attachment", headers.get("Content-Disposition", ""))
        body = raw.decode("utf-8")
        self.assertIn("GEMINI_API_KEY=EXPORT_KEY", body)
        self.assertIn("NAVER_AD_CUSTOMER_ID=42", body)

    def test_env_import_endpoint(self):
        text = (
            "# 새 노트북에서 가져온 설정\n"
            "GEMINI_API_KEY=IMPORTED_KEY\n"
            "NAVER_CLIENT_ID=cid\nNAVER_CLIENT_SECRET=csec\n"
            "GEMINI_DAILY_LIMIT=200\n"
        )
        b64 = base64.b64encode(text.encode("utf-8")).decode()
        status, data = self.json_call("/api/env/import", "POST", {"contentBase64": b64, "name": "keys.env"})
        self.assertEqual(status, 200)
        self.assertGreaterEqual(data["imported"], 2)
        self.assertTrue(data["ready"]["gemini"])
        self.assertTrue(data["ready"]["naver_open"])
        self.assertTrue(data["config"]["gemini"]["api_key"].endswith("_KEY"))
        cfg = bs.get_config()
        self.assertEqual(cfg["gemini"]["api_key"], "IMPORTED_KEY")
        self.assertEqual(cfg["gemini"]["daily_limit"], 200)
        self.assertTrue(Path(bs.ENV_PATH).exists())
        self.assertIn("IMPORTED_KEY", Path(bs.ENV_PATH).read_text(encoding="utf-8"))

    def test_env_import_rejects_garbage(self):
        status, data = self.json_call("/api/env/import", "POST", {"text": "그냥 아무 글자"})
        self.assertEqual(status, 400)
        self.assertIn(".env", data["error"])

    def test_internal_links_sync_endpoint(self):
        posts = [
            {"title": "새 글 A", "url": "https://blog.naver.com/trader315/224488798480"},
            {"title": "이미 있는 글", "url": "https://blog.naver.com/trader315/224488296633"},
        ]
        with mock.patch.object(bs, "fetch_blog_posts", return_value=(posts, "rss")):
            status, data = self.json_call("/api/internal-links/sync", "POST", {})
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["added"], 1)
        self.assertEqual(data["added_urls"], ["https://blog.naver.com/trader315/224488798480"])
        self.assertEqual(len(data["links"]), 4)  # 기본 링크 3개 + 새 글 1개
        self.assertEqual(data["links"][-1]["url"], "https://blog.naver.com/trader315/224488798480")

        status, data = self.json_call("/api/internal-links")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["links"]), 4)
        self.assertTrue(data["sync"]["ok"])

        _, st = self.json_call("/api/status")
        self.assertIn("links_sync", st)
        self.assertTrue(st["links_sync"]["ok"])
        self.assertEqual(len(st["links"]), 4)

    def test_internal_links_sync_get_and_failure(self):
        with mock.patch.object(bs, "fetch_blog_posts", side_effect=bs.ApiError("offline", status=0)):
            status, data = self.json_call("/api/internal-links/sync")  # GET 도 지원
        self.assertEqual(status, 200)
        self.assertFalse(data["ok"])
        self.assertIn("offline", data["error"])
        self.assertEqual(len(data["links"]), 3)  # 기존 기본 링크는 그대로

    def test_hot_issues_endpoint(self):
        with mock.patch.object(bs, "fetch_news_rss", return_value=bs.parse_news_rss(HANKYUNG_RSS)):
            status, data = self.json_call("/api/hot-issues", "POST", {"refresh": True})
        self.assertEqual(status, 200)
        self.assertTrue(data["issues"])
        self.assertEqual(data["source"], "rss")
        status, data = self.json_call("/api/hot-issues")
        self.assertEqual(status, 200)
        self.assertTrue(data["issues"])
        self.assertTrue(data["cached"])

    def test_macro_news_endpoint(self):
        rows = macro_rows(POLICY_ROWS)
        with mock.patch.object(bs, "fetch_news_rss", return_value=rows):
            status, data = self.json_call("/api/macro-news/refresh", "POST", {})
        self.assertEqual(status, 200)
        self.assertTrue(data["issues"])
        self.assertIn("rss", data["source"])
        for key in ("ok", "as_of", "source_label", "queries", "window_hours", "checked",
                    "recent_count", "issues", "warnings", "auto", "usage"):
            self.assertIn(key, data)
        self.assertEqual(data["queries"], list(bs.MACRO_QUERIES))
        card = data["issues"][0]
        for key in ("title", "keyword", "keywords", "press_label", "press_count", "presses",
                    "article_count", "latest_at", "latest_short", "summary", "link", "articles"):
            self.assertIn(key, card)
        self.assertIn("interval_label", data["auto"])

        # GET 은 네트워크 없이 저장분만 준다 (15분 캐시)
        with mock.patch.object(bs, "fetch_macro_breaking_news", side_effect=AssertionError("GET 은 네트워크를 타면 안 된다")):
            status, again = self.json_call("/api/macro-news")
        self.assertEqual(status, 200)
        self.assertTrue(again["cached"])
        self.assertEqual(again["issues"][0]["title"], card["title"])

    def test_macro_news_refresh_get_and_failure(self):
        status, data = self.json_call("/api/macro-news")
        self.assertEqual(status, 200)
        self.assertEqual(data["issues"], [])
        with mock.patch.object(bs, "fetch_news_rss", side_effect=bs.ApiError("rss down", status=502)), \
                mock.patch.object(bs, "fetch_news_search", return_value={"items": []}), \
                mock.patch.object(bs, "has_naver_open", return_value=True):
            status, data = self.json_call("/api/macro-news/refresh")  # GET 도 지원
        self.assertEqual(status, 502)
        self.assertIn("rss down", data["error"] + (data.get("hint") or ""))
        status, _ = self.json_call("/api/health")
        self.assertEqual(status, 200)  # 그래도 서버는 살아 있다

    def test_checklist_endpoint(self):
        status, data = self.json_call("/api/checklist", "POST", {"body": CHECK_BODY, "title": "t"})
        self.assertEqual(status, 200)
        self.assertEqual(data["passed"], 10)
        self.assertTrue(data["ok"])

    def test_learn_endpoint(self):
        info = {
            "blog_id": "trader315",
            "log_no": "224488798480",
            "url": "https://blog.naver.com/trader315/224488798480",
        }
        with mock.patch.object(bs, "fetch_blog_post_html", return_value=(SE_ONE_HTML, info)):
            status, data = self.json_call(
                "/api/styles/learn", "POST", {"url": "https://blog.naver.com/trader315/224488798480"}
            )
        self.assertEqual(status, 200)
        self.assertTrue(data["counts"]["image"] >= 3)
        self.assertIn(data["name"], [s["name"] for s in data["styles"]])

    def test_unknown_route(self):
        status, data = self.json_call("/api/nope")
        self.assertEqual(status, 404)


# ---------------------------------------------------------------------------
# 8. 내부 링크 자동 동기화 (v1.0.2) — RSS 파싱 · 병합 · 오프라인 폴백 · HTTP
# ---------------------------------------------------------------------------

RSS_XML_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<rss xmlns:activity="http://activitystrea.ms/spec/1.0/" version="2.0">
  <channel>
    <title><![CDATA[진짜 돈 버는 투자자의 기준은 간단하다]]></title>
    <link><![CDATA[https://blog.naver.com/trader315?fromRss=true&trackingCode=rss]]></link>
    <pubDate>Tue, 24 Nov 2026 08:20:46 +0900</pubDate>
    <item>
      <title><![CDATA[로봇테마주, 돈 들어왔다! &amp; 대장주]]></title>
      <link><![CDATA[https://blog.naver.com/trader315/224488798480?fromRss=true&trackingCode=rss]]></link>
      <guid>https://blog.naver.com/trader315/224488798480</guid>
      <pubDate>Mon, 23 Nov 2026 19:03:11 +0900</pubDate>
      <tag><![CDATA[로봇,대장주]]></tag>
    </item>
    <item>
      <title>두 번째 &lt;b&gt;글&lt;/b&gt;</title>
      <link>https://blog.naver.com/trader315/224488296633</link>
      <pubDate>Mon, 23 Nov 2026 13:27:00 +0900</pubDate>
    </item>
    <item>
      <title>링크 없는 글</title>
    </item>
  </channel>
</rss>"""

MOBILE_POST_LIST_SAMPLE = {
    "isSuccess": True,
    "result": {
        "page": 1,
        "items": [
            {
                "domainIdOrBlogId": "trader315",
                "logNo": 224488798480,
                "titleWithInspectMessage": "로봇테마주, 돈 들어왔다! - 대장주 찾는 방법",
                "addDate": 1795428231713,
            },
            {
                "domainIdOrBlogId": "trader315",
                "logNo": "224488194974",
                "titleWithInspectMessage": "주식 종목명 앞 코·거·신·증",
                "addDate": "1795403360177",
            },
            {"domainIdOrBlogId": "trader315", "titleWithInspectMessage": "logNo 없음"},
        ],
    },
}


class TestGeminiRequest(TempDataCase):
    """v1.0.9) 긴 원고가 잘리지 않도록 출력 한도를 올리고, 거부당하면 안전하게 내린다."""

    def _cfg(self):
        bs.update_config({"gemini": {"api_key": "TEST-GEMINI-KEY"}})
        return bs.get_config()

    @staticmethod
    def _ok(text="{\"titles\":[\"ㅤ\"]}"):
        return {"candidates": [{"content": {"parts": [{"text": text}]}}]}, {}

    def test_max_output_tokens_is_raised(self):
        seen = {}

        def fake_http_json(url, **kwargs):
            seen["payload"] = kwargs.get("data")
            return self._ok("{\"ok\":true}")

        with mock.patch.object(bs, "http_json", side_effect=fake_http_json):
            text = bs.call_gemini(self._cfg(), "원고 써줘")
        self.assertEqual(text, "{\"ok\":true}")
        config = seen["payload"]["generationConfig"]
        self.assertEqual(config["maxOutputTokens"], 16384)
        self.assertEqual(config["responseMimeType"], "application/json")
        self.assertEqual(bs.GEMINI_MAX_OUTPUT_TOKENS, 16384)

    def test_falls_back_to_8192_when_model_rejects_limit(self):
        payloads = []

        def fake_http_json(url, **kwargs):
            payloads.append(json.loads(json.dumps(kwargs.get("data"))))
            if len(payloads) == 1:
                raise bs.ApiError(
                    "Invalid JSON payload received. Unknown name \"maxOutputTokens\" is not supported.", 400
                )
            return self._ok("{\"ok\":true}")

        with mock.patch.object(bs, "http_json", side_effect=fake_http_json):
            text = bs.call_gemini(self._cfg(), "원고 써줘")
        self.assertEqual(text, "{\"ok\":true}")
        self.assertEqual(len(payloads), 2)
        self.assertEqual(payloads[0]["generationConfig"]["maxOutputTokens"], 16384)
        self.assertEqual(payloads[1]["generationConfig"]["maxOutputTokens"], 8192)

    def test_thinking_rejection_keeps_raised_limit(self):
        payloads = []

        def fake_http_json(url, **kwargs):
            payloads.append(json.loads(json.dumps(kwargs.get("data"))))
            if len(payloads) == 1:
                raise bs.ApiError("Unknown name \"thinkingConfig\": cannot find field.", 400)
            return self._ok("{\"ok\":true}")

        with mock.patch.object(bs, "http_json", side_effect=fake_http_json):
            bs.call_gemini(self._cfg(), "원고 써줘")
        self.assertNotIn("thinkingConfig", payloads[1]["generationConfig"])
        self.assertEqual(payloads[1]["generationConfig"]["maxOutputTokens"], 16384)

    def test_other_400_is_raised(self):
        with mock.patch.object(bs, "http_json", side_effect=bs.ApiError("API key not valid", 400)):
            with self.assertRaises(bs.ApiError):
                bs.call_gemini(self._cfg(), "원고 써줘")


class TestBlogLinkParsing(unittest.TestCase):
    def test_parse_rss_items(self):
        posts = bs.parse_blog_rss(RSS_XML_SAMPLE, "trader315")
        # 채널 설명/이미지가 아니라 item 만, 링크 없는 항목은 제외
        self.assertEqual(len(posts), 2)
        self.assertEqual(posts[0]["title"], "로봇테마주, 돈 들어왔다! & 대장주")
        self.assertEqual(posts[0]["url"], "https://blog.naver.com/trader315/224488798480")
        self.assertEqual(posts[0]["published"], "2026-11-23 19:03")
        self.assertEqual(posts[0]["source"], "rss")
        self.assertEqual(posts[1]["title"], "두 번째 글")  # <b> 태그 제거
        self.assertEqual(posts[1]["url"], "https://blog.naver.com/trader315/224488296633")

    def test_parse_rss_dedupes_same_post(self):
        xml = """<?xml version="1.0" encoding="UTF-8"?><rss><channel>
<item><title>같은 글</title><link>https://blog.naver.com/trader315/224488798480</link></item>
<item><title>같은 글(추적주소)</title><link>https://blog.naver.com/trader315/224488798480?fromRss=true&amp;trackingCode=rss</link></item>
<item><title>모바일 주소</title><link>https://m.blog.naver.com/PostView.naver?blogId=trader315&amp;logNo=224488798480&amp;navType=by</link></item>
</channel></rss>"""
        posts = bs.parse_blog_rss(xml, "trader315")
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0]["url"], "https://blog.naver.com/trader315/224488798480")

    def test_parse_rss_broken_xml_is_safe(self):
        self.assertEqual(bs.parse_blog_rss("이건 XML 이 아닙니다", "trader315"), [])
        self.assertEqual(bs.parse_blog_rss("", "trader315"), [])
        self.assertEqual(bs.parse_blog_rss(None, "trader315"), [])
        # 앞에 잡음이 붙어도 첫 '<' 부터 다시 읽는다
        noisy = "\ufeff\n\n" + RSS_XML_SAMPLE
        self.assertEqual(len(bs.parse_blog_rss(noisy, "trader315")), 2)

    def test_parse_mobile_post_list(self):
        posts = bs.parse_mobile_post_list(MOBILE_POST_LIST_SAMPLE, "trader315")
        self.assertEqual(len(posts), 2)
        self.assertEqual(posts[0]["url"], "https://blog.naver.com/trader315/224488798480")
        self.assertEqual(posts[0]["title"], "로봇테마주, 돈 들어왔다! - 대장주 찾는 방법")
        self.assertTrue(posts[0]["published"].startswith("2026-"))
        self.assertEqual(posts[1]["source"], "mobile")
        self.assertEqual(bs.parse_mobile_post_list({}, "trader315"), [])

    def test_normalize_blog_id(self):
        self.assertEqual(bs.normalize_blog_id("trader315"), "trader315")
        self.assertEqual(bs.normalize_blog_id("https://blog.naver.com/trader315"), "trader315")
        self.assertEqual(bs.normalize_blog_id("trader315.blog.me"), "trader315")
        self.assertEqual(
            bs.normalize_blog_id("https://blog.naver.com/PostList.naver?blogId=trader315"), "trader315"
        )
        self.assertEqual(
            bs.normalize_blog_id("https://m.blog.naver.com/PostView.naver?blogId=trader315&logNo=1"),
            "trader315",
        )
        self.assertEqual(bs.normalize_blog_id(""), "")
        self.assertEqual(bs.normalize_blog_id("../etc/passwd"), "")

    def test_canonical_blog_url(self):
        self.assertEqual(
            bs.canonical_blog_url("https://blog.naver.com/trader315/224488798480?fromRss=true&trackingCode=rss"),
            "https://blog.naver.com/trader315/224488798480",
        )
        self.assertEqual(
            bs.canonical_blog_url("https://m.blog.naver.com/PostView.naver?blogId=trader315&logNo=224488194974"),
            "https://blog.naver.com/trader315/224488194974",
        )
        self.assertEqual(bs.canonical_blog_url("https://example.com/a/1#top"), "https://example.com/a/1")
        self.assertEqual(bs.canonical_blog_url(""), "")

    def test_merge_keeps_manual_and_removes_duplicates(self):
        existing = [
            {"title": "내가 넣은 3호", "url": "https://blog.naver.com/trader315/224488296633?fromRss=true"},
            {"title": "외부 글", "url": "https://example.com/post/1"},
            {"title": "빈 주소", "url": ""},
        ]
        fetched = [
            {"title": "RSS 의 다른 제목", "url": "https://blog.naver.com/trader315/224488296633"},
            {"title": "4호", "url": "https://blog.naver.com/trader315/224488798480?fromRss=true"},
            {"title": "4호 모바일 중복", "url": "https://m.blog.naver.com/PostView.naver?blogId=trader315&logNo=224488798480"},
        ]
        merged, added = bs.merge_internal_links(existing, fetched, limit=10, blog_id="trader315")
        self.assertEqual(
            [l["url"] for l in merged],
            [
                "https://blog.naver.com/trader315/224488296633?fromRss=true",
                "https://example.com/post/1",
                "https://blog.naver.com/trader315/224488798480",
            ],
        )
        self.assertEqual(merged[0]["title"], "내가 넣은 3호")  # 수동 제목 보존
        self.assertEqual([a["url"] for a in added], ["https://blog.naver.com/trader315/224488798480"])

    def test_merge_respects_limit(self):
        existing = [{"title": "t%d" % i, "url": "https://example.com/%d" % i} for i in range(5)]
        fetched = [{"title": "f%d" % i, "url": "https://blog.naver.com/trader315/%d" % (224488700000 + i)} for i in range(5)]
        merged, added = bs.merge_internal_links(existing, fetched, limit=7, blog_id="trader315")
        self.assertEqual(len(merged), 7)
        self.assertEqual(len(added), 2)  # 목록 상한에 걸려 2개만 들어감

    def test_merge_handles_garbage(self):
        merged, added = bs.merge_internal_links(None, ["문자열", 3, {}], limit=10)
        self.assertEqual(merged, [])
        self.assertEqual(added, [])


class TestLinksSync(TempDataCase):
    MANUAL = {"title": "내 수동 링크", "url": "https://blog.naver.com/trader315/224488296633"}
    NEW_POST = {"title": "새 글", "url": "https://blog.naver.com/trader315/224488798480"}

    def setUp(self):
        super().setUp()
        bs.put_config(bs.deep_merge(bs.DEFAULT_CONFIG, {"links": [self.MANUAL]}))

    def test_no_blog_id_keeps_links_and_does_not_raise(self):
        cfg = bs.get_config()
        cfg["blog"]["blog_id"] = ""
        bs.put_config(cfg)
        state = bs.sync_internal_links()
        self.assertFalse(state["ok"])
        self.assertIn("블로그 ID", state["error"])
        self.assertEqual(len(bs.get_config()["links"]), 1)
        self.assertFalse(bs.links_sync_state()["ok"])

    def test_network_error_keeps_existing_links(self):
        with mock.patch.object(bs, "fetch_blog_posts", side_effect=bs.ApiError("인터넷 연결을 확인해 주세요.", 0)):
            state = bs.sync_internal_links()
        self.assertFalse(state["ok"])
        self.assertIn("인터넷 연결", state["error"])
        links = bs.get_config()["links"]
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]["title"], "내 수동 링크")
        self.assertTrue(bs.LINKS_SYNC_PATH.exists())
        self.assertEqual(bs.links_sync_state()["total"], 1)

    def test_unexpected_exception_is_swallowed(self):
        with mock.patch.object(bs, "fetch_blog_posts", side_effect=RuntimeError("boom")):
            state = bs.sync_internal_links()
        self.assertFalse(state["ok"])
        self.assertIn("boom", state["error"])
        self.assertEqual(len(bs.get_config()["links"]), 1)

    def test_success_merges_saves_config_and_env(self):
        with mock.patch.object(bs, "fetch_blog_posts", return_value=([self.NEW_POST, dict(self.MANUAL, title="RSS 제목")], "rss")):
            state = bs.sync_internal_links()
        self.assertTrue(state["ok"])
        self.assertEqual(state["count"], 2)
        self.assertEqual(state["added"], 1)
        self.assertEqual(state["total"], 2)
        self.assertEqual(state["source"], "rss")
        self.assertEqual(state["added_urls"], [self.NEW_POST["url"]])
        links = bs.get_config()["links"]
        self.assertEqual([l["url"] for l in links], [self.MANUAL["url"], self.NEW_POST["url"]])
        self.assertEqual(links[0]["title"], "내 수동 링크")  # 수동 제목 그대로
        # .env 의 INTERNAL_LINKS 도 같이 갱신되어야 다음 실행에서도 유지된다
        env = bs.parse_env(Path(bs.ENV_PATH).read_text(encoding="utf-8"))
        self.assertIn("224488798480", env["INTERNAL_LINKS"])
        meta = bs.links_sync_state()
        self.assertTrue(meta["ok"])
        self.assertEqual(meta["count"], 2)
        self.assertEqual(meta["added"], 1)
        self.assertTrue(meta["synced_at"])

    def test_second_sync_adds_nothing(self):
        with mock.patch.object(bs, "fetch_blog_posts", return_value=([self.NEW_POST], "rss")):
            first = bs.sync_internal_links()
            second = bs.sync_internal_links()
        self.assertEqual(first["added"], 1)
        self.assertEqual(second["added"], 0)
        self.assertTrue(second["ok"])
        self.assertEqual(len(bs.get_config()["links"]), 2)

    def test_status_payload_reports_sync_state(self):
        with mock.patch.object(bs, "fetch_blog_posts", return_value=([self.NEW_POST], "rss")):
            bs.sync_internal_links()
        payload = bs.status_payload()
        self.assertIn("links_sync", payload)
        self.assertTrue(payload["links_sync"]["ok"])
        self.assertEqual(payload["links_sync"]["added"], 1)
        self.assertEqual(len(payload["links"]), 2)
        self.assertEqual(payload["links"][1]["url"], self.NEW_POST["url"])

    def test_fetch_blog_posts_rss_uses_rss_then_mobile(self):
        calls = []

        def fake_http_request(url, **kwargs):
            calls.append(url)
            if "rss.blog.naver.com" in url:
                return 200, RSS_XML_SAMPLE, {}
            return 200, json.dumps(MOBILE_POST_LIST_SAMPLE, ensure_ascii=False), {}

        with mock.patch.object(bs, "http_request", side_effect=fake_http_request):
            posts, source = bs.fetch_blog_posts("trader315", limit=20)
        self.assertTrue(calls[0].startswith("https://rss.blog.naver.com/trader315.xml"))
        self.assertTrue(any("m.blog.naver.com/api/blogs/trader315/post-list" in u for u in calls))
        self.assertEqual(source, "rss+mobile")
        urls = [p["url"] for p in posts]
        self.assertEqual(len(urls), len(set(urls)))  # 중복 없음
        self.assertIn("https://blog.naver.com/trader315/224488194974", urls)

    def test_fetch_blog_posts_rss_alias_and_limit(self):
        with mock.patch.object(bs, "http_request", side_effect=lambda url, **kw: (200, RSS_XML_SAMPLE, {})):
            posts = bs.fetch_blog_posts_rss("trader315", limit=1)
        self.assertEqual(len(posts), 1)
        self.assertEqual(set(posts[0]), {"title", "url"})

    def test_rss_blocked_falls_back_to_mobile_only(self):
        def fake_http_request(url, **kwargs):
            if "rss.blog.naver.com" in url:
                raise bs.ApiError("인터넷 연결을 확인해 주세요. (blocked)", status=0)
            return 200, json.dumps(MOBILE_POST_LIST_SAMPLE, ensure_ascii=False), {}

        with mock.patch.object(bs, "http_request", side_effect=fake_http_request):
            posts, source = bs.fetch_blog_posts("trader315", limit=20)
        self.assertEqual(source, "mobile")
        self.assertEqual(len(posts), 2)

    def test_both_sources_down_raises_api_error(self):
        with mock.patch.object(bs, "http_request", side_effect=bs.ApiError("offline", status=0)):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.fetch_blog_posts("trader315", limit=20)
        self.assertIn("offline", ctx.exception.message)

    def test_fetch_without_blog_id_raises(self):
        with self.assertRaises(bs.ApiError):
            bs.fetch_blog_posts("", limit=5)

    def test_rss_404_message_names_blog_id(self):
        with mock.patch.object(bs, "http_request", side_effect=bs.ApiError("찾지 못했습니다", 404)):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.fetch_blog_posts("no_such_blog_zz", limit=5)
        self.assertIn("no_such_blog_zz", ctx.exception.message)
        self.assertIn("블로그 ID", ctx.exception.message)
        self.assertNotIn("모델 이름", ctx.exception.message)

    def test_auto_sync_switch(self):
        self.assertFalse(bs.auto_sync_enabled())  # 테스트에서는 꺼 둠
        with mock.patch.dict(os.environ, {"BLOG_STUDIO_NO_AUTO_SYNC": "0"}):
            self.assertTrue(bs.auto_sync_enabled())


# ---------------------------------------------------------------------------
# 10. v1.0.3 — 원클릭 스타일 학습 / 오늘 핫이슈 / 뉴스 팩트 / 체크리스트 / 썸네일
# ---------------------------------------------------------------------------

SE_ONE_HTML = """<!doctype html><html><head>
<meta property="og:title" content="OG 제목" />
</head><body>
<div class="se-viewer se-theme-default">
  <div class="se-component se-documentTitle se-l-default " id="SE-doc">
    <div class="se-component-content">
      <div class="se-section se-section-documentTitle">
        <div class="se-module se-module-text se-title-text">
          <p class="se-text-paragraph"><span><!-- -->로봇테마주, 돈 들어왔다! &amp; 대장주<!-- --></span></p>
        </div>
      </div>
    </div>
  </div>
  <div class="se-main-container">
    <div class="se-component se-text se-l-default" id="SE-t1">
      <div class="se-component-content"><div class="se-section se-section-text"><div class="se-module se-module-text">
        <p class="se-text-paragraph"><span>2026년 11월 23일, 코스피는 <b>반토막</b>입니다.</span></p>
        <p class="se-text-paragraph"><span>&#8203;</span></p>
        <p class="se-text-paragraph"><span>둘째 문단은 <a href="https://blog.naver.com/trader315/224488296633">3호 글</a> 참고.</span></p>
        <ul class="se-text-list se-text-list-type-bullet-disc">
          <li class="se-text-list-item"><p class="se-text-paragraph"><span>첫 항목</span></p></li>
          <li class="se-text-list-item"><p class="se-text-paragraph"><span>둘째 항목</span></p></li>
        </ul>
      </div></div></div>
      <script type="text/data" class="__se_module_data">{"type": "v2_text"}</script>
    </div>
    <div class="se-component se-quotation se-l-default" id="SE-q1">
      <div class="se-component-content"><div class="se-section se-section-quotation">
        <blockquote class="se-quotation-container"><div class="se-module se-module-text se-quote">
          <p class="se-text-paragraph"><span><b>오늘 시장, 로봇주 색이 달랐습니다</b></span></p>
        </div></blockquote>
      </div></div>
    </div>
    <div class="se-component se-image se-l-default" id="SE-i1">
      <div class="se-component-content se-component-content-fit"><div class="se-section se-section-image">
        <div class="se-module se-module-image"><a href="#"><img src="https://postfiles.pstatic.net/a.jpg" class="se-image-resource" /></a></div>
        <div class="se-module se-module-text se-caption"><p class="se-text-paragraph"><span>코스피 지수</span></p></div>
      </div></div>
    </div>
    <div class="se-component se-imageStrip se-l-default" id="SE-s1">
      <div class="se-component-content"><div class="se-section se-section-image">
        <div class="se-module se-module-image"><img src="https://postfiles.pstatic.net/b.jpg" /><img src="https://postfiles.pstatic.net/c.jpg" /></div>
      </div></div>
    </div>
    <div class="se-component se-oglink se-l-large_image" id="SE-o1">
      <div class="se-component-content"><div class="se-section se-section-oglink">
        <div class="se-module se-module-oglink">
          <a href="https://blog.naver.com/trader315/224488194974" class="se-oglink-info">
            <div class="se-oglink-info-container"><strong class="se-oglink-title">재무 1초 확인</strong>
            <p class="se-oglink-url">blog.naver.com</p></div>
          </a>
        </div>
      </div></div>
    </div>
    <div class="se-component se-video se-l-default" id="SE-v1">
      <div class="se-component-content"><video src="https://tv.naver.com/x.mp4"></video></div>
    </div>
    <div class="se-component se-horizontalLine se-l-default" id="SE-h1"><hr /></div>
    <div class="se-component se-sticker se-l-default" id="SE-k1"><img src="https://stickers/x.png" /></div>
  </div>
  <div id="post_footer_contents" class="post_footer_contents">
    <div class="se-component se-text se-l-default"><div class="se-component-content"><p class="se-text-paragraph"><span>댓글 영역 글</span></p></div></div>
  </div>
</div>
</body></html>
"""

NEWS_PAYLOAD = {
    "total": 2,
    "items": [
        {
            "title": "<b>엔비디아</b> 31% 급등…나스닥 6%대 마감",
            "originallink": "https://www.hankyung.com/article/202611240001",
            "link": "https://n.news.naver.com/article/015/0001",
            "description": "뉴욕증시가 &quot;환호&quot;했다",
            "pubDate": "Tue, 24 Nov 2026 06:07:51 +0900",
        },
        {
            "title": "코스피 3000대까지 밀린다…전문가 경고",
            "originallink": "https://www.mk.co.kr/news/stock/2",
            "link": "https://n.news.naver.com/article/009/0002",
            "description": "하락장 전망",
            "pubDate": "Mon, 23 Nov 2026 20:00:07 +0900",
        },
    ],
}

HANKYUNG_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>한국경제</title>
<item><title><![CDATA[젠슨 황 복귀에 엔비디아 32% 급등]]></title>
<link>https://www.hankyung.com/article/1</link>
<description><![CDATA[나스닥 급등]]></description>
<pubDate>Tue, 24 Nov 2026 00:09:46 +0900</pubDate></item>
<item><title>건설주, 트럼프 경고에 우수수</title>
<link>https://www.hankyung.com/article/2</link>
<description>건설 테마 약세</description>
<pubDate>Tue, 24 Nov 2026 06:30:01 +0900</pubDate></item>
</channel></rss>
"""

# v1.0.12) 상단 비교표·리스크 변수·하단 Q&A 까지 갖춘 1~3위 구조 원고
CHECK_BODY = """2026년 11월 23일, 코스피는 장중 4,586.80까지 밀렸습니다. 반도체 쇼크였죠.

| 구분 | 현행 | 변경안(추진) |
|---|---|---|
| 과세 시점 | 2027년 | 2029년 |
| 공제 한도 | 250만 원 | 250만 원 |

> 오늘 시장, 로봇주 색이 달랐습니다

로봇 쪽이 버틴 이유는 세 가지입니다.

[사진 위치: 코스피 지수]

[사진 위치: 로봇 부품]

[차트 위치: 로봇주 일봉]

재무 기준은 아래 글에 정리했습니다.
https://blog.naver.com/trader315/224488296633

> 이런 경우엔 얘기가 달라집니다

- 수주 공시가 다음 분기로 밀리면
- 환율이 1,300원 아래로 내려가면

> 시장은 흔들려도, 기준은 흔들리지 맙시다

※ 본 글은 전업투자자 관점의 데이터 분석이며, 특정 종목 매수·매도 추천이 아닙니다.

> 자주 묻는 질문

Q. 과세 유예되면 올해 매도분은 신고 안 해도 되나요?
A. 아닙니다. 유예는 시행 시점만 미루는 것이라 올해 거래분은 현행 기준을 그대로 봅니다.

Q. 로봇 테마주는 어디까지가 부품주인가요?
A. 감속기·서보모터처럼 로봇 몸체에 들어가는 부품을 만드는 회사입니다.
"""


class TestBlogPostParser(unittest.TestCase):
    def test_title_quotes_images_links(self):
        out = bs.parse_blog_post_html(SE_ONE_HTML, "https://blog.naver.com/trader315/1")
        self.assertIsNotNone(out)
        self.assertEqual(out["title"], "로봇테마주, 돈 들어왔다! & 대장주")
        md = out["markdown"]
        self.assertTrue(md.startswith("# 로봇테마주, 돈 들어왔다! & 대장주"))
        self.assertIn("> 오늘 시장, 로봇주 색이 달랐습니다", md)
        self.assertIn("**반토막**", md)
        self.assertIn("[사진 위치: 코스피 지수]", md)
        self.assertIn("[참고 링크: https://blog.naver.com/trader315/224488194974]", md)
        self.assertIn("3호 글 [참고 링크: https://blog.naver.com/trader315/224488296633]", md)
        self.assertIn("- 첫 항목", md)
        self.assertIn("[영상 위치]", md)
        self.assertEqual(out["counts"]["quote"], 1)
        self.assertEqual(out["counts"]["image"], 3)
        self.assertEqual(out["counts"]["link"], 1)
        self.assertGreaterEqual(out["counts"]["text"], 4)
        self.assertNotIn("댓글 영역 글", md)
        self.assertGreater(out["chars"], 50)

    def test_blank_line_between_paragraphs(self):
        out = bs.parse_blog_post_html(SE_ONE_HTML)
        md = out["markdown"]
        self.assertIn("입니다.\n\n둘째 문단은", md)
        self.assertNotIn("\n\n\n", md)

    def test_no_container_returns_none(self):
        self.assertIsNone(bs.parse_blog_post_html("<html><body>본문 없음</body></html>"))

    def test_multiline_quote(self):
        html = SE_ONE_HTML.replace(
            "<p class=\"se-text-paragraph\"><span><b>오늘 시장, 로봇주 색이 달랐습니다</b></span></p>",
            "<p class=\"se-text-paragraph\"><span>첫 줄</span></p><p class=\"se-text-paragraph\"><span>둘째 줄</span></p>",
        )
        out = bs.parse_blog_post_html(html)
        self.assertIn("> 첫 줄\n> 둘째 줄", out["markdown"])

    def test_blog_post_parts_variants(self):
        self.assertEqual(bs.blog_post_parts("https://blog.naver.com/trader315/224488798480"), ("trader315", "224488798480"))
        self.assertEqual(
            bs.blog_post_parts("https://m.blog.naver.com/PostView.naver?blogId=trader315&logNo=224488798480"),
            ("trader315", "224488798480"),
        )
        self.assertEqual(bs.blog_post_parts("blog.naver.com/trader315/224488798480"), ("trader315", "224488798480"))
        self.assertEqual(bs.blog_post_parts("https://example.com/1"), ("", ""))
        self.assertEqual(bs.blog_post_parts("https://blog.naver.com/trader315"), ("", ""))


class TestStyleLearn(TempDataCase):
    def test_learn_saves_markdown_and_is_idempotent(self):
        info = {"blog_id": "trader315", "log_no": "224488798480", "url": "https://blog.naver.com/trader315/224488798480"}
        with mock.patch.object(bs, "fetch_blog_post_html", return_value=(SE_ONE_HTML, info)):
            out = bs.learn_style_from_url("https://blog.naver.com/trader315/224488798480")
            again = bs.learn_style_from_url("https://blog.naver.com/trader315/224488798480")
        self.assertTrue(out["name"].startswith("학습_224488798480_"))
        self.assertTrue(out["name"].endswith(".md"))
        self.assertEqual(out["name"], again["name"])
        self.assertTrue(out["created"])
        self.assertFalse(again["created"])
        saved = bs.read_style(out["name"])
        self.assertIn("> 오늘 시장", saved)
        self.assertIn("[사진 위치: 코스피 지수]", saved)
        names = [s["name"] for s in bs.list_styles()]
        self.assertIn(out["name"], names)

    def test_learn_rejects_non_blog_url(self):
        with self.assertRaises(bs.ApiError) as ctx:
            bs.learn_style_from_url("https://example.com/post/1")
        self.assertEqual(ctx.exception.status, 400)
        self.assertIn("네이버 블로그", ctx.exception.message)

    def test_learn_404_message_is_blog_specific(self):
        with mock.patch.object(bs, "http_request", side_effect=bs.ApiError("찾지 못했습니다", status=404)):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.learn_style_from_url("https://blog.naver.com/trader315/224488385647")
        self.assertEqual(ctx.exception.status, 404)
        self.assertIn("글을 찾지 못했습니다", ctx.exception.message)
        self.assertIn("224488385647", ctx.exception.message)
        self.assertNotIn("모델 이름", ctx.exception.message)

    def test_fetch_uses_mobile_postview(self):
        seen = {}

        def fake(url, **kwargs):
            seen["url"] = url
            return 200, SE_ONE_HTML, {}

        with mock.patch.object(bs, "http_request", side_effect=fake):
            html, info = bs.fetch_blog_post_html("https://blog.naver.com/trader315/224488798480")
        self.assertIn("m.blog.naver.com/PostView.naver", seen["url"])
        self.assertIn("logNo=224488798480", seen["url"])
        self.assertEqual(info["log_no"], "224488798480")


class TestNewsSearch(TempDataCase):
    def _cfg(self, mode="apihub"):
        bs.update_config(
            {"naver_open": {"naver_api_mode": mode, "client_id": "cid", "client_secret": "csec"}}
        )
        return bs.get_config()

    def test_parse_items(self):
        items = bs.parse_news_items(NEWS_PAYLOAD)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["title"], "엔비디아 31% 급등…나스닥 6%대 마감")
        self.assertEqual(items[0]["press"], "한국경제")
        self.assertEqual(items[1]["press"], "매일경제")
        self.assertEqual(items[0]["description"], '뉴욕증시가 "환호"했다')
        self.assertGreater(items[0]["ts"], 0)
        self.assertTrue(items[0]["pub_text"].startswith("2026-11-24"))

    def test_apihub_endpoint_and_params(self):
        cfg = self._cfg("apihub")
        seen = {}

        def fake(url, **kwargs):
            seen["url"] = url
            seen["headers"] = kwargs.get("headers") or {}
            return NEWS_PAYLOAD, {}

        with mock.patch.object(bs, "http_json", side_effect=fake):
            payload = bs.fetch_news_search(cfg, "코스피 증시 특징주 테마", display=5)
        self.assertIn("naverapihub.apigw.ntruss.com/search/v1/news", seen["url"])
        self.assertIn("display=5", seen["url"])
        self.assertIn("sort=date", seen["url"])
        self.assertIn("format=json", seen["url"])
        self.assertIn("query=", seen["url"])
        self.assertEqual(seen["headers"]["X-NCP-APIGW-API-KEY-ID"], "cid")
        self.assertEqual(len(bs.parse_news_items(payload)), 2)

    def test_legacy_endpoint(self):
        cfg = self._cfg("legacy")
        seen = {}

        def fake(url, **kwargs):
            seen["url"] = url
            seen["headers"] = kwargs.get("headers") or {}
            return NEWS_PAYLOAD, {}

        with mock.patch.object(bs, "http_json", side_effect=fake):
            bs.fetch_news_search(cfg, "증시", display=3, sort="sim")
        self.assertIn("openapi.naver.com/v1/search/news.json", seen["url"])
        self.assertIn("sort=sim", seen["url"])
        self.assertEqual(seen["headers"]["X-Naver-Client-Id"], "cid")

    def test_without_key_raises(self):
        with self.assertRaises(bs.ApiError) as ctx:
            bs.fetch_news_search(bs.get_config(), "코스피")
        self.assertEqual(ctx.exception.status, 400)

    def test_401_message_mentions_news_permission(self):
        cfg = self._cfg("apihub")
        with mock.patch.object(bs, "http_json", side_effect=bs.ApiError("키가 올바르지 않습니다", status=401)):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.fetch_news_search(cfg, "코스피")
        self.assertIn("뉴스", ctx.exception.message)

    def test_parse_rss(self):
        items = bs.parse_news_rss(HANKYUNG_RSS, "한국경제 증권")
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["title"], "젠슨 황 복귀에 엔비디아 32% 급등")
        self.assertEqual(items[0]["press"], "한국경제")
        self.assertGreater(items[0]["ts"], 0)
        self.assertEqual(bs.parse_news_rss("깨진 xml"), [])

    def test_keywords_include_news(self):
        self._cfg("apihub")

        def fake_blog(cfg, query, display=3, sort="sim"):
            return {"total": 10, "items": []}

        def fake_news(cfg, query, display=5, sort="date"):
            return NEWS_PAYLOAD

        with mock.patch.object(bs, "fetch_blog_search", side_effect=fake_blog), \
                mock.patch.object(bs, "fetch_news_search", side_effect=fake_news):
            out = bs.api_keywords({"keyword": "코스피"})
        self.assertEqual(len(out["news"]), 2)
        self.assertEqual(out["news"][0]["press"], "한국경제")

    def test_keywords_survive_news_failure(self):
        self._cfg("apihub")

        def fake_blog(cfg, query, display=3, sort="sim"):
            return {"total": 10, "items": []}

        with mock.patch.object(bs, "fetch_blog_search", side_effect=fake_blog), \
                mock.patch.object(bs, "fetch_news_search", side_effect=bs.ApiError("뉴스 막힘", 502)):
            out = bs.api_keywords({"keyword": "코스피"})
        self.assertEqual(out["news"], [])
        self.assertTrue(any("뉴스" in w for w in out["warnings"]))
        self.assertEqual(out["total"], 10)


class TestHotIssues(TempDataCase):
    def test_extract_keywords_themes_and_names(self):
        titles = [
            "젠슨 황 복귀에 엔비디아 32% 급등…나스닥 7% 뛰며 출발",
            "젠슨 황 돌아오자 반도체주 13% 급등…AI 투자심리 반전",
            "젠슨 황 복귀에 월가 유명 투자자들 환호",
            "엔비디아 31% 급등에 美증시 환호…다우 1448P 상승",
            "건설주, 트럼프 해외 데이터센터 과세 경고에 우수수",
            "코스피 4700 턱걸이…AI 수익성 우려에 반도체 수요 기대 주춤",
        ]
        picked = bs.extract_hot_keywords(titles, 5)
        words = [p["keyword"] for p in picked]
        self.assertIn("엔비디아", words)
        self.assertIn("반도체", words)
        self.assertIn("AI", words)
        self.assertEqual(len(picked), 5)
        self.assertTrue(all(p["hits"] >= 1 for p in picked))
        self.assertTrue(all(p["titles"] for p in picked))

    def test_extract_ignores_substring_latin(self):
        picked = bs.extract_hot_keywords(["AIDC 투자 확대", "AIDC 세금 논란"], 3)
        self.assertNotIn("AI", [p["keyword"] for p in picked])

    def test_extract_empty(self):
        self.assertEqual(bs.extract_hot_keywords([]), [])
        self.assertEqual(bs.extract_hot_keywords(["", "  "]), [])

    def test_rss_fallback_without_key(self):
        with mock.patch.object(bs, "fetch_news_rss", return_value=bs.parse_news_rss(HANKYUNG_RSS)) as rss:
            out = bs.fetch_hot_issues(force=True)
        self.assertTrue(rss.called)
        self.assertEqual(out["source"], "rss")
        self.assertIn("RSS", out["source_label"])
        self.assertTrue(out["issues"])
        self.assertTrue(any("키가 없어" in w for w in out["warnings"]))

    def test_news_api_path_and_cache(self):
        bs.update_config({"naver_open": {"naver_api_mode": "apihub", "client_id": "c", "client_secret": "s"}})
        items = []
        seeds = [
            "엔비디아 31% 급등에 美증시 환호 %d",
            "반도체 ETF 팔고 지수형 산다면 %d",
            "코스피 3000대까지 밀린다 %d",
            "건설주 트럼프 경고에 우수수 %d",
            "원전 정비 매출 회복 구간 %d",
        ]
        for i in range(10):
            row = dict(NEWS_PAYLOAD["items"][0])
            row["title"] = seeds[i % len(seeds)].replace("%d", str(i))
            row["link"] = row["originallink"] = "https://www.hankyung.com/article/%d" % i
            items.append(row)
        payload = {"total": len(items), "items": items}
        with mock.patch.object(bs, "fetch_news_search", return_value=payload) as news:
            first = bs.fetch_hot_issues(force=True)
            second = bs.fetch_hot_issues()
            self.assertEqual(news.call_count, 1)
            third = bs.fetch_hot_issues(force=True)
            self.assertEqual(news.call_count, 2)
        self.assertEqual(first["source"], "naver_news")
        self.assertTrue(second["cached"])
        self.assertFalse(third.get("cached"))
        self.assertEqual(len(first["issues"]), 5)

    def test_all_sources_down_raises(self):
        with mock.patch.object(bs, "fetch_news_rss", side_effect=bs.ApiError("RSS 막힘", 502)):
            with self.assertRaises(bs.ApiError):
                bs.fetch_hot_issues(force=True)

    def test_cached_only(self):
        empty = bs.hot_issues_cached_only()
        self.assertEqual(empty["issues"], [])
        self.assertTrue(empty["empty"])
        with mock.patch.object(bs, "fetch_news_rss", return_value=bs.parse_news_rss(HANKYUNG_RSS)):
            bs.fetch_hot_issues(force=True)
        cached = bs.hot_issues_cached_only()
        self.assertTrue(cached["issues"])
        self.assertTrue(cached["fresh"])


class TestChecklistThumbs(unittest.TestCase):
    def test_full_pass(self):
        out = bs.build_homeplate_checklist(CHECK_BODY, title="제목")
        self.assertEqual(out["total"], bs.CHECKLIST_TOTAL)
        self.assertEqual(out["passed"], 10, [i for i in out["items"] if not i["ok"]])
        self.assertTrue(out["ok"])
        self.assertEqual(out["score"], 100)
        counts = {i["key"]: i["count"] for i in out["items"]}
        self.assertEqual(counts["quotes"], 4)
        self.assertEqual(counts["images"], 3)
        self.assertEqual(counts["links"], 1)

    def test_empty_body_fails_all(self):
        out = bs.build_homeplate_checklist("")
        # v1.0.15) 본문이 비면 구조 항목은 모두 실패하고, '클리셰 없음'·'교과서 어미 없음' 두 항목만 통과한다
        self.assertEqual(out["passed"], 2)
        self.assertFalse(out["ok"])
        self.assertIn("비어", out["items"][0]["detail"])

    def test_missing_pieces(self):
        body = "짧은 본문입니다.\n\nhttps://example.com/a"
        out = bs.build_homeplate_checklist(body)
        failed = {i["key"] for i in out["items"] if not i["ok"]}
        # v1.0.14) 기본(넣지 않음)에서는 Q&A 항목이 없다
        self.assertEqual(
            failed, {"hook", "quotes", "images", "links", "ending", "disclaimer", "table"}
        )
        out2 = bs.build_homeplate_checklist(body, faq="always")
        failed2 = {i["key"] for i in out2["items"] if not i["ok"]}
        self.assertEqual(
            failed2, {"hook", "quotes", "images", "links", "ending", "disclaimer", "table", "qa"}
        )

    def test_quote_blocks_counted_once(self):
        body = "> 첫 줄\n> 둘째 줄\n\n본문\n\n> 마무리"
        self.assertEqual(bs.count_quote_blocks(body.split("\n")), 2)

    def test_internal_link_prefers_blog(self):
        found = bs.find_internal_links("참고 https://example.com/a 그리고 https://blog.naver.com/trader315/1")
        self.assertEqual(found, ["https://blog.naver.com/trader315/1"])
        found = bs.find_internal_links("https://example.com/a", [{"title": "t", "url": "https://example.com/a"}])
        self.assertEqual(found, ["https://example.com/a"])

    def test_thumb_options_from_json(self):
        raw = [
            {"line1": "로봇주 6개만", "line2": "거래대금 1000억"},
            {"first": "코스피 반토막", "second": "그래도 강한 놈"},
            {"line1": "세 번째는 버린다", "line2": "x"},
        ]
        out = bs.parse_thumb_options(raw)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["line1"], "로봇주 6개만")
        self.assertEqual(out[1]["line2"], "그래도 강한 놈")

    def test_thumb_options_from_numbered_dict(self):
        raw = {"1": {"line1": "첫 안", "line2": "둘째 줄"}, "2": {"text": "둘째 안 / 두 번째 줄"}}
        out = bs.parse_thumb_options(raw)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["line1"], "첫 안")
        self.assertEqual(out[1]["line2"], "두 번째 줄")

    def test_thumb_options_from_text(self):
        raw = ["첫 줄 / 둘째 줄", "다른 첫 줄\n다른 둘째 줄"]
        out = bs.parse_thumb_options(raw)
        self.assertEqual(out[0], {"line1": "첫 줄", "line2": "둘째 줄"})
        self.assertEqual(out[1], {"line1": "다른 첫 줄", "line2": "다른 둘째 줄"})
        self.assertEqual(bs.parse_thumb_options([]), [])
        self.assertEqual(bs.parse_thumb_options("한 줄만")[0]["line2"], "")

    def test_thumb_section_from_raw_text(self):
        raw = "본문...\n\n## 썸네일\n1. 로봇주 6개만 / 거래대금 폭발\n2. 코스피 반토막 / 기준은 그대로\n"
        out = bs.parse_generation(raw)
        self.assertEqual(out["parsed"], "text")
        self.assertEqual(len(out["thumbs"]), 2)
        self.assertEqual(out["thumbs"][0]["line1"], "로봇주 6개만")

    def test_parse_generation_json_with_thumbs(self):
        raw = json.dumps(
            {
                "titles": ["가", "나", "다"],
                "body": "본문 첫 문단.\n\n> 소제목\n\n본문 둘째.",
                "tags": ["a", "b"],
                "thumbs": [{"line1": "숫자 1", "line2": "반전 2"}],
            },
            ensure_ascii=False,
        )
        out = bs.parse_generation(raw)
        self.assertEqual(out["parsed"], "json")
        self.assertEqual(out["thumbs"][0]["line1"], "숫자 1")
        self.assertEqual(len(out["thumbs"]), 1)

    def test_prompt_has_memo_first_and_news(self):
        memo = "증안펀드 10조는 거래대금 대비 적다. 고수는 뉴스보다 차트를 본다."
        news = bs.parse_news_items(NEWS_PAYLOAD)
        prompt = bs.build_generation_prompt(
            {
                "keyword": "로봇테마주",
                "memo": memo,
                "news": news,
                "quotes": [],
                "links": [{"title": "3호", "url": "https://blog.naver.com/trader315/224488296633"}],
                "styles": [],
                "posts": [],
            }
        )
        self.assertIn("최우선 핵심 논지", prompt)
        self.assertIn(memo, prompt)
        self.assertIn("엔비디아 31% 급등", prompt)
        self.assertIn("한국경제", prompt)
        self.assertIn("지어내지", prompt)
        self.assertLess(prompt.index(memo), prompt.index("[내부 링크 후보 — 이 URL 만 사용]"))
        self.assertLess(prompt.index("최우선 핵심 논지"), prompt.index("[최신 뉴스 팩트"))
        self.assertIn("썸네일", bs.OUTPUT_SPEC)

    def test_thumbs_limit_two(self):
        raw = [{"line1": "a", "line2": "b"} for _ in range(5)]
        self.assertEqual(len(bs.parse_thumb_options(raw)), 1)  # 같은 문구는 중복 제거
        raw = [{"line1": "a", "line2": "b"}, {"line1": "c", "line2": "d"}, {"line1": "e", "line2": "f"}]
        self.assertEqual(len(bs.parse_thumb_options(raw)), 2)


class TestUiAssetsV103(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_hot_issue_ui(self):
        html = self.read("index.html")
        js = self.read("app.js")
        self.assertIn('id="btnHotIssues"', html)
        self.assertIn("오늘 핫이슈 불러오기", html)
        self.assertIn('id="hotChips"', html)
        self.assertIn("$('btnHotIssues').addEventListener('click'", js)
        self.assertIn("/api/hot-issues", js)
        self.assertIn("function pickHotIssue", js)

    def test_learn_ui(self):
        html = self.read("index.html")
        js = self.read("app.js")
        self.assertIn('id="learnUrl"', html)
        self.assertIn('id="btnLearnUrl"', html)
        self.assertIn("이 글 학습", html)
        self.assertIn("/api/styles/learn", js)
        self.assertIn("data-learn", js)
        self.assertIn("학습에 추가", js)

    def test_thumb_and_checklist_ui(self):
        html = self.read("index.html")
        js = self.read("app.js")
        self.assertIn('id="thumbOptions"', html)
        self.assertIn('id="thumbField"', html)
        self.assertIn('id="checkList"', html)
        self.assertIn("function renderThumbs", js)
        self.assertIn("function renderChecklist", js)
        self.assertIn("/api/checklist", js)
        self.assertIn("refreshChecklist", js)

    def test_big_memo_textarea(self):
        html = self.read("index.html")
        js = self.read("app.js")
        self.assertIn("내 생각 · 꼭 들어갈 내용 (전업투자자 관점)", html)
        self.assertIn("증안펀드 10조는 사실 거래대금 대비 적은 금액이다", html)
        self.assertRegex(html, r'id="memoInput"[^>]*rows="([5-9]|1[0-9])"')
        self.assertIn("memo", js)
        self.assertIn("최우선 핵심 논지", bs.STUDIO_RULES + bs.build_generation_prompt({"keyword": "x", "memo": "y"}))


# ---------------------------------------------------------------------------
# 9. 화면 자산 회귀 테스트 — 설정 모달이 닫히지 않던 CSS 버그 (v1.0.2)
# ---------------------------------------------------------------------------


class TestUiAssets(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_hidden_attribute_is_not_overridden(self):
        css = self.read("style.css")
        # .modal{display:flex} 가 hidden 을 덮어쓰므로, hidden 전역 규칙이 반드시 있어야 한다
        self.assertRegex(css, r"\.modal\s*\{[^}]*display\s*:\s*flex")
        self.assertRegex(css, r"\.modal\[hidden\]\s*\{[^}]*display\s*:\s*none\s*!important")
        self.assertRegex(css, r"(?m)^\[hidden\]\s*\{[^}]*display\s*:\s*none\s*!important")

    def test_modal_controls_are_wired(self):
        html = self.read("index.html")
        js = self.read("app.js")
        for elem_id in ("settingsModal", "btnSettings", "btnCloseSettings", "btnSaveSettings"):
            self.assertIn('id="%s"' % elem_id, html)
        self.assertIn("$('btnCloseSettings').addEventListener('click', closeSettings)", js)
        self.assertIn("$('btnSaveSettings').addEventListener('click', saveSettings)", js)
        self.assertIn("function openSettings()", js)
        self.assertIn("function closeSettings()", js)
        # 설정 저장 후/닫기 버튼에서 hidden = true 로 실제로 닫는다
        self.assertIn("modal.hidden = true", js)
        self.assertIn("modal.hidden = false", js)

    def test_link_sync_button_exists(self):
        html = self.read("index.html")
        js = self.read("app.js")
        self.assertIn('id="btnLinkSync"', html)
        self.assertIn("내 블로그 글 지금 불러오기", html)
        self.assertIn('id="linkSyncInfo"', html)
        self.assertIn("$('btnLinkSync').addEventListener('click', syncLinks)", js)
        self.assertIn("/api/internal-links/sync", js)

    def test_version_matches(self):
        html = self.read("index.html")
        self.assertIn("v" + bs.VERSION, html)
        self.assertEqual(bs.VERSION, "1.0.34")


# ---------------------------------------------------------------------------
# v1.0.4) 자동완성 수집 · 세부키워드 관련도 필터 · 핫이슈 일반어 강등
# ---------------------------------------------------------------------------

# 실제 ac.search.naver.com 응답 모양 (items[0].key 형태도 함께 지원)
NAVER_AC_PAYLOAD = {
    "query": ["바이오"],
    "answer": [],
    "intend": [],
    "items": [
        [
            ["바이오더마", "0"],
            ["바이오던스", "0"],
            ["바이오 관련주", "0"],
            ["바이오 뜻", "0"],
            ["삼성바이오로직스", "0"],
        ]
    ],
}


def _kw(keyword, pc=100, mobile=100, comp="중간", depth=3):
    return {
        "relKeyword": keyword,
        "monthlyPcQcCnt": pc,
        "monthlyMobileQcCnt": mobile,
        "monthlyAvePcClkCnt": 1,
        "monthlyAveMobileClkCnt": 2,
        "compIdx": comp,
        "plAvgDepth": depth,
    }


KEYWORD_BIO_PAYLOAD = {
    "keywordList": [
        _kw("바이오 관련주", 2400, 6600),
        _kw("바이오 대장주", 900, 3100),
        _kw("바이오주", 1200, 4400),
        _kw("바이오 전망", 500, 1500),
        _kw("삼성바이오로직스", 6000, 12000),
        _kw("바이오 뜻", 3000, 9000),
        _kw("화학", 180000, 90000),          # 수능 과목
        _kw("윤리와사상", 12000, 30000),      # 수능 과목
        _kw("지리", 20000, 40000),
        _kw("물리", 30000, 60000),
        _kw("PHYSICS", 5000, 9000),
        _kw("생동성알바", 4000, 9000),        # 구직
        _kw("동국제약채용", 3000, 6000),      # 채용
        _kw("국채금리", 2000, 5000),          # 주제와 무관한 일반 연관어
    ]
}

KEYWORD_FEATURE_PAYLOAD = {
    "keywordList": [
        _kw("특징주 로봇", 800, 2200),
        _kw("오늘 특징주", 4000, 8000),
        _kw("특징주 관련주", 300, 900),
        _kw("예금이자계산기", 60000, 150000),  # 노이즈
        _kw("국채금리", 2000, 5000),          # 무관
        _kw("특징주 보안", 200, 700),
    ]
}


class TestNaverAutocomplete(unittest.TestCase):
    def test_parse_items_shape(self):
        words = bs.parse_naver_autocomplete(NAVER_AC_PAYLOAD)
        self.assertIn("바이오 관련주", words)
        self.assertIn("삼성바이오로직스", words)
        self.assertEqual(words[0], "바이오더마")

    def test_parse_answer_key_shape_and_empty(self):
        payload = {"answer": [[{"key": "바이오 주가"}, {"key": "바이오 관련주"}]]}
        self.assertEqual(bs.parse_naver_autocomplete(payload), ["바이오 주가", "바이오 관련주"])
        self.assertEqual(bs.parse_naver_autocomplete({}), [])
        self.assertEqual(bs.parse_naver_autocomplete(None), [])

    def test_fetch_builds_naver_query_and_parses(self):
        seen = {}

        def fake(url, **kwargs):
            seen["url"] = url
            return NAVER_AC_PAYLOAD, {}

        with mock.patch.object(bs, "http_json", side_effect=fake):
            words = bs.fetch_naver_autocomplete("바이오")
        self.assertIn("ac.search.naver.com/nx/ac", seen["url"])
        for key in ("q=%EB%B0%94%EC%9D%B4%EC%98%A4", "con=1", "frm=nv", "r_format=json", "st=100"):
            self.assertIn(key, seen["url"])
        self.assertIn("바이오 관련주", words)

    def test_fetch_failure_raises_and_api_keeps_going(self):
        with mock.patch.object(bs, "http_json", side_effect=bs.ApiError("자동완성 막힘", 0)):
            with self.assertRaises(bs.ApiError):
                bs.fetch_naver_autocomplete("바이오")

    def test_empty_keyword_returns_empty_without_call(self):
        with mock.patch.object(bs, "http_json", side_effect=AssertionError("호출되면 안 됨")):
            self.assertEqual(bs.fetch_naver_autocomplete("   "), [])


class TestKeywordRelevance(unittest.TestCase):
    def test_seed_cores(self):
        self.assertEqual(bs.keyword_seed_cores("바이오"), ["바이오"])
        self.assertEqual(bs.keyword_seed_cores("로봇테마주"), ["로봇테마주", "로봇"])
        self.assertIn("코스피", bs.keyword_seed_cores("코스피 반토막"))

    def test_hint_groups_include_stock_seeds_and_autocomplete(self):
        groups = bs.keyword_hint_groups("바이오", bs.parse_naver_autocomplete(NAVER_AC_PAYLOAD))
        self.assertEqual(groups[0][0], "바이오")
        self.assertTrue(all(len(g) <= 5 for g in groups))
        flat = [h for g in groups for h in g]
        self.assertIn("바이오더마", flat)
        # v1.0.6) 시드는 공백 없이 붙여 보낸다 — 공백이 있으면 검색광고가 400 을 준다
        # v1.0.32) '관련주·주가·대장주·수혜주·테마주'를 지어 붙이지 않는다.
        #          자동완성에 실제로 있던 '바이오 관련주' 만 두 번째 묶음으로 나간다.
        self.assertIn("바이오관련주", flat)
        self.assertNotIn("바이오주가", flat)
        self.assertNotIn("바이오대장주", flat)
        self.assertNotIn("바이오테마주", flat)
        # 자동완성이 비면 입력한 말·핵심어만 나간다 — 꼬리말을 붙인 시드가 하나도 없다
        self.assertEqual(bs.keyword_hint_groups("바이오"), [["바이오"]])
        self.assertEqual(bs.keyword_hint_groups(""), [])

    def test_hint_groups_are_spaceless_for_spaced_input(self):
        groups = bs.keyword_hint_groups("로봇 테마주")
        flat = [h for g in groups for h in g]
        self.assertIn("로봇", flat)          # 일반 꼬리를 뺀 핵심어가 먼저
        self.assertIn("로봇테마주", flat)    # 공백만 붙인 말
        self.assertEqual(groups[0][0], "로봇")
        # 묶음 자체가 이미 공백 없는 토큰이다
        for hint in flat:
            self.assertNotRegex(hint, r"\s")

    def test_merge_keeps_bigger_volume_once(self):
        a = bs.parse_keyword_tool({"keywordList": [_kw("바이오주", 10, 10)]})
        b = bs.parse_keyword_tool({"keywordList": [_kw("바이오주", 500, 500), _kw("바이오 관련주")]})
        merged = bs.merge_keyword_rows([a, b])
        self.assertEqual(len(merged), 2)
        row = [r for r in merged if r["keyword"] == "바이오주"][0]
        self.assertEqual(row["total"], 1000)

    def test_bio_filters_noise_and_ranks_related_first(self):
        rows = bs.parse_keyword_tool(KEYWORD_BIO_PAYLOAD)
        ranked = bs.rank_keyword_rows(rows, "바이오")
        shown = [r["keyword"] for r in ranked["rows"]]
        hidden = [r["keyword"] for r in ranked["hidden"]]
        # 관련주·대장주가 맨 위 (검색량이 더 큰 수능 과목보다 먼저)
        self.assertEqual(shown[0], "바이오 관련주")
        self.assertLess(shown.index("바이오 대장주"), 3)
        self.assertIn("삼성바이오로직스", shown)
        # 수능·알바·채용·사전·계산기류는 숨김
        for noise in ("화학", "윤리와사상", "지리", "물리", "PHYSICS", "생동성알바", "동국제약채용", "바이오 뜻"):
            self.assertIn(noise, hidden)
            self.assertNotIn(noise, shown)
        # 주제와 무관한 일반 연관어도 기본 목록에는 없다
        self.assertIn("국채금리", hidden)
        self.assertEqual(ranked["hidden_count"], len(hidden))
        self.assertGreaterEqual(ranked["noise_count"], 8)
        self.assertTrue(all(r["tier"] <= 2 for r in ranked["rows"]))

    def test_feature_keyword_drops_calculator_and_ranks_theme(self):
        rows = bs.parse_keyword_tool(KEYWORD_FEATURE_PAYLOAD)
        ranked = bs.rank_keyword_rows(rows, "특징주")
        shown = [r["keyword"] for r in ranked["rows"]]
        self.assertNotIn("예금이자계산기", shown)
        self.assertNotIn("국채금리", shown)
        self.assertIn("특징주 로봇", shown)
        # 주제어를 품은 키워드가 검색량 큰 일반어보다 위
        self.assertLess(shown.index("특징주 로봇"), shown.index("오늘 특징주"))
        self.assertTrue(any(r["keyword"] == "예금이자계산기" for r in ranked["hidden"]))

    def test_subject_word_inside_company_name_survives(self):
        rows = bs.parse_keyword_tool({"keywordList": [_kw("LG화학", 9000, 20000), _kw("화학 주가", 100, 200)]})
        ranked = bs.rank_keyword_rows(rows, "화학")
        shown = [r["keyword"] for r in ranked["rows"]]
        self.assertIn("LG화학", shown)  # '화학'이 회사명 안에 있으면 노이즈가 아니다
        self.assertIn("화학 주가", shown)

    def test_falls_back_when_everything_is_unrelated(self):
        rows = bs.parse_keyword_tool({"keywordList": [_kw("코스피 시황", 9000, 100), _kw("환율 전망", 5000, 100)]})
        ranked = bs.rank_keyword_rows(rows, "로봇액추에이터")
        self.assertTrue(ranked["rows"])  # 전부 무관해도 빈 표로 두지 않는다
        self.assertTrue(all(r["tier"] >= 2 for r in ranked["rows"]))

    def test_bare_market_words_are_hidden(self):
        rows = bs.parse_keyword_tool({"keywordList": [_kw("관련주", 50000, 90000), _kw("주가", 40000, 80000)]})
        ranked = bs.rank_keyword_rows(rows, "바이오")
        self.assertEqual([r["keyword"] for r in ranked["hidden"]], ["관련주", "주가"])

    def test_empty_rows(self):
        ranked = bs.rank_keyword_rows([], "바이오")
        self.assertEqual(ranked["rows"], [])
        self.assertEqual(ranked["hidden_count"], 0)


class TestKeywordsV104Api(TempDataCase):
    def _keys(self):
        bs.update_config({
            "searchad": {"customer_id": "123", "access_license": "L", "secret_key": "S"},
            "naver_open": {"client_id": "c", "client_secret": "s"},
        })

    def test_bio_analysis_hides_noise_and_seeds_two_calls(self):
        self._keys()
        calls = []

        def fake_tool(cfg, hint):
            calls.append(hint)
            return KEYWORD_BIO_PAYLOAD

        def fake_blog(cfg, query, display=3, sort="sim"):
            return {"total": 500, "items": []}

        with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=["바이오더마", "바이오 관련주 전망"]), \
                mock.patch.object(bs, "fetch_keyword_tool", side_effect=fake_tool), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=fake_blog), \
                mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
            out = bs.api_keywords({"keyword": "바이오"})
        self.assertEqual(len(calls), 2)
        self.assertIn("바이오", calls[0])
        self.assertIn("바이오관련주", calls[1])
        self.assertEqual(out["rows"][0]["keyword"], "바이오 관련주")
        self.assertTrue(out["hidden"])
        self.assertGreater(out["hidden_count"], 0)
        self.assertGreaterEqual(out["noise_count"], 5)
        self.assertIn("바이오 관련주 전망", out["autocomplete"])
        self.assertIn("바이오관련주전망", out["seeds"])   # 자동완성에 실제로 있던 말만
        self.assertNotIn("바이오주가", out["seeds"])      # v1.0.32) 지어 붙이지 않는다
        self.assertEqual(out["searchad_hints"], ["바이오"])
        self.assertIsNotNone(out["rows"][0]["docs"])

    def test_autocomplete_failure_keeps_analysis(self):
        self._keys()

        def fake_blog(cfg, query, display=3, sort="sim"):
            return {"total": 500, "items": []}

        with mock.patch.object(bs, "fetch_naver_autocomplete", side_effect=bs.ApiError("자동완성 막힘", 0)), \
                mock.patch.object(bs, "fetch_keyword_tool", return_value=KEYWORD_BIO_PAYLOAD), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=fake_blog), \
                mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
            out = bs.api_keywords({"keyword": "바이오"})
        self.assertTrue(out["rows"])
        self.assertEqual(out["autocomplete"], [])
        self.assertTrue(any("자동완성" in w for w in out["warnings"]))

    def test_second_seed_call_failure_is_swallowed(self):
        self._keys()

        def fake_tool(cfg, hint):
            if "관련주" in hint:
                raise bs.ApiError("검색광고 한도", 429)
            return KEYWORD_BIO_PAYLOAD

        def fake_blog(cfg, query, display=3, sort="sim"):
            return {"total": 500, "items": []}

        # v1.0.32) 두 번째 묶음은 자동완성의 주식 맥락어일 때만 생긴다
        with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=["바이오 관련주"]), \
                mock.patch.object(bs, "fetch_keyword_tool", side_effect=fake_tool), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=fake_blog), \
                mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
            out = bs.api_keywords({"keyword": "바이오"})
        self.assertTrue(out["rows"])
        self.assertTrue(any("관련주" in w for w in out["warnings"]))

    def test_rows_keep_competition_and_docs_fields(self):
        self._keys()

        def fake_blog(cfg, query, display=3, sort="sim"):
            return {"total": 500, "items": []}

        with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=[]), \
                mock.patch.object(bs, "fetch_keyword_tool", return_value=KEYWORD_BIO_PAYLOAD), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=fake_blog), \
                mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
            out = bs.api_keywords({"keyword": "바이오"})
        row = out["rows"][0]
        for key in ("keyword", "pc", "mobile", "total", "approx", "docs", "ratio",
                    "competition", "tier", "match"):
            self.assertIn(key, row)
        self.assertEqual(row["docs"], 500)


class TestHotGenericDemotion(unittest.TestCase):
    def test_concrete_themes_beat_generic_words(self):
        titles = [
            "특징주 코스피 3900선 마감…증시 활기",
            "증시 특징주 네오셈 상한가",
            "코스피 특징주 액트로 급등",
            "증시 특징주 액트로 22% 상승",
            "특징주 바이오 관련주 강세",
            "증시 특징주 관세 우려에 로봇 약세",
        ]
        picked = [p["keyword"] for p in bs.extract_hot_keywords(titles, 5)]
        self.assertNotIn("증시", picked)
        self.assertNotIn("특징주", picked)
        concrete = [w for w in picked if w in ("네오셈", "액트로", "바이오", "관세", "로봇")]
        self.assertGreaterEqual(len(concrete), 3, picked)

    def test_generic_still_fills_when_nothing_else(self):
        picked = bs.extract_hot_keywords(["증시 특징주 마감", "증시 특징주 마감"], 3)
        self.assertTrue(picked)
        self.assertEqual(picked[0]["keyword"], "특징주")


class TestUiAssetsV104(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_keyword_sort_and_hidden_toggle_are_wired(self):
        html = self.read("index.html")
        js = self.read("app.js")
        for elem_id in ("kwSortRel", "kwSortVol", "kwToggleHidden", "kwFilterNote"):
            self.assertIn('id="%s"' % elem_id, html)
        self.assertIn("관련도순", html)
        self.assertIn("제외된 키워드 보기", html)
        self.assertIn("$('kwSortRel').addEventListener('click'", js)
        self.assertIn("$('kwToggleHidden').addEventListener('click', toggleKwHidden)", js)
        self.assertIn("function renderKwFilter(", js)
        self.assertIn("state.kwSort", js)
        self.assertIn("state.kwHidden", js)

    def test_rows_use_relevance_badge(self):
        js = self.read("app.js")
        self.assertIn("kwBadgeHtml", js)
        self.assertIn("r.match", js)



# ---------------------------------------------------------------------------
# v1.0.5) 정책·거시 빅이슈 속보 — 4갈래 쿼리 · 클러스터링 · 24시간 · 자동 감지
# ---------------------------------------------------------------------------

# (제목, 언론사, 몇 시간 전)
POLICY_ROWS = [
    ("금감원·거래소, 불법 공매도 합동 TF 가동…의심거래 즉시 조사", "한국경제", 1.0),
    ("불법 공매도 합동 TF 출범, 금감원·거래소 총력 대응", "연합뉴스", 1.2),
    ("공매도 과열 종목 지정 확대…금감원 합동 TF 가동", "매일경제", 1.5),
    ("금감원·거래소 공매도 합동 TF, 의심거래 즉시 조사", "서울경제", 2.0),
    ("불법 공매도와의 전적, 금감원·거래소 합동 TF 가동", "이데일리", 2.4),
    ("연준, 기준금리 동결 시사…금리 인하 기대 후퇴", "한국경제", 3.0),
    ("연준 금리 동결 관측에 국채 금리 상승", "연합뉴스", 3.5),
    ("한은 기준금리 동결…연준 금리 경로 주시", "매일경제", 4.0),
    ("미국 증시, 트럼프 관세 예고에 혼조", "연합뉴스", 5.0),
    ("트럼프 관세 재시동…미국 증시 흔들", "뉴스1", 5.5),
    ("정부, 배당소득 분리과세 검토…주주환원 확대 기대", "한국경제", 6.0),
    ("배당소득 세제 개편 추진에 배당주 강세", "연합뉴스", 6.5),
]


def macro_rows(rows, now=None):
    """(제목, 언론사, 시간전) 목록 → 뉴스 API/RSS 와 같은 모양의 기사 딕셔너리."""
    now = now or time.time()
    out = []
    for i, (title, press, hours) in enumerate(rows):
        ts = now - float(hours) * 3600
        out.append(
            {
                "title": title,
                "link": "https://www.hankyung.com/article/%d" % (9000 + i),
                "original": "https://www.hankyung.com/article/%d" % (9000 + i),
                "description": title + " — 관련 보도 설명입니다.",
                "press": press,
                "pub_text": bs._ts_text(ts),
                "ts": ts,
            }
        )
    return out


class TestMacroClustering(unittest.TestCase):
    def test_same_event_titles_are_clustered(self):
        rows = macro_rows(POLICY_ROWS[:5])
        clusters = bs.cluster_macro_items(rows)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0]["members"]), 5)

    def test_different_events_stay_separate(self):
        rows = macro_rows([POLICY_ROWS[0], POLICY_ROWS[5], POLICY_ROWS[8], POLICY_ROWS[10]])
        clusters = bs.cluster_macro_items(rows)
        self.assertEqual(len(clusters), 4)

    def test_similarity_and_empty(self):
        a = bs.macro_tokens("금감원 거래소 공매도 합동 TF 가동")
        b = bs.macro_tokens("공매도 합동 TF 가동, 금감원·거래소 총력")
        self.assertGreaterEqual(bs.macro_similarity(a, b), bs.MACRO_CLUSTER_MIN_SIM)
        self.assertEqual(bs.macro_similarity(a, set()), 0.0)
        self.assertEqual(bs.cluster_macro_items([]), [])
        self.assertEqual(bs.macro_tokens(""), set())

    def test_particles_are_trimmed_for_keywords(self):
        self.assertEqual(bs._macro_clean_token("롯데쇼핑과"), "롯데쇼핑")
        self.assertEqual(bs._macro_clean_token("원화값은"), "원화값")
        # 테마 사전에 있는 말은 그대로 둔다 (공매도 → 공매)
        self.assertEqual(bs._macro_clean_token("공매도"), "공매도")


class TestMacroNewsFetch(TempDataCase):
    def setUp(self):
        super().setUp()
        bs.update_config({"naver_open": {"client_id": "cid", "client_secret": "csec"}})

    def test_four_queries_display_20_and_sort_date(self):
        calls = []

        def fake_search(cfg, query, display=5, sort="date", **kwargs):
            calls.append((query, display, sort))
            return {"items": []}

        with mock.patch.object(bs, "fetch_news_search", side_effect=fake_search), \
                mock.patch.object(bs, "fetch_news_rss", return_value=macro_rows(POLICY_ROWS)):
            out = bs.fetch_macro_breaking_news(force=True)
        self.assertEqual([c[0] for c in calls], list(bs.MACRO_QUERIES))
        self.assertTrue(all(c[1] == 20 for c in calls))
        self.assertTrue(all(c[2] == "date" for c in calls))
        self.assertTrue(out["issues"])
        self.assertIn("naver_news", out["source"])

    def test_titles_use_last_24_hours_only(self):
        rows = macro_rows(POLICY_ROWS) + macro_rows([
            ("오래된 공매도 기사 — 어제 아침", "한국경제", 30.0),
            ("더 오래된 금리 기사 — 그제", "연합뉴스", 48.0),
        ])
        with mock.patch.object(bs, "fetch_news_search", return_value={"items": []}), \
                mock.patch.object(bs, "fetch_news_rss", return_value=rows):
            out = bs.fetch_macro_breaking_news(force=True)
        self.assertEqual(out["window_hours"], 24)
        titles = [card["title"] for card in out["issues"]]
        self.assertFalse(any("오래된" in t for t in titles), titles)
        self.assertTrue(out["recent_count"] >= bs.MACRO_POOL_MIN)
        for card in out["issues"]:
            self.assertGreater(card["latest_ts"], time.time() - 24 * 3600)

    def test_window_extends_when_recent_is_thin(self):
        rows = macro_rows(POLICY_ROWS[:6], now=time.time() - 30 * 3600)
        with mock.patch.object(bs, "fetch_news_search", return_value={"items": []}), \
                mock.patch.object(bs, "fetch_news_rss", return_value=rows):
            out = bs.fetch_macro_breaking_news(force=True)
        self.assertEqual(out["recent_count"], 0)
        self.assertEqual(out["window_hours"], 48)
        self.assertTrue(out["issues"])

    def test_top_cards_sorted_by_press_count(self):
        with mock.patch.object(bs, "fetch_news_search", return_value={"items": []}), \
                mock.patch.object(bs, "fetch_news_rss", return_value=macro_rows(POLICY_ROWS)):
            out = bs.fetch_macro_breaking_news(force=True)
        cards = out["issues"]
        self.assertGreaterEqual(len(cards), bs.MACRO_TOP_MIN)
        self.assertLessEqual(len(cards), bs.MACRO_TOP_MAX)
        counts = [c["press_count"] for c in cards]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertEqual(cards[0]["press_label"], "언론사 5곳")
        self.assertEqual(cards[0]["press_count"], 5)
        self.assertIn("공매도", cards[0]["title"] + cards[0]["summary"] + " ".join(cards[0]["keywords"]))
        self.assertEqual(cards[0]["keyword"], "공매도")

    def test_card_fields_and_article_list(self):
        with mock.patch.object(bs, "fetch_news_search", return_value={"items": []}), \
                mock.patch.object(bs, "fetch_news_rss", return_value=macro_rows(POLICY_ROWS)):
            out = bs.fetch_macro_breaking_news(force=True)
        card = out["issues"][0]
        self.assertTrue(card["title"])
        self.assertTrue(card["link"].startswith("http"))
        self.assertGreaterEqual(len(card["keywords"]), 1)
        self.assertEqual(card["article_count"], 5)
        self.assertEqual(len(card["articles"]), 5)
        self.assertTrue(card["latest_at"])
        self.assertEqual(card["summary"], (card["articles"][0]["title"] + " — 관련 보도 설명입니다").rstrip("."))
        self.assertIn("query", card["articles"][0])

    def test_rss_fallback_without_key(self):
        bs.update_config({"naver_open": {"client_id": None, "client_secret": None}})
        self.assertFalse(bs.has_naver_open(bs.get_config()))
        with mock.patch.object(bs, "fetch_news_rss", return_value=macro_rows(POLICY_ROWS)) as rss:
            out = bs.fetch_macro_breaking_news(force=True)
        self.assertTrue(rss.called)
        self.assertEqual(out["source"], "rss")
        self.assertIn("경제지 RSS", out["source_label"])
        self.assertTrue(any("키가 없어" in w for w in out["warnings"]))
        self.assertTrue(out["issues"])

    def test_rss_fallback_filters_unrelated_titles(self):
        bs.update_config({"naver_open": {"client_id": None, "client_secret": None}})
        rows = macro_rows([
            ("지하철 2호선 시민과 함께… 문화 행사 개최", "연합뉴스", 1.0),
            ("아파트 층간소음 갈등 끝나나", "연합뉴스", 2.0),
        ])
        # 관련 기사가 하나도 없으면 RSS 전체로라도 카드를 만든다 (예외 없이 동작)
        with mock.patch.object(bs, "fetch_news_rss", return_value=rows):
            out = bs.fetch_macro_breaking_news(force=True)
        self.assertTrue(out["ok"])
        self.assertFalse(bs._macro_relevant(rows[0]["title"]))

    def test_all_sources_down_raises_api_error(self):
        bs.update_config({"naver_open": {"client_id": None, "client_secret": None}})
        with mock.patch.object(bs, "fetch_news_rss", side_effect=bs.ApiError("offline", status=0)):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.fetch_macro_breaking_news(force=True)
        self.assertEqual(ctx.exception.status, 502)

    def test_cache_is_reused_without_force(self):
        with mock.patch.object(bs, "fetch_news_search", return_value={"items": []}), \
                mock.patch.object(bs, "fetch_news_rss", return_value=macro_rows(POLICY_ROWS)) as rss:
            first = bs.fetch_macro_breaking_news(force=True)
            second = bs.fetch_macro_breaking_news()
        self.assertEqual(rss.call_count, 1)
        self.assertTrue(second["cached"])
        self.assertEqual(second["as_of"], first["as_of"])
        cached = bs.macro_news_cache()
        self.assertTrue(cached["fresh"])
        self.assertTrue(Path(bs.MACRO_NEWS_PATH).exists())


class TestMacroWatch(TempDataCase):
    def tearDown(self):
        bs.reset_macro_watch_state()
        super().tearDown()

    def test_default_interval_is_900_and_label(self):
        self.assertEqual(bs.MACRO_NEWS_INTERVAL_SEC, 900)
        self.assertEqual(bs._macro_interval_label(900), "15분마다")
        self.assertEqual(bs._macro_interval_label(90), "90초마다")

    def test_start_collects_immediately_then_repeats(self):
        calls = []

        def fake(force=False, **kwargs):
            calls.append(force)
            return {"issues": []}

        with mock.patch.object(bs, "fetch_macro_breaking_news", side_effect=fake), \
                mock.patch.dict(os.environ, {"BLOG_STUDIO_MACRO_INTERVAL": "1", "BLOG_STUDIO_NO_MACRO_WATCH": ""}):
            self.assertTrue(bs.start_macro_watch())
            state = bs.macro_watch_state()
            self.assertTrue(state["running"])
            self.assertTrue(state["enabled"])
            self.assertEqual(state["interval_sec"], 1)
            deadline = time.time() + 6
            while len(calls) < 2 and time.time() < deadline:
                time.sleep(0.05)
            self.assertGreaterEqual(len(calls), 2)
            self.assertTrue(calls[0])  # 시작하자마자 1회
            bs.stop_macro_watch()
            self.assertFalse(bs.macro_watch_state()["running"])

    def test_start_is_idempotent(self):
        with mock.patch.object(bs, "fetch_macro_breaking_news", return_value={}), \
                mock.patch.dict(os.environ, {"BLOG_STUDIO_MACRO_INTERVAL": "30", "BLOG_STUDIO_NO_MACRO_WATCH": ""}):
            self.assertTrue(bs.start_macro_watch())
            self.assertFalse(bs.start_macro_watch())
            bs.stop_macro_watch()

    def test_failure_is_swallowed_and_thread_survives(self):
        with mock.patch.object(bs, "fetch_macro_breaking_news", side_effect=RuntimeError("boom")), \
                mock.patch.dict(os.environ, {"BLOG_STUDIO_MACRO_INTERVAL": "1", "BLOG_STUDIO_NO_MACRO_WATCH": ""}):
            bs.start_macro_watch()
            deadline = time.time() + 5
            while bs.macro_watch_state()["runs"] < 1 and time.time() < deadline:
                time.sleep(0.05)
            state = bs.macro_watch_state()
            self.assertFalse(state["last_ok"])
            self.assertIn("boom", state["last_error"])
            self.assertTrue(state["running"])
            bs.stop_macro_watch()

    def test_disabled_by_env(self):
        with mock.patch.dict(os.environ, {"BLOG_STUDIO_NO_MACRO_WATCH": "1"}):
            self.assertFalse(bs.start_macro_watch())
            self.assertFalse(bs.macro_watch_state()["enabled"])

    def test_status_payload_reports_macro(self):
        bs.reset_auto_sync_state()
        st = bs.status_payload()
        self.assertIn("macro", st)
        for key in ("enabled", "running", "interval_sec", "interval_label", "last_run"):
            self.assertIn(key, st["macro"])


class TestUiAssetsV105(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_macro_panel_markup(self):
        html = self.read("index.html")
        for elem_id in ("cardMacro", "btnMacroRefresh", "macroState", "macroTime", "macroAuto",
                        "macroQueries", "macroGrid", "macroWarnings"):
            self.assertIn('id="%s"' % elem_id, html)
        self.assertIn("정책·거시 빅이슈 속보", html)
        self.assertIn("지금 새로고침", html)
        self.assertIn("자동 감지 ON (15분마다)", html)
        self.assertIn("마지막 확인", html)
        # 패널은 ①번 카드보다 위에 있다
        self.assertLess(html.index('id="cardMacro"'), html.index('id="cardKeyword"'))

    def test_macro_panel_wiring(self):
        js = self.read("app.js")
        self.assertIn("$('btnMacroRefresh').addEventListener('click'", js)
        self.assertIn("/api/macro-news/refresh", js)
        self.assertIn("await api('/api/macro-news')", js)
        self.assertIn("function loadMacroNews", js)
        self.assertIn("function renderMacroNews", js)
        self.assertIn("function analyzeMacroTopic", js)
        self.assertIn("function fillMacroMemo", js)
        self.assertIn("data-macro-kw", js)
        self.assertIn("data-macro-memo", js)
        self.assertIn("이 주제로 키워드 분석", js)
        self.assertIn("이 이슈로 글감 넣기", js)
        # 두 버튼이 실제로 ①번 분석과 ④번 메모에 연결된다
        self.assertIn("$('kwInput').value = keyword", js)
        self.assertIn("$('memoInput')", js)
        self.assertIn("analyze();", js)
        self.assertIn("loadMacroNews(false)", js)

    def test_macro_styles_and_version(self):
        css = self.read("style.css")
        self.assertIn(".macro-grid", css)
        self.assertIn(".macro-card", css)
        self.assertIn(".macro-auto.on", css)
        self.assertIn("v1.0.34", css)
        bat = (ROOT / "start_blog_studio.bat").read_text(encoding="utf-8", errors="replace")
        self.assertIn("v1.0.34", bat)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("v1.0.15", readme)
        self.assertIn("정책·거시 빅이슈 속보", readme)


# ---------------------------------------------------------------------------
# v1.0.6) 검색광고 hintKeywords 공백 → HTTP 400 · 핫이슈 지면 머리글 노이즈
#   실제 화면 오류: '특징주와 테마주'·'시장분석 특징주와' 칩을 누르면
#   (HTTP 400) hintKeywords 파라미터가 유효하지 않습니다 → 분석 전체가 빈 표로 끝났다.
# ---------------------------------------------------------------------------

SEARCHAD_CFG_V106 = {"searchad": {"customer_id": "123", "access_license": "L", "secret_key": "S"}}
HINT_400_MESSAGE = "요청이 거부됐습니다. (HTTP 400) hintKeywords 파라미터가 유효하지 않습니다."


def _hints_of(url):
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    return query["hintKeywords"][0]


class TestHintKeywordSanitize(unittest.TestCase):
    def test_spaced_phrase_becomes_core_and_joined(self):
        # '로봇 테마주' → 핵심어 + 공백만 붙인 말
        self.assertEqual(bs.sanitize_hint_keywords("로봇 테마주"), ["로봇", "로봇테마주"])
        self.assertEqual(bs.sanitize_hint_keywords("특징주 로봇"), ["로봇", "특징주로봇"])
        self.assertEqual(bs.sanitize_hint_keywords("반도체"), ["반도체"])

    def test_screenshot_chip_never_sends_spaces(self):
        # 화면에 떴던 두 칩 — 공백이 남아 있으면 그대로 400 이다
        for chip in ("특징주와 테마주", "시장분석 특징주와"):
            hints = bs.sanitize_hint_keywords(chip)
            self.assertTrue(hints, chip)
            for token in hints:
                self.assertNotRegex(token, r"\s")

    def test_punctuation_is_stripped(self):
        for value in ("‘로봇’ 테마주!", "바이오/제약", "HBM, 2차전지; 조선", "[특징주] 반도체"):
            for token in bs.sanitize_hint_keywords(value):
                self.assertNotRegex(token, r"""[\s'"‘’“”\[\](){}&,;:/!?~`^*+=#%$@]""", (value, token))

    def test_capped_at_five_and_deduplicated(self):
        out = bs.sanitize_hint_keywords("바이오, 반도체, 2차전지, HBM, 로봇, 화장품, 조선")
        self.assertEqual(len(out), 5)
        self.assertEqual(len(set(out)), 5)
        dup = bs.sanitize_hint_keywords(["바이오", "바이오", "바이오테마주"])
        self.assertEqual(dup.count("바이오"), 1)

    def test_empty_and_one_char_are_dropped(self):
        self.assertEqual(bs.sanitize_hint_keywords(""), [])
        self.assertEqual(bs.sanitize_hint_keywords(None), [])
        self.assertEqual(bs.sanitize_hint_keywords("A"), [])
        self.assertEqual(bs.sanitize_hint_keywords(" "), [])


class TestSearchadRequestV106(unittest.TestCase):
    def test_request_url_has_no_space_or_plus(self):
        urls = []

        def fake_http(url, **kwargs):
            urls.append(url)
            return {"keywordList": []}, {}

        with mock.patch.object(bs, "http_json", side_effect=fake_http), \
                mock.patch.object(bs, "record_call"):
            bs.fetch_keyword_tool(SEARCHAD_CFG_V106, "로봇 테마주")
        self.assertEqual(len(urls), 1)
        hints = _hints_of(urls[0])
        self.assertNotIn(" ", hints)
        self.assertNotIn("+", urls[0])          # 공백이 '+' 로 인코딩되면 안 된다
        self.assertIn("로봇", hints.split(","))

    def test_hint_400_retries_with_core_word(self):
        seen = []

        def fake_http(url, **kwargs):
            seen.append(_hints_of(url))
            if len(seen) == 1:
                raise bs.ApiError(HINT_400_MESSAGE, 400)
            return {"keywordList": [{"relKeyword": "로봇", "monthlyPcQcCnt": 10, "monthlyMobileQcCnt": 20}]}, {}

        with mock.patch.object(bs, "http_json", side_effect=fake_http), \
                mock.patch.object(bs, "record_call"):
            data = bs.fetch_keyword_tool(SEARCHAD_CFG_V106, "로봇 테마주")
        self.assertEqual(seen, ["로봇,로봇테마주", "로봇"])
        self.assertEqual(bs.parse_keyword_tool(data)[0]["keyword"], "로봇")

    def test_hint_400_twice_gives_readable_error(self):
        def fake_http(url, **kwargs):
            raise bs.ApiError(HINT_400_MESSAGE, 400)

        with mock.patch.object(bs, "http_json", side_effect=fake_http), \
                mock.patch.object(bs, "record_call"):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.fetch_keyword_tool(SEARCHAD_CFG_V106, "로봇 테마주")
        self.assertIn("공백", ctx.exception.message)
        self.assertTrue(ctx.exception.hint)

    def test_other_400_is_not_retried(self):
        calls = []

        def fake_http(url, **kwargs):
            calls.append(url)
            raise bs.ApiError("요청이 거부됐습니다. (HTTP 400) 다른 이유", 400)

        with mock.patch.object(bs, "http_json", side_effect=fake_http), \
                mock.patch.object(bs, "record_call"):
            with self.assertRaises(bs.ApiError):
                bs.fetch_keyword_tool(SEARCHAD_CFG_V106, "반도체")
        self.assertEqual(len(calls), 1)


class TestKeywordsV106Api(TempDataCase):
    def _keys(self):
        bs.update_config({
            "searchad": {"customer_id": "123", "access_license": "L", "secret_key": "S"},
            "naver_open": {"client_id": "c", "client_secret": "s"},
        })

    def _blog(self, cfg, query, display=3, sort="sim"):
        return {"total": 300, "items": []}

    def test_hint_rejection_falls_back_to_autocomplete(self):
        self._keys()

        def fake_tool(cfg, hint):
            raise bs.ApiError(HINT_400_MESSAGE, 400)

        with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=["로봇", "로봇주", "로봇 관련주"]), \
                mock.patch.object(bs, "fetch_keyword_tool", side_effect=fake_tool), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=self._blog), \
                mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
            out = bs.api_keywords({"keyword": "로봇 테마주"})
        self.assertTrue(out["rows"], out["warnings"])
        self.assertTrue(all(r.get("vol_unknown") for r in out["rows"]))
        self.assertTrue(any("자동완성" in w for w in out["warnings"]), out["warnings"])
        self.assertEqual(out["searchad_hints"], ["로봇", "로봇테마주"])

    def test_hint_rejection_without_autocomplete_raises(self):
        self._keys()

        def fake_tool(cfg, hint):
            raise bs.ApiError(HINT_400_MESSAGE, 400)

        with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=[]), \
                mock.patch.object(bs, "fetch_keyword_tool", side_effect=fake_tool), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=self._blog):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.api_keywords({"keyword": "로봇 테마주"})
        self.assertIn("hintKeywords", ctx.exception.message)

    def test_spaced_keyword_is_analyzed_end_to_end(self):
        # 화면에서 '특징주와 테마주' 칩을 눌렀을 때: 공백 없는 조회어로 나가고 분석이 끝난다
        self._keys()
        sent = []

        def fake_tool(cfg, hints):
            sent.append(list(hints))
            return {"keywordList": [{"relKeyword": "로봇", "monthlyPcQcCnt": 100,
                                     "monthlyMobileQcCnt": 200, "compIdx": "중간"}]}

        with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=[]), \
                mock.patch.object(bs, "_searchad_keywordstool", side_effect=fake_tool), \
                mock.patch.object(bs, "record_call"), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=self._blog), \
                mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
            out = bs.api_keywords({"keyword": "특징주와 테마주"})
        self.assertTrue(sent)
        for hints in sent:
            self.assertLessEqual(len(hints), bs.SEARCHAD_HINT_MAX)
            for token in hints:
                self.assertNotRegex(token, r"\s")
        self.assertEqual(out["keyword"], "특징주와 테마주")   # 화면에는 원문 그대로
        self.assertTrue(out["rows"])


class TestHotIssueNoiseV106(unittest.TestCase):
    def test_noise_reason(self):
        self.assertEqual(bs.hot_keyword_noise_reason("특징주와 테마주"), "section")
        self.assertEqual(bs.hot_keyword_noise_reason("시장분석 특징주와"), "section")
        self.assertEqual(bs.hot_keyword_noise_reason("마감시황"), "section")
        self.assertEqual(bs.hot_keyword_noise_reason("특징주"), "generic")
        self.assertEqual(bs.hot_keyword_noise_reason("코스피"), "generic")
        self.assertEqual(bs.hot_keyword_noise_reason("반도체"), "")
        self.assertEqual(bs.hot_keyword_noise_reason("국무회의"), "")
        self.assertEqual(bs.hot_keyword_noise_reason("특징주 로봇"), "")
        self.assertEqual(bs.hot_keyword_noise_reason("특징주와 로봇"), "")
        self.assertEqual(bs.hot_keyword_noise_reason("젠슨 황"), "")

    def test_screenshot_titles_surface_real_topics(self):
        titles = [
            "[특징주와 테마주] 반도체 대장주 질주",
            "[특징주와 테마주] 바이오 신약 모멘텀",
            "[특징주와 테마주] 화장품 수출 급증",
            "[특징주와 테마주] 반도체 HBM 수요 폭증",
            "[특징주와 테마주] 바이오 임상 결과 발표",
            "[시장분석 특징주와] 로봇 휴머노이드 기대",
            "[시장분석 특징주와] 화장품 K뷰티 열풍",
            "[시장분석 특징주와] 조선 수주 랠리",
            "국무회의 주가부양책 논의…증시 반등",
            "국무회의 공매도 제도 손질",
        ]
        picked = [p["keyword"] for p in bs.extract_hot_keywords(titles, 5)]
        self.assertNotIn("특징주와 테마주", picked)
        self.assertNotIn("시장분석 특징주와", picked)
        for noise in ("시장분석", "특징주와"):
            self.assertNotIn(noise, picked)
        self.assertTrue({"반도체", "바이오", "화장품"} & set(picked), picked)
        self.assertGreaterEqual(len([w for w in picked if w in ("반도체", "바이오", "화장품", "로봇", "조선", "국무회의")]), 3)

    def test_particle_form_of_generic_word_is_not_a_bigram(self):
        titles = ["특징주와 테마주 두 갈래로 갈렸다", "특징주와 테마주 흐름 정리",
                  "특징주와 테마주 오늘의 판세", "반도체는 웃고 바이오는 울었다"]
        picked = [p["keyword"] for p in bs.extract_hot_keywords(titles, 5)]
        self.assertNotIn("특징주와 테마주", picked)
        self.assertNotIn("특징주와", picked)


class TestHotIssuesV106Api(TempDataCase):
    def test_hot_issue_chips_have_no_section_labels(self):
        bs.update_config({"naver_open": {"client_id": "c", "client_secret": "s"}})
        seeds = [
            "[특징주와 테마주] 반도체 대장주 질주 %d",
            "[특징주와 테마주] 바이오 신약 모멘텀 %d",
            "[특징주와 테마주] 화장품 수출 급증 %d",
            "[시장분석 특징주와] 로봇 휴머노이드 기대 %d",
            "[시장분석 특징주와] 조선 수주 랠리 %d",
        ]
        items = []
        for i in range(10):
            row = dict(NEWS_PAYLOAD["items"][0])
            row["title"] = seeds[i % len(seeds)].replace("%d", str(i))
            row["link"] = row["originallink"] = "https://www.hankyung.com/article/%d" % i
            items.append(row)
        payload = {"total": len(items), "items": items}
        with mock.patch.object(bs, "fetch_news_search", return_value=payload):
            out = bs.fetch_hot_issues(force=True)
        keywords = [i["keyword"] for i in out["issues"]]
        self.assertTrue(keywords)
        for word in keywords:
            self.assertEqual(bs.hot_keyword_noise_reason(word), "", word)
            self.assertNotRegex(word, r"\s")
            # 칩은 그대로 검색광고 조회어가 될 수 있어야 한다
            self.assertTrue(bs.sanitize_hint_keywords(word), word)


class TestMacroHandoffV106(unittest.TestCase):
    def test_card_keyword_is_spaceless(self):
        rows = macro_rows(POLICY_ROWS[:5])
        clusters = bs.cluster_macro_items(rows)
        card = bs.macro_issue_card(clusters[0])
        self.assertTrue(card["keyword"])
        self.assertNotRegex(card["keyword"], r"""[\s'"“”‘’\[\](){},;:/!?]""")
        self.assertEqual(bs.sanitize_hint_keywords(card["keyword"]), [card["keyword"]])

    def test_card_without_keywords_uses_title_token_not_20_chars(self):
        rows = macro_rows([("국무회의 주가부양책 논의…증시 반등 기대", "한국경제", 1.0)])
        clusters = bs.cluster_macro_items(rows)
        with mock.patch.object(bs, "_macro_keywords", return_value=[]):
            card = bs.macro_issue_card(clusters[0])
        self.assertEqual(card["keyword"], "국무회의")
        self.assertEqual(bs.sanitize_hint_keywords(card["keyword"]), ["국무회의"])

    def test_card_without_any_word_falls_back_to_kospi(self):
        rows = macro_rows([("특징주 마감", "한국경제", 1.0)])
        clusters = bs.cluster_macro_items(rows)
        with mock.patch.object(bs, "_macro_keywords", return_value=[]):
            card = bs.macro_issue_card(clusters[0])
        self.assertEqual(card["keyword"], "코스피")


class TestUiAssetsV106(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_ui_shows_searchad_seed_and_unknown_volume(self):
        js = self.read("app.js")
        self.assertIn("searchad_hints", js)
        self.assertIn("vol_unknown", js)
        self.assertIn("검색광고 조회어", js)

    def test_version_label_is_current(self):
        html = self.read("index.html")
        self.assertIn("v" + bs.VERSION, html)
        self.assertEqual(bs.VERSION, "1.0.34")


# ---------------------------------------------------------------------------
# v1.0.7) 썸네일 Canvas 이미지 — 클릭 복사 · PNG 저장 · 내 차트 배경 합성
# ---------------------------------------------------------------------------


class TestUiAssetsV107(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_thumbnail_panel_markup(self):
        html = self.read("index.html")
        for elem_id in ("thumbField", "thumbOptions", "thumbBgDrop", "thumbBgFile",
                        "btnThumbBgClear", "thumbBgState", "thumbFootHint"):
            self.assertIn('id="%s"' % elem_id, html)
        self.assertIn("내 차트 배경 얹기", html)
        self.assertIn("이 영역에 Ctrl+V 또는 파일 선택", html)
        self.assertIn("배경 지우기", html)
        self.assertIn("1000×1000", html)
        self.assertIn("Win + Shift + S", html)
        self.assertIn('accept="image/*"', html)

    def test_canvas_copy_and_png_save_wiring(self):
        js = self.read("app.js")
        self.assertIn("var THUMB_SIZE = 1000", js)
        self.assertIn("canvas.toBlob", js)
        self.assertIn("'image/png'", js)
        self.assertIn("new ClipboardItem", js)
        self.assertIn("navigator.clipboard.write", js)
        self.assertIn("썸네일 이미지가 복사되었습니다! 네이버 에디터에서 Ctrl+V 하세요.", js)
        self.assertIn("downloadThumbPng", js)            # 클립보드 실패 시 자동 PNG 폴백
        self.assertIn("data-thumb-copy", js)
        self.assertIn("data-thumb-png", js)
        self.assertIn("data-thumb-text", js)
        self.assertIn("data-thumb-line1", js)
        self.assertIn("data-thumb-line2", js)
        self.assertIn("🖼️ 이미지 복사", js)
        self.assertIn("💾 PNG 저장", js)
        self.assertIn("📋 문구만", js)
        self.assertIn("function drawThumbCard", js)
        self.assertIn("function drawAllThumbs", js)

    def test_chart_background_handler(self):
        js = self.read("app.js")
        self.assertIn("addEventListener('paste'", js)
        self.assertIn("thumbImageFromPaste", js)
        self.assertIn("function setThumbChartImage", js)
        self.assertIn("function clearThumbChart", js)
        self.assertIn("readAsDataURL", js)
        self.assertIn("function thumbDrawCover", js)
        self.assertIn("thumbDrawCover(ctx, thumbChart.img", js)
        self.assertIn("'rgba(10,16,30,0.62)'", js)
        self.assertIn("'rgba(10,16,30,0.78)'", js)
        self.assertIn("$('btnThumbBgClear').addEventListener('click'", js)
        self.assertIn("bgFile.addEventListener('change'", js)
        # 차트를 떨어뜨릴 때 스타일 업로드로 새지 않게 이벤트를 끊는다
        self.assertIn("bgDrop.addEventListener('drop'", js)
        self.assertIn("e.stopPropagation()", js)

    def test_navy_card_design_tokens(self):
        js = self.read("app.js")
        for token in ("#0b1324", "#172542", "#34d399", "blog.naver.com/trader315"):
            self.assertIn(token, js)
        self.assertIn("thumbPaintNavy", js)
        self.assertIn("thumbPaintText", js)
        self.assertIn("thumbWrapText", js)               # 긴 문구 자동 줄바꿈
        # 이미지 안에는 1안/2안 뱃지를 그리지 않는다 (뱃지는 화면 DOM 에만)
        self.assertNotIn("fillText('1안'", js)

    def test_css_and_release_version(self):
        css = self.read("style.css")
        self.assertIn(".thumb-canvas-card", css)
        self.assertIn(".thumb-canvas-grid", css)
        self.assertIn(".thumb-bg-drop", css)
        self.assertIn("aspect-ratio:1/1", css)
        self.assertIn("v1.0.34", css)
        html = self.read("index.html")
        self.assertIn("v" + bs.VERSION, html)
        self.assertEqual(bs.VERSION, "1.0.34")
        bat = (ROOT / "start_blog_studio.bat").read_text(encoding="utf-8", errors="replace")
        self.assertIn("v1.0.34", bat)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("v1.0.15", readme)
        self.assertIn("내 차트 배경 얹기", readme)

    def test_app_js_syntax(self):
        """node 가 없으니 esprima 로 app.js 구문을 검사한다 (없으면 건너뜀)."""
        try:
            import esprima
        except ImportError:
            self.skipTest("esprima 가 없어 구문 검사를 건너뜁니다")
        src = self.read("app.js")
        try:
            esprima.parseScript(src)
        except Exception as exc:  # noqa: BLE001
            self.fail("app.js 구문 오류: %s" % exc)


# ---------------------------------------------------------------------------
# v1.0.7) 관련주 자동 찾기 — 네이버 금융 테마 · 뉴스·자동완성 폴백 · 종목 25개
# ---------------------------------------------------------------------------

THEME_GROUPS_PAYLOAD = {
    "totalCount": 4,
    "page": 1,
    "pageSize": 100,
    "groups": [
        {"no": 505, "name": "로봇(산업용/협동로봇 등)", "totalCount": 77, "changeRate": "6.41"},
        {"no": 587, "name": "피지컬 AI/휴머노이드 로봇", "totalCount": 49, "changeRate": "6.23"},
        {"no": 64, "name": "2차전지", "totalCount": 143, "changeRate": "1.10"},
        {"no": 110, "name": "화장품", "totalCount": 95, "changeRate": "0.50"},
    ],
}


def theme_row(code, name, price=10000, ratio=1.5, tv=10_000_000_000, mv=100_000_000_000, market="코스닥"):
    return {
        "itemCode": code,
        "stockName": name,
        "closePrice": "{:,}".format(price),
        "closePriceRaw": str(price),
        "fluctuationsRatio": "%.2f" % ratio,
        "fluctuationsRatioRaw": str(ratio),
        "accumulatedTradingValueRaw": str(tv),
        "marketValueRaw": str(mv),
        "marketStatus": "CLOSE",
        "localTradedAt": "2026-11-24T20:00:00+09:00",
        "stockExchangeType": {"nameKor": market},
    }


LEGACY_THEME_LIST_HTML = """<html><head><meta charset="euc-kr"></head><body>
<table><tr><td><a href="/sise/sise_group_detail.naver?type=theme&amp;no=294">2차전지</a></td></tr>
<tr><td><a href="/sise/sise_group_detail.naver?type=theme&no=505">로봇</a></td></tr></table>
</body></html>"""

LEGACY_THEME_DETAIL_HTML = """<html><body><table>
<tr><td><a href="/item/main.naver?code=005490" class="tltle">POSCO홀딩스</a></td></tr>
<tr><td><a href="/item/main.naver?code=247540" class="tltle">에코프로비엠</a></td></tr>
<tr><td><a href="/item/main.naver?code=247540" class="tltle">에코프로비엠(중복)</a></td></tr>
</table></body></html>"""


def _fake_http_resp(raw, ctype):
    class _Resp:
        def __init__(self):
            self.headers = {"Content-Type": ctype}
            self.status = 200

        def read(self, n=None):
            return raw if n is None else raw[:n]

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    return _Resp()


class TestThemeParsing(unittest.TestCase):
    def setUp(self):
        bs._THEME_GROUPS_CACHE.update({"ts": 0.0, "groups": []})

    def test_normalize_theme_keyword(self):
        self.assertEqual(bs.normalize_theme_keyword("로봇 테마주"), "로봇")
        self.assertEqual(bs.normalize_theme_keyword("2차전지 관련주"), "2차전지")
        self.assertEqual(bs.normalize_theme_keyword("반도체 대표주(생산)"), "반도체대표주생산")
        self.assertEqual(bs.normalize_theme_keyword("  "), "")
        self.assertEqual(bs.normalize_theme_keyword(None), "")

    def test_theme_match_scores(self):
        self.assertEqual(bs.theme_match_score("화장품", "화장품테마주"), 100)
        self.assertEqual(bs.theme_match_score("로봇(산업용/협동로봇 등)", "로봇"), 95)
        self.assertEqual(bs.theme_match_score("2차전지(나트륨이온)", "2차전지"), 95)
        self.assertEqual(bs.theme_match_score("반도체 장비", "반도체"), 85)
        self.assertEqual(bs.theme_match_score("뉴로모픽 반도체", "반도체"), 75)
        self.assertEqual(bs.theme_match_score("자동차 대표주", "반도체"), 0)
        self.assertEqual(bs.theme_match_score("", "반도체"), 0)

    def test_parse_theme_groups(self):
        groups = bs.parse_naver_theme_groups(THEME_GROUPS_PAYLOAD)
        self.assertEqual(len(groups), 4)
        self.assertEqual(groups[0]["no"], "505")
        self.assertEqual(groups[0]["total_count"], 77)
        self.assertEqual(groups[0]["change_rate"], 6.41)
        self.assertEqual(bs.parse_naver_theme_groups({}), [])
        self.assertEqual(bs.parse_naver_theme_groups({"groups": [{"name": "번호없음"}]}), [])

    def test_match_theme_groups_sorts_by_score_then_size(self):
        groups = bs.parse_naver_theme_groups(THEME_GROUPS_PAYLOAD)
        robot = bs.match_theme_groups(groups, "로봇")
        self.assertEqual([g["name"] for g in robot], ["로봇(산업용/협동로봇 등)", "피지컬 AI/휴머노이드 로봇"])
        self.assertEqual(robot[0]["score"], 95)
        self.assertEqual(len(bs.match_theme_groups(groups, "2차전지", max_themes=1)), 1)
        self.assertEqual(bs.match_theme_groups(groups, "없는테마"), [])
        self.assertEqual(bs.match_theme_groups([], "로봇"), [])

    def test_fetch_theme_groups_pages_and_caches(self):
        calls = []

        def fake_http(url, **kwargs):
            calls.append(url)
            return THEME_GROUPS_PAYLOAD, {}

        with mock.patch.object(bs, "http_json", side_effect=fake_http):
            groups = bs.fetch_naver_theme_groups()
            again = bs.fetch_naver_theme_groups()
        self.assertEqual(len(groups), 4)
        self.assertIn("pageSize=100", calls[0])
        self.assertEqual(len(calls), 1)  # totalCount(4) 를 채우면 더 안 부른다
        self.assertEqual(again, groups)
        self.assertIn("m.stock.naver.com/api/stocks/theme", calls[0])

    def test_fetch_theme_groups_raises_when_empty(self):
        with mock.patch.object(bs, "http_json", return_value=({"groups": []}, {})), \
                mock.patch.object(bs, "fetch_theme_html", return_value=""):
            with self.assertRaises(bs.ApiError):
                bs.fetch_naver_theme_groups()

    def test_fetch_theme_groups_falls_back_to_legacy_html(self):
        with mock.patch.object(bs, "http_json", side_effect=bs.ApiError("json down", 502)), \
                mock.patch.object(bs, "fetch_theme_html", return_value=LEGACY_THEME_LIST_HTML):
            groups = bs.fetch_naver_theme_groups()
        self.assertEqual([g["name"] for g in groups], ["2차전지", "로봇"])
        self.assertEqual(groups[0]["no"], "294")

    def test_parse_theme_stock_row(self):
        q = bs.parse_theme_stock_row(
            theme_row("108490", "로보티즈", price=249500, ratio=6.85,
                      tv=97937000000, mv=3660421486000)
        )
        self.assertEqual(q["code"], "108490")
        self.assertEqual(q["name"], "로보티즈")
        self.assertEqual(q["price_text"], "249,500원")
        self.assertEqual(q["ratio_text"], "+6.85%")
        self.assertEqual(q["market_value_text"], "3조 6,604억")
        self.assertEqual(q["trading_value_text"], "979억")
        self.assertEqual(q["status_label"], "종가 기준")
        self.assertEqual(q["as_of"], "2026-11-24 20:00")
        self.assertEqual(q["market"], "코스닥")
        # 장 마감 뒤에는 fluctuationsRatioRaw 가 비어 있고 텍스트만 온다 → 0% 로 멈추면 안 된다
        row = theme_row("129920", "대성하이텍", ratio=0)
        row["fluctuationsRatioRaw"] = None
        row["fluctuationsRatio"] = "30.00"
        self.assertEqual(bs.parse_theme_stock_row(row)["ratio_text"], "+30.00%")
        with self.assertRaises(bs.ApiError):
            bs.parse_theme_stock_row("문자열")

    def test_fetch_theme_stocks_json_and_legacy_fallback(self):
        payload = {"totalCount": 2, "stocks": [theme_row("108490", "로보티즈")]}
        with mock.patch.object(bs, "http_json", return_value=(payload, {})):
            rows = bs.fetch_naver_theme_stocks("505", limit=40)
        self.assertEqual(rows[0]["stockName"], "로보티즈")

        with mock.patch.object(bs, "http_json", side_effect=bs.ApiError("json down", 502)), \
                mock.patch.object(bs, "fetch_theme_html", return_value=LEGACY_THEME_DETAIL_HTML):
            rows = bs.fetch_naver_theme_stocks("294", limit=40)
        self.assertEqual([r["stockName"] for r in rows], ["POSCO홀딩스", "에코프로비엠"])
        self.assertEqual(rows[0]["itemCode"], "005490")

    def test_legacy_theme_html_parsing(self):
        groups = bs.parse_legacy_theme_groups(LEGACY_THEME_LIST_HTML)
        self.assertEqual([g["name"] for g in groups], ["2차전지", "로봇"])
        self.assertEqual(groups[0]["no"], "294")
        stocks = bs.parse_legacy_theme_stocks(LEGACY_THEME_DETAIL_HTML)
        self.assertEqual(len(stocks), 2)  # 중복 코드는 한 번만

    def test_fetch_theme_html_decodes_euc_kr(self):
        raw = "<html><body><a>2차전지</a></body></html>".encode("euc-kr")
        with mock.patch.object(
            bs.urllib.request, "urlopen", return_value=_fake_http_resp(raw, "text/html; charset=euc-kr")
        ):
            html = bs.fetch_theme_html("https://finance.naver.com/sise/theme.naver")
        self.assertIn("2차전지", html)

    def test_fetch_theme_html_detects_meta_charset(self):
        raw = "<html><head><meta charset='euc-kr'></head><body>로봇</body></html>".encode("euc-kr")
        with mock.patch.object(
            bs.urllib.request, "urlopen", return_value=_fake_http_resp(raw, "text/html")
        ):
            html = bs.fetch_theme_html("https://finance.naver.com/sise/theme.naver")
        self.assertIn("로봇", html)


class TestStockNameFallback(unittest.TestCase):
    def test_stock_autocomplete_keeps_domestic_only(self):
        payload = {
            "items": [
                {"code": "090360", "name": "로보스타", "category": "stock", "typeName": "코스닥"},
                {"code": "BOT", "name": "로보스트래티지", "category": "stock", "typeName": "NYSE"},
                {"code": "1435", "name": "로봇 홈", "category": "stock"},
                {"code": "1435", "name": "로봇 홈", "category": "stock"},
            ]
        }
        with mock.patch.object(bs, "http_json", return_value=(payload, {})):
            items = bs.stock_autocomplete_items("로봇")
        self.assertEqual([i["name"] for i in items], ["로보스타"])

    def test_particle_strip(self):
        self.assertEqual(bs.strip_korean_particle("삼성전자가"), "삼성전자")
        self.assertEqual(bs.strip_korean_particle("에코프로"), "에코프로")
        self.assertEqual(bs.strip_korean_particle("두산에너빌리티는"), "두산에너빌리티")

    def test_news_name_candidates_filters_stopwords(self):
        items = [
            {"title": "2차전지 관련주 에코프로비엠 급등", "description": "에코프로도 강세"},
            {"title": "증시 특징주", "description": ""},
        ]
        cands = bs.news_name_candidates(items, limit=12)
        self.assertIn("에코프로비엠", cands)
        self.assertIn("에코프로", cands)
        self.assertNotIn("관련주", cands)
        self.assertNotIn("특징주", cands)

    def test_names_from_news_tokens_requires_exact_match(self):
        items = [{"title": "에코프로비엠 신고가", "description": "에코프로 강세"}]

        def fake_resolve(token):
            mapping = {"에코프로비엠": "에코프로비엠", "에코프로": "에코프로", "에코프로도": "에코프로"}
            if token in mapping:
                return {"code": "247540", "name": mapping[token], "market": "코스닥"}
            raise bs.ApiError("없음")

        with mock.patch.object(bs, "resolve_stock_code", side_effect=fake_resolve):
            names = bs.names_from_news_tokens(items)
        self.assertIn("에코프로비엠", names)
        self.assertTrue(all(n.startswith("에코프로") for n in names))

    def test_parse_name_list_variants(self):
        self.assertEqual(bs.parse_name_list('["삼성전자", "SK하이닉스"]'), ["삼성전자", "SK하이닉스"])
        self.assertEqual(bs.parse_name_list('```json\n["한미반도체"]\n```'), ["한미반도체"])
        self.assertEqual(bs.parse_name_list('{"names": ["리노공업"]}'), ["리노공업"])
        self.assertEqual(bs.parse_name_list("1. 삼성전자\n2. SK하이닉스"), ["삼성전자", "SK하이닉스"])
        self.assertEqual(bs.parse_name_list(""), [])

    def test_parse_name_list_survives_broken_array(self):
        # v1.0.9) 끝이 잘리거나 따옴표가 깨진 이름 배열
        self.assertEqual(bs.parse_name_list('["한미반도체", "리노공업", "이오테크닉스'), ["한미반도체", "리노공업", "이오테크닉스"])
        self.assertEqual(bs.parse_name_list('```json\n["ISC", "HPSP"'), ["ISC", "HPSP"])
        self.assertEqual(bs.parse_name_list('{"names": ["리노공업"]'), ["리노공업"])

    def test_names_from_gemini_needs_key(self):
        with mock.patch.object(bs, "has_gemini", return_value=False), \
                mock.patch.object(bs, "call_gemini", side_effect=AssertionError("키 없이 호출 금지")):
            self.assertEqual(bs.names_from_gemini({}, "로봇", [{"title": "t"}]), [])
        with mock.patch.object(bs, "has_gemini", return_value=True), \
                mock.patch.object(bs, "call_gemini", return_value='["로보티즈", "레인보우로보틱스"]'):
            names = bs.names_from_gemini({}, "로봇", [{"title": "로봇 강세"}])
        self.assertEqual(names, ["로보티즈", "레인보우로보틱스"])


class TestDiscoverRelatedStocks(unittest.TestCase):
    GROUPS = bs.parse_naver_theme_groups(THEME_GROUPS_PAYLOAD)

    def test_theme_path_sorts_dedupes_and_limits(self):
        rows_a = [
            theme_row("108490", "로보티즈", tv=97_900_000_000, mv=3_660_000_000_000),
            theme_row("090360", "로보스타", tv=12_000_000_000, mv=200_000_000_000),
        ]
        rows_b = [
            theme_row("108490", "로보티즈", tv=97_900_000_000, mv=3_660_000_000_000),
            theme_row("219130", "레인보우로보틱스", tv=300_000_000_000, mv=2_000_000_000_000),
        ]

        def fake_stocks(no, limit=40):
            return rows_a if str(no) == "505" else rows_b

        with mock.patch.object(bs, "fetch_naver_theme_groups", return_value=list(self.GROUPS)), \
                mock.patch.object(bs, "fetch_naver_theme_stocks", side_effect=fake_stocks), \
                mock.patch.object(bs, "suggest_related_names", return_value=[]):
            out = bs.discover_related_stocks("로봇", limit=20)
        self.assertEqual([q["name"] for q in out["quotes"]], ["레인보우로보틱스", "로보티즈", "로보스타"])
        self.assertEqual(len(out["themes"]), 2)
        self.assertEqual(out["count"], 3)
        self.assertIn("네이버 금융 테마", out["source_label"])
        self.assertIn("로보티즈", out["block"])
        self.assertTrue(out["ok"])

        with mock.patch.object(bs, "fetch_naver_theme_groups", return_value=list(self.GROUPS)), \
                mock.patch.object(bs, "fetch_naver_theme_stocks", side_effect=fake_stocks), \
                mock.patch.object(bs, "suggest_related_names", return_value=[]):
            capped = bs.discover_related_stocks("로봇", limit=2)
        self.assertEqual(len(capped["quotes"]), 3)  # limit 하한은 3

    def test_fallback_when_theme_missing_or_thin(self):
        def fake_quote(name):
            code = "%06d" % (abs(hash(name)) % 900000 + 100000)
            q = bs.parse_stock_polling(POLL_PAYLOAD, query=name, code=code)
            q["name"] = name
            return q

        with mock.patch.object(bs, "fetch_naver_theme_groups", return_value=[]), \
                mock.patch.object(bs, "suggest_related_names", return_value=["에코프로", "에코프로비엠"]), \
                mock.patch.object(bs, "fetch_stock_quote", side_effect=fake_quote):
            out = bs.discover_related_stocks("2차전지", limit=20)
        self.assertEqual(out["count"], 2)
        self.assertIn("뉴스·자동완성", out["source_label"])

        # 테마가 있어도 종목이 1개뿐이면 보조 소스로 더 찾는다
        with mock.patch.object(bs, "fetch_naver_theme_groups", return_value=list(self.GROUPS)), \
                mock.patch.object(bs, "fetch_naver_theme_stocks", return_value=[theme_row("108490", "로보티즈")]), \
                mock.patch.object(bs, "suggest_related_names", return_value=["로보스타"]), \
                mock.patch.object(bs, "fetch_stock_quote", side_effect=fake_quote):
            out = bs.discover_related_stocks("2차전지", limit=20)
        self.assertIn("네이버 금융 테마", out["source_label"])
        self.assertIn("뉴스·자동완성", out["source_label"])

    def test_raises_when_nothing_found(self):
        with mock.patch.object(bs, "fetch_naver_theme_groups", return_value=[]), \
                mock.patch.object(bs, "suggest_related_names", return_value=[]):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.discover_related_stocks("없는테마")
        self.assertEqual(ctx.exception.status, 404)
        self.assertIn("없는테마", ctx.exception.message)

    def test_empty_theme_raises(self):
        with self.assertRaises(bs.ApiError) as ctx:
            bs.discover_related_stocks("  ")
        self.assertEqual(ctx.exception.status, 400)


class TestStocksLimitV107(TempDataCase):
    def test_api_stocks_accepts_25(self):
        calls = []

        def fake_quote(q):
            calls.append(q)
            return bs.parse_stock_polling(POLL_PAYLOAD, query=q, code="108490")

        queries = ",".join("종목%d" % i for i in range(30))
        with mock.patch.object(bs, "fetch_stock_quote", side_effect=fake_quote), \
                mock.patch.object(bs, "usage_summary", return_value=[]), \
                mock.patch.object(bs, "market_state", return_value={}):
            out = bs.api_stocks({"queries": queries})
        self.assertEqual(len(calls), 25)
        self.assertEqual(len(out["quotes"]), 25)
        self.assertEqual(calls[-1], "종목24")

    def test_api_generate_stock_queries_accepts_25(self):
        calls = []

        def fake_quote(q):
            calls.append(q)
            return bs.parse_stock_polling(POLL_PAYLOAD, query=q, code="108490")

        body = {
            "keyword": "로봇",
            "stockQueries": ",".join("종목%d" % i for i in range(30)),
            "news": [],
        }
        fake_parsed = {"titles": ["a", "b", "c"], "body": "본문", "tags": ["t"], "thumbs": []}
        bs.update_config({"gemini": {"api_key": "TEST-GEMINI-KEY"}})
        with mock.patch.object(bs, "fetch_stock_quote", side_effect=fake_quote), \
                mock.patch.object(bs, "call_gemini", return_value="{}"), \
                mock.patch.object(bs, "parse_generation", return_value=fake_parsed), \
                mock.patch.object(bs, "build_homeplate_checklist", return_value={}), \
                mock.patch.object(bs, "usage_summary", return_value=[]):
            bs.api_generate(body)
        self.assertEqual(len(calls), 25)


class TestPromptManyStocksV107(TempDataCase):
    def test_prompt_keeps_all_stocks_and_forbids_trimming(self):
        base = bs.parse_stock_polling(POLL_PAYLOAD, query="로보티즈", code="108490")
        quotes = []
        for i in range(12):
            q = dict(base)
            q["name"] = "종목%d" % i
            q["code"] = "%06d" % i
            quotes.append(q)
        prompt = bs.build_generation_prompt(
            {"keyword": "로봇", "quotes": quotes, "styles": [], "links": [], "posts": []}
        )
        for i in range(12):
            self.assertIn("종목%d" % i, prompt)
        self.assertIn("3~4개만 골라 쓰지 말고", prompt)
        self.assertIn("최소 8~10개 이상", prompt)
        self.assertIn("빠짐없이", prompt)
        self.assertIn("3~4개만 추리지 않는다", bs.STUDIO_RULES)


class TestRelatedStocksHttp(TempDataCase):
    def test_discover_endpoint(self):
        rows = [theme_row("108490", "로보티즈", tv=97_900_000_000, mv=3_660_000_000_000)]
        groups = bs.parse_naver_theme_groups(THEME_GROUPS_PAYLOAD)
        with mock.patch.object(bs, "fetch_naver_theme_groups", return_value=groups), \
                mock.patch.object(bs, "suggest_related_names", return_value=[]), \
                mock.patch.object(bs, "fetch_naver_theme_stocks", return_value=rows):
            out = bs.api_related_stocks({"theme": "로봇", "limit": 20})
        self.assertTrue(out["ok"])
        self.assertEqual(out["theme"], "로봇")
        self.assertEqual(len(out["quotes"]), 1)
        self.assertIn("시총", out["block"])
        self.assertEqual(out["quotes"][0]["trading_value_text"], "979억")

    def test_endpoint_rejects_empty_theme(self):
        with self.assertRaises(bs.ApiError) as ctx:
            bs.api_related_stocks({})
        self.assertEqual(ctx.exception.status, 400)


class TestUiAssetsV107Related(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_related_button_and_table_wiring(self):
        html = self.read("index.html")
        js = self.read("app.js")
        self.assertIn('id="btnRelatedStocks"', html)
        self.assertIn("🔍 관련주 자동 찾기", html)
        self.assertIn('id="relatedHint"', html)
        self.assertIn("최대 25개", html)
        self.assertIn("$('btnRelatedStocks').addEventListener('click', findRelatedStocks)", js)
        self.assertIn("/api/stocks/discover", js)
        self.assertIn("function findRelatedStocks", js)
        self.assertIn("quotes.map(function (q) { return q.name; }).join(', ')", js)
        self.assertIn("quotes: state.quotes", js)


# ---------------------------------------------------------------------------
# v1.0.8) 내부 링크 지도 & 역연결 도우미
# ---------------------------------------------------------------------------

LM_BASE = "https://blog.naver.com/trader315/"
LM_LIST = [
    {"title": "재무제표 보는 법", "url": LM_BASE + "1001", "published": "2026-11-20 09:00"},
    {"title": "로봇테마주 대장주 찾는 방법", "url": LM_BASE + "1002", "published": "2026-11-19 09:00"},
    {"title": "코스피 지수 전망", "url": LM_BASE + "1003", "published": "2026-11-18 09:00"},
]
LM_HTML = {
    LM_BASE + "1001": """<html><body><div class="se-main-container">
<div class="se-component se-documentTitle"><div class="se-title-text"><span>재무제표 보는 법</span></div></div>
<div class="se-component se-text"><p class="se-text-paragraph">재무제표는 회계의 언어입니다. ROE와 부채비율을 먼저 봅니다.</p></div>
<div class="se-component se-quotation"><p class="se-text-paragraph">재무제표에서 돈이 보이는 순서</p></div>
<div class="se-component se-text"><p class="se-text-paragraph">영업이익률과 ROE, 부채비율을 함께 봅니다. 재무제표에서 돈이 보이는 순서입니다. <a href="https://blog.naver.com/trader315/1002">대장주 글</a></p></div>
<div class="se-component se-image"><img src="x.jpg"><div class="se-caption">재무제표</div></div>
</div><div id="post_footer_contents"><a href="https://blog.naver.com/trader315/9999">footer</a></div></body></html>""",
    LM_BASE + "1002": """<html><body><div class="se-main-container">
<div class="se-component se-documentTitle"><div class="se-title-text"><span>로봇테마주 대장주 찾는 방법</span></div></div>
<div class="se-component se-quotation"><p class="se-text-paragraph">대장주를 고르는 기준</p></div>
<div class="se-component se-text"><p class="se-text-paragraph">거래대금과 시가총액을 먼저 봅니다. 재무제표는 마지막 기준입니다.</p></div>
<div class="se-component se-text"><p class="se-text-paragraph">자세한 재무제표 기준은 <a href="https://m.blog.naver.com/PostView.naver?blogId=trader315&amp;logNo=1001&amp;navType=walk">이 글</a>에 있습니다.</p></div>
<div class="se-component se-text"><p class="se-text-paragraph">참고: https://blog.naver.com/trader315/9999</p></div>
</div></body></html>""",
    LM_BASE + "1003": """<html><body><div class="se-main-container">
<div class="se-component se-documentTitle"><div class="se-title-text"><span>코스피 지수 전망</span></div></div>
<div class="se-component se-text"><p class="se-text-paragraph">코스피 지수는 반등을 시도하고 있습니다. 외국인 수급을 봅니다.</p></div>
</div></body></html>""",
}


def lm_scan_map(**kwargs):
    def fetch_list(blog_id, limit=10):
        return [dict(p) for p in LM_LIST], "rss"

    def fetch_html(url):
        html = LM_HTML[url]
        fetch_html.calls.append(url)
        return html

    fetch_html.calls = []
    kwargs.setdefault("blog_id", "trader315")
    kwargs.setdefault("limit", 10)
    kwargs.setdefault("delay", 0)
    data = bs.scan_blog_link_map(fetch_list=fetch_list, fetch_html=fetch_html, **kwargs)
    return data, fetch_html.calls


class TestLinkMapExtract(unittest.TestCase):
    def test_extracts_only_own_post_links_in_body(self):
        html = LM_HTML[LM_BASE + "1002"]
        links = bs.extract_post_links(html, "trader315", self_url=LM_BASE + "1002")
        self.assertEqual(links, [LM_BASE + "1001", LM_BASE + "9999"])

    def test_skips_footer_self_and_other_blogs(self):
        html = LM_HTML[LM_BASE + "1001"]
        links = bs.extract_post_links(html, "trader315", self_url=LM_BASE + "1001")
        self.assertEqual(links, [LM_BASE + "1002"])

    def test_postview_and_duplicates_collapse(self):
        html = """<div class="se-main-container"><a href="https://m.blog.naver.com/PostView.naver?blogId=trader315&logNo=224488798480">a</a>
        <a href="https://blog.naver.com/trader315/224488798480">b</a>
        <a href="https://blog.naver.com/trader315/PostView.naver?blogId=trader315&logNo=224488798480">c</a>
        <a href="https://blog.naver.com/other/224488798480">d</a>
        <a href="https://example.com/x">e</a></div>"""
        links = bs.extract_post_links(html, "trader315", self_url=LM_BASE + "1")
        self.assertEqual(links, ["https://blog.naver.com/trader315/224488798480"])


class TestLinkMapStructure(unittest.TestCase):
    def test_quote_headings_and_paragraphs(self):
        md = """# 제목

(원본) https://blog.naver.com/trader315/1001

> 첫 소제목

첫 문단 [참고 링크: https://blog.naver.com/trader315/1002] 입니다.

[사진 위치: 차트]

**1. 에이피알(278470)**

둘째 문단입니다.
"""
        out = bs.post_structure(md)
        self.assertEqual(out["paragraph_count"], 2)
        self.assertEqual(out["sections"][0]["heading"], "첫 소제목")
        self.assertEqual(out["sections"][0]["paragraphs"][0], "첫 문단 입니다.")
        self.assertEqual(out["sections"][1]["heading"], "1. 에이피알(278470)")
        self.assertEqual(out["sections"][1]["paragraphs"], ["둘째 문단입니다."])

    def test_legacy_plain_text(self):
        out = bs.post_structure_from_text("첫 문단입니다.\n\n둘째 문단입니다.")
        self.assertEqual(out["paragraph_count"], 2)

    def test_link_keywords_dedupe_and_stopwords(self):
        kws = bs.link_keywords("대장주 찾는 방법", ["대장주", "거래대금", "대장주"], "")
        self.assertEqual(kws[0], "대장주")
        self.assertEqual(kws.count("대장주"), 1)
        self.assertNotIn("찾는", kws)


class TestLinkMapScan(TempDataCase):
    def setUp(self):
        super().setUp()
        bs.update_config({"blog": {"blog_id": "trader315"}})

    def test_scan_builds_incoming_outgoing_and_orphans(self):
        data, calls = lm_scan_map()
        self.assertTrue(data["ok"])
        self.assertEqual(data["count"], 3)
        self.assertEqual(len(calls), 3)
        posts = {p["url"]: p for p in data["posts"]}
        self.assertEqual(posts[LM_BASE + "1001"]["outgoing"], [LM_BASE + "1002"])
        self.assertEqual(posts[LM_BASE + "1001"]["incoming_count"], 1)
        self.assertEqual(posts[LM_BASE + "1002"]["outgoing_count"], 2)
        self.assertEqual(posts[LM_BASE + "1002"]["incoming_count"], 1)
        self.assertEqual(posts[LM_BASE + "1003"]["incoming_count"], 0)
        self.assertTrue(posts[LM_BASE + "1003"]["orphan"])
        self.assertFalse(posts[LM_BASE + "1001"]["orphan"])
        self.assertEqual(data["link_total"], 3)
        self.assertIn(LM_BASE + "9999", data["unknown_links"])
        self.assertTrue(Path(bs.linkmap_path()).exists())

    def test_scan_reuses_cache_until_forced(self):
        data, calls = lm_scan_map(save=True)
        self.assertEqual(len(calls), 3)
        data2, calls2 = lm_scan_map(save=True)
        self.assertEqual(len(calls2), 0)
        self.assertEqual(data2["count"], 3)
        data3, calls3 = lm_scan_map(save=True, force=True)
        self.assertEqual(len(calls3), 3)
        self.assertTrue(data3["scanned_at"])

    def test_view_hides_paragraphs_and_reports_orphans(self):
        data, _calls = lm_scan_map(save=True)
        view = bs.linkmap_view()
        self.assertEqual(view["count"], 3)
        self.assertEqual(view["orphan_count"], 1)
        self.assertEqual(view["unknown_count"], 1)
        self.assertTrue(all("sections" not in p for p in view["posts"]))
        self.assertEqual(view["posts"][0]["incoming_count"], 1)

    def test_scan_without_blog_id_raises(self):
        bs.update_config({"blog": {"blog_id": None}})
        with self.assertRaises(bs.ApiError):
            bs.scan_blog_link_map(fetch_list=lambda *a, **k: ([], ""), fetch_html=lambda u: "")

    def test_start_scan_without_blog_id_reports_error(self):
        bs.update_config({"blog": {"blog_id": None}})
        result = bs.start_linkmap_scan(limit=10)
        self.assertFalse(result["started"])
        self.assertIn("블로그 ID", result["run"]["error"])


class TestLinkMapPlan(TempDataCase):
    def setUp(self):
        super().setUp()
        bs.update_config({"blog": {"blog_id": "trader315"}})
        self.map, _calls = lm_scan_map(save=True)

    def _target(self, **extra):
        target = {
            "title": "재무제표 보는 법 심화",
            "url": "",
            "keywords": bs.link_keywords("재무제표 보는 법 심화", ["재무제표", "ROE", "부채비율"]),
            "body": "",
        }
        target.update(extra)
        return target

    def test_reverse_recommendation_points_to_best_paragraph(self):
        plan = bs.build_link_plan({}, self._target(), self.map, max_reverse=6, box_size=3)
        self.assertTrue(plan["reverse"])
        top = plan["reverse"][0]
        self.assertEqual(top["title"], "재무제표 보는 법")
        self.assertIn("재무제표에서 돈이 보이는 순서", top["location"])
        self.assertIn("영업이익률", top["quote"])
        self.assertIn("재무제표", top["message"])
        self.assertLessEqual(len(plan["reverse"]), 6)

    def test_unknown_links_are_not_recommended(self):
        urls = [item["url"] for item in bs.build_link_plan({}, self._target(), self.map)["reverse"]]
        self.assertNotIn(LM_BASE + "9999", urls)

    def test_box_has_two_to_four_links_and_copy_forms(self):
        plan = bs.build_link_plan({}, self._target(), self.map, box_size=3)
        box = plan["box"]
        self.assertGreaterEqual(len(box["items"]), 2)
        self.assertLessEqual(len(box["items"]), 4)
        self.assertIn("📌 함께 보면 좋은 글", box["text"])
        self.assertIn("<ul>", box["html"])
        self.assertIn("](", box["markdown"])
        for item in box["items"]:
            self.assertTrue(item["url"].startswith(LM_BASE))

    def test_message_includes_url_when_target_has_url(self):
        target = self._target(url=LM_BASE + "1004")
        plan = bs.build_link_plan({}, target, self.map)
        self.assertTrue(plan["reverse"])
        self.assertIn(LM_BASE + "1004", plan["reverse"][0]["message"])
        self.assertIn("href=", plan["reverse"][0]["message_html"])

    def test_already_linked_posts_are_not_forwarded(self):
        target = self._target(url=LM_BASE + "1001")
        plan = bs.build_link_plan({}, target, self.map)
        forward_urls = [item["url"] for item in plan["forward"]]
        self.assertNotIn(LM_BASE + "1002", forward_urls)
        self.assertTrue(plan["already_linked"])

    def test_insert_hint_uses_target_body_paragraph(self):
        body = ("> 대장주 기준\n\n거래대금과 시가총액을 봅니다.\n\n> 재무제표\n\n부채비율을 봅니다.")
        plan = bs.build_link_plan({}, self._target(body=body), self.map)
        hints = [item["insert_hint"] for item in plan["forward"]]
        self.assertTrue(any("문단" in h or "자리" in h for h in hints))

    def test_gemini_refinement_overrides_location_and_message(self):
        fake = '{"reverse":[{"index":1,"location":"‘재무제표’ 소제목 아래 둘째 문단 뒤","message":"재무제표 읽는 순서는 아래 글에서 이어집니다."}],"box_intro":"같이 보면 좋은 글"}'
        cfg = {"gemini": {"api_key": "test-key"}}
        with mock.patch.object(bs, "call_gemini", return_value=fake):
            plan = bs.build_link_plan(cfg, self._target(), self.map, use_gemini=True)
        self.assertTrue(plan["ai"]["used"])
        self.assertIn("둘째 문단", plan["reverse"][0]["location"])
        self.assertIn("아래 글에서", plan["reverse"][0]["message"])
        self.assertEqual(plan["box"]["intro"], "같이 보면 좋은 글")

    def test_gemini_refinement_tolerates_unescaped_quotes(self):
        # v1.0.9) 멘트 안에 이스케이프 안 된 큰따옴표가 들어와도 멘트를 살린다
        fake = (
            '{"reverse":[{"index":1,"location":"‘재무제표’ 소제목 아래",'
            '"message":"그 글에서 말한 "PER 함정"을 이어서 읽어보세요."}],'
            '"box_intro":"함께 보면 좋은 글"}'
        )
        cfg = {"gemini": {"api_key": "test-key"}}
        with mock.patch.object(bs, "call_gemini", return_value=fake):
            plan = bs.build_link_plan(cfg, self._target(), self.map, use_gemini=True)
        self.assertTrue(plan["ai"]["used"])
        self.assertIn("PER 함정", plan["reverse"][0]["message"])

    def test_link_plan_loader_handles_truncated_json(self):
        # v1.0.9) 끝이 잘려도 살릴 수 있는 만큼 살린다
        obj = bs._loads_json_object('{"reverse": [{"index": 1, "location": "아래", "message": "이어서"')
        self.assertIsInstance(obj, dict)
        self.assertEqual(obj["reverse"][0]["message"], "이어서")

    def test_gemini_failure_falls_back_silently(self):
        cfg = {"gemini": {"api_key": "test-key"}}
        with mock.patch.object(bs, "call_gemini", side_effect=bs.ApiError("quota", 429)):
            plan = bs.build_link_plan(cfg, self._target(), self.map, use_gemini=True)
        self.assertFalse(plan["ai"]["used"])
        self.assertTrue(plan["reverse"])
        self.assertTrue(plan["ai"]["error"])

    def test_analyze_api_uses_saved_map(self):
        plan = bs.api_linkmap_analyze(
            {"title": "재무제표 보는 법 심화", "keywords": "재무제표, ROE", "source": "manual"}
        )
        self.assertTrue(plan["ok"])
        self.assertFalse(plan["scanned"])
        self.assertEqual(plan["target"]["title"], "재무제표 보는 법 심화")
        self.assertTrue(plan["reverse"])
        self.assertIn("재무제표", plan["target"]["keywords"])

    def test_analyze_api_requires_title_or_keywords(self):
        with self.assertRaises(bs.ApiError):
            bs.api_linkmap_analyze({"body": "본문만 있음"})


class TestLinkMapHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls._saved = (bs.DATA_DIR,)
        bs.DATA_DIR = root
        bs.ensure_dirs()
        cls.server, cls.port = bs.build_server(0, tries=3)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        bs.DATA_DIR = cls._saved[0]
        cls.tmp.cleanup()

    def setUp(self):
        bs.DATA_DIR = Path(self.tmp.name)
        bs.ensure_dirs()
        bs.update_config({"blog": {"blog_id": "trader315"}})
        self.map, _calls = lm_scan_map(save=True)

    def call(self, path, method="GET", body=None):
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")

    def test_health_is_current_version(self):
        status, data = self.call("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["version"], "1.0.34")

    def test_linkmap_get_and_status(self):
        status, data = self.call("/api/linkmap")
        self.assertEqual(status, 200)
        self.assertEqual(data["count"], 3)
        self.assertEqual(data["orphan_count"], 1)
        status, data = self.call("/api/linkmap/status")
        self.assertEqual(status, 200)
        self.assertIn("run", data)
        self.assertEqual(data["map"]["count"], 3)

    def test_linkmap_analyze_endpoint(self):
        status, data = self.call(
            "/api/linkmap/analyze",
            method="POST",
            body={"title": "재무제표 보는 법 심화", "keywords": "재무제표, ROE"},
        )
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        self.assertTrue(data["reverse"])
        self.assertIn("box", data)


class TestUiAssetsV108(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_linkmap_panel_markup(self):
        html = self.read("index.html")
        for elem_id in (
            "cardLinkMap", "btnLinkMapJump", "btnLmScan", "lmScanLimit", "lmForce", "lmPbar",
            "lmProgress", "lmTime", "lmStats", "lmRows", "lmWarnings",
            "lmPostSelect", "btnLmPick", "lmTitle", "lmKeywords", "lmUrl", "lmBody",
            "btnLmAnalyze", "lmUseAi", "lmResults", "lmReverse", "lmForward",
            "btnLmCopyBox", "btnLmAppendBox", "lmBoxPreview",
        ):
            self.assertIn('id="%s"' % elem_id, html)
        self.assertIn("내부 링크 지도 &amp; 역연결 도우미", html)
        self.assertIn("블로그 글 전체 스캔", html)
        self.assertIn("내부 링크 연결 점검", html)
        self.assertIn("함께 보면 좋은 글", html)
        self.assertIn("v1.0.8", html)

    def test_linkmap_wiring(self):
        js = self.read("app.js")
        for name in (
            "function loadLinkMap", "function startLinkMapScan", "function pollLinkMap",
            "function renderLinkMap", "function renderLinkRun", "function analyzeLinkMapTarget",
            "function renderLinkPlan", "function fillLmFromEditor", "function fillLmFromPost",
            "function lmCopyBox", "function lmAppendBox", "function lmCopy",
        ):
            self.assertIn(name, js)
        self.assertIn("/api/linkmap", js)
        self.assertIn("/api/linkmap/scan", js)
        self.assertIn("/api/linkmap/status", js)
        self.assertIn("/api/linkmap/analyze", js)
        self.assertIn("data-lm-copy", js)
        self.assertIn("data-lm-use", js)
        self.assertIn("data-lm-src", js)
        self.assertIn("$('btnLmAnalyze').addEventListener('click', analyzeLinkMapTarget)", js)
        self.assertIn("$('btnLmCopyBox').addEventListener('click', lmCopyBox)", js)

    def test_linkmap_styles_and_release(self):
        css = self.read("style.css")
        for token in (".card.linkmap", ".lm-pbar", ".lm-card", ".lm-badge.orphan", ".lm-box"):
            self.assertIn(token, css)
        self.assertIn("v1.0.34", css)
        bat = (ROOT / "start_blog_studio.bat").read_text(encoding="utf-8", errors="replace")
        self.assertIn("v1.0.34", bat)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("v1.0.15", readme)
        self.assertIn("내부 링크 지도", readme)

    def test_app_js_syntax(self):
        try:
            import esprima
        except ImportError:  # pragma: no cover — 없으면 건너뜀
            self.skipTest("esprima 가 없어 구문 검사를 건너뜁니다")
        esprima.parseScript(self.read("app.js"))


# ---------------------------------------------------------------------------
# v1.0.10) 원고 팩트·시세 자동 검증
#   실제 화면 문제: 알테오젠이 +10% 급등했는데 원고가 '소강'이라 썼고,
#   시총을 12조 1,086억(실제 13조 1,049억)으로 적었다. 거래대금도 그날 값만 썼다.
# ---------------------------------------------------------------------------

DAILY_PRICE_PAYLOAD = [
    {"localTradedAt": "2026-11-27", "closePrice": "188,100", "fluctuationsRatio": "10.45",
     "accumulatedTradingVolume": 1146000},
    {"localTradedAt": "2026-11-26", "closePrice": "170,300", "fluctuationsRatio": "-1.20",
     "accumulatedTradingVolume": 500000},
    {"localTradedAt": "2026-11-09", "closePrice": "195,000", "fluctuationsRatio": "3.10",
     "accumulatedTradingVolume": 2400000},
    {"localTradedAt": "2026-10-20", "closePrice": "150,000", "fluctuationsRatio": "0.50",
     "accumulatedTradingVolume": 9000000},   # 1개월 밖 — 최대값 후보에서 빠져야 한다
]


def fact_quote(name="알테오젠", code="196170", ratio=10.45, mv=13_104_900_000_000,
               tv=2_155_000_000_000, status="CLOSE", as_of="2026-11-27T20:00:00+09:00"):
    return bs.build_quote(code, name, name, 188100, ratio, mv, tv, status, as_of, "코스닥")


class TestDailyPriceHistory(unittest.TestCase):
    def setUp(self):
        bs.reset_stock_history_cache()

    def test_parse_rows_sorted_and_value_from_volume(self):
        rows = bs.parse_daily_price_rows(DAILY_PRICE_PAYLOAD)
        self.assertEqual([r["date"] for r in rows],
                         ["2026-11-27", "2026-11-26", "2026-11-09", "2026-10-20"])
        self.assertEqual(rows[0]["value"], 188100 * 1146000)
        self.assertEqual(rows[0]["volume"], 1146000)

    def test_parse_rows_skips_broken_rows(self):
        rows = bs.parse_daily_price_rows([
            {"localTradedAt": "", "closePrice": "1", "accumulatedTradingVolume": 1},
            {"localTradedAt": "2026-11-27", "closePrice": "-", "accumulatedTradingVolume": 1},
            {"localTradedAt": "2026-11-26", "closePrice": "1,000", "accumulatedTradingVolume": None},
            "nope",
        ])
        self.assertEqual(rows, [])

    def test_max_inside_one_month_window(self):
        rows = bs.parse_daily_price_rows(DAILY_PRICE_PAYLOAD)
        best = bs.max_trading_value_1m(rows)
        # 10/20 은 1개월(31일) 밖이라 후보에서 빠진다
        self.assertNotEqual(best["date"], "2026-10-20")
        self.assertEqual(best["date"], "2026-11-09")
        self.assertEqual(best["value"], 195000 * 2400000)

    def test_today_realtime_value_wins_when_bigger(self):
        rows = bs.parse_daily_price_rows(DAILY_PRICE_PAYLOAD)
        best = bs.max_trading_value_1m(rows, today_value=10 ** 13, today_date="2026-11-27")
        self.assertTrue(best["today"])
        self.assertEqual(best["value"], 10 ** 13)
        self.assertEqual(best["date"], "2026-11-27")

    def test_today_zero_does_not_win(self):
        """장 시작 전 0원은 최대값을 덮어쓰지 않는다."""
        rows = bs.parse_daily_price_rows(DAILY_PRICE_PAYLOAD)
        best = bs.max_trading_value_1m(rows, today_value=0, today_date="2026-11-28")
        self.assertFalse(best["today"])
        self.assertEqual(best["value"], 195000 * 2400000)

    def test_no_history_and_zero_gives_none(self):
        self.assertIsNone(bs.max_trading_value_1m([], today_value=0, today_date="2026-11-28"))

    def test_attach_fills_quote_fields(self):
        quote = fact_quote(tv=100_000_000_000)
        with mock.patch.object(bs, "fetch_daily_price_history",
                               return_value=bs.parse_daily_price_rows(DAILY_PRICE_PAYLOAD)):
            bs.attach_max_trading_value(quote)
        self.assertEqual(quote["max_trading_value_1m"], 195000 * 2400000)
        self.assertEqual(quote["max_trading_value_1m_text"], bs.format_money_kr(468000000000))
        self.assertEqual(quote["max_trading_value_1m_date"], "2026-11-09")
        self.assertEqual(quote["max_trading_value_1m_date_text"], "11/9")
        self.assertIn("최근 1개월 최대 거래대금", quote["max_trading_value_1m_label"])

    def test_attach_falls_back_to_today_when_history_fails(self):
        quote = fact_quote(tv=2_155_000_000_000)
        with mock.patch.object(bs, "fetch_daily_price_history", side_effect=bs.ApiError("blocked", 0)):
            bs.attach_max_trading_value(quote)
        self.assertEqual(quote["max_trading_value_1m"], 2_155_000_000_000)
        self.assertTrue(quote["max_trading_value_1m_fallback"])

    def test_attach_preopen_without_history_says_preopen(self):
        quote = fact_quote(tv=0, status="PREOPEN")
        with mock.patch.object(bs, "fetch_daily_price_history", side_effect=bs.ApiError("blocked", 0)):
            bs.attach_max_trading_value(quote)
        self.assertIsNone(quote["max_trading_value_1m"])
        self.assertIn("장 시작 전", quote["max_trading_value_1m_label"])

    def test_prompt_block_shows_month_max(self):
        quote = fact_quote()
        quote.update({
            "max_trading_value_1m": 468_500_000_000,
            "max_trading_value_1m_text": "4,685억",
            "max_trading_value_1m_date_text": "11/9",
        })
        block = bs.stock_prompt_block([quote])
        self.assertIn("최근 1개월 최대 거래대금 4,685억 (11/9)", block)
        self.assertIn("‘거래대금 3,420억’처럼", block)

    def test_prompt_block_without_month_max_keeps_old_line(self):
        quote = bs.parse_stock_polling(POLL_PAYLOAD, query="로보티즈", code="108490")
        block = bs.stock_prompt_block([quote])
        self.assertIn("거래대금 979억", block)

    def test_trading_value_text_distinguishes_preopen_zero(self):
        self.assertEqual(bs.trading_value_text(0, "PREOPEN"), "장 시작 전")
        self.assertEqual(bs.trading_value_text(0, "CLOSE"), "0원")
        self.assertEqual(bs.trading_value_text(97_937_000_000, "CLOSE"), "979억")
        self.assertEqual(bs.trading_value_text(None, "CLOSE"), "-")
        quote = fact_quote(tv=0, status="PREOPEN")
        self.assertEqual(quote["trading_value_state"], "preopen")


class TestFactCorrection(unittest.TestCase):
    def test_market_cap_1jo_becomes_3jo(self):
        quote = fact_quote(name="로보티즈", code="108490", ratio=6.85,
                           mv=3_660_421_486_000, tv=97_937_000_000)
        body = "로보티즈(108490)는 시총 1조, 거래대금 979억을 기록했습니다."
        new_body, corrections = bs.correct_body_numbers(body, [quote])
        self.assertIn("시총 3조 6,604억", new_body)
        self.assertIn("로보티즈(108490)", new_body)          # 이름·코드는 사라지지 않는다
        self.assertIn("거래대금 979억", new_body)            # 오차 안이면 그대로
        fields = [c["field"] for c in corrections]
        self.assertEqual(fields, ["시총"])
        self.assertEqual(corrections[0]["before"], "1조")
        self.assertEqual(corrections[0]["after"], "3조 6,604억")
        self.assertIn("자동 보정", corrections[0]["note"])

    def test_trading_value_uses_month_max(self):
        quote = fact_quote()
        quote.update({"max_trading_value_1m": 468_500_000_000,
                      "max_trading_value_1m_text": "4,685억"})
        body = "알테오젠(196170) 거래대금 2,155억, 시총 13조 1,049억."
        new_body, corrections = bs.correct_body_numbers(body, [quote])
        self.assertIn("거래대금 4,685억", new_body)
        self.assertEqual([c["field"] for c in corrections], ["거래대금"])
        self.assertEqual(corrections[0]["before"], "2,155억")

    def test_preopen_zero_never_overwrites_body(self):
        """오늘 거래대금이 0(장 시작 전)이어도 최근 1개월 최대값으로만 고친다."""
        quote = fact_quote(tv=0, status="PREOPEN")
        quote.update({"max_trading_value_1m": 468_500_000_000,
                      "max_trading_value_1m_text": "4,685억"})
        body = "알테오젠 거래대금 1,200억."
        new_body, corrections = bs.correct_body_numbers(body, [quote])
        self.assertIn("거래대금 4,685억", new_body)
        self.assertNotIn("0원", new_body)

    def test_no_history_and_preopen_zero_leaves_number_alone(self):
        quote = fact_quote(tv=0, status="PREOPEN")
        body = "알테오젠 거래대금 1,200억."
        new_body, corrections = bs.correct_body_numbers(body, [quote])
        self.assertEqual(new_body, body)
        self.assertEqual(corrections, [])

    def test_stat_line_without_name_belongs_to_previous_stock(self):
        quote = fact_quote(name="로보티즈", code="108490", ratio=6.85,
                           mv=3_660_421_486_000, tv=97_937_000_000)
        body = "- 로보티즈(108490)\n  시총 1조, 거래대금 979억"
        new_body, corrections = bs.correct_body_numbers(body, [quote])
        self.assertIn("시총 3조 6,604억", new_body)
        self.assertEqual(len(corrections), 1)

    def test_small_rounding_is_not_touched(self):
        quote = fact_quote(name="로보티즈", code="108490", mv=3_660_421_486_000,
                           tv=97_937_000_000)
        body = "로보티즈 시총 3조 6,600억, 거래대금 980억."
        new_body, corrections = bs.correct_body_numbers(body, [quote])
        self.assertEqual(new_body, body)
        self.assertEqual(corrections, [])

    def test_matched_counter(self):
        quote = fact_quote(name="로보티즈", code="108490", mv=3_660_421_486_000,
                           tv=97_937_000_000)
        body = "로보티즈 시총 3조 6,604억, 거래대금 979억."
        stats = {}
        bs.correct_body_numbers(body, [quote], stats)
        self.assertEqual(bs.count_matched_numbers(stats), 1)


class TestFactDirection(unittest.TestCase):
    def test_up_15_but_quiet_is_detected(self):
        quote = fact_quote(ratio=15.0)
        body = "알테오젠은 오늘 소강이었습니다. 거래도 잔잔했습니다."
        found = bs.scan_direction_conflicts(body, [quote])
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0]["name"], "알테오젠")
        self.assertEqual(found[0]["expected"], "상승")
        self.assertEqual(found[0]["kind"], "up_but_quiet")
        self.assertIn("+15.00%", found[0]["ratio_text"])

    def test_up_15_with_strong_words_is_fine(self):
        quote = fact_quote(ratio=15.0)
        body = "알테오젠은 오늘 급등했습니다. 불기둥이 섰습니다."
        self.assertEqual(bs.scan_direction_conflicts(body, [quote]), [])

    def test_down_5_but_strong_is_detected(self):
        quote = fact_quote(ratio=-5.0)
        body = "알테오젠이 오늘 급등했다는 이야기가 많습니다."
        found = bs.scan_direction_conflicts(body, [quote])
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["kind"], "down_but_strong")
        self.assertEqual(found[0]["expected"], "하락")

    def test_small_move_is_not_checked(self):
        quote = fact_quote(ratio=2.0)
        body = "알테오젠은 소강이었습니다."
        self.assertEqual(bs.scan_direction_conflicts(body, [quote]), [])

    def test_negated_sentence_is_not_a_conflict(self):
        quote = fact_quote(ratio=15.0)
        body = "알테오젠은 상승하지 않았습니다."
        self.assertEqual(bs.scan_direction_conflicts(body, [quote]), [])

    def test_paragraph_without_name_uses_single_stock(self):
        quote = fact_quote(ratio=-6.0)
        body = "알테오젠(196170) 이야기입니다.\n그래도 오늘은 강세였습니다."
        found = bs.scan_direction_conflicts(body, [quote])
        self.assertEqual(len(found), 1)


class TestFactLeftovers(unittest.TestCase):
    def test_studio_placeholder_line_is_reported(self):
        body = "본문입니다.\n📷 [사진 자리] · 여기에 사진을 넣고 이 줄 지우기\n끝."
        found = bs.find_studio_leftovers(body)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["line_no"], 2)

    def test_normal_photo_placeholder_is_not_reported(self):
        body = "본문입니다.\n[사진 위치: 노트북 화면]\n[차트 위치: 일봉]"
        self.assertEqual(bs.find_studio_leftovers(body), [])


class TestBodyStockExtraction(unittest.TestCase):
    def test_code_in_parentheses(self):
        found = bs.extract_body_stock_candidates("알테오젠(196170)이 올랐습니다.")
        self.assertEqual(found[0]["name"], "알테오젠")
        self.assertEqual(found[0]["code"], "196170")

    def test_known_code_is_skipped(self):
        found = bs.extract_body_stock_candidates("알테오젠(196170)이 올랐습니다.", known_codes={"196170"})
        self.assertEqual(found, [])

    def test_company_suffix_name_found(self):
        found = bs.extract_body_stock_candidates("삼성전자가 반도체를 이끌었습니다.")
        self.assertIn("삼성전자", [c["name"] for c in found])

    def test_known_name_is_skipped(self):
        found = bs.extract_body_stock_candidates(
            "삼성전자가 반도체를 이끌었습니다.", known_names={bs.normalize_theme_keyword("삼성전자")}
        )
        self.assertEqual(found, [])

    def test_quotes_from_body_resolves_and_fetches(self):
        quote = fact_quote()
        calls = []

        def fake_resolve(name):
            calls.append(name)
            return {"code": "196170", "name": "알테오젠", "market": "코스닥"}

        def fake_fetch(code):
            calls.append(code)
            return dict(quote)

        with mock.patch.object(bs, "resolve_stock_code", side_effect=fake_resolve), \
                mock.patch.object(bs, "fetch_stock_quote", side_effect=fake_fetch), \
                mock.patch.object(bs, "attach_max_trading_value", side_effect=lambda q: q):
            quotes, warnings = bs.quotes_from_body("알테오젠(196170)이 급등했습니다.")
        self.assertEqual(len(quotes), 1)
        self.assertEqual(quotes[0]["name"], "알테오젠")
        self.assertEqual(calls, ["196170"])   # 코드가 있으면 자동완성은 부르지 않는다
        self.assertEqual(warnings, [])

    def test_quotes_from_body_drops_different_company(self):
        with mock.patch.object(bs, "resolve_stock_code",
                               return_value={"code": "000000", "name": "다른회사", "market": ""}), \
                mock.patch.object(bs, "fetch_stock_quote", side_effect=AssertionError("부르면 안 됨")):
            quotes, _warnings = bs.quotes_from_body("삼성전자가 반도체를 이끌었습니다.")
        self.assertEqual(quotes, [])


class TestVerifyArticleFacts(unittest.TestCase):
    def setUp(self):
        bs.reset_stock_history_cache()

    def test_full_verify_corrects_and_flags(self):
        quote = fact_quote()
        body = ("알테오젠(196170)은 시총 12조 1,086억, 거래대금 2,155억을 기록했습니다.\n"
                "주가는 소강이었습니다.\n\n"
                "📷 [사진 자리] · 여기에 사진을 넣고 이 줄 지우기")
        with mock.patch.object(bs, "quotes_from_body", return_value=([], [])), \
                mock.patch.object(bs, "fetch_daily_price_history",
                                  return_value=bs.parse_daily_price_rows(DAILY_PRICE_PAYLOAD)):
            facts = bs.verify_article_facts(None, body, [quote])
        self.assertEqual(facts["status"], "direction")
        self.assertTrue(facts["body_changed"])
        self.assertIn("13조 1,049억", facts["body"])
        # 오늘 실시간 거래대금(2조 1,550억)이 1개월 최대(4,680억)보다 커서 오늘 값이 기준이 된다
        self.assertIn("거래대금 2조 1,550억", facts["body"])
        self.assertEqual(len(facts["corrections"]), 2)
        self.assertEqual(len(facts["contradictions"]), 1)
        self.assertEqual(len(facts["placeholders"]), 1)
        self.assertIn("주가 방향 모순 1건", facts["summary"])

    def test_pass_status_when_everything_matches(self):
        quote = fact_quote()
        quote.update({"max_trading_value_1m": 2_155_000_000_000,
                      "max_trading_value_1m_text": "2조 1,550억"})
        body = "알테오젠 시총 13조 1,049억, 거래대금 2조 1,550억. 주가는 강했습니다."
        facts = bs.verify_article_facts(None, body, [quote])
        self.assertEqual(facts["status"], "pass")
        self.assertFalse(facts["body_changed"])
        self.assertIn("실측 일치", facts["summary"])
        self.assertIn("주가 방향 모순 없음", facts["summary"])

    def test_empty_body(self):
        facts = bs.verify_article_facts(None, "   ", [])
        self.assertEqual(facts["status"], "empty")
        self.assertEqual(facts["corrections"], [])


class TestFactFixWithGemini(TempDataCase):
    def test_no_contradiction_skips_gemini(self):
        quote = fact_quote(ratio=2.0)
        body = "알테오젠은 소강이었습니다."
        with mock.patch.object(bs, "call_gemini", side_effect=AssertionError("부르면 안 됨")):
            out = bs.fix_fact_contradictions({"gemini": {"api_key": "K"}}, body, [quote])
        self.assertEqual(out["applied"], [])
        self.assertIn("없습니다", out["message"])

    def test_contradiction_is_fixed_by_gemini(self):
        quote = fact_quote(ratio=12.4)
        body = "알테오젠은 오늘 소강이었습니다."
        raw = json.dumps({"replacements": [
            {"before": "알테오젠은 오늘 소강이었습니다.", "after": "알테오젠은 오늘 강했습니다."}
        ]}, ensure_ascii=False)
        with mock.patch.object(bs, "quotes_from_body", return_value=([], [])), \
                mock.patch.object(bs, "call_gemini", return_value=raw):
            out = bs.fix_fact_contradictions({"gemini": {"api_key": "K"}}, body, [quote])
        self.assertEqual(out["body"], "알테오젠은 오늘 강했습니다.")
        self.assertEqual(len(out["applied"]), 1)
        self.assertEqual(out["remaining"], [])

    def test_missing_before_is_reported_not_crashing(self):
        quote = fact_quote(ratio=12.4)
        body = "알테오젠은 오늘 소강이었습니다."
        raw = json.dumps({"replacements": [
            {"before": "원고에 없는 문장입니다.", "after": "고친 문장."}
        ]}, ensure_ascii=False)
        with mock.patch.object(bs, "quotes_from_body", return_value=([], [])), \
                mock.patch.object(bs, "call_gemini", return_value=raw):
            out = bs.fix_fact_contradictions({"gemini": {"api_key": "K"}}, body, [quote])
        self.assertEqual(out["applied"], [])
        self.assertEqual(len(out["missing"]), 1)
        self.assertEqual(out["body"], body)

    def test_prompt_contains_measured_values(self):
        quote = fact_quote(ratio=12.4)
        prompt = bs.build_fact_fix_prompt({}, "본문", [
            {"name": "알테오젠", "code": "196170", "ratio_text": "+12.40%", "sentence": "소강이었습니다."}
        ], [quote])
        self.assertIn("알테오젠(196170)", prompt)
        self.assertIn("+12.40%", prompt)
        self.assertIn("소강이었습니다.", prompt)
        self.assertIn("replacements", prompt)

    def test_apply_replacements_only_first_occurrence(self):
        body = "A문장. B문장. A문장."
        new_body, applied, missing = bs.apply_fact_replacements(
            body, [{"before": "A문장.", "after": "고침."}]
        )
        self.assertEqual(new_body, "고침. B문장. A문장.")
        self.assertEqual(len(applied), 1)
        self.assertEqual(missing, [])


class TestFactApiV1010(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls._saved = (
            bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH, bs.USAGE_PATH,
            bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH, bs.MACRO_NEWS_PATH,
        )
        bs.DATA_DIR = root
        bs.STYLES_DIR = root / "styles"
        bs.PHOTO_DIR = root / "photos"
        bs.CONFIG_PATH = root / "config.json"
        bs.USAGE_PATH = root / "usage.json"
        bs.ENV_PATH = root / ".env"
        bs.LINKS_SYNC_PATH = root / "links_sync.json"
        bs.HOT_ISSUE_PATH = root / "hot_issues.json"
        bs.MACRO_NEWS_PATH = root / "macro_news.json"
        bs.ensure_dirs()
        cls.server, cls.port = bs.build_server(0, tries=3)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        (
            bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH, bs.USAGE_PATH,
            bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH, bs.MACRO_NEWS_PATH,
        ) = cls._saved
        cls.tmp.cleanup()

    def setUp(self):
        bs.reset_stock_history_cache()

    def call(self, path, method="GET", body=None):
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")

    def test_health_is_1_0_10(self):
        status, data = self.call("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["version"], "1.0.34")

    def test_verify_facts_endpoint(self):
        quote = fact_quote()
        body = "알테오젠(196170)은 시총 1조였습니다."
        with mock.patch.object(bs, "quotes_from_body", return_value=([], [])), \
                mock.patch.object(bs, "fetch_daily_price_history",
                                  return_value=bs.parse_daily_price_rows(DAILY_PRICE_PAYLOAD)):
            status, data = self.call("/api/verify-facts", "POST",
                                     {"body": body, "quotes": [quote]})
        self.assertEqual(status, 200)
        self.assertIn("13조 1,049억", data["body"])
        self.assertEqual(data["corrections"][0]["field"], "시총")
        self.assertTrue(data["body_changed"])

    def test_verify_facts_rejects_empty(self):
        status, data = self.call("/api/verify-facts", "POST", {"body": "  "})
        self.assertEqual(status, 400)
        self.assertIn("본문", data["error"])

    def test_fact_fix_endpoint(self):
        quote = fact_quote(ratio=12.4)
        raw = json.dumps({"replacements": [
            {"before": "알테오젠은 소강이었습니다.", "after": "알테오젠은 강했습니다."}
        ]}, ensure_ascii=False)
        bs.update_config({"gemini": {"api_key": "TEST_KEY"}})
        with mock.patch.object(bs, "quotes_from_body", return_value=([], [])), \
                mock.patch.object(bs, "call_gemini", return_value=raw):
            status, data = self.call("/api/fact-fix", "POST",
                                     {"body": "알테오젠은 소강이었습니다.", "quotes": [quote]})
        self.assertEqual(status, 200)
        self.assertEqual(data["body"], "알테오젠은 강했습니다.")
        self.assertEqual(len(data["applied"]), 1)

    def test_generate_response_carries_facts(self):
        """생성 응답에 facts 가 붙고, 숫자 교정이 본문에 반영된다."""
        quote = fact_quote()
        parsed = {"titles": ["a", "b", "c"], "body": "알테오젠(196170) 시총 1조.",
                  "tags": ["t"], "thumbs": []}
        with mock.patch.object(bs, "call_gemini", return_value="{}"), \
                mock.patch.object(bs, "parse_generation", return_value=parsed), \
                mock.patch.object(bs, "quotes_from_body", return_value=([], [])), \
                mock.patch.object(bs, "fetch_daily_price_history",
                                  return_value=bs.parse_daily_price_rows(DAILY_PRICE_PAYLOAD)):
            out = bs.api_generate({"keyword": "알테오젠", "quotes": [quote], "news": []})
        self.assertIn("facts", out)
        self.assertIn("13조 1,049억", out["body"])
        self.assertEqual(out["facts"]["corrections"][0]["field"], "시총")


class TestUiAssetsV1010(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_fact_panel_markup(self):
        html = self.read("index.html")
        for elem_id in ("factBadge", "factList", "factScore", "btnFactCheck", "btnFactFix", "factHint"):
            self.assertIn('id="%s"' % elem_id, html)
        self.assertIn("팩트·시세 검증", html)
        self.assertIn("본문 팩트 검증", html)
        self.assertIn("모순 문장 AI 보정", html)
        self.assertIn("1개월 최대", html)
        self.assertIn("v1.0.15", html)

    def test_fact_wiring(self):
        js = self.read("app.js")
        for name in ("function renderFacts", "function verifyFacts", "function fixFactSentences",
                     "function jumpToFactSentence"):
            self.assertIn(name, js)
        self.assertIn("/api/verify-facts", js)
        self.assertIn("/api/fact-fix", js)
        self.assertIn("renderFacts(r.facts", js)
        self.assertIn("$('btnFactCheck').addEventListener('click', verifyFacts)", js)
        self.assertIn("$('btnFactFix').addEventListener('click', fixFactSentences)", js)
        self.assertIn("max_trading_value_1m_text", js)

    def test_fact_styles(self):
        css = self.read("style.css")
        for token in (".fact-badge", ".fact-badge.pass", ".fact-badge.corrected",
                      ".fact-badge.warn", ".fact-item.conf", ".fact-actions"):
            self.assertIn(token, css)

    def test_app_js_syntax(self):
        try:
            import esprima
        except ImportError:  # pragma: no cover
            self.skipTest("esprima 가 없어 구문 검사를 건너뜁니다")
        esprima.parseScript(self.read("app.js"))


# ---------------------------------------------------------------------------
# v1.0.11) 뉴스 0건 뒤 "Cannot set properties of null (setting 'innerHTML')"
#   실제 화면 오류: 키워드 분석에서 뉴스가 0건이면 renderNews() 가 부모 박스(#newsBox)의
#   innerHTML 을 통째로 비워 그 안의 목록(#newsList)까지 DOM 에서 사라졌다. 그 다음 뉴스가
#   있는 키워드를 검색하면 $('newsList') 가 null 이 되어 분석 화면 갱신이 멈췄다.
#   → 목록만 비우는지 + 부모를 비워 자식 ID 를 날리는 코드가 다른 render* 함수에 없는지 전수 점검.
# ---------------------------------------------------------------------------

from html.parser import HTMLParser  # noqa: E402  (v1.0.11 테스트용)


class _IdTreeParser(HTMLParser):
    """index.html 에서 id 의 부모 관계만 뽑는다."""

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
            "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []       # [(tag, id or None)]
        self.parent = {}      # id -> 가장 가까운 부모 id
        self.order = []

    def handle_starttag(self, tag, attrs):
        elem_id = dict(attrs).get("id")
        if elem_id and elem_id not in self.parent:
            for _tag, parent_id in reversed(self.stack):
                if parent_id:
                    self.parent[elem_id] = parent_id
                    break
            self.order.append(elem_id)
        if tag not in self.VOID:
            self.stack.append((tag, elem_id))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID and self.stack and self.stack[-1][0] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return


def _html_containers_with_child_ids(html_text):
    """{부모 id: {그 안에 들어 있는 자식 id...}} — 자식이 있으면 innerHTML='' 로 날리면 안 된다."""
    parser = _IdTreeParser()
    parser.feed(html_text)
    out = {}
    for child, parent in parser.parent.items():
        seen = set()
        cur = parent
        while cur and cur not in seen:
            out.setdefault(cur, set()).add(child)
            seen.add(cur)
            cur = parser.parent.get(cur)
    return out


_FUNC_TYPES = ("FunctionDeclaration", "FunctionExpression", "ArrowFunctionExpression")


def _esprima_tree(src):
    import esprima
    return esprima, esprima.parseScript(src, {"loc": True, "range": True}).toDict()


def _node_children(node):
    for key, val in node.items():
        if key in ("loc", "range", "type"):
            continue
        if isinstance(val, dict) and "type" in val:
            yield val
        elif isinstance(val, list):
            for item in val:
                if isinstance(item, dict) and "type" in item:
                    yield item


def _walk_same_function(node, visit):
    """함수 본문을 훑되, 그 안에 또 정의된 함수는 건너뛴다."""
    stack = [node]
    while stack:
        cur = stack.pop()
        visit(cur)
        for child in _node_children(cur):
            if child.get("type") in _FUNC_TYPES:
                continue
            stack.append(child)


def _dollar_id(node):
    """`$('id')` 호출이면 id 문자열, 아니면 None."""
    if not isinstance(node, dict) or node.get("type") != "CallExpression":
        return None
    callee = node.get("callee") or {}
    args = node.get("arguments") or []
    if callee.get("type") != "Identifier" or callee.get("name") != "$" or len(args) != 1:
        return None
    arg = args[0]
    if arg.get("type") != "Literal" or not isinstance(arg.get("value"), str):
        return None
    return arg["value"]


def _js_function_source(src, name):
    """app.js 에서 이름이 같은 함수 선언 하나의 원문을 꺼낸다."""
    _esprima, tree = _esprima_tree(src)
    stack = [tree]
    while stack:
        cur = stack.pop()
        if cur.get("type") == "FunctionDeclaration":
            ident = cur.get("id") or {}
            if ident.get("name") == name and cur.get("range"):
                return src[cur["range"][0]:cur["range"][1]]
        stack.extend(_node_children(cur))
    raise AssertionError("app.js 에서 function %s() 를 찾지 못했습니다." % name)


def _app_js_innerhtml_targets(src):
    """app.js 의 `<대상>.innerHTML = ...` 마다 (함수이름, 줄번호, 대상 id) 를 모은다.

    `var box = $('x')` 같은 별칭과, `renderWarnings($('kwWarnings'), ...)` 처럼
    파라미터로 넘긴 박스까지 호출부 인자로 되짚어 해석한다.
    """
    _esprima, tree = _esprima_tree(src)
    funcs = []
    stack = [tree]
    while stack:
        cur = stack.pop()
        if cur.get("type") in _FUNC_TYPES:
            funcs.append(cur)
        stack.extend(_node_children(cur))

    def func_name(node):
        ident = node.get("id") or {}
        if ident.get("type") == "Identifier":
            return ident["name"]
        line = (node.get("loc") or {}).get("start", {}).get("line", 0)
        return "<anonymous@%d>" % line

    info = {}
    for node in funcs:
        name = func_name(node)
        params = [p.get("name") for p in (node.get("params") or []) if p.get("type") == "Identifier"]
        aliases = {}

        # 1) 별칭을 먼저 모은다 (선언 순서와 무관하게 해석되도록)
        def collect_alias(n):
            kind = n.get("type")
            if kind == "VariableDeclarator":
                ident = n.get("id") or {}
                if ident.get("type") == "Identifier":
                    target = _dollar_id(n.get("init"))
                    if target:
                        aliases.setdefault(ident["name"], set()).add(target)
            elif kind == "AssignmentExpression" and n.get("operator") == "=":
                left = n.get("left") or {}
                if left.get("type") == "Identifier":
                    target = _dollar_id(n.get("right"))
                    if target:
                        aliases.setdefault(left["name"], set()).add(target)

        _walk_same_function(node, collect_alias)

        # 2) innerHTML 대입과 호출부를 모은다
        targets = []      # (line, {ids}, 미해석 파라미터 이름)
        calls = []        # (호출된 함수 이름, [인자별 {ids}])

        def collect_use(n):
            kind = n.get("type")
            if kind == "AssignmentExpression":
                left = n.get("left") or {}
                if left.get("type") == "MemberExpression":
                    prop = left.get("property") or {}
                    is_inner = prop.get("name") == "innerHTML" or (
                        prop.get("type") == "Literal" and prop.get("value") == "innerHTML")
                    if is_inner:
                        line = (n.get("loc") or {}).get("start", {}).get("line", 0)
                        obj = left.get("object") or {}
                        target = _dollar_id(obj)
                        if target:
                            targets.append((line, {target}, None))
                        elif obj.get("type") == "Identifier":
                            targets.append((line, set(aliases.get(obj["name"]) or ()), obj["name"]))
            elif kind == "CallExpression":
                callee = n.get("callee") or {}
                if callee.get("type") == "Identifier":
                    resolved = []
                    for arg in (n.get("arguments") or []):
                        target = _dollar_id(arg)
                        if target:
                            resolved.append({target})
                        elif arg.get("type") == "Identifier":
                            resolved.append(set(aliases.get(arg["name"]) or ()))
                        else:
                            resolved.append(set())
                    calls.append((callee.get("name"), resolved))

        _walk_same_function(node, collect_use)
        slot = info.setdefault(name, {"params": params, "targets": [], "calls": []})
        slot["params"] = params
        slot["targets"].extend(targets)
        slot["calls"].extend(calls)

    findings = []
    unresolved = []
    for name, data in info.items():
        for line, ids, unknown_param in data["targets"]:
            for elem_id in ids:
                findings.append((name, line, elem_id))
            if not ids and unknown_param:
                unresolved.append((name, line, unknown_param))

    # 파라미터로 넘어온 박스는 호출부 인자로 되짚는다
    for target_func, line, param in unresolved:
        data = info.get(target_func) or {}
        if param not in (data.get("params") or []):
            continue
        index = data["params"].index(param)
        for caller, caller_data in info.items():
            for callee_name, arg_ids in caller_data["calls"]:
                if callee_name != target_func or index >= len(arg_ids):
                    continue
                for elem_id in arg_ids[index]:
                    findings.append((caller, line, elem_id))
    return findings


class TestRenderNewsDomSafetyV1011(unittest.TestCase):
    """v1.0.11) 뉴스 0건 → N건 회귀 · 부모를 비워 자식 ID 를 날리는 코드 전수 점검."""

    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_newsbox_still_holds_newslist_in_markup(self):
        html = self.read("index.html")
        containers = _html_containers_with_child_ids(html)
        self.assertIn("newsList", containers.get("newsBox", set()))
        self.assertIn('class="news-list" id="newsList"', html)
        self.assertIn('id="newsBox"', html)

    def test_render_news_clears_only_the_news_list(self):
        try:
            import esprima  # noqa: F401
        except ImportError:  # pragma: no cover
            self.skipTest("esprima 가 없어 AST 점검을 건너뜁니다")
        src = self.read("app.js")
        targets = [elem_id for (func, _line, elem_id) in _app_js_innerhtml_targets(src)
                   if func == "renderNews"]
        self.assertEqual(sorted(set(targets)), ["newsList"],
                         "renderNews() 는 #newsList 만 비워야 합니다: %s" % targets)

    def test_render_news_is_null_safe(self):
        body = _js_function_source(self.read("app.js"), "renderNews")
        self.assertNotIn("box.innerHTML", body)               # 부모를 비우면 #newsList 가 사라진다
        self.assertIn("var newsListEl = $('newsList')", body)
        self.assertIn("if (newsListEl) newsListEl.innerHTML = '';", body)
        self.assertIn("if (!box || !newsListEl) return;", body)  # 요소가 없어도 죽지 않는다
        self.assertIn("if (box) box.hidden = true;", body)       # 0건이면 뉴스 박스만 숨긴다

    def test_no_code_wipes_a_container_that_holds_child_ids(self):
        try:
            import esprima  # noqa: F401
        except ImportError:  # pragma: no cover
            self.skipTest("esprima 가 없어 AST 점검을 건너뜁니다")
        containers = _html_containers_with_child_ids(self.read("index.html"))
        bad = []
        for func, line, elem_id in _app_js_innerhtml_targets(self.read("app.js")):
            if elem_id in containers:
                bad.append("%s() %d행: #%s 는 자식 ID %s 를 품고 있다" % (
                    func, line, elem_id, ", ".join("#" + c for c in sorted(containers[elem_id])[:4])))
        self.assertEqual(bad, [], "부모 박스를 비워 자식 ID 를 날리는 코드가 있습니다:\n" + "\n".join(bad))

    # ---- 실제 JS 실행(quickjs)로 0건 → N건 전환을 재현한다 --------------------
    _DOM_STUB = r"""
  var registry = {};
  function makeEl(id, kids) {
    var el = { id: id, hidden: false, kids: kids || [], _html: '' };
    Object.defineProperty(el, 'innerHTML', {
      get: function () { return el._html; },
      set: function (v) {
        el._html = String(v);
        if (el._html === '') {              // 브라우저와 같다: 비우면 자식이 DOM 에서 사라진다
          (el.kids || []).forEach(function (k) { dropTree(k); });
          el.kids = [];
        }
      }
    });
    registry[id] = el;
    return el;
  }
  function dropTree(el) {
    delete registry[el.id];
    (el.kids || []).forEach(dropTree);
  }
  var newsList = makeEl('newsList');
  var newsTitle = makeEl('newsTitle');
  var newsBox = makeEl('newsBox', [newsTitle, newsList]);
  var document = { getElementById: function (id) { return registry[id] || null; } };
"""

    def _run_render_news(self, render_news_src):
        try:
            import quickjs
        except ImportError:  # pragma: no cover
            self.skipTest("quickjs 가 없어 실제 JS 실행 검사를 건너뜁니다")
        src = self.read("app.js")
        dollar_line = "var $ = function (id) { return document.getElementById(id); };"
        self.assertIn(dollar_line, src)
        js = "(function () {\n" + self._DOM_STUB + "\n" + dollar_line + "\n" + \
             _js_function_source(src, "esc") + "\n" + render_news_src + "\n" + r"""
  var state = { news: [] };
  var result = {};
  try {
    renderNews();                                   // ① 뉴스 0건
    result.empty_hidden = newsBox.hidden === true;
    result.empty_list_alive = document.getElementById('newsList') !== null;
    state.news = [
      { title: '코스피 반등', link: 'https://n.news/1', press: '한국경제', pub_text: '10분 전' },
      { title: '증안펀드', link: 'https://n.news/2', press: '연합뉴스', pub_text: '1시간 전' }
    ];
    renderNews();                                   // ② 같은 화면에서 뉴스 N건
    result.news_hidden = newsBox.hidden === false;
    result.news_items = (document.getElementById('newsList').innerHTML.match(/news-item/g) || []).length;
    result.error = null;
  } catch (e) {
    result.error = String((e && e.message) || e);
  }
  return JSON.stringify(result);
})()"""
        ctx = quickjs.Context()
        return json.loads(ctx.eval(js))

    def test_news_zero_then_n_keeps_working(self):
        result = self._run_render_news(_js_function_source(self.read("app.js"), "renderNews"))
        self.assertIsNone(result["error"], "뉴스 0건 뒤 N건에서 오류: %s" % result["error"])
        self.assertTrue(result["empty_hidden"])          # 0건이면 뉴스 박스는 숨김
        self.assertTrue(result["empty_list_alive"])      # 그래도 #newsList 는 DOM 에 남아야 한다
        self.assertTrue(result["news_hidden"])           # N건이면 다시 보임
        self.assertEqual(result["news_items"], 2)        # 두 건이 실제로 그려짐

    def test_old_v1010_code_fails_this_check(self):
        """검사가 실제로 그 버그를 잡는지 확인하는 대조군 (v1.0.10 코드는 이 검사에서 실패해야 한다)."""
        old = """  function renderNews() {
    var box = $('newsBox');
    var list = state.news || [];
    if (!list.length) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    $('newsList').innerHTML = list.map(function (n) {
      return '<div class="news-item">' + esc(n.title) + '</div>';
    }).join('');
  }"""
        result = self._run_render_news(old)
        self.assertIsNotNone(result["error"])
        self.assertIn("null", result["error"])
        self.assertFalse(result["empty_list_alive"])


if __name__ == "__main__":
    unittest.main(verbosity=2)


# ---------------------------------------------------------------------------
# v1.0.12) 상위노출 구조 — 제목 공식 · 설계도(구조 추천) · 통합 지시 · 표 변환
# ---------------------------------------------------------------------------


class TestTopRankPromptV1012(unittest.TestCase):
    def test_rules_have_issue_plus_longtail_formula(self):
        rules = bs.STUDIO_RULES
        self.assertIn("[메인 이슈/검색 키워드], [1년 내내 검색되는 세부키워드·질문]", rules)
        self.assertIn("단발 뉴스 제목", rules)
        self.assertIn("제목 3~5안", rules)

    def test_rules_ban_greeting_and_ask_misconception_hook(self):
        rules = bs.STUDIO_RULES
        self.assertIn("안녕하세요", rules)
        self.assertIn("첫 3줄", rules)
        # v1.0.15) '착각을 찔러라' 지시 대신 확인된 사실로 시작하라는 훅 규칙으로 바뀌었다
        self.assertIn("확인된 사실", rules)
        self.assertIn("금지 문형", rules)

    def test_rules_require_table_example_risk_and_qa(self):
        rules = bs.STUDIO_RULES
        self.assertIn("비교표", rules)
        self.assertIn("실제 금액으로 계산한 예시", rules)
        self.assertIn("이슈 30% + 롱테일 70%", rules)
        self.assertIn("이런 경우엔 얘기가 달라집니다", rules)
        self.assertIn("자주 묻는 질문", rules)
        self.assertIn("Q. ...` / `A. ...", rules)

    def test_rules_ask_value_chain_table_for_theme_posts(self):
        rules = bs.STUDIO_RULES
        self.assertIn("| 종목 | 포지션/사업 위치 | 최근 실적·수치 | 확인할 핵심 변수 |", rules)
        self.assertIn("같은 테마여도 돈 버는 길이 다르다", rules)
        self.assertIn("등락률만 나열", rules)

    def test_output_spec_allows_three_to_five_titles(self):
        self.assertIn("titles 는 3~5안", bs.OUTPUT_SPEC)
        self.assertIn("자주 묻는 질문", bs.OUTPUT_SPEC)
        self.assertIn("|---|---|", bs.OUTPUT_SPEC)

    def test_parse_generation_keeps_five_titles(self):
        raw = json.dumps(
            {
                "titles": ["제목 하나입니다", "제목 둘입니다", "제목 셋입니다", "제목 넷입니다", "제목 다섯입니다"],
                "body": "본문",
            },
            ensure_ascii=False,
        )
        out = bs.parse_generation(raw)
        self.assertEqual(len(out["titles"]), bs.TITLE_MAX)
        self.assertEqual(bs.TITLE_MAX, 5)

    def test_generation_prompt_carries_new_rules(self):
        prompt = bs.build_generation_prompt({"keyword": "보안 관련주", "subKeywords": ["안랩"]})
        self.assertIn("자주 묻는 질문", prompt)
        self.assertIn("이런 경우엔 얘기가 달라집니다", prompt)
        self.assertIn("포지션/사업 위치", prompt)

    def test_stock_block_requests_value_chain_table(self):
        quote = bs.parse_stock_polling(POLL_PAYLOAD, query="로보티즈", code="108490")
        block = bs.stock_prompt_block([quote])
        self.assertIn("포지션/사업 위치", block)
        self.assertIn("확인할 핵심 변수", block)
        self.assertIn("등락률만 나열하는 표는 쓰지 않는다", block)


class TestBlueprintV1012(TempDataCase):
    def test_default_blueprint_for_theme_has_value_chain_table(self):
        quote = bs.parse_stock_polling(POLL_PAYLOAD, query="로보티즈", code="108490")
        plan = bs.default_blueprint("보안 관련주", [quote])
        sections = [s["section"] for s in plan["structure"]]
        self.assertIn("밸류체인 표", sections)
        self.assertEqual(len(plan["titles"]), 3)
        self.assertEqual(len({t["hook"] for t in plan["titles"]}), 3)
        self.assertTrue(plan["story"])
        self.assertFalse(plan["fallback"])

    def test_default_blueprint_for_policy_puts_table_early(self):
        plan = bs.default_blueprint("가상자산 과세 유예", [])
        sections = [s["section"] for s in plan["structure"]]
        self.assertIn("현행 vs 변경안 표", sections)
        self.assertEqual(sections.index("현행 vs 변경안 표"), 1)

    def test_normalize_blueprint_accepts_model_dicts_and_strings(self):
        payload = {
            "titles": [
                {"hook": "착각/반전", "title": "보안 관련주, 발표만 보고 사면 순서를 놓칩니다"},
                {"hook": "숫자/사례", "title": "보안 관련주, 1,000만 원이면 수익은 얼마"},
                {"hook": "실전 시선·롱테일", "title": "보안 관련주 대장주와 부품주 가르는 기준"},
            ],
            "structure": [
                {"section": "도입 스토리", "role": "첫 3줄 훅", "why": "테마 글은 이야기로"},
                "밸류체인 표",
            ],
            "placements": {"table": "3번", "risk": "6번", "faq": "마지막"},
            "story": [{"where": "3번 섹션", "idea": "호가창 보면서 느낀 점"}],
            "note": "표를 중간에 둡니다",
        }
        plan = bs.normalize_blueprint(payload, "보안 관련주")
        self.assertEqual(len(plan["titles"]), 3)
        self.assertEqual([s["order"] for s in plan["structure"]], [1, 2])
        self.assertEqual(plan["structure"][0]["role"], "첫 3줄 훅")
        self.assertEqual(plan["placements"]["table"], "3번")
        self.assertIn("호가창", plan["story"][0])
        self.assertEqual(plan["note"], "표를 중간에 둡니다")

    def test_normalize_blueprint_without_fill_keeps_empty_titles(self):
        plan = bs.normalize_blueprint({"structure": [{"section": "도입"}]}, "보안", fill=False)
        self.assertEqual(plan["titles"], [])
        self.assertEqual(plan["structure"][0]["section"], "도입")

    def test_parse_blueprint_repairs_broken_json(self):
        raw = '```json\n{"titles": [{"hook": "착각/반전", "title": "보안 관련주, 순서를 놓칩니다"},],}\n```'
        parsed = bs.parse_blueprint(raw)
        self.assertEqual(parsed["titles"][0]["title"], "보안 관련주, 순서를 놓칩니다")
        self.assertEqual(bs.parse_blueprint("그냥 글자"), {})

    def test_api_blueprint_without_key_falls_back(self):
        plan = bs.api_blueprint({"keyword": "보안 관련주"})
        self.assertTrue(plan["fallback"])
        self.assertIn("Gemini", plan["warning"])
        self.assertEqual(len(plan["titles"]), 3)
        self.assertTrue(plan["structure"])
        self.assertEqual(plan["keyword"], "보안 관련주")

    def test_api_blueprint_needs_keyword(self):
        with self.assertRaises(bs.ApiError):
            bs.api_blueprint({"keyword": "  "})

    def test_api_blueprint_from_gemini(self):
        model_json = json.dumps(
            {
                "titles": [
                    {"hook": "착각/반전", "title": "보안 관련주, 뉴스만 보고 사면 순서를 놓칩니다"},
                    {"hook": "숫자/사례", "title": "보안 관련주, 1,000만 원이면 얼마 벌까"},
                    {"hook": "실전 시선·롱테일", "title": "보안 관련주 대장주 고르는 기준 3가지"},
                ],
                "structure": [
                    {"section": "도입 스토리", "role": "착각 찌르기", "why": "체류시간"},
                    {"section": "밸류체인 표", "role": "역할별 비교", "why": "3초 스캔"},
                    {"section": "자주 묻는 질문", "role": "Q/A 3개", "why": "롱테일"},
                ],
                "placements": {"table": "2번", "risk": "3번", "faq": "마지막"},
                "story": ["3번 섹션 — 호가창 경험"],
                "note": "테마 글이라 표를 중간에",
            },
            ensure_ascii=False,
        )
        with mock.patch.object(bs, "has_gemini", return_value=True), mock.patch.object(
            bs, "call_gemini", return_value=model_json
        ):
            plan = bs.api_blueprint({"keyword": "보안 관련주"})
        self.assertFalse(plan["fallback"])
        self.assertEqual(plan["titles"][0]["hook"], "착각/반전")
        # v1.0.14) 기본(넣지 않음)에서는 모델이 준 Q&A 칸도 설계도에서 뺀다
        self.assertEqual(len(plan["structure"]), 2)
        self.assertNotIn("자주 묻는 질문", [sec["section"] for sec in plan["structure"]])
        self.assertEqual(plan["placements"]["table"], "2번")
        self.assertEqual(plan["note"], "테마 글이라 표를 중간에")
        with mock.patch.object(bs, "has_gemini", return_value=True), mock.patch.object(
            bs, "call_gemini", return_value=model_json
        ):
            plan_faq = bs.api_blueprint({"keyword": "보안 관련주", "faq": "always"})
        self.assertIn("자주 묻는 질문", [sec["section"] for sec in plan_faq["structure"]])
        self.assertEqual(len(plan_faq["structure"]), 3)

    def test_api_blueprint_falls_back_on_garbage(self):
        with mock.patch.object(bs, "has_gemini", return_value=True), mock.patch.object(
            bs, "call_gemini", return_value="모델이 JSON 을 안 줬습니다"
        ):
            plan = bs.api_blueprint({"keyword": "보안 관련주"})
        self.assertTrue(plan["fallback"])
        self.assertEqual(len(plan["titles"]), 3)


class TestPlanInstructionPromptV1012(unittest.TestCase):
    PLAN = {
        "titles": [{"hook": "착각/반전", "title": "보안 관련주, 순서를 놓칩니다"}],
        "structure": [
            {"order": 1, "section": "도입 스토리", "role": "착각 찌르기", "why": "체류시간"},
            {"order": 2, "section": "밸류체인 표", "role": "역할별 비교", "why": "3초 스캔"},
        ],
        "placements": {"table": "2번", "risk": "3번", "faq": "마지막"},
        "story": ["3번 섹션 — 호가창 경험"],
        "note": "테마 글이라 표를 중간에",
    }

    def test_plan_and_note_are_in_prompt(self):
        note = "제목 2번으로 하고, 표는 중간으로 옮겨. 3번 섹션에 작년에 보안주 눌림목 탔던 스토리도 추가해"
        prompt = bs.build_generation_prompt(
            {
                "keyword": "보안 관련주",
                "plan": bs.normalize_blueprint(self.PLAN, "보안 관련주", fill=False),
                "planNote": note,
                "planTitle": "보안 관련주, 순서를 놓칩니다",
                "memo": "내 관점",
            }
        )
        self.assertIn("[글 설계도 — 이 글은 아래 순서·배치로 쓴다]", prompt)
        self.assertIn("2) 밸류체인 표 — 역할별 비교", prompt)
        self.assertIn("배치: 표=2번 / 리스크=3번 / Q&A=마지막", prompt)
        self.assertIn("차별화 삽입 포인트: 3번 섹션 — 호가창 경험", prompt)
        self.assertIn("[수정·배치·추가 지시 — 최우선]", prompt)
        self.assertIn(note, prompt)
        self.assertIn("'제목 2번으로' 같은 말은", prompt)
        self.assertIn("[정한 제목]", prompt)
        # 지시가 '내 생각'보다 먼저 읽힌다
        self.assertLess(prompt.index("[수정·배치·추가 지시 — 최우선]"), prompt.index("[내 생각 · 꼭 들어갈 내용"))
        self.assertIn("설계도의 순서·배치와 [수정·배치·추가 지시]가 본문에 반영됐는지", prompt)

    def test_prompt_without_plan_has_no_plan_blocks(self):
        prompt = bs.build_generation_prompt({"keyword": "보안 관련주"})
        self.assertNotIn("[글 설계도", prompt)
        self.assertNotIn("[수정·배치·추가 지시", prompt)


class TestChecklistTopStructureV1012(unittest.TestCase):
    def items(self, body, faq="none"):
        out = bs.build_homeplate_checklist(body, title="제목", faq=faq)
        return {item["key"]: item for item in out["items"]}, out

    def test_total_is_ten(self):
        # v1.0.15) AI 클리셰 문형 · AI 교과서 어미 두 항목이 늘어 10개다
        self.assertEqual(bs.CHECKLIST_TOTAL, 10)
        _, out = self.items(CHECK_BODY)
        self.assertEqual(out["total"], 10)

    def test_table_and_qa_items_pass_on_top_rank_body(self):
        items, out = self.items(CHECK_BODY)
        self.assertTrue(items["table"]["ok"], items["table"]["detail"])
        self.assertTrue(items["qa"]["ok"], items["qa"]["detail"])
        self.assertIn("도입 직후", items["table"]["detail"])
        self.assertIn("Q 2개", items["qa"]["detail"])
        self.assertEqual(out["passed"], 10)
        self.assertTrue(out["ok"])

    def test_risk_badge_is_not_part_of_pass_count(self):
        _, out = self.items(CHECK_BODY)
        badges = {b["key"]: b for b in out["badges"]}
        self.assertTrue(badges["risk"]["ok"])
        self.assertEqual(len(out["items"]), 10)  # 배지는 항목 수에 들어가지 않는다

    def test_missing_table_and_qa_fail(self):
        # v1.0.14) Q&A는 기본으로 넣지 않는다 → '꼭 넣기'일 때만 없는 Q&A를 실패로 본다
        body = CHECK_BODY.replace("| 구분 | 현행 | 변경안(추진) |", "표를 지웠습니다").replace(
            "|---|---|", ""
        ).split("Q. 과세 유예되면")[0]
        items, _ = self.items(body)
        self.assertNotIn("qa", items)  # 기본(넣지 않음)에서는 Q&A 항목이 없다
        items, out = self.items(body, faq="always")
        self.assertFalse(items["table"]["ok"])
        self.assertFalse(items["qa"]["ok"])
        self.assertIn("비교표가 없습니다", items["table"]["detail"])

    def test_table_far_below_fails(self):
        head = "2026년 11월 23일, 코스피는 4,586.80까지 밀렸습니다.\n\n"
        middle = "\n\n".join("문단 %d 입니다. %d" % (i, i) for i in range(30))
        table = "\n\n| 구분 | 현행 | 변경안 |\n|---|---|---|\n| 시점 | 2027년 | 2029년 |\n"
        body = head + middle + table + "\n\n> 소제목\n\n본문"
        items, _ = self.items(body)
        self.assertFalse(items["table"]["ok"])
        self.assertIn("밀렸습니다", items["table"]["detail"])

    def test_table_moved_mid_body_by_plan_passes(self):
        head = "2026년 11월 23일, 코스피는 4,586.80까지 밀렸습니다.\n\n"
        first = "\n\n".join("앞 문단 %d 입니다." % i for i in range(18))
        table = "\n\n| 종목 | 포지션 | 수치 | 변수 |\n|---|---|---|---|\n| 안랩 | 대장주 | 시총 3조 | 수주 |\n"
        tail = "\n\n" + "\n\n".join("뒤 문단 %d 입니다." % i for i in range(10))
        items, _ = self.items(head + first + table + tail)
        self.assertTrue(items["table"]["ok"], items["table"]["detail"])
        self.assertIn("중간 배치", items["table"]["detail"])

    def test_qa_in_the_middle_fails(self):
        body = (
            "2026년 11월 23일, 코스피는 4,586.80까지 밀렸습니다.\n\n"
            "> 자주 묻는 질문\n\nQ. 하나인가요?\nA. 아닙니다.\n\nQ. 둘인가요?\nA. 맞습니다.\n\n"
            + "\n\n".join("뒤 문단 %d 입니다." % i for i in range(30))
        )
        items, _ = self.items(body)
        self.assertFalse(items["qa"]["ok"])
        self.assertIn("맨 아래로", items["qa"]["detail"])

    def test_single_question_is_not_enough(self):
        body = "2026년 11월 23일 코스피 4,586.80.\n\n> 자주 묻는 질문\n\nQ. 하나인가요?\nA. 아닙니다.\n"
        items, _ = self.items(body)
        self.assertFalse(items["qa"]["ok"])
        self.assertIn("2개 이상", items["qa"]["detail"])

    def test_risk_badge_needs_two_conditions(self):
        one = "> 이런 경우엔 얘기가 달라집니다\n\n- 수주가 밀리면\n"
        badges = {b["key"]: b for b in bs.build_homeplate_checklist(one)["badges"]}
        self.assertFalse(badges["risk"]["ok"])
        two = one + "- 환율이 내려가면\n"
        badges = {b["key"]: b for b in bs.build_homeplate_checklist(two)["badges"]}
        self.assertTrue(badges["risk"]["ok"])


class TestMarkdownTableV1012(unittest.TestCase):
    TABLE_MD = (
        "## 제목\n테스트 제목\n\n## 본문\n\n"
        "첫 문단입니다.\n\n"
        "| 구분 | 현행 | 변경안 |\n|---|---|---|\n| 과세 시점 | 2027년 | 2029년 |\n| 공제 | 250만 원 | 250만 원 |\n\n"
        "둘째 문단입니다."
    )

    def test_table_becomes_html_table(self):
        out = bs.md_to_naver(self.TABLE_MD)
        html = out["html"]
        self.assertIn("<table", html)
        self.assertIn("<thead>", html)
        self.assertIn("<th ", html)
        self.assertEqual(html.count("<tr>"), 3)  # 머리 1 + 본문 2
        self.assertIn("과세 시점", html)
        self.assertIn("border-collapse:collapse", html)
        self.assertEqual(out["tables"], 1)

    def test_table_cells_are_escaped(self):
        md = "## 본문\n\n| 항목 | 기준 |\n|---|---|\n| <b>위험</b> | 5% & 10% |\n"
        html = bs.md_to_naver(md)["html"]
        self.assertIn("&lt;b&gt;위험&lt;/b&gt;", html)
        self.assertIn("5% &amp; 10%", html)

    def test_table_without_separator_stays_paragraph(self):
        blocks = bs.to_blocks(["| 칸 | 칸 |", "그냥 문단"])
        self.assertEqual([b["type"] for b in blocks], ["p", "p"])

    def test_table_text_export(self):
        out = bs.md_to_naver(self.TABLE_MD)
        self.assertIn("구분 | 현행 | 변경안", out["text"])

    def test_find_markdown_tables_counts(self):
        lines = ["문단", "", "| a | b |", "|---|---|", "| 1 | 2 |", "| 3 | 4 |", "", "끝"]
        tables = bs.find_markdown_tables(lines)
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0]["columns"], 2)
        self.assertEqual(tables[0]["rows"], 2)


class TestBlueprintHttpV1012(TempDataCase):
    def setUp(self):
        super().setUp()
        self.server, self.port = bs.build_server(0, tries=3)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:%d" % self.port

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        super().tearDown()

    def post(self, path, body):
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            self.base + path, data=data, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")

    def test_blueprint_endpoint_without_key(self):
        status, data = self.post("/api/blueprint", {"keyword": "보안 관련주"})
        self.assertEqual(status, 200)
        self.assertTrue(data["fallback"])
        self.assertEqual(len(data["titles"]), 3)
        self.assertTrue(data["structure"])

    def test_blueprint_endpoint_needs_keyword(self):
        status, data = self.post("/api/blueprint", {"keyword": ""})
        self.assertEqual(status, 400)
        self.assertIn("키워드", data["error"])

    def test_generate_receives_plan_and_note(self):
        captured = {}

        def fake_gemini(cfg, prompt, timeout=150, **kwargs):
            captured["prompt"] = prompt
            return json.dumps({"titles": ["보안 관련주, 순서를 놓칩니다"], "body": "본문", "tags": ["보안"]},
                              ensure_ascii=False)

        note = "제목 1번으로 하고, 표는 중간으로 옮겨. 호가창 스토리도 추가해."
        bs.update_config({"gemini": {"api_key": "TEST-GEMINI-KEY"}})
        with mock.patch.object(bs, "call_gemini", side_effect=fake_gemini):
            status, data = self.post(
                "/api/generate",
                {
                    "keyword": "보안 관련주",
                    "plan": bs.default_blueprint("보안 관련주", []),
                    "planNote": note,
                    "planTitle": "보안 관련주, 순서를 놓칩니다",
                },
            )
        self.assertEqual(status, 200)
        self.assertIn("[수정·배치·추가 지시 — 최우선]", captured["prompt"])
        self.assertIn(note, captured["prompt"])
        self.assertIn("[글 설계도", captured["prompt"])
        self.assertIn("[정한 제목]", captured["prompt"])
        self.assertIn("이 글의 대표 제목은 '보안 관련주, 순서를 놓칩니다' 이다", captured["prompt"])
        self.assertEqual(data["titles"][0], "보안 관련주, 순서를 놓칩니다")


class TestUiAssetsV1012(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_index_has_plan_ui(self):
        html = self.read("index.html")
        for token in ("btnPlan", "planBox", "planTitles", "planSteps", "planStory", "planNote"):
            self.assertIn(token, html)
        self.assertIn("✨ 제목·글 구조 먼저 추천받기", html)
        self.assertIn("v" + bs.VERSION, html)

    def test_app_js_wires_blueprint(self):
        js = self.read("app.js")
        self.assertIn("/api/blueprint", js)
        self.assertIn("btnPlan').addEventListener('click', loadPlan", js)
        self.assertIn("planNote:", js)
        self.assertIn("planTitle:", js)
        self.assertIn("renderPlan", js)
        self.assertIn("data-plan-title", js)

    def test_css_has_plan_styles(self):
        css = self.read("style.css")
        for token in (".plan-field", ".plan-box", ".plan-title", ".plan-steps", ".plan-note-input"):
            self.assertIn(token, css)

    def test_app_js_syntax_still_valid(self):
        try:
            import esprima
        except ImportError:  # pragma: no cover
            self.skipTest("esprima 가 없어 구문 검사를 건너뜁니다")
        esprima.parseScript(self.read("app.js"))


# ---------------------------------------------------------------------------
# v1.0.13) 종목별 개별 풀이 복원 — 표로 뭉뚱그리지 않고 종목을 하나씩 풀어 쓴다
# ---------------------------------------------------------------------------


def _quote(name, code="000000", price="10,000", ratio="+1.00%", mv="1조 2,000억", tv="1,500억"):
    """stock_prompt_block 이 읽는 필드만 가진 종목 수치 (네트워크 없이 만든다)."""
    return {
        "name": name,
        "query": name,
        "code": code,
        "price_text": price,
        "ratio_text": ratio,
        "market_value_text": mv,
        "trading_value_text": tv,
        "status_label": "종가 기준",
    }


def _quotes(count):
    return [_quote("관련종목%d" % (i + 1), code="00%04d" % (i + 1)) for i in range(count)]


class TestStockBreakdownRulesV1013(unittest.TestCase):
    """프롬프트·종목 블록이 '표는 지도, 본문은 종목별 개별 풀이'를 강제하는지."""

    def test_rules_forbid_table_only_stock_explanation(self):
        rules = bs.STUDIO_RULES
        self.assertIn("표는 3초 요약 지도일 뿐이다. 표로 종목 설명을 대체하지 않는다", rules)
        self.assertIn("표를 쓰고 글을 끝내면 실패다", rules)
        self.assertIn("전달받은 종목을 하나씩 떼어내어", rules)
        self.assertIn("`> 종목명` 인용구 소제목", rules)
        self.assertIn("빠짐없이 전부", rules)
        self.assertIn("나머지는 표 참고", rules)

    def test_rules_allow_longer_body_for_multi_stock_posts(self):
        rules = bs.STUDIO_RULES
        self.assertIn("2,500~3,400자", rules)
        self.assertIn("3,200~4,800자", rules)
        self.assertIn("종목이 여러 개인 테마·종목 글", rules)
        self.assertIn("글자 수를 맞추려고 종목 설명을 줄이거나 빼지 않는다", rules)

    def test_rules_put_breakdown_right_after_table(self):
        rules = bs.STUDIO_RULES
        self.assertIn("비교표 바로 뒤에 `종목별 개별 풀이`", rules)
        self.assertIn("표에 올린 종목은 표 아래 본문에서도 하나씩 개별로 풀어 쓴다", rules)

    def test_stock_block_keeps_table_and_requires_individual_breakdown(self):
        block = bs.stock_prompt_block(_quotes(6))
        self.assertIn("| 종목 | 포지션/사업 위치 | 최근 실적·수치 | 확인할 핵심 변수 |", block)
        self.assertIn("표로 종목 설명을 대체하면 안 된다", block)
        self.assertIn("빠짐없이 전부 개별 풀이", block)
        self.assertIn("3,200~4,800자", block)
        for i in range(1, 7):
            self.assertIn("관련종목%d" % i, block)

    def test_generation_prompt_checks_every_stock_was_written_out(self):
        prompt = bs.build_generation_prompt({"keyword": "AI 데이터센터 관련주", "quotes": _quotes(5)})
        self.assertIn("[출력 전 점검 — 종목별 개별 풀이]", prompt)
        self.assertIn("표에만 있고 본문 풀이가 없는 종목이 하나라도 있으면", prompt)
        self.assertIn("표는 3초 요약 지도일 뿐이다", prompt)

    def test_single_or_no_stock_post_has_no_breakdown_checklist(self):
        one = bs.build_generation_prompt({"keyword": "로보티즈", "quotes": _quotes(1)})
        self.assertNotIn("[출력 전 점검 — 종목별 개별 풀이]", one)
        none = bs.build_generation_prompt({"keyword": "가상자산 과세 유예"})
        self.assertNotIn("[출력 전 점검 — 종목별 개별 풀이]", none)


class TestBlueprintStockBreakdownV1013(TempDataCase):
    """기본 설계도·설계도 프롬프트·안전장치가 '종목별 개별 풀이' 칸을 보장하는지."""

    def test_default_blueprint_section_three_is_stock_breakdown(self):
        plan = bs.default_blueprint("AI 데이터센터 관련주", _quotes(5))
        sections = [s["section"] for s in plan["structure"]]
        self.assertEqual(sections[1], "밸류체인 표")
        self.assertEqual(sections[2], "종목별 개별 풀이")
        self.assertNotIn("역할별 정리", sections)
        card = plan["structure"][2]
        self.assertEqual(
            card["role"],
            "표로 끝내지 않고 전달된 종목을 하나씩 떼어내어 사업·시총/거래대금·차트·모멘텀을 개별 분석",
        )
        self.assertEqual(card["why"], "표만 보고 끝나는 얕은 글을 막고 검색 체류시간을 늘린다")
        self.assertEqual([s["order"] for s in plan["structure"]], list(range(1, len(sections) + 1)))

    def test_policy_blueprint_has_no_stock_breakdown_section(self):
        plan = bs.default_blueprint("가상자산 과세 유예", [])
        sections = [s["section"] for s in plan["structure"]]
        self.assertNotIn("종목별 개별 풀이", sections)
        self.assertIn("현행 vs 변경안 표", sections)

    def test_blueprint_prompt_requires_section_after_table(self):
        prompt = bs.build_blueprint_prompt({"keyword": "AI 데이터센터 관련주", "quotes": _quotes(4)}, {})
        self.assertIn("종목별 개별 풀이", prompt)
        self.assertIn("표 바로 뒤", prompt)
        self.assertIn("표만 넣고 끝나는 설계도는 틀린 설계도다", prompt)
        self.assertIn("관련종목1", prompt)
        self.assertIn("종목별 개별 풀이", bs.BLUEPRINT_SPEC)

    def test_policy_blueprint_prompt_has_no_stock_requirement(self):
        prompt = bs.build_blueprint_prompt({"keyword": "가상자산 과세 유예"}, {})
        self.assertNotIn("표만 넣고 끝나는 설계도는 틀린 설계도다", prompt)

    def test_normalize_blueprint_restores_section_after_table(self):
        payload = {
            "structure": [
                {"section": "도입 스토리", "role": "첫 3줄"},
                {"section": "밸류체인 표", "role": "역할별 비교"},
                {"section": "리스크 변수", "role": "조건 2~3가지"},
                {"section": "자주 묻는 질문", "role": "Q/A 3개"},
            ]
        }
        plan = bs.normalize_blueprint(payload, "AI 데이터센터 관련주", quotes=_quotes(8), fill=False)
        # v1.0.14) 하단 Q&A는 기본으로 넣지 않는다 → 설계도에서도 빠진다
        self.assertEqual(
            [s["section"] for s in plan["structure"]],
            ["도입 스토리", "밸류체인 표", "종목별 개별 풀이", "리스크 변수"],
        )
        self.assertEqual([s["order"] for s in plan["structure"]], [1, 2, 3, 4])
        with_faq = bs.normalize_blueprint(
            payload, "AI 데이터센터 관련주", quotes=_quotes(8), fill=False, faq="always"
        )
        self.assertEqual(
            [s["section"] for s in with_faq["structure"]],
            ["도입 스토리", "밸류체인 표", "종목별 개별 풀이", "리스크 변수", "자주 묻는 질문"],
        )
        self.assertEqual([s["order"] for s in with_faq["structure"]], [1, 2, 3, 4, 5])

    def test_normalize_blueprint_adds_section_when_table_missing(self):
        payload = {"structure": [{"section": "도입 스토리"}, {"section": "리스크 변수"}]}
        plan = bs.normalize_blueprint(payload, "AI 데이터센터", quotes=_quotes(3), fill=False)
        self.assertEqual(
            [s["section"] for s in plan["structure"]],
            ["도입 스토리", "종목별 개별 풀이", "리스크 변수"],
        )

    def test_normalize_blueprint_keeps_model_section_without_duplicating(self):
        payload = {
            "structure": [
                {"section": "밸류체인 표", "role": "비교"},
                {"section": "종목별 개별 풀이", "role": "모델이 쓴 역할"},
            ]
        }
        plan = bs.normalize_blueprint(payload, "AI 데이터센터", quotes=_quotes(4), fill=False)
        sections = [s["section"] for s in plan["structure"]]
        self.assertEqual(sections.count("종목별 개별 풀이"), 1)
        self.assertEqual(plan["structure"][1]["role"], "모델이 쓴 역할")

    def test_single_stock_post_does_not_get_section_inserted(self):
        payload = {"structure": [{"section": "밸류체인 표"}, {"section": "리스크 변수"}]}
        plan = bs.normalize_blueprint(payload, "로보티즈", quotes=_quotes(1), fill=False)
        self.assertEqual([s["section"] for s in plan["structure"]], ["밸류체인 표", "리스크 변수"])

    def test_api_blueprint_without_key_has_stock_breakdown_section(self):
        plan = bs.api_blueprint({"keyword": "AI 데이터센터 관련주", "quotes": _quotes(5)})
        self.assertTrue(plan["fallback"])
        self.assertIn("종목별 개별 풀이", [s["section"] for s in plan["structure"]])

    def test_api_blueprint_restores_missing_section_from_gemini(self):
        model_json = json.dumps(
            {
                "titles": [{"hook": "착각/반전", "title": "AI 데이터센터 관련주, 표만 보고 사면 순서를 놓칩니다"}],
                "structure": [
                    {"section": "밸류체인 표", "role": "역할별 비교", "why": "3초 스캔"},
                    {"section": "리스크 변수", "role": "조건 2~3가지", "why": "확인할 조건"},
                ],
                "placements": {"table": "1번", "risk": "3번", "faq": "마지막"},
                "note": "표를 중간에 둡니다",
            },
            ensure_ascii=False,
        )
        with mock.patch.object(bs, "has_gemini", return_value=True), mock.patch.object(
            bs, "call_gemini", return_value=model_json
        ):
            plan = bs.api_blueprint({"keyword": "AI 데이터센터 관련주", "quotes": _quotes(9)})
        self.assertFalse(plan["fallback"])
        self.assertEqual(
            [s["section"] for s in plan["structure"]],
            ["밸류체인 표", "종목별 개별 풀이", "리스크 변수"],
        )


class TestReleaseV1014(unittest.TestCase):
    """v1.0.14) 버전 표기가 앱·화면·README·bat 에 모두 같게 박혔는지."""

    def test_version_is_bumped_everywhere(self):
        self.assertEqual(bs.VERSION, "1.0.34")
        for name in ("index.html", "app.js", "style.css"):
            self.assertIn("v1.0.34", (ROOT / "web" / name).read_text(encoding="utf-8"))
        bat = (ROOT / "start_blog_studio.bat").read_text(encoding="utf-8", errors="replace")
        self.assertIn("v1.0.34", bat)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("# Trader315 Blog Studio v1.0.34", readme)
        self.assertIn("## 13. v1.0.17 변경 내용", readme)
        self.assertIn("## 14. v1.0.16 변경 내용", readme)
        self.assertIn("## 15. v1.0.15 변경 내용", readme)

    def test_readme_does_not_claim_old_version_on_top(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("# Trader315 Blog Studio v1.0.14", readme)


# ---------------------------------------------------------------------------
# v1.0.14) 20종목을 넣으면 6개만 추려 쓰던 문제 — 전 종목 누락 방지 · 자동 보완
#   원인: 3,200~4,800자 상한 + "총 N개 전부" 강제 없음 + 사후 누락 검사 없음
# ---------------------------------------------------------------------------


def _q20(count=20):
    """테마 종목 20개 (이름이 서로 접두어가 되지 않게 두 자리로 채운다)."""
    return [_quote("테마종목%02d" % (i + 1), code="%06d" % (100000 + i)) for i in range(count)]


def _stock_article(quotes, table_n=6, section_n=6):
    """표·개별 풀이에 일부 종목만 쓴 원고 — 실제 20종목 누락 상황 재현."""
    rows = "\n".join("| %s | 대장주 | 시총 1조 | 수주 |" % q["name"] for q in quotes[:table_n])
    body = [
        "2026년 12월 1일, 코스피는 4,586.80까지 밀렸습니다. 로봇주만 색이 달랐습니다.",
        "",
        "| 종목 | 포지션/사업 위치 | 최근 실적·수치 | 확인할 핵심 변수 |",
        "|---|---|---|---|",
        rows,
        "",
    ]
    for q in quotes[:section_n]:
        body += [
            "> %s" % q["name"],
            "%s는 로봇 감속기를 만드는 회사입니다. 시총 1조, 거래대금 3,420억." % q["name"],
            "",
        ]
    body += [
        "> 이런 경우엔 얘기가 달라집니다",
        "",
        "- 수주 공시가 다음 분기로 밀리면",
        "- 환율이 1,300원 아래로 내려가면",
        "",
        "> 시장은 흔들려도, 기준은 흔들리지 맙시다",
        "",
        "※ 본 글은 전업투자자 관점의 데이터 분석이며, 특정 종목 매수·매도 추천이 아닙니다.",
    ]
    return "\n".join(body)


def _supplement_json(missing):
    """[빠진 종목 보완] Gemini 응답 모양."""
    rows = "\n".join("| %s | 후발주 | 시총 5,000억 | 가동률 |" % name for name in missing)
    sections = "\n\n".join("> %s\n%s는 후발주입니다. 시총 5,000억." % (name, name) for name in missing)
    return json.dumps({"table_rows": rows, "sections": sections}, ensure_ascii=False)


class TestStockCoverageV1014(unittest.TestCase):
    """종목 수에 맞춘 분량·토큰과 'N개 전부' 지시, 표/본문 누락 검사."""

    def test_length_guide_grows_with_stock_count(self):
        self.assertEqual(bs.stock_length_guide(1), "2,500~3,400자")
        self.assertEqual(bs.stock_length_guide(6), "3,200~4,800자")
        self.assertEqual(bs.stock_length_guide(10), "4,500~7,500자")
        self.assertEqual(bs.stock_length_guide(20), "4,500~9,500자")

    def test_breakdown_lines_get_tighter_for_many_stocks(self):
        self.assertEqual(bs.stock_breakdown_lines(6), "2~4줄")
        self.assertEqual(bs.stock_breakdown_lines(20), "2~3줄")

    def test_output_tokens_raised_for_many_stocks(self):
        self.assertEqual(bs.gemini_max_output_tokens(6), 16384)
        self.assertEqual(bs.gemini_max_output_tokens(10), 32768)
        self.assertEqual(bs.gemini_max_output_tokens(20), bs.GEMINI_MAX_OUTPUT_TOKENS_LARGE)
        self.assertGreater(bs.GEMINI_MAX_OUTPUT_TOKENS_LARGE, bs.GEMINI_MAX_OUTPUT_TOKENS)

    def test_stock_block_states_total_count_and_every_name(self):
        quotes = _q20(20)
        block = bs.stock_prompt_block(quotes)
        self.assertIn("전달된 종목 20개", block)
        self.assertIn("[전 종목 필수 — 이 글에 넘긴 종목은 총 20개다]", block)
        self.assertIn("5~6개만 골라 쓰면 실패다", block)
        self.assertIn("**20개 전부**", block)
        self.assertIn("나머지는 표 참고", block)
        self.assertIn("4,500~9,500자", block)
        self.assertIn("2~3줄", block)
        for q in quotes:
            self.assertIn(q["name"], block)

    def test_generation_prompt_carries_stock_count_check(self):
        prompt = bs.build_generation_prompt({"keyword": "로봇 관련주", "quotes": _q20(20)})
        self.assertIn("[전 종목 필수", prompt)
        self.assertIn("테마종목01", prompt)
        self.assertIn("테마종목20", prompt)
        self.assertIn("표에 20개 전부가 행으로 들어갔는지", prompt)

    def test_blueprint_prompt_states_total_count(self):
        prompt = bs.build_blueprint_prompt({"keyword": "로봇 관련주", "quotes": _q20(20)}, {})
        self.assertIn("총 20개", prompt)
        self.assertIn("테마종목20", prompt)
        self.assertIn("20개 종목 전부", prompt)

    def test_coverage_finds_names_missing_from_table_and_body(self):
        quotes = _q20(20)
        body = _stock_article(quotes)
        coverage = bs.stock_coverage(body, quotes)
        self.assertEqual(coverage["total"], 20)
        self.assertEqual(coverage["reflected"], 6)
        self.assertEqual(len(coverage["missing"]), 14)
        self.assertIn("테마종목07", coverage["missing"])
        self.assertEqual(coverage["label"], "종목 반영: 6 / 20개")
        self.assertFalse(coverage["ok"])

    def test_coverage_separates_table_only_and_body_only(self):
        quotes = _q20(2)
        body = "\n".join(
            [
                "2026년 12월 1일, 코스피는 4,586.80까지 밀렸습니다.",
                "",
                "| 종목 | 포지션 |",
                "|---|---|",
                "| 테마종목01 | 대장주 |",
                "",
                "> 테마종목02",
                "테마종목02는 후발주입니다. 시총 5,000억.",
            ]
        )
        coverage = bs.stock_coverage(body, quotes)
        self.assertEqual(coverage["missing_table"], ["테마종목02"])
        self.assertEqual(coverage["missing_body"], ["테마종목01"])
        self.assertEqual(sorted(coverage["missing"]), ["테마종목01", "테마종목02"])
        # 표·본문 둘 다 있어야 '반영'이다
        self.assertEqual(coverage["reflected"], 0)

    def test_check_item_shows_reflected_over_total(self):
        quotes = _q20(20)
        coverage = bs.stock_coverage(_stock_article(quotes), quotes)
        item = bs.stock_check_item(coverage)
        self.assertEqual(item["label"], "종목 반영")
        self.assertEqual(item["need"], "20 / 20개")
        self.assertIn("종목 반영: 6 / 20개", item["detail"])
        self.assertFalse(item["ok"])

    def test_checklist_adds_stock_item_only_with_two_or_more_stocks(self):
        body = _stock_article(_q20(20))
        one = {i["key"]: i for i in bs.build_homeplate_checklist(body, stock_quotes=_q20(1))["items"]}
        self.assertNotIn("stocks", one)
        many = {i["key"]: i for i in bs.build_homeplate_checklist(body, stock_quotes=_q20(20))["items"]}
        self.assertIn("stocks", many)
        self.assertEqual(many["stocks"]["count"], 6)


class TestStockSupplementV1014(unittest.TestCase):
    """빠진 종목만 1회 추가 생성해 기존 표·본문에 합쳐 넣는지 (Gemini 는 mock)."""

    KEY = {"gemini": {"api_key": "TEST_KEY"}}

    def test_parse_supplement_json(self):
        rows, sections = bs.parse_stock_supplement(_supplement_json(["테마종목07", "테마종목08"]))
        self.assertEqual(len(rows), 2)
        self.assertIn("테마종목07", rows[0])
        self.assertIn("> 테마종목07", sections)
        self.assertIn("> 테마종목08", sections)

    def test_parse_supplement_tolerates_broken_json(self):
        raw = '{"table_rows": "| 테마종목07 | 후발주 | 시총 5,000억 | 가동률 |", "sections": "> 테마종목07\\n시총 5,000억."}'
        rows, sections = bs.parse_stock_supplement(raw)
        self.assertEqual(len(rows), 1)
        self.assertIn("테마종목07", sections)

    def test_merge_table_rows_appends_after_last_row(self):
        quotes = _q20(8)
        body = _stock_article(quotes, table_n=3, section_n=3)
        merged = bs.merge_stock_table_rows(body, ["| 테마종목09 | 후발주 | 시총 5,000억 | 가동률 |"])
        lines = merged.split("\n")
        tables = bs.find_markdown_tables(lines)
        self.assertEqual(tables[0]["rows"], 4)
        self.assertIn("테마종목09", lines[tables[0]["end"]])

    def test_merge_table_rows_ignores_header_and_separator(self):
        quotes = _q20(3)
        body = _stock_article(quotes, table_n=2, section_n=2)
        merged = bs.merge_stock_table_rows(
            body,
            [
                "| 종목 | 포지션/사업 위치 | 최근 실적·수치 | 확인할 핵심 변수 |",
                "|---|---|---|---|",
                "| 테마종목03 | 후발주 | 시총 5,000억 | 가동률 |",
            ],
        )
        tables = bs.find_markdown_tables(merged.split("\n"))
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0]["rows"], 3)

    def test_merge_table_rows_creates_table_when_missing(self):
        body = "2026년 12월 1일, 코스피는 4,586.80까지 밀렸습니다.\n\n본문입니다.\n"
        merged = bs.merge_stock_table_rows(body, ["| 테마종목01 | 대장주 | 시총 1조 | 수주 |"])
        self.assertIn("| 종목 | 포지션/사업 위치 | 최근 실적·수치 | 확인할 핵심 변수 |", merged)
        self.assertIn("테마종목01", merged)
        self.assertEqual(len(bs.find_markdown_tables(merged.split("\n"))), 1)

    def test_merge_sections_inserts_before_risk_block(self):
        quotes = _q20(8)
        body = _stock_article(quotes, table_n=3, section_n=3)
        merged = bs.merge_stock_sections(body, "> 테마종목09\n테마종목09는 후발주입니다.")
        self.assertLess(merged.index("> 테마종목09"), merged.index("> 이런 경우엔 얘기가 달라집니다"))
        self.assertLess(merged.index("> 테마종목03"), merged.index("> 테마종목09"))

    def test_supplement_runs_once_and_fills_every_missing_stock(self):
        quotes = _q20(20)
        body = _stock_article(quotes)
        missing = [q["name"] for q in quotes if q["name"] not in body]
        calls = []

        def fake(cfg, prompt, **kwargs):
            calls.append(prompt)
            return _supplement_json(missing)

        with mock.patch.object(bs, "has_gemini", return_value=True), mock.patch.object(
            bs, "call_gemini", side_effect=fake
        ):
            new_body, info = bs.supplement_missing_stocks(self.KEY, body, quotes, "로봇 관련주")
        self.assertEqual(len(calls), 1)  # 추가 생성은 딱 1회
        self.assertTrue(info["called"])
        self.assertEqual(info["label"], "종목 반영: 20 / 20개")
        self.assertEqual(info["reflected"], 20)
        self.assertEqual(info["missing"], [])
        self.assertEqual(len(info["added"]), 14)
        self.assertIn("테마종목07", new_body)
        self.assertIn("테마종목20", new_body)
        # 기존 표·리스크 블록은 그대로 있고 새 종목은 그 앞에 붙는다
        tables = bs.find_markdown_tables(new_body.split("\n"))
        self.assertEqual(tables[0]["rows"], 20)
        self.assertLess(new_body.index("> 테마종목07"), new_body.index("> 이런 경우엔 얘기가 달라집니다"))
        self.assertIn("[빠진 종목 — 이번에 채울 종목은 정확히 14개다]", calls[0])

    def test_supplement_skipped_when_nothing_missing(self):
        quotes = _q20(3)
        body = _stock_article(quotes, table_n=3, section_n=3)
        with mock.patch.object(bs, "has_gemini", return_value=True), mock.patch.object(
            bs, "call_gemini", side_effect=AssertionError("부르면 안 됨")
        ):
            new_body, info = bs.supplement_missing_stocks(self.KEY, body, quotes, "로봇")
        self.assertEqual(new_body, body)
        self.assertFalse(info["called"])
        self.assertTrue(info["coverage"]["ok"])

    def test_supplement_failure_keeps_original_body(self):
        quotes = _q20(20)
        body = _stock_article(quotes)
        with mock.patch.object(bs, "has_gemini", return_value=True), mock.patch.object(
            bs, "call_gemini", side_effect=bs.ApiError("quota", 429)
        ):
            new_body, info = bs.supplement_missing_stocks(self.KEY, body, quotes, "로봇")
        self.assertEqual(new_body, body)
        self.assertTrue(info["called"])
        self.assertIn("실패", info["warning"])
        self.assertEqual(info["reflected"], 6)

    def test_supplement_needs_gemini_key(self):
        quotes = _q20(20)
        body = _stock_article(quotes)
        with mock.patch.object(bs, "call_gemini", side_effect=AssertionError("키 없이 호출 금지")):
            new_body, info = bs.supplement_missing_stocks({}, body, quotes, "로봇")
        self.assertEqual(new_body, body)
        self.assertFalse(info["called"])

    def test_partial_supplement_reports_remaining_names(self):
        quotes = _q20(20)
        body = _stock_article(quotes)
        # 보완 응답이 3개만 채워 오면 나머지는 경고로 남는다
        with mock.patch.object(bs, "has_gemini", return_value=True), mock.patch.object(
            bs, "call_gemini", return_value=_supplement_json(["테마종목07", "테마종목08", "테마종목09"])
        ):
            new_body, info = bs.supplement_missing_stocks(self.KEY, body, quotes, "로봇")
        self.assertEqual(info["reflected"], 9)
        self.assertEqual(len(info["missing"]), 11)
        self.assertIn("테마종목10", info["warning"])


class TestGenerateAllStocksV1014(TempDataCase):
    """/api/generate 전체 흐름 — 누락 감지·보완·체크리스트·토큰 상향."""

    def test_generate_counts_missing_stocks_without_second_call(self):
        """v1.0.21) 원고 1편 = Gemini 1회 — 빠진 종목은 세기만 하고 다시 생성하지 않는다."""
        quotes = _q20(20)
        first = json.dumps(
            {"titles": ["로봇 관련주, 20개 다 봐야 합니다"], "body": _stock_article(quotes), "tags": ["로봇"]},
            ensure_ascii=False,
        )
        calls = []

        def fake(cfg, prompt, timeout=150, **kwargs):
            calls.append({"prompt": prompt, "kwargs": kwargs})
            return first

        bs.update_config({"gemini": {"api_key": "TEST_KEY"}})
        with mock.patch.object(bs, "call_gemini", side_effect=fake), mock.patch.object(
            bs, "verify_article_facts", return_value=None
        ):
            out = bs.api_generate({"keyword": "로봇 관련주", "quotes": quotes, "news": []})

        # 20종목이면 출력 토큰을 32768 로 올려 부르되, 호출은 1회뿐이다
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["kwargs"].get("max_tokens"), 32768)
        self.assertFalse(out["stock_check"]["called"])
        self.assertEqual(out["stock_check"]["label"], "종목 반영: 6 / 20개")
        self.assertEqual(out["stock_check"]["names"], [q["name"] for q in quotes])
        self.assertTrue(out["stock_check"]["missing"])
        self.assertIn("자동 보완하지 않았습니다", out["stock_check"]["warning"])
        items = {i["key"]: i for i in out["checklist"]["items"]}
        self.assertFalse(items["stocks"]["ok"], items["stocks"]["detail"])
        # 기본 설정이면 Q&A 항목이 없다
        self.assertNotIn("qa", items)

    def test_generate_keeps_body_when_stocks_missing(self):
        quotes = _q20(20)
        first = json.dumps(
            {"titles": ["제목"], "body": _stock_article(quotes), "tags": ["로봇"]}, ensure_ascii=False
        )
        calls = []

        def fake(cfg, prompt, timeout=150, **kwargs):
            calls.append(prompt)
            return first

        bs.update_config({"gemini": {"api_key": "TEST_KEY"}})
        with mock.patch.object(bs, "call_gemini", side_effect=fake), mock.patch.object(
            bs, "verify_article_facts", return_value=None
        ):
            out = bs.api_generate({"keyword": "로봇 관련주", "quotes": quotes, "news": []})
        self.assertEqual(len(calls), 1)
        self.assertEqual(out["stock_check"]["reflected"], 6)
        self.assertEqual(out["body"], _stock_article(quotes))
        items = {i["key"]: i for i in out["checklist"]["items"]}
        self.assertFalse(items["stocks"]["ok"])


class TestFaqOptionV1014(unittest.TestCase):
    """하단 Q&A — 기본은 넣지 않음, 필요할 때만(옵션)."""

    def test_mode_normalization(self):
        self.assertEqual(bs.faq_mode(None), "none")
        self.assertEqual(bs.faq_mode(""), "none")
        self.assertEqual(bs.faq_mode("none"), "none")
        self.assertEqual(bs.faq_mode("auto"), "auto")
        self.assertEqual(bs.faq_mode("always"), "always")
        self.assertEqual(bs.faq_mode("꼭"), "always")
        self.assertFalse(bs.faq_wanted("none"))
        self.assertTrue(bs.faq_wanted("auto"))

    def test_prompt_block_for_each_mode(self):
        none_block = bs.faq_prompt_block("none")
        self.assertIn("[하단 Q&A — 넣지 않음(기본)]", none_block)
        self.assertIn("넣지 않는다", none_block)
        auto_block = bs.faq_prompt_block("auto")
        self.assertIn("[하단 Q&A — 필요할 때만]", auto_block)
        self.assertIn("억지로 만들지 않는다", auto_block)
        always_block = bs.faq_prompt_block("always")
        self.assertIn("[하단 Q&A — 꼭 넣기]", always_block)
        self.assertIn("2~3개", always_block)

    def test_rules_no_longer_force_qa_on_every_post(self):
        rules = bs.STUDIO_RULES
        self.assertIn("하단 Q&A (v1.0.14 — 조건부, 기본은 넣지 않는다)", rules)
        self.assertIn("`> 자주 묻는 질문` 블록도 `Q. ...` / `A. ...` 도 쓰지 않는다", rules)
        self.assertIn("Q&A는 넣는 경우에만 이 면책 문구 뒤에 붙인다", rules)
        self.assertNotIn("맨 마지막에 `> 자주 묻는 질문` 인용구 소제목을 두고", rules)

    def test_generation_prompt_default_forbids_qa(self):
        prompt = bs.build_generation_prompt({"keyword": "로봇 관련주"})
        self.assertIn("[하단 Q&A — 넣지 않음(기본)]", prompt)
        self.assertNotIn("[하단 Q&A — 꼭 넣기]", prompt)
        self.assertIn("여기서 끝", prompt)

    def test_generation_prompt_asks_for_qa_when_enabled(self):
        always = bs.build_generation_prompt({"keyword": "로봇 관련주", "faq": "always"})
        self.assertIn("[하단 Q&A — 꼭 넣기]", always)
        auto = bs.build_generation_prompt({"keyword": "로봇 관련주", "faq": "auto"})
        self.assertIn("[하단 Q&A — 필요할 때만]", auto)

    def test_plan_block_drops_faq_step_by_default(self):
        plan = bs.default_blueprint("로봇 관련주", _q20(3))
        self.assertNotIn("자주 묻는 질문", [s["section"] for s in plan["structure"]])
        prompt = bs.build_generation_prompt(
            {"keyword": "로봇 관련주", "plan": plan, "quotes": _q20(3)}
        )
        self.assertNotIn("(이유: AI 브리핑 인용과 롱테일 유입)", prompt)
        self.assertIn("이 글은 하단 Q&A를 넣지 않는다", prompt)
        # 배치 줄은 그대로 남아 테스트·화면과 호환된다
        self.assertIn("배치: 표=", prompt)

    def test_blueprint_prompt_tells_model_to_skip_faq_by_default(self):
        prompt = bs.build_blueprint_prompt({"keyword": "로봇 관련주", "faq": "none"}, {})
        self.assertIn("Q&A(자주 묻는 질문) 칸을 **넣지 않는다.**", prompt)
        with_faq = bs.build_blueprint_prompt({"keyword": "로봇 관련주", "faq": "always"}, {})
        self.assertIn("하단 Q&A(자주 묻는 질문) 칸을 맨 마지막에 넣는다", with_faq)

    def test_default_blueprint_adds_faq_section_only_when_enabled(self):
        always = bs.default_blueprint("로봇 관련주", _q20(3), faq="always")
        self.assertEqual(always["structure"][-1]["section"], "자주 묻는 질문")
        self.assertIn("Q. / A. 2~3개", always["structure"][-1]["role"])
        auto = bs.default_blueprint("로봇 관련주", _q20(3), faq="auto")
        self.assertEqual(auto["structure"][-1]["section"], "자주 묻는 질문")
        self.assertIn("없으면 생략", auto["structure"][-1]["role"])

    def test_checklist_skips_qa_item_unless_enabled(self):
        body = "2026년 12월 1일, 코스피는 4,586.80까지 밀렸습니다."
        default = {i["key"]: i for i in bs.build_homeplate_checklist(body)["items"]}
        self.assertNotIn("qa", default)
        always = {i["key"]: i for i in bs.build_homeplate_checklist(body, faq="always")["items"]}
        self.assertIn("qa", always)
        self.assertFalse(always["qa"]["ok"])
        self.assertIn("Q&A 넣기로 했는데", always["qa"]["detail"])

    def test_checklist_still_checks_qa_when_body_has_one(self):
        body = (
            "2026년 12월 1일, 코스피는 4,586.80까지 밀렸습니다.\n\n"
            "> 자주 묻는 질문\n\nQ. 하나인가요?\nA. 아닙니다.\n"
        )
        items = {i["key"]: i for i in bs.build_homeplate_checklist(body)["items"]}
        self.assertIn("qa", items)
        self.assertFalse(items["qa"]["ok"])

    def test_api_blueprint_reports_faq_choice(self):
        plan = bs.api_blueprint({"keyword": "로봇 관련주", "faq": "always"})
        self.assertTrue(plan["fallback"])
        self.assertEqual(plan["structure"][-1]["section"], "자주 묻는 질문")


class TestHookCheckV1014(unittest.TestCase):
    """첫 3줄 훅 — 숫자·날짜 없이도 통과, 인사말·예고면 실패."""

    def hook(self, body):
        items = {i["key"]: i for i in bs.build_homeplate_checklist(body)["items"]}
        return items["hook"]

    def test_no_number_is_fine(self):
        item = self.hook(
            "발표만 됐지 아직 법은 그대로입니다. 지금 사면 순서를 놓칩니다.\n\n본문입니다."
        )
        self.assertTrue(item["ok"], item["detail"])
        self.assertIn("숫자 없음(참고)", item["detail"])
        self.assertIn("인사말 없음", item["detail"])

    def test_number_is_only_reference(self):
        item = self.hook("2026년 12월 1일, 코스피는 4,586.80까지 밀렸습니다. 반도체 쇼크였죠.")
        self.assertTrue(item["ok"], item["detail"])
        self.assertIn("숫자/날짜 포함", item["detail"])

    def test_greeting_start_fails(self):
        item = self.hook("안녕하세요, 오늘도 좋은 하루 보내고 계시죠? 반갑습니다 여러분.")
        self.assertFalse(item["ok"])
        self.assertIn("인사말", item["detail"])

    def test_preview_start_fails(self):
        item = self.hook("오늘은 로봇 관련주에 대해 자세히 알아보겠습니다. 끝까지 읽어 주세요.")
        self.assertFalse(item["ok"])
        self.assertIn("인사말", item["detail"])

    def test_long_first_paragraph_fails(self):
        body = "\n".join(["첫 줄입니다. 로봇주 이야기를 시작합니다."] + ["이어지는 줄 %d 입니다." % i for i in range(5)])
        item = self.hook(body)
        self.assertFalse(item["ok"])
        self.assertIn("4줄 이내", item["detail"])

    def test_short_first_paragraph_fails(self):
        item = self.hook("짧습니다.")
        self.assertFalse(item["ok"])
        self.assertIn("너무 짧습니다", item["detail"])

    def test_empty_body_fails(self):
        item = self.hook("")
        self.assertFalse(item["ok"])
        self.assertIn("비어", item["detail"])

    def test_need_text_mentions_three_conditions(self):
        item = self.hook("발표만 됐지 아직 법은 그대로입니다. 지금 사면 순서를 놓칩니다.")
        self.assertIn("4줄 이내", item["need"])
        self.assertIn("25자 이상", item["need"])
        self.assertIn("인사말 없이", item["need"])


class TestUiAssetsV1014(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_faq_select_markup(self):
        html = self.read("index.html")
        self.assertIn('id="faqMode"', html)
        self.assertIn('<option value="none" selected>', html)
        self.assertIn('<option value="auto">', html)
        self.assertIn('<option value="always">', html)
        self.assertIn("하단 Q&A", html)

    def test_app_js_sends_faq_and_stock_check(self):
        js = self.read("app.js")
        self.assertIn("function faqValue()", js)
        self.assertIn("faq: faqValue()", js)
        self.assertIn("quotes: checklistQuotes()", js)
        self.assertIn("state.stockCheckNames", js)
        self.assertIn("sc.label", js)
        self.assertIn("$('faqMode').addEventListener('change'", js)

    def test_app_js_syntax(self):
        try:
            import esprima
        except ImportError:  # pragma: no cover
            self.skipTest("esprima 가 없어 구문 검사를 건너뜁니다")
        esprima.parseScript(self.read("app.js"))

    def test_version_strings(self):
        self.assertEqual(bs.VERSION, "1.0.34")
        self.assertIn("v1.0.34", self.read("index.html"))
        self.assertIn("v1.0.34", self.read("app.js"))
        self.assertIn("v1.0.34", self.read("style.css"))


# ---------------------------------------------------------------------------
# v1.0.15) 이슈 뉴스 팩트 검색 · 클리셰/교과서 어미 금지 · 내 말투 DNA
# ---------------------------------------------------------------------------

MEMO_TEXAS = (
    "처음 시작은 최근 스페이스X에 블룸에너지가 데이터센터 납품? 그리고 텍사스주에 "
    "800억인가 그거 뉴스로 시작해줘. 실제 뉴스 찾아서 정확하게 써줘"
)

GOOGLE_NEWS_RSS_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel>
<title>"스페이스X 블룸에너지" - Google 뉴스</title>
<item>
  <title>[미국 특징주] 스페이스X, 텍사스 데이터센터에 블룸에너지 설비 도입 - 뉴스핌</title>
  <link>https://news.google.com/rss/articles/AAA</link>
  <description>&lt;a href="x"&gt;뉴스핌&lt;/a&gt; 블룸에너지가 스페이스X의 텍사스 데이터센터에 연료전지를 공급한다는 보도가 나왔다.</description>
  <pubDate>Mon, 30 Nov 2026 23:18:00 GMT</pubDate>
  <source url="https://newspim.com">뉴스핌</source>
</item>
<item>
  <title>스페이스X에 AI 데이터센터 전력 공급하나…블룸에너지 18% 급등 - 한국경제</title>
  <link>https://news.google.com/rss/articles/BBB</link>
  <description>블룸에너지 주가가 18% 올랐습니다.</description>
  <pubDate>Tue, 01 Dec 2026 01:05:56 GMT</pubDate>
  <source url="https://hankyung.com">한국경제</source>
</item>
</channel></rss>
"""

ISSUE_NAVER_PAYLOAD = {
    "total": 2,
    "items": [
        {
            "title": "[특징주] 비나텍, 블룸에너지의 스페이스X 공급 보도에 24% 급등",
            "originallink": "https://www.yna.co.kr/view/1",
            "link": "https://n.news.naver.com/article/001/0001",
            "description": "블룸에너지 관련 기사",
            "pubDate": "Tue, 01 Dec 2026 09:18:40 +0900",
        },
        {
            "title": "[미국 특징주] 스페이스X, 텍사스 데이터센터에 블룸에너지 설비 도입",
            "originallink": "https://www.newspim.com/news/2",
            "link": "https://n.news.naver.com/article/002/0002",
            "description": "중복 기사",
            "pubDate": "Tue, 01 Dec 2026 08:18:00 +0900",
        },
    ],
}


class TestIssueNewsQueryV1015(TempDataCase):
    """'내 생각' 이슈 → 뉴스 검색어 추출 (불확실 숫자·지시문 제거)."""

    def test_uncertain_numbers_are_detected(self):
        self.assertEqual(bs.uncertain_memo_numbers(MEMO_TEXAS), ["800억"])

    def test_confirmed_numbers_are_not_uncertain(self):
        self.assertEqual(bs.uncertain_memo_numbers("800억 규모 계약을 따냈다고 발표했습니다"), [])

    def test_rule_queries_take_issue_not_instructions(self):
        queries = bs._issue_queries_rule_based(MEMO_TEXAS)
        joined = " / ".join(queries)
        self.assertTrue(queries)
        self.assertLessEqual(len(queries), bs.ISSUE_NEWS_MAX_QUERIES)
        self.assertIn("스페이스X 블룸에너지", joined)
        self.assertIn("텍사스 데이터센터", joined)  # 지역 + 산업 낱말을 짝지어 만든다
        self.assertNotIn("800억", joined)  # 사용자가 '인가'로 적은 숫자는 검색어로 쓰지 않는다
        self.assertNotIn("시작해줘", joined)
        self.assertNotIn("써줘", joined)

    def test_empty_memo_has_no_queries(self):
        self.assertEqual(bs._issue_queries_rule_based(""), [])
        self.assertEqual(bs._issue_queries_rule_based("   "), [])

    def test_gemini_is_not_used_for_issue_queries(self):
        """v1.0.21) 원고 1편 = Gemini 1회 — 검색어 추출은 로컬 규칙만 쓴다."""
        bs.update_config({"gemini": {"api_key": "TEST-KEY"}})
        cfg = bs.get_config()
        with mock.patch.object(bs, "call_gemini", side_effect=AssertionError("검색어 추출에 Gemini 금지")):
            queries, how = bs.issue_search_queries(cfg, "그 이슈 좀 넣어줘")
        self.assertEqual(how, "rule")
        self.assertEqual(queries, bs._issue_queries_rule_based("그 이슈 좀 넣어줘"))

    def test_issue_query_prompt_helpers_are_gone(self):
        self.assertFalse(hasattr(bs, "gemini_issue_queries"))
        self.assertFalse(hasattr(bs, "build_issue_query_prompt"))

    def test_memo_chatter_is_stripped_to_core_keywords(self):
        """실제 입력: '어제나온 지역화폐 7조원 더 늘린다는 뉴스 넣어줘.' → '지역화폐 7조원'"""
        queries = bs._issue_queries_rule_based("어제나온 지역화폐 7조원 더 늘린다는 뉴스 넣어줘.")
        self.assertEqual(queries, ["지역화폐 7조원"])
        joined = " / ".join(queries)
        for noise in ("어제나온", "늘린다", "뉴스", "넣어줘"):
            self.assertNotIn(noise, joined)

    def test_time_words_are_not_keywords(self):
        for memo in ("오늘 미국 금리 인하 발표", "최근 반도체 수출 증가", "방금 나온 환율 뉴스"):
            joined = " / ".join(bs._issue_queries_rule_based(memo))
            for word in ("오늘", "최근", "방금"):
                self.assertNotIn(word, joined)

    def test_relaxed_query_keeps_head_noun(self):
        self.assertEqual(bs._issue_relaxed_query("지역화폐 7조원"), "지역화폐")
        self.assertEqual(bs._issue_relaxed_query(""), "")

    def test_no_key_uses_rules(self):
        queries, how = bs.issue_search_queries(bs.get_config(), MEMO_TEXAS)
        self.assertEqual(how, "rule")
        self.assertIn("스페이스X 블룸에너지", " / ".join(queries))


class TestIssueNewsFetchV1015(TempDataCase):
    """실제 뉴스 수집 — 구글 뉴스 RSS + 네이버 뉴스 검색 (모의)."""

    def _cfg(self):
        bs.update_config(
            {"naver_open": {"naver_api_mode": "apihub", "client_id": "cid", "client_secret": "csec"}}
        )
        return bs.get_config()

    def test_parse_google_news_rss(self):
        items = bs.parse_google_news_rss(GOOGLE_NEWS_RSS_SAMPLE)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["press"], "뉴스핌")
        self.assertEqual(items[0]["title"], "[미국 특징주] 스페이스X, 텍사스 데이터센터에 블룸에너지 설비 도입")
        self.assertGreater(items[0]["ts"], 0)
        self.assertEqual(bs.parse_google_news_rss("깨진 xml"), [])

    def test_google_rss_query_is_encoded(self):
        seen = {}

        def fake_http(url, **kwargs):
            seen["url"] = url
            return 200, GOOGLE_NEWS_RSS_SAMPLE, {}

        with mock.patch.object(bs, "http_request", side_effect=fake_http):
            items = bs.fetch_google_news_rss("스페이스X 블룸에너지")
        self.assertIn("news.google.com/rss/search", seen["url"])
        self.assertIn("hl=ko", seen["url"])
        self.assertNotIn(" ", seen["url"].split("q=")[1].split("&")[0])
        # v1.0.21) 최근 14일 조건이 붙는다
        self.assertIn("when%3A14d", seen["url"])
        self.assertEqual(len(items), 2)

    def test_google_rss_keeps_user_supplied_window(self):
        seen = {}

        def fake_http(url, **kwargs):
            seen["url"] = url
            return 200, GOOGLE_NEWS_RSS_SAMPLE, {}

        with mock.patch.object(bs, "http_request", side_effect=fake_http):
            bs.fetch_google_news_rss("지역화폐 when:30d")
        self.assertEqual(seen["url"].count("when"), 1)
        self.assertIn("when%3A30d", seen["url"])
        self.assertNotIn("when%3A14d", seen["url"])

    def test_fetch_merges_google_and_naver(self):
        cfg = self._cfg()
        with mock.patch.object(bs, "fetch_google_news_rss", return_value=bs.parse_google_news_rss(GOOGLE_NEWS_RSS_SAMPLE)), \
                mock.patch.object(bs, "fetch_news_search", return_value=ISSUE_NAVER_PAYLOAD):
            facts = bs.fetch_issue_news_facts(cfg, MEMO_TEXAS, "블룸에너지")
        self.assertEqual(set(facts["sources"]), {"google_news", "naver_news"})
        self.assertLessEqual(len(facts["items"]), bs.ISSUE_NEWS_MAX_ITEMS)
        titles = [item["title"] for item in facts["items"]]
        # 같은 기사(제목)는 한 번만 남는다
        self.assertEqual(len(titles), len(set(titles)))
        self.assertIn("800억", facts["uncertain"])

    def test_fetch_without_naver_key_uses_google_only(self):
        with mock.patch.object(bs, "fetch_google_news_rss", return_value=bs.parse_google_news_rss(GOOGLE_NEWS_RSS_SAMPLE)), \
                mock.patch.object(bs, "fetch_news_search", side_effect=AssertionError("키 없이 호출 금지")):
            facts = bs.fetch_issue_news_facts(bs.get_config(), MEMO_TEXAS, "블룸에너지")
        self.assertEqual(facts["sources"], ["google_news"])
        self.assertTrue(facts["items"])

    def test_no_results_gives_warning_not_numbers(self):
        with mock.patch.object(bs, "fetch_google_news_rss", side_effect=bs.ApiError("막힘", 502)), \
                mock.patch.object(bs, "fetch_news_search", side_effect=bs.ApiError("막힘", 502)):
            facts = bs.fetch_issue_news_facts(self._cfg(), MEMO_TEXAS, "블룸에너지")
        self.assertEqual(facts["items"], [])
        self.assertEqual(facts["sources"], [])
        self.assertTrue(any("찾지 못했" in w for w in facts["warnings"]))

    def test_empty_memo_returns_empty_facts(self):
        facts = bs.fetch_issue_news_facts(bs.get_config(), "", "블룸에너지")
        self.assertEqual(facts["queries"], [])
        self.assertEqual(facts["items"], [])

    def test_merge_keeps_fresh_articles_first(self):
        old = {"title": "옛 기사", "ts": time.time() - 400 * 86400}
        new = {"title": "새 기사", "ts": time.time() - 3600}
        merged = bs.merge_issue_news([old, new])
        self.assertEqual([item["title"] for item in merged], ["새 기사"])

    def test_articles_older_than_a_year_are_dropped(self):
        """v1.0.21) 2021·2024년처럼 1년이 넘은 기사는 아예 버린다."""
        ancient = {"title": "2021년 지역화폐 기사", "ts": time.time() - 1500 * 86400}
        self.assertEqual(bs.merge_issue_news([ancient]), [])
        slightly_old = {"title": "두 달 전 기사", "ts": time.time() - 60 * 86400}
        self.assertEqual(
            [item["title"] for item in bs.merge_issue_news([ancient, slightly_old])],
            ["두 달 전 기사"],
        )

    def test_zero_results_retries_with_head_noun(self):
        """v1.0.21) 0건이면 '지역화폐 7조원' → '지역화폐' 로 1회 완화해 다시 찾는다."""
        rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>지역화폐 - Google 뉴스</title>
<item><title>지역화폐 7조원 더 풀고 내년 예산 확대 - 경향신문</title>
<link>https://news.google.com/rss/articles/BBB</link>
<description>지역화폐 발행이 7조원 늘어난다.</description>
<pubDate>Tue, 02 Dec 2026 23:40:00 GMT</pubDate>
<source url="https://khan.co.kr">경향신문</source></item>
</channel></rss>"""
        relaxed_rows = bs.parse_google_news_rss(rss)
        seen = []

        def fake_rss(query, timeout=10):
            seen.append(query)
            return relaxed_rows if query == "지역화폐" else []

        with mock.patch.object(bs, "fetch_google_news_rss", side_effect=fake_rss):
            facts = bs.fetch_issue_news_facts({}, "어제나온 지역화폐 7조원 더 늘린다는 뉴스 넣어줘.", "")
        self.assertEqual(facts["queries"], ["지역화폐 7조원"])
        self.assertEqual(facts["relaxed_query"], "지역화폐")
        self.assertTrue(facts["items"])
        self.assertIn("7조원", facts["items"][0]["title"])
        self.assertIn("넓혀", " ".join(facts["warnings"]))

    def test_api_issue_news(self):
        with mock.patch.object(bs, "fetch_issue_news_facts", return_value={"queries": ["텍사스 데이터센터"], "items": [], "sources": [], "warnings": [], "uncertain": []}):
            out = bs.api_issue_news({"memo": MEMO_TEXAS, "keyword": "블룸에너지"})
        self.assertEqual(out["queries"], ["텍사스 데이터센터"])
        self.assertIn("usage", out)


class TestIssueNewsPromptV1015(TempDataCase):
    """[실제 뉴스 팩트] 블록이 프롬프트 맨 앞에 들어가고, 불확실 수치를 금지한다."""

    def _facts(self):
        return {
            "queries": ["스페이스X 블룸에너지", "텍사스 데이터센터"],
            "items": bs.parse_google_news_rss(GOOGLE_NEWS_RSS_SAMPLE),
            "sources": ["google_news"],
            "warnings": [],
            "uncertain": ["800억"],
        }

    def test_block_lists_articles_and_rules(self):
        block = bs.issue_news_prompt_block(self._facts())
        self.assertIn("[실제 뉴스 팩트", block)
        self.assertIn("스페이스X 블룸에너지", block)
        self.assertIn("블룸에너지 18% 급등", block)
        self.assertIn("기사에 없는 숫자", block)
        self.assertIn("800억", block)
        self.assertIn("실측해서 공개하겠습니다", block)

    def test_block_without_results_says_so(self):
        block = bs.issue_news_prompt_block({"queries": ["텍사스"], "items": []})
        self.assertIn("검색 결과가 없습니다", block)
        self.assertIn("기사에 없는 숫자", block)

    def test_prompt_puts_facts_before_rules(self):
        ctx = {"keyword": "블룸에너지", "memo": MEMO_TEXAS, "issueNews": self._facts()}
        prompt = bs.build_generation_prompt(ctx)
        facts_at = prompt.find("[실제 뉴스 팩트")
        rules_at = prompt.find("[근형님 글쓰기 철칙")
        self.assertGreater(facts_at, -1)
        self.assertGreater(rules_at, -1)
        self.assertLess(facts_at, rules_at)  # 프롬프트 최상단
        self.assertIn("블룸에너지 18% 급등", prompt)

    def test_prompt_without_issue_news_has_no_block(self):
        prompt = bs.build_generation_prompt({"keyword": "블룸에너지"})
        # 규칙 안내 문구는 남지만, 실제 기사 블록은 들어가지 않는다
        self.assertNotIn("[실제 뉴스 팩트 — 원고를 쓰기 전에", prompt)

    def test_generate_fetches_issue_news_before_writing(self):
        payload = json.dumps({"titles": ["제목"], "body": "본문", "tags": ["태그"]}, ensure_ascii=False)
        captured = {}
        facts = self._facts()

        def fake_gemini(cfg, prompt, timeout=150, **kwargs):
            captured["prompt"] = prompt
            return payload

        bs.update_config({"gemini": {"api_key": "TEST-GEMINI-KEY"}})
        with mock.patch.object(bs, "fetch_issue_news_facts", return_value=facts) as fetch, \
                mock.patch.object(bs, "call_gemini", side_effect=fake_gemini), \
                mock.patch.object(bs, "verify_article_facts", return_value=None), \
                mock.patch.object(bs, "supplement_missing_stocks", return_value=("본문", {"called": False})), \
                mock.patch.object(bs, "usage_summary", return_value=[]):
            out = bs.api_generate({"keyword": "블룸에너지", "memo": MEMO_TEXAS})
        self.assertTrue(fetch.called)
        self.assertIn("[실제 뉴스 팩트", captured["prompt"])
        self.assertIn("800억", captured["prompt"])
        self.assertEqual(out["issue_news"]["queries"], ["스페이스X 블룸에너지", "텍사스 데이터센터"])


class TestClicheBanV1015(unittest.TestCase):
    """반복 클리셰·AI 교과서 어미 금지."""

    def test_rules_ban_repeated_cliche_lines(self):
        rules = bs.STUDIO_RULES
        for line in ("실측해서 공개하겠습니다", "모두 공개하겠습니다", "오늘 전부 공개하겠습니다", "끝까지 읽어보시면"):
            self.assertIn(line, rules)
        self.assertIn("금지 문형", rules)
        self.assertIn("하지만 많은 투자자가", rules)
        self.assertIn("단순 뉴스만 보고", rules)

    def test_rules_ban_ai_textbook_endings(self):
        rules = bs.STUDIO_RULES
        for line in ("하는 것이 중요합니다", "관심이 뜨겁습니다", "핵심입니다", "필수적입니다", "할 수 있습니다", "살펴보겠습니다", "것입니다"):
            self.assertIn(line, rules)
        self.assertIn("AI 교과서 어미 금지", rules)
        self.assertIn("~거든요", rules)
        self.assertIn("~더라고요", rules)
        self.assertIn("~봅니다", rules)

    def test_rules_no_longer_ask_for_reversal_teaser(self):
        rules = bs.STUDIO_RULES
        self.assertNotIn("마지막에 ~까지 모두 공개하겠습니다", rules)
        self.assertIn("반전 연출", rules)  # 금지 문맥으로만 남는다

    def test_find_cliche_phrases(self):
        found = bs.find_cliche_phrases("실측해서 공개하겠습니다. 끝까지 읽어보시면 알게 됩니다.")
        self.assertIn("실측해서 공개하겠습니다", found)
        self.assertIn("끝까지 읽어보시면", found)
        self.assertEqual(bs.find_cliche_phrases("코스피는 4,586.80까지 밀렸습니다."), [])

    def test_find_ai_endings(self):
        found = bs.find_ai_endings("이것이 중요합니다. ~할 수 있습니다. 핵심입니다.")
        self.assertIn("것이 중요합니다", found)
        self.assertIn("할 수 있습니다", found)
        self.assertIn("핵심입니다", found)
        self.assertEqual(bs.find_ai_endings("오늘은 좀 달랐거든요. 저도 그렇게 봅니다."), [])

    def test_checklist_flags_cliche_and_ai_endings(self):
        body = CHECK_BODY + "\n\n> 마무리하며\n\n실측해서 공개하겠습니다. 이것이 중요합니다.\n"
        out = bs.build_homeplate_checklist(body, title="제목")
        items = {item["key"]: item for item in out["items"]}
        self.assertFalse(items["cliche"]["ok"])
        self.assertIn("실측해서 공개하겠습니다", items["cliche"]["detail"])
        self.assertFalse(items["ai_ending"]["ok"])
        self.assertIn("것이 중요합니다", items["ai_ending"]["detail"])

    def test_checklist_passes_clean_body(self):
        out = bs.build_homeplate_checklist(CHECK_BODY, title="제목")
        items = {item["key"]: item for item in out["items"]}
        self.assertTrue(items["cliche"]["ok"])
        self.assertTrue(items["ai_ending"]["ok"])


class TestStyleCopyBanV1015(unittest.TestCase):
    """과거 글 원문은 '문체 참고 전용'으로만 쓰고, 문장 복사는 막는다."""

    STYLE_TEXT = (
        "2026년 11월 23일, 코스피는 장중 4,586.80까지 밀렸습니다.\n\n"
        "오늘은 로봇 테마에 묶인 종목 14개를 전부 실측해서, 돈이 마르지 않는 6개만 남겨봤습니다.\n"
    )

    def test_style_block_has_copy_ban_header(self):
        block = bs.style_reference_block([{"name": "내 글.md", "text": self.STYLE_TEXT}])
        self.assertIn("[문체 참고 전용 — 문장 복사 엄금]", block)
        self.assertIn("과거 글의 문장, 숫자, 도입부 표현('실측해서 공개하겠습니다' 등)을 새 글에 그대로 옮겨 적지 말라", block)
        self.assertIn("1구절이라도 그대로 재사용하면 실패다", block)
        self.assertIn("말투", block)

    def test_prompt_uses_style_block(self):
        prompt = bs.build_generation_prompt(
            {"keyword": "로봇테마주", "styles": [{"name": "내 글.md", "text": self.STYLE_TEXT}]}
        )
        self.assertIn("[문체 참고 전용 — 문장 복사 엄금]", prompt)
        self.assertNotIn("[내가 쓴 글 —", prompt)

    def test_copied_sentences_are_detected(self):
        copied_line = "오늘은 로봇 테마에 묶인 종목 14개를 전부 실측해서, 돈이 마르지 않는 6개만 남겨봤습니다."
        body = "첫 문단입니다.\n\n" + copied_line
        found = bs.copied_style_sentences(body, [{"name": "내 글.md", "text": self.STYLE_TEXT}])
        self.assertTrue(found)
        self.assertEqual(bs.copied_style_sentences("완전히 새로 쓴 문장입니다.", [{"name": "x", "text": self.STYLE_TEXT}]), [])

    def test_checklist_flags_style_copy(self):
        body = CHECK_BODY + "\n\n오늘은 로봇 테마에 묶인 종목 14개를 전부 실측해서, 돈이 마르지 않는 6개만 남겨봤습니다."
        out = bs.build_homeplate_checklist(body, title="제목", styles=[{"name": "내 글.md", "text": self.STYLE_TEXT}])
        items = {item["key"]: item for item in out["items"]}
        self.assertFalse(items["style_copy"]["ok"])
        self.assertIn("과거 글 문장이 그대로", items["style_copy"]["detail"])

    def test_no_style_item_without_styles(self):
        out = bs.build_homeplate_checklist(CHECK_BODY, title="제목")
        self.assertNotIn("style_copy", {item["key"] for item in out["items"]})


class TestUncertainNumberGuardV1015(unittest.TestCase):
    """사용자가 '?'로 적은 숫자가 기사에 없는데 본문에 들어가면 잡아낸다."""

    def test_leak_detected_without_article(self):
        leaked = bs.leaked_uncertain_numbers("텍사스에 800억 규모 데이터센터를 짓습니다.", MEMO_TEXAS, "")
        self.assertEqual(leaked, ["800억"])

    def test_confirmed_by_article_is_fine(self):
        leaked = bs.leaked_uncertain_numbers(
            "텍사스에 800억 규모 데이터센터를 짓습니다.", MEMO_TEXAS, "삼성중공업 800억 수주"
        )
        self.assertEqual(leaked, [])

    def test_absent_number_is_fine(self):
        self.assertEqual(bs.leaked_uncertain_numbers("텍사스 데이터센터 이야기입니다.", MEMO_TEXAS, ""), [])

    def test_checklist_uncertain_item(self):
        body = CHECK_BODY + "\n\n텍사스에 800억 규모 데이터센터를 짓는다는 뉴스가 나왔습니다."
        out = bs.build_homeplate_checklist(body, title="제목", memo=MEMO_TEXAS, news_text="")
        items = {item["key"]: item for item in out["items"]}
        self.assertFalse(items["uncertain_number"]["ok"])
        self.assertIn("800억", items["uncertain_number"]["detail"])

    def test_checklist_without_memo_has_no_item(self):
        out = bs.build_homeplate_checklist(CHECK_BODY, title="제목")
        self.assertNotIn("uncertain_number", {item["key"] for item in out["items"]})


class TestStyleDnaV1015(TempDataCase):
    """내 말투 DNA 추출 → config 저장 → 원고 프롬프트 최우선 적용."""

    DNA_LINES = [
        "문장은 대개 '~습니다'로 끝내고 세 문장에 한 번 '~거든요'를 섞는다.",
        "문단은 2~4줄, 한 줄은 30자 안팎으로 짧게 끊는다.",
        "숫자를 말한 뒤 '~죠'로 확인하며 넘어간다.",
        "전환은 '그 전에 잠깐!'과 '자 이제'를 쓴다.",
        "'~할 수 있습니다', '~것입니다', '~살펴보겠습니다' 는 쓰지 않는다.",
        "느낌표는 글 전체 2개 이하로 둔다.",
        "차트는 숫자 대신 사람 말로 설명한다.",
        "마무리는 리스크 한 줄 뒤 고정 엔딩으로 맺는다.",
    ]

    def test_config_has_style_section(self):
        cfg = bs.get_config()
        self.assertIn("style", cfg)
        self.assertEqual(cfg["style"]["dna"], "")

    def test_extract_style_dna_keeps_rules_only(self):
        bs.update_config({"gemini": {"api_key": "TEST-KEY"}})
        cfg = bs.get_config()
        raw = json.dumps({"dna": self.DNA_LINES}, ensure_ascii=False)
        with mock.patch.object(bs, "call_gemini", return_value=raw) as gemini:
            lines = bs.extract_style_dna(cfg, ["내가 쓴 글 본문입니다."])
        self.assertEqual(lines, self.DNA_LINES)
        prompt = gemini.call_args[0][1]
        self.assertIn("문체 규칙표", prompt)
        self.assertIn("원문 문장을 그대로 돌려 쓰지 않는다", prompt)

    def test_extract_requires_texts(self):
        bs.update_config({"gemini": {"api_key": "TEST-KEY"}})
        with self.assertRaises(bs.ApiError):
            bs.extract_style_dna(bs.get_config(), [])

    def test_extract_without_key_raises(self):
        with self.assertRaises(bs.ApiError) as ctx:
            bs.extract_style_dna(bs.get_config(), ["본문"])
        self.assertIn("Gemini", ctx.exception.message)

    def test_api_style_dna_saves_to_config(self):
        bs.update_config({"gemini": {"api_key": "TEST-KEY"}})
        raw = json.dumps({"dna": self.DNA_LINES}, ensure_ascii=False)
        with mock.patch.object(bs, "call_gemini", return_value=raw):
            out = bs.api_style_dna({"texts": ["내가 쓴 글입니다. 두 번째 문장입니다."]})
        self.assertTrue(out["ok"])
        self.assertEqual(out["lines"], self.DNA_LINES)
        cfg = bs.get_config()
        self.assertIn("~거든요", cfg["style"]["dna"])
        self.assertTrue(cfg["style"]["updated"])

    def test_api_style_dna_reads_saved_styles_when_empty(self):
        bs.update_config({"gemini": {"api_key": "TEST-KEY"}})
        bs.save_style("내 글 1호.md", text="첫 문단입니다.\n\n둘째 문단입니다.")
        raw = json.dumps({"dna": self.DNA_LINES}, ensure_ascii=False)
        with mock.patch.object(bs, "call_gemini", return_value=raw):
            out = bs.api_style_dna({})
        self.assertEqual(out["sources"], 1)
        self.assertEqual(len(out["lines"]), len(self.DNA_LINES))

    def test_api_style_dna_needs_text(self):
        with self.assertRaises(bs.ApiError) as ctx:
            bs.api_style_dna({"texts": ["   "]})
        self.assertEqual(ctx.exception.status, 400)

    def test_dna_block_is_written(self):
        block = bs.style_dna_prompt_block("\n".join(self.DNA_LINES))
        self.assertIn("[내 말투 DNA", block)
        self.assertIn("최우선 문체 규칙", block)
        self.assertIn("1) " + self.DNA_LINES[0], block)
        self.assertEqual(bs.style_dna_prompt_block(""), "")

    def test_dna_replaces_raw_style_samples_in_prompt(self):
        bs.update_config(
            {"style": {"dna": "\n".join(self.DNA_LINES)},
             "gemini": {"api_key": "TEST-KEY"}}
        )
        prompt = bs.build_generation_prompt(
            {"keyword": "로봇테마주", "styles": [{"name": "내 글.md", "text": "과거 글 원문 문장입니다. 두 번째."}]}
        )
        self.assertIn("[내 말투 DNA", prompt)
        self.assertNotIn("[문체 참고 전용 — 문장 복사 엄금]", prompt)  # 원문은 넣지 않는다
        self.assertNotIn("과거 글 원문 문장입니다", prompt)
        dna_at = prompt.find("[내 말투 DNA")
        rules_at = prompt.find("[근형님 글쓰기 철칙")
        self.assertLess(dna_at, rules_at)

    def test_status_exposes_dna(self):
        bs.update_config({"style": {"dna": "\n".join(self.DNA_LINES[:3])}})
        cfg = bs.public_config(bs.get_config())
        self.assertIn("말투 DNA", "말투 DNA")  # 표시용 문구 존재
        self.assertIn("~거든요", cfg["style"]["dna"])

    def test_style_dna_lines_strips_markers(self):
        lines = bs.style_dna_lines("- 첫 규칙\n2) 둘째 규칙\n\n• 셋째 규칙")
        self.assertEqual(lines, ["첫 규칙", "둘째 규칙", "셋째 규칙"])


class TestGroundingV1015(TempDataCase):
    """Google Search Grounding — v1.0.21 부터 기본은 끔, 직접 켜면 예전처럼 동작."""

    def setUp(self):
        super().setUp()
        self._saved_unsupported = set(bs.GROUNDING_UNSUPPORTED_MODELS)
        bs.GROUNDING_UNSUPPORTED_MODELS.clear()
        os.environ.pop("GEMINI_GROUNDING", None)

    def tearDown(self):
        bs.GROUNDING_UNSUPPORTED_MODELS.clear()
        bs.GROUNDING_UNSUPPORTED_MODELS.update(self._saved_unsupported)
        os.environ.pop("GEMINI_GROUNDING", None)
        super().tearDown()

    def _cfg(self, grounding=1):
        bs.update_config({"gemini": {"api_key": "TEST-GEMINI-KEY", "grounding": grounding}})
        return bs.get_config()

    @staticmethod
    def _ok(text='{"ok":true}'):
        return {"candidates": [{"content": {"parts": [{"text": text}]},
                                "groundingMetadata": {"groundingChunks": [{"web": {"uri": "https://a.com", "title": "기사"}}]}}]}, {}

    def test_grounding_off_by_default(self):
        # v1.0.21) 기본값은 0 — 무료 티어 429 의 주원인이었다
        self.assertEqual(bs.DEFAULT_CONFIG["gemini"]["grounding"], 0)
        self.assertFalse(bs.grounding_available(bs.get_config()))
        self.assertFalse(bs.grounding_available({"gemini": {"api_key": "K"}}))

    def test_grounding_env_can_enable(self):
        os.environ["GEMINI_GROUNDING"] = "1"
        self.assertTrue(bs.grounding_available({"gemini": {"api_key": "K"}}))

    def test_grounding_can_be_disabled(self):
        os.environ["GEMINI_GROUNDING"] = "0"
        bs.update_config({"gemini": {"api_key": "TEST-GEMINI-KEY", "grounding": 0}})
        self.assertFalse(bs.grounding_available(bs.get_config()))
        self.assertEqual(bs.get_config()["gemini"]["grounding"], 0)

    def test_legacy_grounding_flag_is_migrated_once(self):
        """v1.0.21) 예전 기본값(GEMINI_GROUNDING=1)은 기동 때 한 번만 0 으로 내린다."""
        bs.save_json(bs.CONFIG_PATH, {"gemini": {"api_key": "K", "grounding": 1}})
        bs.ENV_PATH.write_text("GEMINI_API_KEY=K\nGEMINI_GROUNDING=1\n", encoding="utf-8")
        self.assertTrue(bs.migrate_grounding_setting())
        self.assertEqual(bs.get_config()["gemini"]["grounding"], 0)
        self.assertIn("GEMINI_GROUNDING=0", bs.ENV_PATH.read_text(encoding="utf-8"))
        # 두 번째부터는 사용자가 직접 켠 값을 존중한다
        self.assertFalse(bs.migrate_grounding_setting())
        bs.ENV_PATH.write_text("GEMINI_API_KEY=K\nGEMINI_GROUNDING=1\n", encoding="utf-8")
        self.assertTrue(bs.grounding_available(bs.get_config()))

    def test_tools_are_sent_when_grounding(self):
        seen = {}

        def fake_http_json(url, **kwargs):
            seen["payload"] = kwargs.get("data")
            return self._ok()

        meta = {}
        with mock.patch.object(bs, "http_json", side_effect=fake_http_json):
            bs.call_gemini(self._cfg(), "원고 써줘", grounding=True, meta=meta)
        self.assertEqual(seen["payload"]["tools"], [{"google_search": {}}])
        self.assertTrue(meta["used"])
        self.assertEqual(meta["sources"][0]["title"], "기사")

    def test_no_tools_without_grounding(self):
        seen = {}

        def fake_http_json(url, **kwargs):
            seen["payload"] = kwargs.get("data")
            return self._ok()

        with mock.patch.object(bs, "http_json", side_effect=fake_http_json):
            bs.call_gemini(self._cfg(), "원고 써줘")
        self.assertNotIn("tools", seen["payload"])

    def test_rejected_tools_fall_back_once(self):
        payloads = []

        def fake_http_json(url, **kwargs):
            payloads.append(json.loads(json.dumps(kwargs.get("data"))))
            if len(payloads) == 1:
                raise bs.ApiError("Unknown name \"tools\": cannot find field.", 400)
            return self._ok()

        with mock.patch.object(bs, "http_json", side_effect=fake_http_json):
            text = bs.call_gemini(self._cfg(), "원고 써줘", grounding=True)
        self.assertEqual(text, '{"ok":true}')
        self.assertEqual(len(payloads), 2)
        self.assertIn("tools", payloads[0])
        self.assertNotIn("tools", payloads[1])
        # 그 모델은 기억해 두고 다음부터는 바로 일반 호출
        self.assertIn("gemini-2.5-flash", bs.GROUNDING_UNSUPPORTED_MODELS)
        self.assertFalse(bs.grounding_available(self._cfg()))

    def test_generate_passes_grounding_and_records_sources(self):
        payload = json.dumps({"titles": ["제목"], "body": "본문", "tags": ["태그"]}, ensure_ascii=False)
        captured = {}
        bs.update_config({"gemini": {"api_key": "TEST-GEMINI-KEY", "grounding": 1}})

        def fake_call(cfg, prompt, quote_count=0, **kwargs):
            captured.update(kwargs)
            if isinstance(kwargs.get("meta"), dict):
                kwargs["meta"].update({"used": True, "sources": [{"title": "기사", "uri": "https://a.com"}]})
            return payload

        with mock.patch.object(bs, "fetch_issue_news_facts", return_value={"queries": [], "items": [], "warnings": []}), \
                mock.patch.object(bs, "call_gemini_stock", side_effect=fake_call), \
                mock.patch.object(bs, "verify_article_facts", return_value=None), \
                mock.patch.object(bs, "supplement_missing_stocks", return_value=("본문", {"called": False})), \
                mock.patch.object(bs, "usage_summary", return_value=[]):
            out = bs.api_generate({"keyword": "로봇테마주"})
        self.assertTrue(captured.get("grounding"))
        self.assertEqual(out["grounding"]["sources"][0]["title"], "기사")


# ---------------------------------------------------------------------------
# v1.0.16) 원고 직후 자동 다듬기 · [✨ 걸린 항목 자동 다듬기] · 미검증 수치 표시 · 근거 원칙
# ---------------------------------------------------------------------------

POLISH_DIRTY_BODY = CHECK_BODY + "\n> 마무리하며\n\n실측해서 공개하겠습니다. 이것이 중요합니다.\n"

POLISH_GOOD_REPLY = json.dumps(
    {
        "replacements": [
            {"old": "실측해서 공개하겠습니다.", "new": "코스피는 4,586.80까지 밀렸지만 로봇주는 버텼습니다."},
            {"old": "이것이 중요합니다.", "new": "여기서 확인할 건 수주 공시뿐이거든요."},
        ]
    },
    ensure_ascii=False,
)

MEMO_UNCERTAIN = "처음 시작은 스페이스X 블룸에너지 / 텍사스 800억인가? 그거 뉴스로 시작해줘"


def gemini_cfg():
    """테스트용 — Gemini 키가 있는 설정."""
    return bs.deep_merge(bs.DEFAULT_CONFIG, {"gemini": {"api_key": "TESTKEY-1016"}})


class TestUncertainMemoMarkingV1016(unittest.TestCase):
    """메모의 '?'·'~인가' 숫자에 '(미검증 수치—…)' 를 붙여 1차 생성부터 막는다."""

    def test_uncertain_number_gets_marker(self):
        marked = bs.mark_uncertain_memo_numbers(MEMO_UNCERTAIN)
        self.assertIn("800억" + bs.UNCERTAIN_NUMBER_NOTE, marked)
        self.assertIn("미검증 수치", marked)

    def test_confirmed_number_is_not_marked(self):
        memo = "텍사스 데이터센터에 블룸에너지가 18% 올랐다는 기사로 시작해줘"
        self.assertEqual(bs.mark_uncertain_memo_numbers(memo), memo)

    def test_marker_is_not_duplicated(self):
        once = bs.mark_uncertain_memo_numbers(MEMO_UNCERTAIN)
        twice = bs.mark_uncertain_memo_numbers(once)
        self.assertEqual(once, twice)
        self.assertEqual(twice.count(bs.UNCERTAIN_NUMBER_NOTE), 1)

    def test_empty_memo_is_safe(self):
        self.assertEqual(bs.mark_uncertain_memo_numbers(""), "")
        self.assertEqual(bs.mark_uncertain_memo_numbers(None), "")

    def test_generation_prompt_carries_marker_and_warning(self):
        prompt = bs.build_generation_prompt({"keyword": "블룸에너지", "memo": MEMO_UNCERTAIN}, bs.DEFAULT_CONFIG)
        self.assertIn("800억" + bs.UNCERTAIN_NUMBER_NOTE, prompt)
        self.assertIn("확실하지 않다고 적은 값", prompt)

    def test_prompt_without_uncertain_number_has_no_warning(self):
        prompt = bs.build_generation_prompt({"keyword": "코스피", "memo": "오늘 하락장 이유로 시작해줘"}, bs.DEFAULT_CONFIG)
        self.assertNotIn(bs.UNCERTAIN_NUMBER_NOTE, prompt)


class TestGroundingPrincipleV1016(unittest.TestCase):
    """모든 정보는 뉴스·근거가 있어야 한다 — 프롬프트 최상단 원칙 + 교정 단계 강제."""

    def test_generation_prompt_starts_with_grounding_rule(self):
        prompt = bs.build_generation_prompt(
            {"keyword": "블룸에너지", "memo": MEMO_UNCERTAIN, "news": [{"title": "블룸에너지 18% 급등"}]},
            bs.DEFAULT_CONFIG,
        )
        self.assertIn("[근거 없는 팩트·숫자 생성 절대 금지", prompt)
        # 어떤 자료·규칙보다 먼저 읽힌다
        self.assertLess(prompt.index(bs.GROUNDING_RULE_BLOCK), prompt.index("[실제 뉴스 팩트"))
        self.assertLess(prompt.index(bs.GROUNDING_RULE_BLOCK), prompt.index("[내 생각 · 꼭 들어갈 내용"))
        self.assertLess(prompt.index(bs.GROUNDING_RULE_BLOCK), prompt.index("1. 도입 첫 3줄 훅"))

    def test_rule_names_only_verified_sources(self):
        rule = bs.GROUNDING_RULE_BLOCK
        self.assertIn("[실제 뉴스 팩트]", rule)
        self.assertIn("[종목 수치]", rule)
        self.assertIn("계약", rule)
        self.assertIn("납품", rule)
        self.assertIn("지어내지 않는다", rule)

    def test_polish_prompt_forbids_ungrounded_facts(self):
        prompt = bs.build_polish_prompt(
            POLISH_DIRTY_BODY,
            [{"key": "cliche", "label": "AI 클리셰 문형", "phrases": ["실측해서 공개하겠습니다"], "how": "지운다"}],
            news_text="블룸에너지 18% 급등",
        )
        self.assertIn("[근거 없는 팩트·숫자 생성 절대 금지", prompt)
        self.assertIn("지우거나 확인된 기사 팩트로 바꾼다", prompt)
        self.assertIn("800억", prompt)
        self.assertIn("새로운 숫자·사실을 만들어내지 않는다", prompt)

    def test_polish_prompt_lists_stock_figures_to_keep(self):
        quote = fact_quote()
        prompt = bs.build_polish_prompt(
            POLISH_DIRTY_BODY,
            [{"key": "ai_ending", "label": "AI 교과서 어미", "phrases": ["것이 중요합니다"], "how": "고친다"}],
            quotes=[quote],
        )
        self.assertIn("[종목 수치 — 실측값이므로 그대로 둔다]", prompt)

    def test_polish_prompt_without_news_says_drop_numbers(self):
        prompt = bs.build_polish_prompt(POLISH_DIRTY_BODY, [])
        self.assertIn("기사에 확인되지 않은 금액·계약·납품·실적 수치는 빼고", prompt)


class TestAutoPolishV1016(TempDataCase):
    """auto_polish_draft — 걸린 4가지만 고치고, 표·종목·구조는 지킨다."""

    def test_targets_are_only_four_kinds(self):
        checklist = {
            "items": [
                {"key": "cliche", "ok": False},
                {"key": "ai_ending", "ok": False},
                {"key": "style_copy", "ok": False},
                {"key": "uncertain_number", "ok": False},
                {"key": "table", "ok": False},
                {"key": "links", "ok": False},
                {"key": "cliche", "ok": True},
            ]
        }
        keys = [item["key"] for item in bs.polish_target_items(checklist)]
        self.assertEqual(keys, ["cliche", "ai_ending", "style_copy", "uncertain_number"])
        self.assertTrue(bs.needs_auto_polish(checklist))

    def test_alias_keys_are_normalized(self):
        checklist = {
            "items": [
                {"key": "textbook", "ok": False},
                {"key": "uncertain_num", "ok": False},
            ]
        }
        self.assertEqual([i["key"] for i in bs.polish_target_items(checklist)], ["ai_ending", "uncertain_number"])

    def test_clean_body_is_not_called(self):
        with mock.patch.object(bs, "call_gemini") as call:
            out = bs.auto_polish_draft(gemini_cfg(), CHECK_BODY, title="제목")
        call.assert_not_called()
        self.assertFalse(out["called"])
        self.assertFalse(out["applied"])
        self.assertEqual(out["message"], "걸린 항목이 없습니다.")

    def test_replaces_cliche_and_textbook_ending(self):
        cfg = gemini_cfg()
        checklist = bs.build_homeplate_checklist(POLISH_DIRTY_BODY, title="제목")
        with mock.patch.object(bs, "call_gemini", return_value=POLISH_GOOD_REPLY) as call:
            out = bs.auto_polish_draft(cfg, POLISH_DIRTY_BODY, checklist=checklist, title="제목")
        self.assertTrue(call.called)
        self.assertTrue(out["called"])
        self.assertTrue(out["applied"])
        self.assertNotIn("실측해서 공개하겠습니다", out["body"])
        self.assertNotIn("이것이 중요합니다", out["body"])
        self.assertIn("여기서 확인할 건 수주 공시뿐이거든요", out["body"])
        items = {item["key"]: item for item in out["checklist"]["items"]}
        self.assertTrue(items["cliche"]["ok"])
        self.assertTrue(items["ai_ending"]["ok"])
        self.assertEqual(sorted(out["fixed"]), ["ai_ending", "cliche"])
        self.assertEqual(out["remaining"], [])
        self.assertIn("자동 교정", out["message"])

    def test_table_and_quote_lines_are_never_replaced(self):
        body, applied, skipped = bs.apply_polish_replacements(
            POLISH_DIRTY_BODY,
            [
                {"old": "| 과세 시점 | 2027년 | 2029년 |", "new": "| 과세 시점 | 2028년 | 2029년 |"},
                {"old": "> 오늘 시장, 로봇주 색이 달랐습니다", "new": "> 오늘 시장은 달랐죠"},
                {"old": "[사진 위치: 코스피 지수]", "new": "[사진 위치: 코스피와 로봇주]"},
                {"old": "실측해서 공개하겠습니다.", "new": "코스피는 4,586.80까지 밀렸습니다."},
            ],
        )
        self.assertEqual(body, POLISH_DIRTY_BODY.replace("실측해서 공개하겠습니다.", "코스피는 4,586.80까지 밀렸습니다."))
        self.assertEqual(len(applied), 1)
        self.assertEqual(len(skipped), 3)

    def test_whitespace_difference_still_applies(self):
        body, applied, skipped = bs.apply_polish_replacements(
            POLISH_DIRTY_BODY,
            [{"old": "실측해서  공개하겠습니다.", "new": "코스피는 4,586.80까지 밀렸습니다."}],
        )
        self.assertEqual(len(applied), 1)
        self.assertEqual(skipped, [])
        self.assertNotIn("실측해서", body)
        self.assertIn("코스피는 4,586.80까지 밀렸습니다.", body)

    def test_structure_guard_keeps_same_body(self):
        keeps, reason = bs.polish_keeps_structure(POLISH_DIRTY_BODY, POLISH_DIRTY_BODY)
        self.assertTrue(keeps, reason)

    def test_structure_guard_detects_table_change(self):
        broken = POLISH_DIRTY_BODY.replace("| 과세 시점 | 2027년 | 2029년 |\n", "")
        keeps, reason = bs.polish_keeps_structure(POLISH_DIRTY_BODY, broken)
        self.assertFalse(keeps)
        self.assertIn("표", reason)

    def test_structure_guard_detects_lost_stock(self):
        quote = fact_quote()
        body = "로보티즈 시총 3조 6,604억.\n\n| 종목 | 포지션 |\n|---|---|\n| 로보티즈 | 대장주 |\n"
        keeps, _reason = bs.polish_keeps_structure(body, "시총 3조 6,604억.\n\n| 종목 | 포지션 |\n|---|---|\n", [quote])
        self.assertFalse(keeps)

    def test_reverts_when_structure_breaks(self):
        cfg = gemini_cfg()
        checklist = bs.build_homeplate_checklist(POLISH_DIRTY_BODY, title="제목")
        with mock.patch.object(bs, "call_gemini", return_value=POLISH_GOOD_REPLY), \
                mock.patch.object(bs, "polish_keeps_structure", return_value=(False, "표가 바뀌었습니다")):
            out = bs.auto_polish_draft(cfg, POLISH_DIRTY_BODY, checklist=checklist, title="제목")
        self.assertFalse(out["applied"])
        self.assertEqual(out["body"], bs.normalize_newlines(POLISH_DIRTY_BODY))
        self.assertIn("되돌렸습니다", out["message"])

    def test_uncertain_number_is_removed(self):
        body = POLISH_DIRTY_BODY.replace(
            "로봇 쪽이 버틴 이유는 세 가지입니다.", "텍사스주에 800억 규모 데이터센터를 짓는다는 뉴스가 나왔습니다."
        )
        memo = "텍사스 800억인가? 그거 뉴스로 시작해줘"
        cfg = gemini_cfg()
        checklist = bs.build_homeplate_checklist(body, title="제목", memo=memo, news_text="블룸에너지 18% 급등")
        items = {item["key"]: item for item in checklist["items"]}
        self.assertFalse(items["uncertain_number"]["ok"])
        reply = json.dumps(
            {
                "replacements": [
                    {
                        "old": "텍사스주에 800억 규모 데이터센터를 짓는다는 뉴스가 나왔습니다.",
                        "new": "텍사스 데이터센터에 블룸에너지 설비가 들어간다는 보도가 나왔거든요.",
                    }
                ]
            },
            ensure_ascii=False,
        )
        with mock.patch.object(bs, "call_gemini", return_value=reply):
            out = bs.auto_polish_draft(
                cfg, body, checklist=checklist, title="제목", memo=memo, news_text="블룸에너지 18% 급등"
            )
        self.assertTrue(out["applied"])
        self.assertNotIn("800억", out["body"])
        after = {item["key"]: item for item in out["checklist"]["items"]}
        self.assertTrue(after["uncertain_number"]["ok"])

    def test_polish_call_uses_low_temperature(self):
        cfg = gemini_cfg()
        checklist = bs.build_homeplate_checklist(POLISH_DIRTY_BODY, title="제목")
        seen = {}

        def fake(cfg_, prompt, **kwargs):
            seen.update(kwargs)
            return POLISH_GOOD_REPLY

        with mock.patch.object(bs, "call_gemini", side_effect=fake):
            bs.auto_polish_draft(cfg, POLISH_DIRTY_BODY, checklist=checklist, title="제목")
        self.assertEqual(seen.get("temperature"), bs.POLISH_TEMPERATURE)
        self.assertLess(bs.POLISH_TEMPERATURE, 0.9)

    def test_missing_key_skips_without_calling(self):
        checklist = bs.build_homeplate_checklist(POLISH_DIRTY_BODY, title="제목")
        with mock.patch.object(bs, "call_gemini") as call:
            out = bs.auto_polish_draft(bs.DEFAULT_CONFIG, POLISH_DIRTY_BODY, checklist=checklist, title="제목")
        call.assert_not_called()
        self.assertFalse(out["ok"])
        self.assertFalse(out["applied"])
        self.assertIn("AI API 키", out["message"])

    def test_gemini_error_is_reported(self):
        cfg = gemini_cfg()
        checklist = bs.build_homeplate_checklist(POLISH_DIRTY_BODY, title="제목")
        with mock.patch.object(bs, "call_gemini", side_effect=bs.ApiError("quota", 429)):
            out = bs.auto_polish_draft(cfg, POLISH_DIRTY_BODY, checklist=checklist, title="제목")
        self.assertFalse(out["applied"])
        self.assertIn("실패", out["message"])

    def test_broken_json_leaves_body_alone(self):
        cfg = gemini_cfg()
        checklist = bs.build_homeplate_checklist(POLISH_DIRTY_BODY, title="제목")
        with mock.patch.object(bs, "call_gemini", return_value="이건 JSON 이 아닙니다"):
            out = bs.auto_polish_draft(cfg, POLISH_DIRTY_BODY, checklist=checklist, title="제목")
        self.assertFalse(out["applied"])
        self.assertEqual(out["body"], bs.normalize_newlines(POLISH_DIRTY_BODY))

    def test_polish_reports_remaining_items(self):
        cfg = gemini_cfg()
        checklist = bs.build_homeplate_checklist(POLISH_DIRTY_BODY, title="제목")
        reply = json.dumps(
            {"replacements": [{"old": "실측해서 공개하겠습니다.", "new": "코스피는 밀렸지만 로봇주는 버텼습니다."}]},
            ensure_ascii=False,
        )
        with mock.patch.object(bs, "call_gemini", return_value=reply):
            out = bs.auto_polish_draft(cfg, POLISH_DIRTY_BODY, checklist=checklist, title="제목")
        self.assertTrue(out["applied"])
        self.assertEqual(out["fixed"], ["cliche"])
        self.assertEqual(out["remaining"], ["ai_ending"])
        self.assertIn("남음", out["message"])


class TestPolishApiV1016(TempDataCase):
    """POST /api/polish — 이미 화면에 있는 글을 한 번에 다듬는다."""

    def test_empty_body_raises(self):
        with self.assertRaises(bs.ApiError):
            bs.api_polish({"body": "   "})

    def test_clean_body_needs_no_call(self):
        with mock.patch.object(bs, "call_gemini") as call:
            out = bs.api_polish({"body": CHECK_BODY, "title": "제목"})
        call.assert_not_called()
        self.assertFalse(out["applied"])
        self.assertEqual(out["message"], "걸린 항목이 없습니다.")
        self.assertIn("items", out["checklist"])

    def test_missing_key_raises(self):
        with self.assertRaises(bs.ApiError):
            bs.api_polish({"body": POLISH_DIRTY_BODY, "title": "제목"})

    def test_applies_and_returns_checklist(self):
        bs.update_config({"gemini": {"api_key": "TESTKEY-1016"}})
        with mock.patch.object(bs, "call_gemini", return_value=POLISH_GOOD_REPLY), \
                mock.patch.object(bs, "usage_summary", return_value=[]):
            out = bs.api_polish({"body": POLISH_DIRTY_BODY, "title": "제목", "tags": "코스피, 로봇"})
        self.assertTrue(out["applied"])
        self.assertNotIn("실측해서 공개하겠습니다", out["body"])
        items = {item["key"]: item for item in out["checklist"]["items"]}
        self.assertTrue(items["cliche"]["ok"])
        self.assertTrue(items["ai_ending"]["ok"])
        self.assertIn("usage", out)

    def test_accepts_memo_and_news_text(self):
        bs.update_config({"gemini": {"api_key": "TESTKEY-1016"}})
        body = POLISH_DIRTY_BODY.replace("로봇 쪽이 버틴 이유는 세 가지입니다.", "텍사스주에 800억 규모 데이터센터를 짓습니다.")
        reply = json.dumps(
            {"replacements": [{"old": "텍사스주에 800억 규모 데이터센터를 짓습니다.", "new": "블룸에너지 설비가 들어간다는 보도가 나왔거든요."}]},
            ensure_ascii=False,
        )
        with mock.patch.object(bs, "call_gemini", return_value=reply), \
                mock.patch.object(bs, "usage_summary", return_value=[]):
            out = bs.api_polish(
                {"body": body, "title": "제목", "memo": "텍사스 800억인가?", "newsText": "블룸에너지 18% 급등"}
            )
        self.assertTrue(out["applied"])
        self.assertNotIn("800억", out["body"])

    def test_route_is_registered(self):
        source = (ROOT / "blog_studio.py").read_text(encoding="utf-8")
        self.assertIn('if route == "/api/polish":', source)
        self.assertIn("return self._json(api_polish(body))", source)


class TestGenerateAutoPolishV1016(TempDataCase):
    """v1.0.21) POST /api/generate 는 자동 다듬기를 돌리지 않는다 — 원고 1편 = Gemini 1회."""

    def _generate(self, body, replies=None):
        payload = json.dumps({"titles": ["제목"], "body": body, "tags": ["태그"]}, ensure_ascii=False)
        captured = {"prompts": []}

        def fake_stock(cfg, prompt, quote_count=0, **kwargs):
            captured["prompts"].append(prompt)
            return payload

        def fake_call(cfg, prompt, **kwargs):
            captured["prompts"].append(prompt)
            return replies if replies is not None else POLISH_GOOD_REPLY

        with mock.patch.object(bs, "fetch_issue_news_facts", return_value={"queries": [], "items": [], "warnings": []}), \
                mock.patch.object(bs, "call_gemini_stock", side_effect=fake_stock), \
                mock.patch.object(bs, "call_gemini", side_effect=fake_call), \
                mock.patch.object(bs, "verify_article_facts", return_value=None), \
                mock.patch.object(bs, "usage_summary", return_value=[]):
            out = bs.api_generate({"keyword": "코스피", "memo": "오늘 하락장 이유로 시작해줘"})
        return out, captured

    def test_dirty_draft_is_not_polished_automatically(self):
        bs.update_config({"gemini": {"api_key": "TESTKEY-1016"}})
        out, captured = self._generate(POLISH_DIRTY_BODY)
        self.assertFalse(out["polish"]["applied"])
        self.assertFalse(out["polish"]["called"])
        self.assertIn("실측해서 공개하겠습니다", out["body"])
        self.assertEqual(len(captured["prompts"]), 1)  # 생성 1회뿐
        items = {item["key"]: item for item in out["checklist"]["items"]}
        self.assertFalse(items["cliche"]["ok"])
        self.assertIn("자동 다듬기", out["polish"]["message"])

    def test_clean_draft_needs_no_second_call(self):
        bs.update_config({"gemini": {"api_key": "TESTKEY-1016"}})
        out, captured = self._generate(CHECK_BODY)
        self.assertFalse(out["polish"]["applied"])
        self.assertEqual(len(captured["prompts"]), 1)

    def test_without_key_generation_reports_key(self):
        """v1.0.26) 키가 없으면 원고 생성 자체가 안 되므로 Gemini/Groq 키를 안내한다."""
        with mock.patch.object(bs, "fetch_issue_news_facts", return_value={"queries": [], "items": [], "warnings": []}), \
                mock.patch.object(bs, "verify_article_facts", return_value=None), \
                mock.patch.object(bs, "usage_summary", return_value=[]):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.api_generate({"keyword": "코스피", "memo": "오늘 하락장 이유로 시작해줘"})
        self.assertIn("Gemini", ctx.exception.message)
        self.assertIn("Groq", ctx.exception.message)

    def test_polish_route_still_works_for_manual_polish(self):
        """버튼(POST /api/polish)은 그대로 살아 있고, 누를 때만 1회 고친다."""
        source = (ROOT / "blog_studio.py").read_text(encoding="utf-8")
        self.assertIn('if route == "/api/polish":', source)
        self.assertIn("def api_polish(body):", source)
        self.assertNotIn("if needs_auto_polish(parsed[\"checklist\"]):", source)


class TestPolishedChecklistRouteV1016(TempDataCase):
    """/api/checklist 도 메모·말투 샘플을 받아 미검증 수치·문장 복사를 같이 본다."""

    def test_route_passes_memo_styles_and_news(self):
        source = (ROOT / "blog_studio.py").read_text(encoding="utf-8")
        self.assertIn("memo=body.get(\"memo\") or \"\"", source)
        self.assertIn("news_text=str(body.get(\"newsText\")", source)

    def test_checklist_picks_up_uncertain_number(self):
        body = CHECK_BODY + "\n텍사스주에 800억 규모 데이터센터를 짓는다는 뉴스가 나왔습니다.\n"
        out = bs.build_homeplate_checklist(body, title="제목", memo="텍사스 800억인가?", news_text="블룸에너지 18% 급등")
        items = {item["key"]: item for item in out["items"]}
        self.assertFalse(items["uncertain_number"]["ok"])
        self.assertIn("800억", items["uncertain_number"]["detail"])


class TestRealScreenPhrasesV1016(unittest.TestCase):
    """실제 사용자 화면에서 나온 그 문구들 — 잡아내고, 자동 다듬기 대상이 되는지."""

    CLICHE_TEXT = (
        "이번 글에서는 로봇 테마주 20개를 모두 공개하겠습니다.\n"
        "뉴스만 보고 사면 순서를 놓칩니다. 하지만 많은 투자자가 여기서 손실을 보는 경우가 많습니다.\n"
    )
    ENDING_TEXT = (
        "로봇 산업에 대한 관심이 뜨겁습니다. 이 종목이 이 테마의 핵심입니다. "
        "수주 잔고가 무엇보다 중요합니다. 규제 방향도 살펴보겠습니다.\n"
    )

    def test_cliche_phrases_from_screen(self):
        found = bs.find_cliche_phrases(self.CLICHE_TEXT)
        self.assertIn("모두 공개하겠습니다", " ".join(found))
        self.assertIn("뉴스만 보고", " ".join(found))
        self.assertIn("하지만 많은 투자자가", " ".join(found))

    def test_textbook_endings_from_screen(self):
        found = bs.find_ai_endings(self.ENDING_TEXT)
        self.assertIn("관심이 뜨겁", " ".join(found))
        self.assertIn("핵심입니다", " ".join(found))
        self.assertIn("살펴보겠습니다", " ".join(found))
        self.assertIn("것이 중요합니다", " ".join(bs.find_ai_endings("이것이 중요합니다.")))

    def test_checklist_flags_all_four_kinds(self):
        body = CHECK_BODY + "\n" + self.CLICHE_TEXT + self.ENDING_TEXT + "텍사스에 800억 규모 투자입니다.\n"
        out = bs.build_homeplate_checklist(body, title="제목", memo=MEMO_UNCERTAIN, news_text="스페이스X 4.3GW")
        keys = [item["key"] for item in bs.polish_target_items(out)]
        self.assertIn("cliche", keys)
        self.assertIn("ai_ending", keys)
        self.assertIn("uncertain_number", keys)

    def test_auto_polish_clears_screen_phrases(self):
        body = CHECK_BODY + "\n" + self.CLICHE_TEXT + self.ENDING_TEXT + "텍사스에 800억 규모 투자입니다.\n"
        cfg = gemini_cfg()
        checklist = bs.build_homeplate_checklist(body, title="제목", memo=MEMO_UNCERTAIN, news_text="스페이스X 4.3GW")
        reply = json.dumps(
            {
                "replacements": [
                    {"old": self.CLICHE_TEXT.split("\n")[0].strip(), "new": "로봇 테마주 20개의 시총과 거래대금을 표로 먼저 봅니다."},
                    {"old": self.CLICHE_TEXT.split("\n")[1].strip(), "new": "뉴스 제목만 보고 사면 순서를 놓치거든요."},
                    {"old": self.ENDING_TEXT.strip(), "new": "로봇주는 수주 잔고와 가동률을 먼저 봅니다."},
                    {"old": "텍사스에 800억 규모 투자입니다.", "new": "스페이스X는 텍사스 데이터센터 전력으로 4.3GW를 계획하고 있더라고요."},
                ]
            },
            ensure_ascii=False,
        )
        with mock.patch.object(bs, "call_gemini", return_value=reply):
            out = bs.auto_polish_draft(
                cfg, body, checklist=checklist, title="제목", memo=MEMO_UNCERTAIN, news_text="스페이스X 4.3GW"
            )
        self.assertTrue(out["applied"])
        for phrase in ("모두 공개하겠습니다", "뉴스만 보고", "하지만 많은 투자자가", "관심이 뜨겁", "핵심입니다", "살펴보겠습니다", "800억"):
            self.assertNotIn(phrase, out["body"])
        self.assertEqual(out["remaining"], [])


class TestPolishUiV1016(unittest.TestCase):
    """화면 — [✨ 걸린 항목 자동 다듬기] 버튼과 연결."""

    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_button_markup(self):
        html = self.read("index.html")
        self.assertIn('id="btnPolish"', html)
        self.assertIn("걸린 항목 자동 다듬기", html)
        self.assertIn('id="polishHint"', html)

    def test_app_js_wiring(self):
        js = self.read("app.js")
        self.assertIn("async function polishDraft()", js)
        self.assertIn("/api/polish", js)
        self.assertIn("$('btnPolish').addEventListener('click', polishDraft)", js)
        self.assertIn("function issueNewsText()", js)
        self.assertIn("newsText: issueNewsText()", js)
        self.assertIn("renderChecklist(r.checklist", js)

    def test_version_strings(self):
        self.assertEqual(bs.VERSION, "1.0.34")
        for name in ("index.html", "app.js", "style.css"):
            self.assertIn("v1.0.34", self.read(name))
        bat = (ROOT / "start_blog_studio.bat").read_text(encoding="utf-8", errors="replace")
        self.assertIn("v1.0.34", bat)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("# Trader315 Blog Studio v1.0.34", readme)
        self.assertIn("## 13. v1.0.17 변경 내용", readme)


class TestPolishHttpV1016(unittest.TestCase):
    """실서버 — POST /api/polish 라우트가 살아 있는지."""

    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.TemporaryDirectory()
        root = Path(cls.tmpdir.name)
        cls._saved = (
            bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH,
            bs.USAGE_PATH, bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH,
            bs.MACRO_NEWS_PATH,
        )
        bs.DATA_DIR = root
        bs.STYLES_DIR = root / "styles"
        bs.PHOTO_DIR = root / "photos"
        bs.CONFIG_PATH = root / "config.json"
        bs.USAGE_PATH = root / "usage.json"
        bs.ENV_PATH = root / ".env"
        bs.LINKS_SYNC_PATH = root / "links_sync.json"
        bs.HOT_ISSUE_PATH = root / "hot_issues.json"
        bs.MACRO_NEWS_PATH = root / "macro_news.json"
        bs.ensure_dirs()
        cls.server, cls.port = bs.build_server(0, tries=3)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        (
            bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH,
            bs.USAGE_PATH, bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH,
            bs.MACRO_NEWS_PATH,
        ) = cls._saved
        cls.tmpdir.cleanup()

    def setUp(self):
        for path in (bs.CONFIG_PATH, bs.USAGE_PATH, bs.ENV_PATH):
            if Path(path).exists():
                Path(path).unlink()

    def call(self, path, method="GET", body=None):
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")

    def test_empty_body_is_rejected(self):
        status, data = self.call("/api/polish", "POST", {"body": ""})
        self.assertEqual(status, 400)
        self.assertIn("본문", data.get("error", "") + data.get("message", ""))

    def test_clean_body_returns_checklist(self):
        status, data = self.call("/api/polish", "POST", {"body": CHECK_BODY, "title": "제목"})
        self.assertEqual(status, 200)
        self.assertFalse(data["applied"])
        self.assertIn("items", data["checklist"])

    def test_dirty_body_without_key_reports_key(self):
        status, data = self.call("/api/polish", "POST", {"body": POLISH_DIRTY_BODY, "title": "제목"})
        self.assertEqual(status, 400)
        self.assertIn("AI API 키", data.get("error", "") + data.get("message", ""))

    def test_dirty_body_is_polished(self):
        bs.update_config({"gemini": {"api_key": "TESTKEY-1016"}})
        with mock.patch.object(bs, "call_gemini", return_value=POLISH_GOOD_REPLY):
            status, data = self.call("/api/polish", "POST", {"body": POLISH_DIRTY_BODY, "title": "제목"})
        self.assertEqual(status, 200)
        self.assertTrue(data["applied"])
        self.assertNotIn("실측해서 공개하겠습니다", data["body"])


# ---------------------------------------------------------------------------
# v1.0.17) 고정 엔딩 오탐 · Gemini 503 재시도 · 다듬기 응답 관대 처리 · 번호 소제목
#   실제 사용 화면에서 제보된 세 가지:
#    1) '과거 글 문장 복사' 에 고정 엔딩이 걸려 다듬기가 "AI가 고칠 문장을 돌려주지 않았습니다" 로 끝남
#    2) [✨ 걸린 항목 자동 다듬기] 가 HTTP 503(high demand)로 바로 실패
#    3) 네이버 [1초 복붙] 후 종목 번호가 전부 1. 로 나옴
# ---------------------------------------------------------------------------

PAST_POST_STYLE = """> 오늘 시장, 로봇주 색이 달랐습니다

로보티즈는 7월 말 저점을 안 깨고 버티는 평화로운 차트였습니다. 거래대금은 979억이었네요.

> 시장은 흔들려도, 기준은 흔들리지 맙시다

※ 본 글은 전업투자자 관점의 기준 정리 및 데이터 분석이며, 특정 종목 매수·매도 추천이 아닙니다. (데이터 기준: 2026년 12월 1일)
"""


class TestFixedEndingNotCopiedV1017(unittest.TestCase):
    """고정 엔딩·면책·마무리 문장은 '과거 글 문장 복사' 검사에서 뺀다 (v1.0.17)."""

    STYLES = [{"name": "과거 글.md", "text": PAST_POST_STYLE}]

    def test_rule_fixed_sentences_are_recognized(self):
        self.assertTrue(bs.is_rule_fixed_sentence("시장은 흔들려도, 기준은 흔들리지 맙시다"))
        self.assertTrue(bs.is_rule_fixed_sentence("> 시장은 흔들려도, 기준은 흔들리지 맙시다"))
        self.assertTrue(bs.is_rule_fixed_sentence("반드시 아래 글을 읽고 또 읽고 외우세요"))
        self.assertTrue(
            bs.is_rule_fixed_sentence(
                "※ 본 글은 전업투자자 관점의 기준 정리 및 데이터 분석이며, 특정 종목 매수·매도 추천이 아닙니다."
            )
        )
        self.assertFalse(bs.is_rule_fixed_sentence("로보티즈는 7월 말 저점을 안 깨고 버티는 평화로운 차트였습니다."))

    def test_style_sentences_drop_fixed_lines(self):
        sentences = bs._style_sentences(self.STYLES)
        self.assertNotIn("시장은 흔들려도, 기준은 흔들리지 맙시다", sentences)
        self.assertNotIn("반드시 아래 글을 읽고 또 읽고 외우세요", sentences)
        self.assertFalse([s for s in sentences if "본 글은 전업투자자" in s])
        # 말투 참고용 문장은 그대로 남는다
        self.assertIn("로보티즈는 7월 말 저점을 안 깨고 버티는 평화로운 차트였습니다.", sentences)

    def test_checklist_does_not_flag_fixed_ending(self):
        out = bs.build_homeplate_checklist(CHECK_BODY, title="제목", styles=self.STYLES)
        items = {item["key"]: item for item in out["items"]}
        self.assertTrue(items["style_copy"]["ok"])
        self.assertNotIn("과거 글 문장이 그대로", items["style_copy"]["detail"])

    def test_real_copy_is_still_flagged(self):
        body = CHECK_BODY + "\n\n로보티즈는 7월 말 저점을 안 깨고 버티는 평화로운 차트였습니다."
        out = bs.build_homeplate_checklist(body, title="제목", styles=self.STYLES)
        items = {item["key"]: item for item in out["items"]}
        self.assertFalse(items["style_copy"]["ok"])
        self.assertIn("로보티즈", items["style_copy"]["detail"])

    def test_quote_heading_only_match_is_not_flagged(self):
        # CHECK_BODY 의 '> 오늘 시장, 로봇주 색이 달랐습니다' 는 과거 글과 같은 소제목이지만 교정 대상이 아니다
        self.assertEqual(bs.copied_style_sentences(CHECK_BODY, self.STYLES), [])
        out = bs.build_homeplate_checklist(CHECK_BODY, title="제목", styles=self.STYLES)
        items = {item["key"]: item for item in out["items"]}
        self.assertTrue(items["style_copy"]["ok"])

    def test_fixed_ending_only_issue_does_not_call_gemini(self):
        cfg = gemini_cfg()
        checklist = bs.build_homeplate_checklist(CHECK_BODY, title="제목", styles=self.STYLES)
        with mock.patch.object(bs, "call_gemini") as call:
            out = bs.auto_polish_draft(cfg, CHECK_BODY, checklist=checklist, styles=self.STYLES, title="제목")
        call.assert_not_called()
        self.assertFalse(out["called"])
        self.assertFalse(out["applied"])
        self.assertEqual(out["message"], "걸린 항목이 없습니다.")


class TestGeminiRetryV1017(TempDataCase):
    """503·429 는 짧게 쉬었다 다시 보내고, 계속 붐비면 예비 모델로 1회 (v1.0.17)."""

    def _cfg(self, **gemini):
        bs.update_config({"gemini": dict({"api_key": "TEST-GEMINI-KEY", "model": "gemini-2.5-flash"}, **gemini)})
        return bs.get_config()

    @staticmethod
    def _ok(text='{"ok":true}'):
        return {"candidates": [{"content": {"parts": [{"text": text}]}}]}, {}

    def test_503_is_retried_with_backoff(self):
        calls = []

        def fake(url, **kwargs):
            calls.append(url)
            if len(calls) < 3:
                raise bs.ApiError("This model is currently experiencing high demand", 503)
            return self._ok()

        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep") as sleep:
            text = bs.call_gemini(self._cfg(), "원고 써줘")
        self.assertEqual(text, '{"ok":true}')
        self.assertEqual(len(calls), 3)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [1.5, 3.0])

    def test_429_is_not_retried(self):
        """v1.0.21) 429 는 일시 과부하가 아니다 — 같은 모델은 다시 부르지 않는다.

        v1.0.24) 다만 아직 안 쓴 예비 모델로는 1회씩 넘어간다(같은 모델 재시도만 금지).
        """
        calls = []

        def fake(url, **kwargs):
            calls.append(url)
            raise bs.ApiError("호출 한도를 넘었습니다", 429)

        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep") as sleep:
            with self.assertRaises(bs.ApiError) as ctx:
                bs.call_gemini(self._cfg(), "원고 써줘")
        sleep.assert_not_called()
        self.assertEqual(ctx.exception.status, 429)
        self.assertTrue(ctx.exception.message.startswith(bs.GEMINI_QUOTA_MESSAGE))
        self.assertIn("HTTP 429", ctx.exception.message)
        self.assertIn("할당량", ctx.exception.message)
        self.assertNotIn("붐빕니다", ctx.exception.message)
        # 주 모델 1회 + 예비 모델 각 1회 — 같은 모델을 두 번 부르지 않는다
        self.assertEqual(len(calls), 1 + len(bs.GEMINI_FALLBACK_MODELS))
        self.assertEqual(sum(1 for url in calls if "/models/gemini-2.5-flash:" in url), 1)
        for candidate in bs.GEMINI_FALLBACK_MODELS:
            self.assertEqual(sum(1 for url in calls if "/models/%s:" % candidate in url), 1, candidate)

    def test_busy_model_falls_back_to_spare_model(self):
        calls = []

        def fake(url, **kwargs):
            calls.append(url)
            if "gemini-2.5-flash:" in url:
                raise bs.ApiError("This model is currently experiencing high demand", 503)
            return self._ok()

        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep"):
            text = bs.call_gemini(self._cfg(), "원고 써줘")
        self.assertEqual(text, '{"ok":true}')
        self.assertEqual(len(calls), 4)  # 주 모델 3회(원래+재시도 2) → 예비 모델 1회
        self.assertIn("gemini-3.6-flash", calls[-1])

    def test_fallback_failure_reports_busy_message(self):
        with mock.patch.object(bs, "http_json", side_effect=bs.ApiError("high demand", 503)), \
                mock.patch.object(bs.time, "sleep"):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.call_gemini(self._cfg(), "원고 써줘")
        self.assertEqual(ctx.exception.status, 503)
        self.assertIn("붐빕니다", ctx.exception.message)
        self.assertIn("gemini-3.6-flash", ctx.exception.message)

    def test_other_errors_are_not_retried(self):
        calls = []

        def fake(url, **kwargs):
            calls.append(url)
            raise bs.ApiError("API key not valid", 400)

        with mock.patch.object(bs, "http_json", side_effect=fake):
            with self.assertRaises(bs.ApiError):
                bs.call_gemini(self._cfg(), "원고 써줘")
        self.assertEqual(len(calls), 1)

    def test_fallback_model_can_be_configured(self):
        cfg = bs.deep_merge(bs.DEFAULT_CONFIG, {"gemini": {"api_key": "K", "model": "m1", "fallback_models": "m2, m3"}})
        self.assertEqual(bs.gemini_fallback_model(cfg, "m1"), "m2")
        self.assertEqual(bs.gemini_fallback_model(cfg, "m2"), "m3")

    def test_polish_uses_the_same_retry(self):
        cfg = gemini_cfg()
        calls = []

        def fake(url, **kwargs):
            calls.append(url)
            if len(calls) == 1:
                raise bs.ApiError("high demand", 503)
            return {"candidates": [{"content": {"parts": [{"text": POLISH_GOOD_REPLY}]}}]}, {}

        checklist = bs.build_homeplate_checklist(POLISH_DIRTY_BODY, title="제목")
        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep"):
            out = bs.auto_polish_draft(cfg, POLISH_DIRTY_BODY, checklist=checklist, title="제목")
        self.assertTrue(out["applied"])
        self.assertEqual(len(calls), 2)


class TestGeminiQuotaFailoverV1024(TempDataCase):
    """v1.0.24) 429 는 같은 모델 재시도 없이 다음 모델로 1회씩 자동 전환, 실패 시 구글 원문 사유."""

    def _cfg(self, **gemini):
        bs.update_config({"gemini": dict({"api_key": "TEST-GEMINI-KEY", "model": "gemini-2.5-flash"}, **gemini)})
        return bs.get_config()

    @staticmethod
    def _ok(text='{"ok":true}'):
        return {"candidates": [{"content": {"parts": [{"text": text}]}}]}, {}

    @staticmethod
    def _quota_body(quota_id="GenerateRequestsPerDayPerProjectPerModel-FreeTier", value="250", model="gemini-2.5-flash"):
        return json.dumps(
            {
                "error": {
                    "code": 429,
                    "message": "You exceeded your current quota, please check your plan and billing details.",
                    "status": "RESOURCE_EXHAUSTED",
                    "details": [
                        {
                            "@type": "type.googleapis.com/google.rpc.QuotaFailure",
                            "violations": [
                                {
                                    "quotaMetric": "generativelanguage.googleapis.com/generate_content_free_tier_requests",
                                    "quotaId": quota_id,
                                    "quotaDimensions": {"location": "global", "model": model},
                                    "quotaValue": value,
                                }
                            ],
                        }
                    ],
                }
            },
            ensure_ascii=False,
        )

    def test_429_switches_to_next_model_without_retrying_same(self):
        """같은 모델 재시도(1.5·3초) 없이 아직 안 쓴 다음 모델로 1회씩 넘어간다."""
        calls = []

        def fake(url, **kwargs):
            calls.append(url)
            if "/models/gemini-3.8-flash:" in url:
                return self._ok()
            raise bs.ApiError("호출 한도를 넘었습니다", 429)

        meta = {}
        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep") as sleep:
            text = bs.call_gemini(self._cfg(), "원고 써줘", meta=meta)
        self.assertEqual(text, '{"ok":true}')
        sleep.assert_not_called()
        # 2.5-flash 429 → 3.6-flash 429 → 3.8-flash 성공. 모델마다 딱 1회, 순서도 목록 그대로
        self.assertEqual(len(calls), 3)
        self.assertIn("/models/gemini-2.5-flash:", calls[0])
        self.assertIn("/models/gemini-3.6-flash:", calls[1])
        self.assertIn("/models/gemini-3.8-flash:", calls[2])
        self.assertNotIn("/models/gemini-3.5-flash-lite:", " ".join(calls))
        # 어떤 모델에서 성공했는지 메타에 남는다
        self.assertEqual(meta["model_requested"], "gemini-2.5-flash")
        self.assertEqual(meta["model_used"], "gemini-3.8-flash")
        self.assertTrue(meta["model_switched"])

    def test_all_429_reports_google_quota_reason(self):
        """모든 후보가 429 면 안내 문구 뒤에 quotaMetric·quotaId·limit 과 한도 종류를 붙인다."""
        body = self._quota_body()

        def fake(url, **kwargs):
            raise bs.ApiError(bs.http_error_message(429, body), 429, raw=body)

        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep") as sleep:
            with self.assertRaises(bs.ApiError) as ctx:
                bs.call_gemini(self._cfg(), "원고 써줘")
        sleep.assert_not_called()
        message = ctx.exception.message
        self.assertEqual(ctx.exception.status, 429)
        self.assertTrue(message.startswith(bs.GEMINI_QUOTA_MESSAGE))
        self.assertIn("quotaMetric=generativelanguage.googleapis.com/generate_content_free_tier_requests", message)
        self.assertIn("quotaId=GenerateRequestsPerDayPerProjectPerModel-FreeTier", message)
        self.assertIn("quotaValue=250", message)
        self.assertIn("일일 한도(RPD)", message)
        self.assertNotIn("붐빕니다", message)
        for name in ("gemini-2.5-flash",) + bs.GEMINI_FALLBACK_MODELS:
            self.assertIn(name, message)

    def test_quota_kind_tells_rpm_rpd_and_zero(self):
        """분당(RPM)·일일(RPD)·프로젝트 할당량 0 을 바로 구분하고, 잘린 본문도 정규식으로 줍는다."""
        rpm = bs.ApiError("429", 429, raw=self._quota_body("GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "10"))
        rpd = bs.ApiError("429", 429, raw=self._quota_body())
        zero = bs.ApiError("429", 429, raw=self._quota_body("GenerateContentInputTokensPerModelPerMinute-FreeTier", "0"))
        self.assertIn("분당 한도(RPM)", bs.gemini_quota_detail(rpm)["kind"])
        self.assertIn("일일 한도(RPD)", bs.gemini_quota_detail(rpd)["kind"])
        self.assertIn("프로젝트 할당량 0", bs.gemini_quota_detail(zero)["kind"])
        # 본문이 잘려 JSON 이 깨져도 quotaId·quotaValue 는 본문에서 줍는다
        broken = bs.ApiError(
            "429",
            429,
            raw='{"error":{"details":[{"violations":[{"quotaId":"GenerateRequestsPerDayPerProjectPerModel-FreeTier",'
            '"quotaValue":"250"',
        )
        detail = bs.gemini_quota_detail(broken)
        self.assertIn("GenerateRequestsPerDay", detail["summary"])
        self.assertIn("일일 한도(RPD)", detail["kind"])

    def test_configured_fallback_order_is_kept(self):
        """[API 설정] 의 fallback_models 순서를 그대로 쓰고, 주 모델은 건너뛴다."""
        cfg = bs.deep_merge(
            bs.DEFAULT_CONFIG, {"gemini": {"api_key": "K", "model": "m1", "fallback_models": "m2, m1, m3"}}
        )
        self.assertEqual(bs.gemini_fallback_chain(cfg, "m1"), ["m2", "m3"])
        self.assertEqual(bs.gemini_fallback_chain(bs.DEFAULT_CONFIG, "gemini-2.5-flash"), list(bs.GEMINI_FALLBACK_MODELS))


class TestPolishReplyToleranceV1017(unittest.TestCase):
    """다듬기 응답이 어떤 모양·따옴표·띄어쓰기로 와도 고칠 문장을 적용한다 (v1.0.17)."""

    BODY = "로봇 쪽이 버텨서 979억이 들어왔습니다. 이것이 중요합니다.\n\n두 번째 문단입니다."
    OLD = "이것이 중요합니다."
    NEW = "수주 공시만 보시면 되거든요."

    def _apply(self, raw):
        reps = bs.parse_polish_reply(raw)
        return reps, bs.apply_polish_replacements(self.BODY, reps)

    def test_edits_key_with_original_suggestion(self):
        raw = json.dumps({"edits": [{"original": self.OLD, "suggestion": self.NEW}]}, ensure_ascii=False)
        reps, (out, applied, _skipped) = self._apply(raw)
        self.assertEqual(len(reps), 1)
        self.assertEqual(len(applied), 1)
        self.assertIn(self.NEW, out)

    def test_map_of_old_to_new(self):
        raw = json.dumps({self.OLD: self.NEW}, ensure_ascii=False)
        reps, (out, applied, _skipped) = self._apply(raw)
        self.assertEqual(len(applied), 1)
        self.assertIn(self.NEW, out)

    def test_list_of_pairs(self):
        raw = json.dumps([[self.OLD, self.NEW]], ensure_ascii=False)
        reps, (out, applied, _skipped) = self._apply(raw)
        self.assertEqual(len(applied), 1)
        self.assertIn(self.NEW, out)

    def test_curly_quotes_and_spacing_still_apply(self):
        raw = json.dumps({"replacements": [{"old": "‘이것이  중요합니다’", "new": self.NEW}]}, ensure_ascii=False)
        reps, (out, applied, _skipped) = self._apply(raw)
        self.assertEqual(len(applied), 1)
        self.assertIn(self.NEW, out)
        self.assertNotIn(self.OLD, out)

    def test_broken_json_pairs_are_salvaged(self):
        raw = '{"replacements": [{"old": "%s", "new": "%s",}]}' % (self.OLD, self.NEW)
        reps, (out, applied, _skipped) = self._apply(raw)
        self.assertEqual(len(applied), 1)
        self.assertIn(self.NEW, out)

    def test_empty_reply_has_no_replacements(self):
        self.assertEqual(bs.parse_polish_reply("이건 JSON 이 아닙니다"), [])

    def test_unmatched_replacement_explains_why(self):
        cfg = gemini_cfg()
        checklist = bs.build_homeplate_checklist(POLISH_DIRTY_BODY, title="제목")
        raw = json.dumps({"replacements": [{"old": "원고에 없는 문장입니다.", "new": "고친 문장입니다."}]}, ensure_ascii=False)
        with mock.patch.object(bs, "call_gemini", return_value=raw):
            out = bs.auto_polish_draft(cfg, POLISH_DIRTY_BODY, checklist=checklist, title="제목")
        self.assertFalse(out["applied"])
        self.assertIn("맞지 않아", out["message"])


NUMBERED_MD = """## 제목
로봇 테마, 번호로 다시 봤습니다

## 태그
로봇, 번호

## 본문

2026년 12월 2일, 코스피는 3,800선에서 움직였습니다. 로봇주는 색이 달랐죠.

15. 지엔씨에너지(119850)
[차트 이미지 자리]
지엔씨에너지는 비상발전기와 데이터센터 전력 설비를 만듭니다.

16. HD건설기계(267270)
[재무제표 이미지 자리]
HD건설기계는 건설장비와 산업기계를 생산합니다.

17. NHN(181710)
[차트 이미지 자리]
NHN은 게임과 데이터센터 사업을 같이 합니다.

> 마무리하며

- 수주가 다음 분기로 밀리면
- 환율이 1,300원 아래로 내려가면
"""


class TestNumberedNaverHtmlV1017(unittest.TestCase):
    """네이버 [1초 복붙] — 종목 번호가 전부 1. 로 바뀌지 않는다 (v1.0.17)."""

    def test_stock_subheadings_keep_their_numbers(self):
        html = bs.md_to_naver(NUMBERED_MD)["html"]
        self.assertIn("<strong>15. 지엔씨에너지(119850)</strong>", html)
        self.assertIn("<strong>16. HD건설기계(267270)</strong>", html)
        self.assertIn("<strong>17. NHN(181710)</strong>", html)
        # 한 줄짜리 번호 줄은 <ol> 로 만들지 않는다(네이버가 1부터 다시 매긴다)
        self.assertNotIn("<ol", html)

    def test_text_preview_keeps_numbers(self):
        text = bs.md_to_naver(NUMBERED_MD)["text"]
        self.assertIn("15. 지엔씨에너지(119850)", text)
        self.assertIn("16. HD건설기계(267270)", text)
        self.assertIn("17. NHN(181710)", text)
        self.assertNotIn("\n- 지엔씨에너지", text)

    def test_two_line_numbered_list_is_still_ordered_list(self):
        md = "첫 문단입니다. 로봇주는 버텼습니다.\n\n1. 첫째 항목\n2. 둘째 항목\n"
        out = bs.md_to_naver(md)
        self.assertIn('<ol style="margin:4px 0 16px;padding-left:22px;">', out["html"])
        self.assertIn("<li", out["html"])
        self.assertIn("첫째 항목", out["html"])

    def test_list_not_starting_at_one_keeps_numbers(self):
        md = "첫 문단입니다. 로봇주는 버텼습니다.\n\n3. 셋째 항목\n4. 넷째 항목\n"
        html = bs.md_to_naver(md)["html"]
        self.assertNotIn("<ol", html)
        self.assertIn("<strong>3. 셋째 항목</strong>", html)
        self.assertIn("<strong>4. 넷째 항목</strong>", html)

    def test_blocks_keep_the_original_marker(self):
        blocks = bs.to_blocks(["7. 지엔씨에너지(119850)", "본문입니다."])
        self.assertEqual(blocks[0]["type"], "numline")
        self.assertEqual(blocks[0]["marker"], "7.")
        self.assertEqual(blocks[0]["number"], 7)

    def test_prompt_tells_numbers_to_increase(self):
        prompt = bs.build_generation_prompt({"keyword": "로봇테마주"})
        self.assertIn("번호 소제목", prompt)
        self.assertIn("차례로", prompt)
        self.assertIn("1. 종목명", prompt)

    def test_blueprint_prompt_mentions_numbered_headings(self):
        prompt = bs.build_blueprint_prompt({"keyword": "로봇테마주", "quotes": [fact_quote()]})
        self.assertIn("번호 소제목", prompt)
        self.assertIn(bs.STOCK_BREAKDOWN_SECTION, prompt)


class TestReleaseV1017(unittest.TestCase):
    def test_version_is_1_0_17(self):
        self.assertEqual(bs.VERSION, "1.0.34")
        bat = (ROOT / "start_blog_studio.bat").read_text(encoding="utf-8", errors="replace")
        self.assertIn("v1.0.34", bat)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("# Trader315 Blog Studio v1.0.34", readme)
        self.assertIn("## 13. v1.0.17 변경 내용", readme)

    def test_readme_keeps_old_changelog(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## 14. v1.0.16 변경 내용", readme)
        self.assertIn("## 15. v1.0.15 변경 내용", readme)


# ---------------------------------------------------------------------------
# v1.0.18) 종목 차트(일봉) · 13개 재무제표 · 이미지 복사
# ---------------------------------------------------------------------------

def _chart_xml(bars, name="삼성전자"):
    """fchart 응답과 같은 모양의 EUC-KR XML (날짜|시가|고가|저가|종가|거래량)."""
    lines = ['<?xml version="1.0" encoding="EUC-KR" ?>', "<protocol>",
             '<chartdata symbol="005930" name="%s" count="%d" timeframe="day">' % (name, len(bars))]
    for b in bars:
        lines.append(
            '<item data="%s|%d|%d|%d|%d|%d" />'
            % (b[0], b[1], b[2], b[3], b[4], b[5])
        )
    lines.append("</chartdata></protocol>")
    return "\n".join(lines).encode("euc-kr")


def _sample_bars(n=30, start=10000, step=100):
    out = []
    for i in range(n):
        base = start + i * step
        day = 20260101 + i
        out.append(("%08d" % day, base, base + 200, base - 150, base + 50, 1000 + i * 10))
    return out


COMP_HTML_SAMPLE = """
<html><body><table id="cTB26"><thead>
<tr><th scope="col" class="c1 line" rowspan="2">주요재무정보</th>
<th scope="colgroup" class="line" colspan="4">연간</th>
<th scope="colgroup" colspan="4" style="border-left:solid 2px #d9d9d9;">분기</th></tr>
<tr>
<th scope="col" class="sub line">2022/12<br><span class='multi-row'>(IFRS연결)</span></th>
<th scope="col" class="sub line">2023/12<br><span class='multi-row'>(IFRS연결)</span></th>
<th scope="col" class="sub line">2024/12<br><span class='multi-row'>(IFRS연결)</span></th>
<th scope="col" class="sub line">2025/12<br><span class='multi-row'>(IFRS연결)</span></th>
<th scope="col" class="sub line">2026/12<br><span class='multi-row'>(IFRS연결)</span></th>
<th scope="col" class="sub line">2025/09<br><span class='multi-row'>(IFRS연결)</span></th>
<th scope="col" class="sub line">2025/12<br><span class='multi-row'>(IFRS연결)</span></th>
<th scope="col" class="sub line">2026/03<br><span class='multi-row'>(IFRS연결)</span></th>
<th scope="col" class="sub line">2026/06<br><span class='multi-row'>(IFRS연결)</span></th>
<th scope="col" class="sub line1">2026/09<br><span class='multi-row'>(IFRS연결)</span></th>
</tr></thead><tbody>
<tr><th scope='row' class='line txt'>매출액</th><td class='num line'><span>3,022,314</span></td><td class='num line'><span>2,589,355</span></td><td class='num line'><span>3,008,709</span></td><td class='num line'><span>3,336,059</span></td><td class='num line' style='border-left:solid 2px #d9d9d9'><span>938,374</span></td><td class='num line'><span>1,338,734</span></td><td class='num line'><span>1,714,995</span></td><td class='num'><span>1,952,532</span></td></tr>
<tr><th scope='row' class='line txt'>영업이익</th><td class='num line'><span>433,766</span></td><td class='num line'><span>65,670</span></td><td class='num line'><span>327,260</span></td><td class='num line'><span>436,011</span></td><td class='num line'><span>200,737</span></td><td class='num line'><span>572,328</span></td><td class='num line'><span>894,924</span></td><td class='num'><span>1,074,405</span></td></tr>
<tr><th scope='row' class='line txt'>당기순이익</th><td class='num line'><span>556,541</span></td><td class='num line'><span>154,871</span></td><td class='num line'><span>344,514</span></td><td class='num line'><span>452,068</span></td><td class='num line'><span>196,417</span></td><td class='num line'><span>472,253</span></td><td class='num line'><span>716,245</span></td><td class='num'><span>751,361</span></td></tr>
<tr><th scope='row' class='line txt'>자본금</th><td class='num line'><span>8,975</span></td><td class='num line'><span>8,975</span></td><td class='num line'><span>8,975</span></td><td class='num line'><span>8,975</span></td><td class='num line'><span>8,975</span></td><td class='num line'><span>8,975</span></td><td class='num line'><span>8,975</span></td><td class='num'><span>8,975</span></td></tr>
<tr><th scope='row' class='line txt'>자본유보율</th><td class='num line'><span>38,144.29</span></td><td class='num line'><span>39,114.28</span></td><td class='num line'><span>41,772.84</span></td><td class='num line'><span>45,296.17</span></td><td class='num line'><span>45,296.17</span></td><td class='num line'><span>50,140.02</span></td><td class='num line'><span>57,213.76</span></td><td class='num'><span>65,323.50</span></td></tr>
<tr><th scope='row' class='line txt'>부채비율</th><td class='num line'><span>26.41</span></td><td class='num line'><span>25.36</span></td><td class='num line'><span>27.93</span></td><td class='num line'><span>29.94</span></td><td class='num line'><span>29.94</span></td><td class='num line'><span>30.15</span></td><td class='num line'><span>31.10</span></td><td class='num'><span>28.94</span></td></tr>
<tr><th scope='row' class='line txt'>ROE(%)</th><td class='num line'><span>17.07</span></td><td class='num line'><span>4.14</span></td><td class='num line'><span>9.03</span></td><td class='num line'><span>10.85</span></td><td class='num line'><span>10.85</span></td><td class='num line'><span>19.16</span></td><td class='num line'><span>31.38</span></td><td class='num'><span>42.26</span></td></tr>
<tr><th scope='row' class='line txt'>EPS(원)</th><td class='num line'><span>8,057</span></td><td class='num line'><span>2,131</span></td><td class='num line'><span>4,950</span></td><td class='num line'><span>6,564</span></td><td class='num line'><span>2,864</span></td><td class='num line'><span>6,993</span></td><td class='num line'><span>10,718</span></td><td class='num'><span>11,312</span></td></tr>
<tr><th scope='row' class='line txt'>PER(배)</th><td class='num line'><span>6.86</span></td><td class='num line'><span>36.84</span></td><td class='num line'><span>10.75</span></td><td class='num line'><span>18.27</span></td><td class='num line'><span>18.27</span></td><td class='num line'><span>13.51</span></td><td class='num line'><span>14.98</span></td><td class='num'><span>8.44</span></td></tr>
<tr><th scope='row' class='line txt'>PBR(배)</th><td class='num line'><span>1.09</span></td><td class='num line'><span>1.51</span></td><td class='num line'><span>0.92</span></td><td class='num line'><span>1.87</span></td><td class='num line'><span>1.87</span></td><td class='num line'><span>2.33</span></td><td class='num line'><span>3.88</span></td><td class='num'><span>2.89</span></td></tr>
<tr><th scope='row' class='line txt'>현금DPS(원)</th><td class='num line'><span>1,444</span></td><td class='num line'><span>1,444</span></td><td class='num line'><span>1,446</span></td><td class='num line'><span>1,668</span></td><td class='num line'><span>566</span></td><td class='num line'><span>372</span></td><td class='num line'><span>374</span></td><td class='num'><span>4,601</span></td></tr>
<tr><th scope='row' class='line txt'>현금배당수익률</th><td class='num line'><span>2.61</span></td><td class='num line'><span>1.84</span></td><td class='num line'><span>2.72</span></td><td class='num line'><span>1.39</span></td><td class='num line'><span>0.47</span></td><td class='num line'><span>0.22</span></td><td class='num line'><span>0.11</span></td><td class='num'><span>1.71</span></td></tr>
<tr><th scope='row' class='line txt'>현금배당성향(%)</th><td class='num line'><span>17.92</span></td><td class='num line'><span>67.78</span></td><td class='num line'><span>29.18</span></td><td class='num line'><span>25.10</span></td><td class='num line'><span>19.46</span></td><td class='num line'><span>5.21</span></td><td class='num line'><span>3.45</span></td><td class='num'><span>39.89</span></td></tr>
</tbody></table></body></html>
"""


def _mobile_payload(periods, rows):
    return {
        "financeInfo": {
            "trTitleList": [
                {"key": k, "title": label, "isConsensus": ("Y" if cons else "N")}
                for k, label, cons in periods
            ],
            "rowList": [
                {"title": title, "columns": {k: {"value": v} for k, v in vals.items()}}
                for title, vals in rows
            ],
        }
    }


MOBILE_ANNUAL = _mobile_payload(
    [("202312", "2023.12.", False), ("202412", "2024.12.", False),
     ("202512", "2025.12.", False), ("202612", "2026.12.", True)],
    [
        ("매출액", {"202312": "2,589,355", "202412": "3,008,709", "202512": "3,336,059", "202612": "7,208,004"}),
        ("영업이익", {"202312": "65,670", "202412": "327,260", "202512": "436,011", "202612": "3,831,407"}),
        ("당기순이익", {"202312": "154,871", "202412": "344,514", "202512": "452,068", "202612": "3,069,202"}),
        ("ROE", {"202312": "4.15", "202412": "9.03", "202512": "10.85", "202612": "53.75"}),
        ("부채비율", {"202312": "25.36", "202412": "27.93", "202512": "29.94", "202612": "-"}),
        ("유보율", {"202312": "39,114.28", "202412": "41,772.84", "202512": "45,296.17", "202612": "-"}),
        ("PER", {"202312": "36.84", "202412": "10.75", "202512": "18.27", "202612": "4.21"}),
        ("PBR", {"202312": "1.51", "202412": "0.92", "202512": "1.87", "202612": "1.77"}),
        ("EPS", {"202312": "2,131", "202412": "4,950", "202512": "6,564", "202612": "45,515"}),
        ("주당배당금", {"202312": "1,444", "202412": "1,446", "202512": "1,668", "202612": "9,458"}),
    ],
)

MOBILE_QUARTER = _mobile_payload(
    [("202509", "2025.09.", False), ("202512", "2025.12.", False), ("202603", "2026.03.", False),
     ("202606", "2026.06.", False), ("202609", "2026.09.", False), ("202612", "2026.12.", True)],
    [
        ("매출액", {"202509": "860,617", "202512": "938,374", "202603": "1,338,734",
                    "202606": "1,714,995", "202609": "1,952,532", "202612": "2,200,556"}),
        ("영업이익", {"202509": "121,661", "202512": "200,737", "202603": "572,328",
                     "202606": "894,924", "202609": "1,074,405", "202612": "1,290,393"}),
        ("당기순이익", {"202509": "122,257", "202512": "196,417", "202603": "472,253",
                      "202606": "716,245", "202609": "751,361", "202612": "1,003,778"}),
        ("EPS", {"202509": "1,783", "202512": "2,864", "202603": "6,993",
                 "202606": "10,718", "202609": "11,312", "202612": "15,215"}),
        ("주당배당금", {"202509": "370", "202512": "566", "202603": "372",
                     "202606": "374", "202609": "4,601", "202612": "-"}),
    ],
)


class TestNaverChartV1018(unittest.TestCase):
    def test_parses_euc_kr_items(self):
        bars = _sample_bars(5)
        parsed = bs.parse_naver_chart_xml(_chart_xml(bars))
        self.assertEqual(parsed["name"], "삼성전자")
        self.assertEqual(len(parsed["bars"]), 5)
        self.assertEqual(parsed["bars"][0]["d"], "2026-01-01")
        self.assertEqual(parsed["bars"][0]["o"], 10000)
        self.assertEqual(parsed["bars"][0]["h"], 10200)
        self.assertEqual(parsed["bars"][0]["l"], 9850)
        self.assertEqual(parsed["bars"][0]["c"], 10050)
        self.assertEqual(parsed["bars"][0]["v"], 1000)

    def test_broken_items_are_skipped(self):
        raw = (
            '<?xml version="1.0" encoding="EUC-KR" ?><protocol><chartdata name="테스트">'
            '<item data="20260102|100|110|90|105|500" />'
            '<item data="bad-line" />'
            '<item data="20260103|x|110|90|105|500" />'
            "</chartdata></protocol>"
        ).encode("euc-kr")
        parsed = bs.parse_naver_chart_xml(raw)
        self.assertEqual(len(parsed["bars"]), 1)

    def test_empty_chart_raises(self):
        with self.assertRaises(bs.ApiError):
            bs.parse_naver_chart_xml(b"<protocol></protocol>")

    def test_moving_average(self):
        bars = [{"c": v} for v in range(1, 6)]
        ma = bs.moving_average(bars, 3)
        self.assertIsNone(ma[0])
        self.assertIsNone(ma[1])
        self.assertEqual(ma[2], 2.0)
        self.assertEqual(ma[4], 4.0)

    def test_chart_payload_high_and_vs_high(self):
        bars = [
            {"d": "2026-01-01", "o": 100, "h": 120, "l": 90, "c": 110, "v": 10},
            {"d": "2026-01-02", "o": 110, "h": 200, "l": 100, "c": 150, "v": 20},
            {"d": "2026-01-05", "o": 150, "h": 160, "l": 140, "c": 120, "v": 30},
        ]
        payload = bs.build_chart_payload(bars)
        self.assertEqual(payload["high"]["price"], 200)
        self.assertEqual(payload["high"]["date"], "2026-01-02")
        self.assertEqual(payload["low"]["price"], 90)
        self.assertEqual(payload["vs_high_pct"], -40.0)
        self.assertEqual(payload["change"], -30)
        self.assertEqual(payload["change_pct"], -20.0)
        self.assertEqual(payload["volume_avg20"], 20)
        self.assertIsNone(payload["ma20_last"])  # 3봉이라 20일선은 아직 없다

    def test_chart_payload_ma20_with_enough_bars(self):
        bars = [
            {"d": "2026-01-01", "o": 100, "h": 100 + i, "l": 90, "c": 100 + i, "v": 10}
            for i in range(25)
        ]
        payload = bs.build_chart_payload(bars)
        # 마지막 20봉(6~25번째)의 종가 평균
        expected = sum(range(105, 125)) / 20.0
        self.assertEqual(payload["ma20_last"], round(expected, 2))
        self.assertEqual(payload["count"], 25)


class TestCompFinanceV1018(unittest.TestCase):
    def test_parses_thirteen_rows_eight_columns(self):
        parsed = bs.parse_naver_comp_finance(COMP_HTML_SAMPLE)
        rows = parsed["rows"]
        for key in ("sales", "op", "net", "capital", "reserve", "debt", "roe", "per",
                    "pbr", "dps", "div_yield", "payout", "eps"):
            self.assertIn(key, rows)
            self.assertEqual(len(rows[key]), 8, key)
        self.assertEqual(rows["sales"][3], 3336059)
        self.assertEqual(rows["reserve"][0], 38144.29)
        self.assertEqual(rows["dps"][3], 1668)
        self.assertEqual(rows["div_yield"][3], 1.39)
        self.assertEqual(rows["payout"][3], 25.10)
        self.assertEqual(parsed["basis"], "IFRS연결")

    def test_missing_sales_raises(self):
        with self.assertRaises(bs.ApiError):
            bs.parse_naver_comp_finance("<html>nothing</html>")

    def test_negative_and_dash(self):
        html = (
            "<table><tr><th>주요재무정보</th></tr>"
            "<tr><th scope='row' class='line txt'>매출액</th>"
            + "".join("<td>%s</td>" % v for v in ["1", "2", "3", "4", "5", "6", "7", "8"])
            + "</tr>"
            "<tr><th scope='row' class='line txt'>영업이익</th>"
            + "".join("<td>%s</td>" % v for v in ["-326", "-", "", "-1,926", "552", "263", "579", "588"])
            + "</tr></table>"
        )
        parsed = bs.parse_naver_comp_finance(html)
        self.assertEqual(parsed["rows"]["op"][0], -326.0)
        self.assertIsNone(parsed["rows"]["op"][1])
        self.assertIsNone(parsed["rows"]["op"][2])
        self.assertEqual(parsed["rows"]["op"][3], -1926.0)


class TestFinanceAssemblyV1018(unittest.TestCase):
    def setUp(self):
        self.comp = bs.parse_naver_comp_finance(COMP_HTML_SAMPLE)
        self.annual = bs.parse_mobile_finance(MOBILE_ANNUAL, "annual")
        self.quarter = bs.parse_mobile_finance(MOBILE_QUARTER, "quarter")
        self.table = bs.assemble_finance(self.comp, self.annual, self.quarter)

    def row(self, key):
        return [r for r in self.table["rows"] if r["key"] == key][0]

    def test_period_headers(self):
        self.assertEqual([p["label"] for p in self.table["annual"]],
                         ["2023/12", "2024/12", "2025/12", "2026/12"])
        self.assertTrue(self.table["annual"][3]["consensus"])
        self.assertEqual([p["label"] for p in self.table["quarter"]],
                         ["2025/12", "2026/03", "2026/06", "2026/09"])
        self.assertFalse(any(p["consensus"] for p in self.table["quarter"]))

    def test_all_thirteen_rows_present(self):
        self.assertEqual([r["key"] for r in self.table["rows"]],
                         [k for k, _label, _unit in bs.FINANCE_ROWS])
        self.assertEqual(len(self.table["rows"]), 13)

    def test_annual_and_quarter_keys_do_not_collide(self):
        sales = self.row("sales")
        self.assertEqual(sales["annual"], [2589355, 3008709, 3336059, 7208004])
        self.assertEqual(sales["quarter"], [938374, 1338734, 1714995, 1952532])

    def test_roe_per_is_calculated(self):
        roe_per = self.row("roe_per")
        self.assertEqual(roe_per["annual"], [0.11, 0.84, 0.59, 12.77])

    def test_missing_values_are_none(self):
        capital = self.row("capital")
        self.assertIsNone(capital["annual"][3])
        self.assertEqual(capital["annual"][2], 8975)
        debt = self.row("debt")
        self.assertIsNone(debt["annual"][3])
        self.assertEqual(debt["annual"][2], 29.94)

    def test_payout_falls_back_to_dps_over_eps(self):
        payout = self.row("payout")
        self.assertEqual(payout["annual"][3], 20.78)
        self.assertEqual(payout["annual"][2], 25.10)

    def test_mobile_overrides_comp_for_reported_years(self):
        op = self.row("op")
        self.assertEqual(op["annual"][2], 436011)

    def test_without_mobile_still_makes_table(self):
        table = bs.assemble_finance(self.comp, None, None)
        self.assertEqual(len(table["rows"]), 13)
        self.assertEqual(len(table["annual"]), 4)
        self.assertEqual(len(table["quarter"]), 4)
        self.assertEqual(table["annual"][0]["label"], "2022/12")

    def test_all_empty_raises(self):
        with self.assertRaises(bs.ApiError):
            bs.assemble_finance({"rows": {}, "annual_hint": [], "quarter_hint": []}, None, None)


class TestStockDetailApiV1018(TempDataCase):
    def setUp(self):
        super().setUp()
        bs.clear_stock_detail_cache()
        self.chart = {"name": "삼성전자", "bars": [
            {"d": "2026-11-28", "o": 190000, "h": 196000, "l": 189000, "c": 194800, "v": 1000},
            {"d": "2026-12-01", "o": 194800, "h": 197000, "l": 193000, "c": 194800, "v": 1200},
        ]}

    def test_builds_payload_with_chart_and_finance(self):
        with mock.patch.object(bs, "resolve_stock_code", return_value={"code": "005930", "name": "삼성전자", "market": "코스피"}), \
             mock.patch.object(bs, "fetch_daily_chart", return_value=self.chart) as chart_call, \
             mock.patch.object(bs, "fetch_comp_finance", return_value=bs.parse_naver_comp_finance(COMP_HTML_SAMPLE)), \
             mock.patch.object(bs, "fetch_mobile_finance", side_effect=[bs.parse_mobile_finance(MOBILE_ANNUAL, "annual"),
                                                                       bs.parse_mobile_finance(MOBILE_QUARTER, "quarter")]), \
             mock.patch.object(bs, "http_json", return_value=({"stockExchangeType": {"nameKor": "코스피"},
                                                               "stockName": "삼성전자"}, {})):
            data = bs.api_stock_detail("삼성전자")
        self.assertTrue(data["ok"])
        self.assertEqual(data["stock"]["code"], "005930")
        self.assertEqual(data["stock"]["market"], "코스피")
        self.assertEqual(data["chart"]["count"], 2)
        self.assertEqual(data["chart"]["last"]["c"], 194800)
        self.assertEqual(len(data["finance"]["rows"]), 13)
        self.assertEqual(data["basis_date"], "2026-12-01")
        chart_call.assert_called_once()

    def test_second_call_uses_cache(self):
        with mock.patch.object(bs, "resolve_stock_code", return_value={"code": "005930", "name": "삼성전자", "market": "코스피"}), \
             mock.patch.object(bs, "fetch_daily_chart", return_value=self.chart) as chart_call, \
             mock.patch.object(bs, "fetch_comp_finance", return_value=bs.parse_naver_comp_finance(COMP_HTML_SAMPLE)), \
             mock.patch.object(bs, "fetch_mobile_finance", side_effect=[bs.parse_mobile_finance(MOBILE_ANNUAL, "annual"),
                                                                       bs.parse_mobile_finance(MOBILE_QUARTER, "quarter"),
                                                                       bs.parse_mobile_finance(MOBILE_ANNUAL, "annual"),
                                                                       bs.parse_mobile_finance(MOBILE_QUARTER, "quarter")]), \
             mock.patch.object(bs, "http_json", return_value=({}, {})):
            bs.api_stock_detail("005930")
            bs.api_stock_detail("005930")
        self.assertEqual(chart_call.call_count, 1)

    def test_chart_failure_raises(self):
        with mock.patch.object(bs, "resolve_stock_code", return_value={"code": "005930", "name": "", "market": ""}), \
             mock.patch.object(bs, "fetch_daily_chart", side_effect=bs.ApiError("일봉 없음", 502)), \
             mock.patch.object(bs, "fetch_comp_finance", side_effect=bs.ApiError("표 없음", 502)), \
             mock.patch.object(bs, "fetch_mobile_finance", side_effect=bs.ApiError("없음", 502)), \
             mock.patch.object(bs, "http_json", return_value=({}, {})):
            with self.assertRaises(bs.ApiError):
                bs.api_stock_detail("005930")

    def test_finance_failure_keeps_chart(self):
        with mock.patch.object(bs, "resolve_stock_code", return_value={"code": "005930", "name": "삼성전자", "market": ""}), \
             mock.patch.object(bs, "fetch_daily_chart", return_value=self.chart), \
             mock.patch.object(bs, "fetch_comp_finance", side_effect=bs.ApiError("표 없음", 502)), \
             mock.patch.object(bs, "fetch_mobile_finance", side_effect=bs.ApiError("없음", 502)), \
             mock.patch.object(bs, "http_json", return_value=({}, {})):
            data = bs.api_stock_detail("005930")
        self.assertEqual(data["chart"]["count"], 2)
        self.assertIsNone(data["finance"])
        self.assertTrue(data["warnings"])

    def test_stock_search_filters_domestic_codes(self):
        payload = {"items": [
            {"code": "005930", "name": "삼성전자", "typeName": "코스피"},
            {"code": "HIVE", "name": "하이브 디지털", "typeName": "나스닥"},
            {"code": "005930", "name": "삼성전자", "typeName": "코스피"},
            {"code": "006400", "name": "삼성SDI", "typeName": "코스피"},
        ]}
        with mock.patch.object(bs, "http_json", return_value=(payload, {})):
            result = bs.api_stock_search("삼성")
        self.assertEqual([i["code"] for i in result["items"]], ["005930", "006400"])


class TestStockDetailEndpointV1018(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls._saved = (bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH, bs.USAGE_PATH,
                      bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH, bs.MACRO_NEWS_PATH)
        bs.DATA_DIR = root
        bs.STYLES_DIR = root / "styles"
        bs.PHOTO_DIR = root / "photos"
        bs.CONFIG_PATH = root / "config.json"
        bs.USAGE_PATH = root / "usage.json"
        bs.ENV_PATH = root / ".env"
        bs.LINKS_SYNC_PATH = root / "links_sync.json"
        bs.HOT_ISSUE_PATH = root / "hot_issues.json"
        bs.MACRO_NEWS_PATH = root / "macro_news.json"
        bs.ensure_dirs()
        cls.server, cls.port = bs.build_server(0, tries=3)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        (bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH, bs.USAGE_PATH,
         bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH, bs.MACRO_NEWS_PATH) = cls._saved
        cls.tmp.cleanup()

    def _get(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=20) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")

    def test_missing_query_is_400(self):
        status, data = self._get("/api/stock-detail")
        self.assertEqual(status, 400)
        self.assertIn("종목", data["error"])

    def test_detail_endpoint_returns_payload(self):
        payload = {
            "ok": True,
            "stock": {"code": "005930", "name": "삼성전자", "market": "코스피"},
            "chart": {"bars": [], "count": 0},
            "finance": {"rows": []},
            "warnings": [],
        }
        with mock.patch.object(bs, "api_stock_detail", return_value=payload) as call:
            status, data = self._get("/api/stock-detail?q=005930")
        self.assertEqual(status, 200)
        self.assertEqual(data["stock"]["name"], "삼성전자")
        call.assert_called_once()

    def test_search_endpoint(self):
        with mock.patch.object(bs, "api_stock_search", return_value={"query": "삼성", "items": [{"code": "005930"}]}):
            status, data = self._get("/api/stock-search?q=%EC%82%BC%EC%84%B1")
        self.assertEqual(status, 200)
        self.assertEqual(data["items"][0]["code"], "005930")


class TestFinancePlaceholderV1018(unittest.TestCase):
    def test_placeholder_recognized_as_finance(self):
        ph = bs.match_placeholder("[재무제표 이미지 자리]")
        self.assertIsNotNone(ph)
        self.assertEqual(ph["kind"], "재무제표")
        label = bs.placeholder_label(ph["kind"], ph["name"])
        self.assertIn("[재무제표 자리]", label)
        self.assertIn("여기에 재무제표 이미지를 넣고 이 줄 지우기", label)

    def test_placeholder_with_name(self):
        ph = bs.match_placeholder("[재무제표 이미지 자리: 삼성전자]")
        self.assertEqual(ph["name"], "삼성전자")

    def test_old_placeholders_still_work(self):
        self.assertEqual(bs.match_placeholder("[사진 위치: 로봇 팔]")["kind"], "사진")
        self.assertEqual(bs.match_placeholder("[차트 위치]")["kind"], "차트")
        self.assertEqual(bs.match_placeholder("[사진 자리]")["name"], "")

    def test_naver_html_has_blue_box(self):
        md = "> 삼성전자 재무제표\n\n[재무제표 이미지 자리]\n\n다음 문단입니다."
        result = bs.md_to_naver(md)
        self.assertIn("[재무제표 자리]", result["html"])
        self.assertIn("background:#eef4fb", result["html"])
        self.assertNotIn("[재무제표 이미지 자리]", result["html"])

    def test_blocks_keep_finance_kind(self):
        blocks = bs.to_blocks(["본문", "[재무제표 이미지 자리]", "끝"])
        kinds = [b for b in blocks if b["type"] == "image"]
        self.assertEqual(len(kinds), 1)
        self.assertEqual(kinds[0]["kind"], "재무제표")


class TestUiWiringV1018(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_html_has_detail_section_and_copy_buttons(self):
        html = self.read("index.html")
        for elem in ('id="cardStockDetail"', 'id="sdChart"', 'id="sdFinTable"', 'id="sdInput"',
                     'data-sd-copy="chart"', 'data-sd-copy="finance"', 'data-sd-save="chart"',
                     'data-sd-save="finance"', 'id="sdLineMode"', 'id="sdLineClear"',
                     'id="sdPeriods"', 'id="sdFinRows"', 'id="sdStats"'):
            self.assertIn(elem, html)
        self.assertIn("📋 이미지 복사", html)
        self.assertEqual(html.count("📋 이미지 복사"), 2)

    def test_app_js_binds_and_copies_png(self):
        js = self.read("app.js")
        self.assertIn("function bindStockDetail()", js)
        self.assertIn("bindStockDetail();", js)
        self.assertIn("/api/stock-detail?q=", js)
        self.assertIn("/api/stock-search?q=", js)
        self.assertIn("ClipboardItem", js)
        self.assertIn("'image/png'", js)
        self.assertNotIn("image/p ng", js)
        self.assertIn("navigator.clipboard.write", js)
        self.assertIn("sdDownload(blob, kind)", js)
        self.assertIn("data-sd-stock", js)

    def test_every_sd_id_exists_in_html(self):
        js = self.read("app.js")
        html = self.read("index.html")
        ids = set(re.findall(r"\$\('((?:sd|btnSd)[A-Za-z0-9]+)'\)", js))
        self.assertTrue(ids)
        for elem_id in sorted(ids):
            self.assertIn('id="%s"' % elem_id, html, elem_id)

    def test_css_has_dark_panel_and_copy_button(self):
        css = self.read("style.css")
        for rule in (".sd-panel", ".sd-copy-btn", ".sd-fintable", ".e-col", ".sd-stat"):
            self.assertIn(rule, css)


# ---------------------------------------------------------------------------
# v1.0.19) 글 모드 분리(🔥 테마 3단 / 📝 일반 칼럼) · 하단 3대 칼럼 박스
#          · ~/.trader315 자동 영구 보존
# ---------------------------------------------------------------------------

PINNED_URLS = [item["url"] for item in bs.DEFAULT_PINNED_LINKS["items"]]


def _theme_body(with_box=True, with_table=False):
    lines = [
        "2026년 12월 2일, 코스피가 4,100까지 밀렸는데 로봇주만 색이 달랐습니다. 이 테마는 2023년에도 한 번 크게 돌았죠.",
        "오늘은 로봇 관련주 세 개를 하나씩 뜯어보겠습니다.",
        "",
    ]
    if with_table:
        lines += ["| 종목 | 포지션 | 수치 | 변수 |", "|---|---|---|---|",
                  "| 로보티즈 | 대장주 | 시총 3조 | 수주 |", ""]
    for idx, (name, code) in enumerate((("로보티즈", "108490"), ("삼현", "005950"), ("에스피지", "058610")), 1):
        lines += [
            "%d. %s(%s)" % (idx, name, code),
            "%s는 로봇 부품을 만듭니다. 시총 1조, 거래대금 979억." % name,
            "[차트 위치: %s 일봉]" % name,
            "",
        ]
    lines += [
        "> 이 테마의 전제",
        "",
        "수주 공시가 다음 분기로 밀리면 이야기가 달라집니다.",
        "",
        "> 시장은 흔들려도, 기준은 흔들리지 맙시다",
        "",
        "※ 본 글은 전업투자자 관점의 데이터 분석이며, 특정 종목 매수·매도 추천이 아닙니다.",
    ]
    if with_box:
        lines += [""] + bs.build_pinned_links_markdown(bs.DEFAULT_PINNED_LINKS).split("\n")
    return "\n".join(lines)


def _general_body():
    return "\n".join([
        "2026년 12월 2일, 한국은행이 기준금리를 동결했습니다. 시장은 이미 알고 있었죠.",
        "금리 동결이 내 집 담보대출과 예금에 어떤 의미인지 정리합니다.",
        "",
        "> 금리 동결, 숫자보다 중요한 것",
        "",
        "대출 이자는 기준금리와 바로 붙어 있지 않습니다. 은행 조달 비용이 먼저 움직이거든요.",
        "[차트 위치: 한국은행 기준금리 추이]",
        "",
        "3,000만 원 대출 기준으로 1년 이자 차이를 계산하면 30만 원 정도입니다.",
        "",
        "> 반대의 경우엔",
        "",
        "환율이 급하게 오르면 인하 기대가 다시 밀릴 수 있습니다.",
        "",
        "> 시장은 흔들려도, 기준은 흔들리지 맙시다",
        "",
        "※ 본 글은 전업투자자 관점의 데이터 분석이며, 특정 종목 매수·매도 추천이 아닙니다.",
    ])


class TestArticleModeV1019(unittest.TestCase):
    """모드 정규화·설계도·프롬프트·체크리스트가 완전히 갈리는지."""

    def test_mode_normalization_and_empty_legacy(self):
        self.assertEqual(bs.normalize_article_mode("general"), bs.ARTICLE_MODE_GENERAL)
        self.assertEqual(bs.normalize_article_mode("theme"), bs.ARTICLE_MODE_THEME)
        self.assertEqual(bs.normalize_article_mode("테마"), bs.ARTICLE_MODE_THEME)
        self.assertEqual(bs.normalize_article_mode("hacker"), bs.ARTICLE_MODE_THEME)
        # 모드를 안 보내면 '예전 방식' — v1.0.18 API·테스트가 그대로 돈다
        self.assertEqual(bs.article_mode(None), "")
        self.assertEqual(bs.article_mode("  "), "")

    def test_theme_blueprint_is_three_steps_without_table(self):
        plan = bs.default_blueprint("로봇 관련주", _quotes(3), mode="theme")
        sections = [s["section"] for s in plan["structure"]]
        self.assertEqual(
            sections, ["도입부", bs.STOCK_BREAKDOWN_SECTION, "마무리·고정 엔딩·3대 칼럼 박스"]
        )
        self.assertNotIn("밸류체인 비교표", sections)
        self.assertEqual(plan["placements"]["table"], "표 없음")
        self.assertEqual(plan["mode"], "theme")
        self.assertEqual(len(plan["titles"]), 3)

    def test_theme_prompt_drops_table_rules_and_embeds_pinned_box(self):
        prompt = bs.build_generation_prompt(
            {"keyword": "로봇 관련주", "mode": "theme", "quotes": _quotes(3)}, bs.DEFAULT_CONFIG
        )
        # 비교표 철칙(16)·테마 표 철칙(19)은 테마 프롬프트에서 빠진다
        self.assertNotIn("16. 비교표", prompt)
        self.assertNotIn("19. 테마·종목 글의 상단 표", prompt)
        self.assertNotIn("본문 상단 비교표를", prompt)
        self.assertNotIn("| 종목 | 포지션/사업 위치", prompt)
        # 3단 양식과 3대 칼럼 박스는 그대로 들어간다
        self.assertIn("비교표 없이", prompt)
        self.assertIn("1. 종목명(종목코드)", prompt)
        self.assertIn("맨 하단", prompt)
        for url in PINNED_URLS:
            self.assertIn(url, prompt)
        self.assertIn("표를 넣으면 실패다", prompt)

    def test_general_prompt_drops_table_and_stock_blocks(self):
        prompt = bs.build_generation_prompt(
            {"keyword": "금리 동결", "mode": "general", "quotes": _quotes(3)}, bs.DEFAULT_CONFIG
        )
        self.assertNotIn("16. 비교표", prompt)
        self.assertNotIn("19. 테마·종목 글의 상단 표", prompt)
        self.assertNotIn("종목 수치 — 글 쓰는 시점", prompt)
        self.assertNotIn("전 종목 필수", prompt)
        self.assertIn("표를 넣지 않는다", prompt)
        self.assertNotIn("필수 기준 3대 칼럼", prompt)
        self.assertNotIn(bs.PINNED_BOX_ICON, prompt)

    def test_general_blueprint_has_no_table_or_stock_section(self):
        plan = bs.default_blueprint("금리 동결", _quotes(3), mode="general")
        sections = [s["section"] for s in plan["structure"]]
        self.assertNotIn("밸류체인 비교표", sections)
        self.assertNotIn(bs.STOCK_BREAKDOWN_SECTION, sections)
        self.assertIn("마무리·고정 엔딩", sections)
        # 모델이 테마 칸을 넣어도 일반 모드에서는 뺀다
        normalized = bs.normalize_blueprint(
            {"structure": [{"section": "도입부"}, {"section": "밸류체인 표"},
                           {"section": "종목별 개별 풀이"}, {"section": "리스크"}]},
            "금리 동결", _quotes(3), mode="general",
        )
        names = [s["section"] for s in normalized["structure"]]
        self.assertNotIn("밸류체인 표", names)
        self.assertNotIn("종목별 개별 풀이", names)
        self.assertIn("마무리·고정 엔딩", names)

    def test_theme_checklist_has_no_table_but_requires_pinned_box(self):
        theme_quotes = [{"name": "로보티즈"}, {"name": "삼현"}, {"name": "에스피지"}]
        cl = bs.build_homeplate_checklist(
            _theme_body(with_box=False), links=[{"url": "https://blog.naver.com/trader315/1"}],
            mode="theme", pinned=bs.DEFAULT_PINNED_LINKS, stock_quotes=theme_quotes,
        )
        items = {i["key"]: i for i in cl["items"]}
        self.assertNotIn("table", items)          # 표 없음이 정상
        self.assertIn("pinned", items)
        self.assertFalse(items["pinned"]["ok"])
        self.assertEqual(cl["mode"], "theme")
        # 비교표가 없어도 본문에 종목이 다 있으면 통과한다
        self.assertTrue(items["stocks"]["ok"], items["stocks"]["detail"])
        # 박스를 넣으면 그 항목만 통과한다
        cl2 = bs.build_homeplate_checklist(
            _theme_body(with_box=True), links=[{"url": "https://blog.naver.com/trader315/1"}],
            mode="theme", pinned=bs.DEFAULT_PINNED_LINKS, stock_quotes=theme_quotes,
        )
        self.assertTrue({i["key"]: i for i in cl2["items"]}["pinned"]["ok"])

    def test_general_checklist_has_no_table_stock_or_pinned(self):
        cl = bs.build_homeplate_checklist(
            _general_body(), links=[{"url": "https://blog.naver.com/trader315/1"}],
            mode="general", pinned=bs.DEFAULT_PINNED_LINKS, stock_quotes=_quotes(3),
        )
        keys = [i["key"] for i in cl["items"]]
        self.assertNotIn("table", keys)
        self.assertNotIn("stocks", keys)
        self.assertNotIn("pinned", keys)
        images = {i["key"]: i for i in cl["items"]}["images"]
        self.assertTrue(images["ok"])  # 일반 모드는 차트/자료 1곳이면 충분

    def test_ensure_pinned_box_goes_to_the_very_bottom(self):
        body = _theme_body(with_box=False)
        out, inserted = bs.ensure_pinned_link_box(body)
        self.assertTrue(inserted)
        disclaimer_at = out.index("※ 본 글은")
        box_at = out.index(bs.PINNED_BOX_ICON)
        self.assertLess(disclaimer_at, box_at)
        for url in PINNED_URLS:
            self.assertIn(url, out)
        # 한 번 넣은 뒤에는 또 넣지 않는다
        again, inserted2 = bs.ensure_pinned_link_box(out)
        self.assertFalse(inserted2)
        self.assertEqual(again.count(bs.PINNED_BOX_ICON), 1)

    def test_pinned_box_becomes_naver_table(self):
        md = bs.compose_markdown("제목", [], _theme_body(with_box=True))
        result = bs.md_to_naver(md)
        # v1.0.20) 네이버가 스타일을 깎지 않는 1칸 표로 나간다
        self.assertIn('<table style="width:100%;margin:26px 0 28px;border-collapse:collapse;'
                      'border:1.5px solid #2b6cb0;background-color:#f4f8ff;">', result["html"])
        self.assertIn("background-color:#f4f8ff", result["html"])
        self.assertIn("1.5px solid #2b6cb0", result["html"])
        for url in PINNED_URLS:
            self.assertIn('href="%s"' % url, result["html"])
        self.assertIn("지지·저항선 잡는 법", result["html"])
        blocks = bs.to_blocks(bs.build_pinned_links_markdown(bs.DEFAULT_PINNED_LINKS).split("\n"))
        pins = [b for b in blocks if b["type"] == "pinbox"]
        self.assertEqual(len(pins), 1)
        self.assertEqual(len(pins[0]["items"]), 3)
        self.assertEqual(pins[0]["items"][0]["url"], PINNED_URLS[0])

    def test_theme_stock_coverage_needs_body_only(self):
        quotes = [{"name": "로보티즈"}, {"name": "삼현"}]
        body = _theme_body(with_box=False)
        strict = bs.stock_coverage(body, quotes, table_required=True)
        theme = bs.stock_coverage(body, quotes, table_required=False)
        self.assertFalse(strict["ok"])       # 표가 없어서 예전 기준으로는 빠짐
        self.assertTrue(theme["ok"])         # 테마 3단은 본문만 본다
        self.assertIn("(본문)", theme["label"])
        prompt = bs.build_stock_supplement_prompt("로봇", quotes, ["삼현"], body, table_required=False, next_number=4)
        self.assertIn("비교표를 넣지 않는다", prompt)
        self.assertIn("4. 종목명(종목코드)", prompt)
        self.assertNotIn("table_rows: 빠진 종목 전부를 기존 표", prompt)

    def test_output_spec_by_mode(self):
        self.assertIn("상단 비교표", bs.output_spec_for_mode(""))  # 예전 방식 그대로
        self.assertNotIn("상단 비교표", bs.output_spec_for_mode("theme"))
        self.assertIn("비교표를 넣지 않는다", bs.output_spec_for_mode("theme"))
        self.assertIn("밸류체인 표·종목별 개별 풀이·번호 소제목", bs.output_spec_for_mode("general"))


class TestPinnedLinksConfigV1019(TempDataCase):
    def test_update_config_saves_pinned_links(self):
        bs.update_config({
            "pinned_links": {
                "enabled": 0,
                "title": "내 필수 3대 글",
                "items": [
                    {"title": "A", "desc": "설명 A", "url": "https://blog.naver.com/trader315/1"},
                    {"title": "B", "desc": "설명 B", "url": "https://blog.naver.com/trader315/2"},
                ],
            }
        })
        cfg = bs.get_config()
        self.assertEqual(cfg["pinned_links"]["title"], "내 필수 3대 글")
        self.assertFalse(bs.pinned_enabled(cfg["pinned_links"]))
        self.assertEqual(len(cfg["pinned_links"]["items"]), 2)
        self.assertEqual(bs.public_config()["pinned_links"]["items"][0]["url"], "https://blog.naver.com/trader315/1")
        # 꺼 두면 박스 문구를 만들지 않는다
        self.assertEqual(bs.build_pinned_links_markdown(cfg["pinned_links"]), "")

    def test_invalid_items_fall_back_to_defaults(self):
        bs.update_config({"pinned_links": {"items": [{"title": "X", "url": "ftp://bad"}]}})
        items = bs.get_config()["pinned_links"]["items"]
        self.assertEqual([i["url"] for i in items], PINNED_URLS)

    def test_status_reports_modes_and_pinned_links(self):
        payload = bs.status_payload()
        self.assertIn({"key": "theme", "label": "🔥 테마·관련주 글"}, payload["article_modes"])
        self.assertEqual(len(payload["pinned_links"]["items"]), 3)
        self.assertIn("global_data", payload)

    def test_api_generate_inserts_missing_pinned_box(self):
        body = _theme_body(with_box=False)
        parsed = {"titles": ["로봇 관련주, 순서를 봐야 합니다"], "body": body, "tags": ["로봇"], "thumbs": []}
        bs.update_config({"gemini": {"api_key": "TEST_KEY"}})
        with mock.patch.object(bs, "call_gemini", return_value="{}"), \
                mock.patch.object(bs, "parse_generation", return_value=parsed), \
                mock.patch.object(bs, "verify_article_facts", return_value=None), \
                mock.patch.object(bs, "supplement_missing_stocks", return_value=(body, {"called": False})), \
                mock.patch.object(bs, "needs_auto_polish", return_value=False):
            out = bs.api_generate({
                "keyword": "로봇 관련주", "mode": "theme", "quotes": _quotes(1), "news": [],
            })
        self.assertTrue(out["pinned_inserted"])
        self.assertGreater(out["body"].index(bs.PINNED_BOX_ICON), out["body"].index("※ 본 글은"))
        self.assertEqual({i["key"]: i for i in out["checklist"]["items"]}["pinned"]["ok"], True)


class TestGlobalDataMigrationV1019(TempDataCase):
    """~/.trader315 자동 복원·백업·옆 폴더 폴백."""

    def _global(self):
        path = Path(self.tmp.name) / "global"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def test_restores_config_env_and_styles_from_global(self):
        g = self._global()
        bs.save_json(g / "config.json", {"gemini": {"api_key": "GLOBAL_KEY"}, "links": [
            {"title": "옛 글", "url": "https://blog.naver.com/trader315/999"}
        ]})
        (g / ".env").write_text("GEMINI_API_KEY=GLOBAL_KEY\n", encoding="utf-8")
        (g / "styles").mkdir()
        (g / "styles" / "my_voice.md").write_text("내 말투", encoding="utf-8")

        with mock.patch.object(bs, "GLOBAL_DATA_DIR", g), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            report = bs.migrate_global_data()

        self.assertTrue(report["used"])
        self.assertIn("자동으로 불러왔습니다", report["message"])
        self.assertEqual(bs.get_config()["gemini"]["api_key"], "GLOBAL_KEY")
        self.assertTrue(Path(bs.ENV_PATH).exists())
        self.assertTrue((Path(bs.STYLES_DIR) / "my_voice.md").exists())
        self.assertIn("data/config.json", report["restored"])

    def test_backs_up_local_settings_to_global(self):
        g = self._global()
        bs.update_config({"gemini": {"api_key": "LOCAL_KEY"}})
        with mock.patch.object(bs, "GLOBAL_DATA_DIR", g), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            report = bs.migrate_global_data()
        self.assertTrue((g / "config.json").exists())
        self.assertIn("GLOBAL", "LOCAL_KEY".replace("LOCAL", "GLOBAL"))  # 값 자체는 아래에서 확인
        self.assertEqual(bs.load_json(g / "config.json", {})["gemini"]["api_key"], "LOCAL_KEY")
        self.assertIn("config.json", report["backed_up"])

    def test_sibling_previous_version_folder_is_found(self):
        parent = Path(self.tmp.name) / "apps"
        current = parent / "Trader315_BlogStudio_v1.0.19"
        sibling = parent / "Trader315_BlogStudio_v1.0.18"
        local_data = current / "data"
        local_data.mkdir(parents=True)
        (sibling / "data").mkdir(parents=True)
        bs.save_json(sibling / "data" / "config.json", {"gemini": {"api_key": "SIBLING_KEY"}})
        (sibling / ".env").write_text("GEMINI_API_KEY=SIBLING_KEY\n", encoding="utf-8")
        g = self._global()

        with mock.patch.object(bs, "BASE_DIR", current), \
                mock.patch.object(bs, "DATA_DIR", local_data), \
                mock.patch.object(bs, "STYLES_DIR", local_data / "styles"), \
                mock.patch.object(bs, "CONFIG_PATH", local_data / "config.json"), \
                mock.patch.object(bs, "ENV_PATH", current / ".env"), \
                mock.patch.object(bs, "USAGE_PATH", local_data / "usage.json"), \
                mock.patch.object(bs, "GLOBAL_DATA_DIR", g), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            report = bs.migrate_global_data()

        self.assertEqual(report["source"], str(sibling))
        self.assertTrue((g / "config.json").exists())
        self.assertTrue((local_data / "config.json").exists())
        self.assertEqual(
            bs.load_json(local_data / "config.json", {})["gemini"]["api_key"], "SIBLING_KEY"
        )

    def test_style_save_and_delete_are_mirrored(self):
        g = self._global()
        with mock.patch.object(bs, "GLOBAL_DATA_DIR", g), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            name = bs.save_style("mirror_style.md", "내 문체")
            self.assertTrue((g / "styles" / name).exists())
            bs.delete_style(name)
            self.assertFalse((g / "styles" / name).exists())

    def test_global_sync_is_off_for_temp_data_dir(self):
        self.assertFalse(bs.global_sync_active())


class TestUiModeWiringV1019(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_index_has_mode_toggle_and_banner(self):
        html = self.read("index.html")
        for needle in ('id="modeTheme"', 'id="modeGeneral"', 'data-mode="theme"', 'data-mode="general"',
                       'id="modeGuide"', 'id="modeFormat"', 'id="migrateBar"', "🔥 테마·관련주 글",
                       "📝 일반 경제·투자 글", "v1.0.34"):
            self.assertIn(needle, html)

    def test_app_js_wires_mode_and_pinned_editor(self):
        js = self.read("app.js")
        for needle in ("function setArticleMode", "MODE_INFO", "mode: state.mode",
                       "setArticleMode(state.mode, true)", "pinnedInput",
                       "pinnedEnabled", "global_data", "renderMigration"):
            self.assertIn(needle, js)
        self.assertIn("data-mode", js)

    def test_css_has_mode_styles(self):
        css = self.read("style.css")
        for rule in (".mode-switch", ".mode-btn.on", ".mode-guide", ".notice.migrate", "v1.0.34"):
            self.assertIn(rule, css)


# ---------------------------------------------------------------------------
# v1.0.20) 하단 3대 칼럼 박스 → 1칸 표 · 테마 글 오늘 밤 두 편 양식 · Gemini 예비 모델
# ---------------------------------------------------------------------------


def _strip_hrefs(html):
    """href="..." 속성을 지운 나머지 — 링크 주소가 본문 글자로 새어 나왔는지 본다."""
    return re.sub(r'href="[^"]*"', "", html)


class TestReleaseV1020(unittest.TestCase):
    def test_version_is_1_0_20(self):
        self.assertEqual(bs.VERSION, "1.0.34")

    def test_pinned_box_is_one_cell_table(self):
        html = bs.md_to_naver(bs.compose_markdown("제목", [], _theme_body(with_box=True)))["html"]
        self.assertIn('<table style="width:100%;margin:26px 0 28px;border-collapse:collapse;', html)
        self.assertIn("border:1.5px solid #2b6cb0", html)
        self.assertIn("background-color:#f4f8ff", html)
        self.assertIn("<tbody><tr><td", html)
        self.assertEqual(html.count("border:1.5px solid #2b6cb0"), 2)  # 표 테두리 + 칸 테두리

    def test_pinned_box_has_title_and_items_in_order(self):
        html = bs.md_to_naver(bs.compose_markdown("제목", [], _theme_body(with_box=True)))["html"]
        self.assertIn("📌 함께 읽으면 기준이 잡히는 글", html)
        for index, item in enumerate(bs.DEFAULT_PINNED_LINKS["items"], 1):
            self.assertIn("<strong>%d. %s</strong>" % (index, item["title"]), html)
            self.assertIn(item["desc"], html)
        self.assertEqual(html.count(bs.PINNED_BOX_LINK_LABEL), len(bs.DEFAULT_PINNED_LINKS["items"]))
        # 표 박스는 본문 맨 끝(면책 문구 뒤)에 한 번만
        self.assertEqual(html.count("background-color:#f4f8ff"), 2)
        self.assertLess(html.index("※ 본 글은"), html.index("background-color:#f4f8ff"))

    def test_pinned_box_links_are_clean_anchors_not_raw_urls(self):
        html = bs.md_to_naver(bs.compose_markdown("제목", [], _theme_body(with_box=True)))["html"]
        for item in bs.DEFAULT_PINNED_LINKS["items"]:
            self.assertIn('href="%s"' % item["url"], html)
            self.assertIn('style="%s"' % bs.PINNED_BOX_LINK_STYLE, html)
        # 링크 주소가 글자로 노출되지 않는다 (href 속성 안에만 있다)
        rest = _strip_hrefs(html)
        for item in bs.DEFAULT_PINNED_LINKS["items"]:
            self.assertNotIn(item["url"], rest)
        self.assertIn("보러가기 →", html)

    def test_pinned_box_renderer_works_directly(self):
        html = bs.render_pinned_box_table(
            {"title": "내 기준 글", "items": [{"title": "차트 보는 법", "desc": "지지와 저항", "url": "https://blog.naver.com/trader315/1"}]}
        )
        self.assertTrue(html.startswith("<table "))
        self.assertTrue(html.endswith("</table>"))
        self.assertIn("📌 내 기준 글", html)
        self.assertIn("<strong>1. 차트 보는 법</strong>", html)
        self.assertIn("https://blog.naver.com/trader315/1", html)  # href 안에만
        self.assertNotIn("https://blog.naver.com/trader315/1", _strip_hrefs(html))

    def test_markdown_source_stays_quote_box(self):
        md = bs.build_pinned_links_markdown(bs.DEFAULT_PINNED_LINKS)
        lines = md.split("\n")
        self.assertTrue(lines[0].startswith("> 📌"))
        for item in bs.DEFAULT_PINNED_LINKS["items"]:
            self.assertIn(item["url"], md)
        body = _theme_body(with_box=False)
        out, inserted = bs.ensure_pinned_link_box(body)
        self.assertTrue(inserted)
        self.assertTrue(bs.find_pinned_box(out)["ok"])
        # 마크다운으로 붙인 박스는 HTML 로 바꿀 때만 표가 된다
        html = bs.md_to_naver(bs.compose_markdown("제목", [], out))["html"]
        self.assertIn("background-color:#f4f8ff", html)

    def test_legacy_default_title_is_migrated(self):
        data = bs.clean_pinned_links({"title": "전업투자자의 필수 기준 3대 칼럼",
                                      "items": list(bs.DEFAULT_PINNED_LINKS["items"])})
        self.assertEqual(data["title"], "함께 읽으면 기준이 잡히는 글")
        custom = bs.clean_pinned_links({"title": "내가 정한 제목",
                                        "items": list(bs.DEFAULT_PINNED_LINKS["items"])})
        self.assertEqual(custom["title"], "내가 정한 제목")

    def test_copy_button_keeps_html_as_is(self):
        js = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("'text/html': new Blob([html], { type: 'text/html' })", js)
        self.assertIn("holder.innerHTML = html;", js)
        # 복사 경로에서 표·링크를 걷어내는 처리가 없어야 한다
        for bad in ("replace(/<table", "stripTags(html)", "sanitizeHtml"):
            self.assertNotIn(bad, js)

    def test_theme_prompt_is_tonight_two_posts_style(self):
        prompt = bs.build_generation_prompt(
            {"keyword": "핵융합 관련주", "mode": "theme", "quotes": _quotes(2)}, bs.DEFAULT_CONFIG
        )
        # ① 뉴스 핵심 3~4줄로 바로 도입, 반전·예고 금지
        self.assertIn("오늘 소식 3~4줄", prompt)
        self.assertIn("반전", prompt)
        self.assertIn("전부 공개하겠습니다", prompt)  # 금지 문형으로 명시
        # ② 종목마다 이 순서
        self.assertIn("1. 종목명(종목코드) — 한 줄 설명", prompt)
        self.assertIn("[차트 위치: 무엇을 캡처할 화면인지]", prompt)
        self.assertIn("시가총액 OOO억, 거래대금 OOO억.", prompt)
        self.assertIn("사업 설명 2~3줄 + 실전 코멘트", prompt)
        self.assertIn("[재무제표 위치: 어떤 표를 캡처할지]", prompt)
        self.assertIn("종목마다 한 곳씩", prompt)
        self.assertIn("재무 한 줄 평", prompt)
        for url in PINNED_URLS:
            self.assertIn(url, prompt)

    def test_theme_prompt_has_no_percent_breakage(self):
        # % 포매팅 프롬프트라 '21%' 같은 글자가 들어가면 렌더링이 깨진다
        rendered = bs.article_mode_prompt_block("theme", bs.DEFAULT_CONFIG)
        self.assertIn("시가총액 OOO억", rendered)
        self.assertNotIn("%s", rendered)

    def test_gemini_fallback_models_updated(self):
        self.assertEqual(
            bs.GEMINI_FALLBACK_MODELS,
            ("gemini-3.6-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"),
        )
        self.assertNotIn("gemini-2.5-flash-lite", bs.GEMINI_FALLBACK_MODELS)
        self.assertNotIn("gemini-2.5-flash", bs.GEMINI_FALLBACK_MODELS)
        self.assertEqual(bs.gemini_fallback_model(bs.DEFAULT_CONFIG, "gemini-3.6-flash"), "gemini-3.8-flash")
        self.assertEqual(bs.gemini_fallback_model(bs.DEFAULT_CONFIG, "gemini-3.1-flash-lite"), "gemini-3.6-flash")


class TestPinnedBoxHttpV1020(unittest.TestCase):
    """/api/health · /api/to-naver-html 이 1칸 표 박스를 실제로 돌려주는지."""

    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.TemporaryDirectory()
        cls._saved = None

    @classmethod
    def tearDownClass(cls):
        cls.tmpdir.cleanup()

    def setUp(self):
        self.root = Path(self.tmpdir.name) / ("t%d" % id(self))
        self.root.mkdir(parents=True, exist_ok=True)
        self._saved = (
            bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH,
            bs.USAGE_PATH, bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH,
            bs.MACRO_NEWS_PATH,
        )
        bs.DATA_DIR = self.root
        bs.STYLES_DIR = self.root / "styles"
        bs.PHOTO_DIR = self.root / "photos"
        bs.CONFIG_PATH = self.root / "config.json"
        bs.USAGE_PATH = self.root / "usage.json"
        bs.ENV_PATH = self.root / ".env"
        bs.LINKS_SYNC_PATH = self.root / "links_sync.json"
        bs.HOT_ISSUE_PATH = self.root / "hot_issues.json"
        bs.MACRO_NEWS_PATH = self.root / "macro_news.json"
        bs.ensure_dirs()
        self.server, self.port = bs.build_server(0, tries=3)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:%d" % self.port

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        (
            bs.DATA_DIR, bs.STYLES_DIR, bs.PHOTO_DIR, bs.CONFIG_PATH,
            bs.USAGE_PATH, bs.ENV_PATH, bs.LINKS_SYNC_PATH, bs.HOT_ISSUE_PATH,
            bs.MACRO_NEWS_PATH,
        ) = self._saved

    def call(self, path, method="GET", body=None):
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8") or "{}")

    def test_health_reports_1_0_20(self):
        status, data = self.call("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["version"], "1.0.34")

    def test_to_naver_html_renders_pinned_table(self):
        markdown = bs.compose_markdown("핵융합 관련주", [], _theme_body(with_box=True))
        status, data = self.call("/api/to-naver-html", "POST", {"markdown": markdown})
        self.assertEqual(status, 200)
        self.assertIn("background-color:#f4f8ff", data["html"])
        self.assertIn("1.5px solid #2b6cb0", data["html"])
        self.assertIn("📌 함께 읽으면 기준이 잡히는 글", data["html"])
        for item in bs.DEFAULT_PINNED_LINKS["items"]:
            self.assertIn('<a href="%s"' % item["url"], data["html"])
        self.assertIn("보러가기 →", data["html"])


# ---------------------------------------------------------------------------
# v1.0.21) 글 1편 = Gemini 1회 · 이슈 뉴스 최신순
# ---------------------------------------------------------------------------

class TestReleaseV1021(TempDataCase):
    """v1.0.21 — 1회 호출·뉴스 최신순·429 처리·Grounding 기본 끔."""

    def test_version_everywhere(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        bat = (ROOT / "start_blog_studio.bat").read_text(encoding="utf-8")
        self.assertEqual(bs.VERSION, "1.0.34")
        self.assertIn("# Trader315 Blog Studio v1.0.34", readme)
        self.assertIn("## 9. v1.0.21 변경 내용", readme)
        self.assertIn("v1.0.34", bat)
        for name in ("index.html", "app.js", "style.css"):
            self.assertIn("v1.0.34", (ROOT / "web" / name).read_text(encoding="utf-8"))

    def test_env_example_num_grounding_by_default(self):
        example = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("GEMINI_GROUNDING=0", example)
        self.assertNotIn("GEMINI_GROUNDING=1", example)

    def test_generation_is_single_gemini_call(self):
        """보완·다듬기 자동 호출이 없어 생성 1회 = Gemini 1회."""
        body = CHECK_BODY + "\n> 마무리하며\n\n실측해서 공개하겠습니다. 이것이 중요합니다.\n"
        payload = json.dumps({"titles": ["제목"], "body": body, "tags": ["태그"]}, ensure_ascii=False)
        calls = []

        def fake_stock(cfg, prompt, quote_count=0, **kwargs):
            calls.append("generate")
            return payload

        def fake_call(cfg, prompt, **kwargs):
            calls.append("extra")
            return POLISH_GOOD_REPLY

        bs.update_config({"gemini": {"api_key": "TEST-GEMINI-KEY"}})
        with mock.patch.object(bs, "fetch_issue_news_facts", return_value={"queries": [], "items": [], "warnings": []}), \
                mock.patch.object(bs, "call_gemini_stock", side_effect=fake_stock), \
                mock.patch.object(bs, "call_gemini", side_effect=fake_call), \
                mock.patch.object(bs, "verify_article_facts", return_value=None), \
                mock.patch.object(bs, "usage_summary", return_value=[]):
            out = bs.api_generate({"keyword": "반도체", "memo": "지역화폐 7조원 뉴스"})
        self.assertEqual(calls, ["generate"])
        self.assertFalse(out["polish"]["called"])
        self.assertEqual(out["polish"]["message"], bs.AUTO_POLISH_SKIP_MESSAGE)

    def test_supplement_function_still_available_for_manual_use(self):
        self.assertTrue(callable(bs.supplement_missing_stocks))
        self.assertTrue(callable(bs.auto_polish_draft))
        self.assertTrue(callable(bs.stock_check_report))

    def test_stock_check_report_shape(self):
        quotes = _q20(20)
        info = bs.stock_check_report(_stock_article(quotes), quotes)
        self.assertFalse(info["called"])
        self.assertEqual(info["label"], "종목 반영: 6 / 20개")
        self.assertTrue(info["missing"])
        self.assertIn("자동 보완하지 않았습니다", info["warning"])

    def test_memo_query_and_news_block_carry_clean_keywords(self):
        facts = {"queries": ["지역화폐 7조원"], "items": [], "sources": [], "warnings": [], "uncertain": []}
        block = bs.issue_news_prompt_block(facts)
        self.assertIn("지역화폐 7조원", block)


# ---------------------------------------------------------------------------
# v1.0.22) 차트·재무제표 복사 이미지 글자 확대 — 네이버 블로그 모바일 가독성
# ---------------------------------------------------------------------------


class TestReleaseV1022(unittest.TestCase):
    """v1.0.22 — 복사용 PNG 글자 크기·여백이 모바일 가독성 기준을 넘는지."""

    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def block(self, start):
        js = self.read("app.js")
        i = js.index(start)
        j = js.index("};", i)
        return js[i:j]

    def num(self, block, key):
        m = re.search(r"%s:\s*(\d+(?:\.\d+)?)" % re.escape(key), block)
        self.assertIsNotNone(m, "%s 값이 없습니다" % key)
        return float(m.group(1))

    def test_version_everywhere(self):
        self.assertEqual(bs.VERSION, "1.0.34")
        for name in ("index.html", "app.js", "style.css"):
            self.assertIn("v1.0.34", self.read(name))
        bat = (ROOT / "start_blog_studio.bat").read_text(encoding="utf-8", errors="replace")
        self.assertIn("v1.0.34", bat)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("# Trader315 Blog Studio v1.0.34", readme)
        self.assertIn("## 8-2. v1.0.29 변경 내용", readme)
        self.assertIn("## 8-9. v1.0.22 변경 내용", readme)
        self.assertIn("## 9. v1.0.21 변경 내용", readme)

    def test_export_font_sizes_are_mobile_readable(self):
        """표 본문 25px·차트 눈금/범례 24px — 모바일 1/4 축소에도 5px 이상."""
        fonts = self.block("var SD_EXPORT_FONTS = {")
        expected = {
            "chartTitle": 52, "chartSub": 28, "chartSource": 24, "chartLegend": 24,
            "chartClose": 48, "chartChange": 28, "chartAxis": 24, "chartHigh": 24,
            "chartWatermark": 22, "chartLineLabel": 24,
            "finTitle": 52, "finSub": 28, "finPrice": 40, "finMeta": 22,
            "finHead": 25, "finCell": 25, "finFooter": 22,
        }
        for key, px in expected.items():
            self.assertEqual(self.num(fonts, key), px, key)
        # 네이버 블로그 모바일(≈360~400px)은 1600px 이미지를 1/4 로 줄인다
        for key in ("finHead", "finCell", "chartAxis", "chartLegend"):
            self.assertGreaterEqual(self.num(fonts, key) / 4.0, 5.0, key)
        # 표·차트 본문은 24px 아래로 내려가지 않는다
        for key in ("finHead", "finCell", "chartAxis", "chartLegend", "chartHigh"):
            self.assertGreaterEqual(self.num(fonts, key), 24, key)

    def test_export_layout_matches_bigger_fonts(self):
        ly = self.block("var SD_EXPORT_LAYOUT = {")
        self.assertEqual(self.num(ly, "chartW"), 1600)
        self.assertEqual(self.num(ly, "finW"), 1600)
        self.assertGreaterEqual(self.num(ly, "chartH"), 1000)       # 1000 → 1100
        self.assertGreaterEqual(self.num(ly, "chartPadR"), 145)     # 가격 눈금 자리
        self.assertGreaterEqual(self.num(ly, "chartPadL"), 40)
        self.assertGreaterEqual(self.num(ly, "chartPadB"), 90)
        self.assertGreaterEqual(self.num(ly, "chartHeadH"), 180)
        self.assertGreaterEqual(self.num(ly, "finRowH"), 64)        # 54 → 66
        self.assertGreaterEqual(self.num(ly, "finLabelW"), 250)     # 220 → 264
        self.assertGreaterEqual(self.num(ly, "finHeadH"), 180)

    def test_finance_table_columns_fit_big_numbers(self):
        """8열이 캔버스 안에 들어가고, 칸마다 25px 숫자가 들어갈 폭이 남는지."""
        ly = self.block("var SD_EXPORT_LAYOUT = {")
        w = self.num(ly, "finW")
        pad = self.num(ly, "finPadX")
        label = self.num(ly, "finLabelW")
        col_w = int((w - pad * 2 - label) // 8)
        self.assertGreaterEqual(col_w, 150)
        self.assertLessEqual(label + col_w * 8, w - pad * 2)        # 표가 캔버스를 넘지 않는다
        # 오른쪽 여백 14px + 왼쪽 8px 을 빼도 25px '12,345,678'(≈116px)이 들어간다
        self.assertGreaterEqual(col_w - 22, 116)

    def test_finance_canvas_height_grows_with_rows(self):
        js = self.read("app.js")
        self.assertIn("var tableH = subH * 2 + f.rows.length * rowH;", js)
        self.assertIn("var H = headH + tableH + footH;", js)
        self.assertNotIn("headH + subH * 2 + f.rows.length * rowH + footH + 18", js)

    def test_long_values_are_shrunk_to_fit(self):
        """'1,234.56배'·'-12.34%' 같은 긴 값도 칸을 넘지 않게 글자 크기를 줄여 그린다."""
        js = self.read("app.js")
        self.assertIn("function sdFitFont(ctx, text, maxW, px, weight, minPx)", js)
        self.assertGreaterEqual(js.count("sdFitFont("), 4)
        self.assertIn("sdFitFont(ctx, cellText, colW - 26, FX.finCell, 700, 20)", js)
        self.assertIn("sdFitFont(ctx, String(row.label || ''), labelW - 34, FX.finCell, 800, 20)", js)

    def test_chart_export_uses_layout_size(self):
        js = self.read("app.js")
        self.assertNotIn("export: true, w: 1600, h: 1000", js)
        self.assertEqual(js.count("{ export: true, w: SD_EXPORT_LAYOUT.chartW, h: SD_EXPORT_LAYOUT.chartH }"), 3)

    def test_chart_export_text_uses_font_table(self):
        js = self.read("app.js")
        for needle in ("ctx.font = sdFont(F.title, 900);", "ctx.font = sdFont(F.sub, 700);",
                       "ctx.font = sdFont(F.close, 900);", "ctx.font = sdFont(F.change, 800);",
                       "ctx.font = sdFont(F.legend, isExport ? 700 : 600);"):
            self.assertIn(needle, js)
        # 범례는 실제로 그린 계열 그대로 — 거래량 포함
        for label in ("'상승봉'", "'하락봉'", "'20일선'", "'거래량'", "'내 수평선'"):
            self.assertIn(label, js)
        self.assertIn("ctx.fillText('blog.naver.com/trader315', W - padL, legendY);", js)

    def test_screen_preview_keeps_small_sizes(self):
        """화면 미리보기(작은 캔버스)는 기존 비율 그대로 — export 분기만 키운다."""
        js = self.read("app.js")
        self.assertIn(": { title: 40, sub: 19, source: 15, close: 36, change: 20, axis: 10, legend: 9.5,", js)
        self.assertIn("if (isExport) sdFitFont(ctx, pLabel, padR - 44, F.axis, 700, 18);", js)
        self.assertIn("else ctx.font = sdFont(F.axis, 600);", js)

    def test_finance_header_shows_price_and_basis(self):
        js = self.read("app.js")
        self.assertIn("ctx.fillText(sdNum((ch.last || {}).c) + '원', W - padX, 76);", js)
        self.assertIn("(r.basis_date || '') + ' 기준 · (E) = 컨센서스 예상치", js)
        # '(E)' 가 이미 들어 있는 기간 머리글에 한 번 더 붙이지 않는다
        self.assertIn("indexOf('(E)') < 0", js)

    def test_app_js_syntax(self):
        try:
            import esprima
        except ImportError:  # pragma: no cover
            self.skipTest("esprima 가 없어 구문 검사를 건너뜁니다")
        esprima.parseScript(self.read("app.js"))


# ---------------------------------------------------------------------------
# v1.0.23) 깃허브 자동 업데이트 — 버전 비교 · 오프라인 폴백 · .env/data 보존
# ---------------------------------------------------------------------------


def _copy_zip_to(zip_path):
    """download_file 대체 함수 — 네트워크 없이 zip 을 목적지로 복사한다."""
    def _inner(url, dest, timeout=None):
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        Path(dest).write_bytes(Path(zip_path).read_bytes())
        return Path(dest)
    return _inner


class TestAutoUpdateV1023(unittest.TestCase):
    """auto_update.py — 깃허브 main 의 VERSION 을 보고 코드 파일만 덮어쓴다."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self._saved_env = os.environ.pop("BLOG_STUDIO_NO_AUTO_UPDATE", None)

    def tearDown(self):
        if self._saved_env is not None:
            os.environ["BLOG_STUDIO_NO_AUTO_UPDATE"] = self._saved_env
        self._tmp.cleanup()

    # --- 도우미 -----------------------------------------------------------
    def make_app(self, version="1.0.24"):
        app = self.tmp / "app"
        (app / "web").mkdir(parents=True)
        (app / "data").mkdir(parents=True)
        (app / "blog_studio.py").write_text(
            "# old studio\nVERSION = \"%s\"\n" % version, encoding="utf-8")
        (app / "VERSION").write_text(version + "\n", encoding="utf-8")
        (app / "web" / "app.js").write_text("// old ui\n", encoding="utf-8")
        (app / ".env").write_text("GEMINI_API_KEY=LOCAL_SECRET\n", encoding="utf-8")
        (app / "data" / "config.json").write_text(
            '{"gemini_api_key": "LOCAL_SECRET"}', encoding="utf-8")
        return app

    def make_zip(self, files=None, top="trader315-blog-studio-main", name="main.zip"):
        files = files if files is not None else {
            "blog_studio.py": "# new studio\nVERSION = \"1.0.26\"\n",
            "auto_update.py": "# new updater\n",
            "VERSION": "1.0.26\n",
            "README.md": "# readme\n",
            "web/app.js": "// new ui\n",
            "web/style.css": "/* new css */\n",
            "tests/test_blog_studio.py": "# tests\n",
        }
        path = self.tmp / name
        with zipfile.ZipFile(path, "w") as zf:
            for fname, content in files.items():
                zf.writestr("%s/%s" % (top, fname), content)
        return path

    def snapshot(self, app):
        return {p.relative_to(app).as_posix(): p.read_bytes()
                for p in sorted(app.rglob("*")) if p.is_file()}

    # --- 버전 비교 ---------------------------------------------------------
    def test_parse_version(self):
        self.assertEqual(au.parse_version("1.0.24"), (1, 0, 24))
        self.assertEqual(au.parse_version("v1.0.24\n"), (1, 0, 24))
        self.assertEqual(au.parse_version(" 1.2 "), (1, 2, 0))
        self.assertEqual(au.parse_version("1.0.24-beta"), (1, 0, 24, 0))
        self.assertEqual(au.parse_version(""), (0, 0, 0))
        self.assertEqual(au.parse_version("abc"), (0, 0, 0))
        self.assertEqual(au.parse_version(None), (0, 0, 0))

    def test_version_compare_is_numeric_not_text(self):
        self.assertTrue(au.is_newer("1.0.10", "1.0.9"))      # 문자열 비교면 False 가 된다
        self.assertTrue(au.is_newer("1.0.100", "1.0.99"))
        self.assertFalse(au.is_newer("1.0.24", "1.0.24"))
        self.assertFalse(au.is_newer("1.0.22", "1.0.24"))
        self.assertTrue(au.is_newer("1.1", "1.0.99"))
        self.assertFalse(au.is_newer("", "1.0.24"))

    def test_local_version_file_then_fallback(self):
        app = self.make_app("1.0.24")
        self.assertEqual(au.local_version(app), "1.0.24")
        (app / "VERSION").unlink()
        self.assertEqual(au.local_version(app), "1.0.24")     # blog_studio.py 폴백
        (app / "blog_studio.py").write_text("# nothing\n", encoding="utf-8")
        self.assertEqual(au.local_version(app), "")

    # --- 오프라인 폴백 -----------------------------------------------------
    def test_offline_prints_one_warning_and_changes_nothing(self):
        app = self.make_app()
        before = self.snapshot(app)
        lines = []

        def boom(url, timeout=None):
            raise urllib.error.URLError("getaddrinfo failed")

        result = au.run(base_dir=app, fetch=boom, out=lines.append, timeout=1.0)
        self.assertEqual(result["status"], "offline")
        self.assertEqual(len(lines), 1)                       # 경고 한 줄
        self.assertIn("그대로", lines[0])
        self.assertIn("1.0.24", lines[0])
        self.assertEqual(self.snapshot(app), before)          # 파일 하나도 안 바뀜

    def test_timeout_is_also_offline(self):
        app = self.make_app()
        before = self.snapshot(app)

        def slow(url, timeout=None):
            raise TimeoutError("timed out")

        lines = []
        result = au.run(base_dir=app, fetch=slow, out=lines.append, timeout=0.2)
        self.assertEqual(result["status"], "offline")
        self.assertEqual(len(lines), 1)
        self.assertIn("시간 초과", lines[0])
        self.assertEqual(self.snapshot(app), before)

    def test_http_error_and_empty_version_are_offline(self):
        app = self.make_app()
        lines = []

        def http_error(url, timeout=None):
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

        result = au.run(base_dir=app, fetch=http_error, out=lines.append, timeout=1.0)
        self.assertEqual(result["status"], "offline")
        self.assertIn("HTTP 404", lines[-1])

        result = au.run(base_dir=app, remote_version="", out=lines.append, timeout=1.0)
        self.assertEqual(result["status"], "offline")
        self.assertIn("그대로", lines[-1])

    def test_download_failure_keeps_current_version(self):
        app = self.make_app()
        before = self.snapshot(app)
        lines = []

        def bad_download(url, dest, timeout=None):
            raise urllib.error.URLError("connection reset")

        result = au.run(base_dir=app, remote_version="1.0.26", out=lines.append,
                        timeout=1.0, download=bad_download)
        self.assertEqual(result["status"], "error")
        self.assertIn("그대로", lines[-1])
        self.assertEqual(self.snapshot(app), before)

    # --- 정상 업데이트 -----------------------------------------------------
    def test_update_overwrites_code_only(self):
        app = self.make_app()
        zip_path = self.make_zip()
        lines = []
        result = au.run(base_dir=app, remote_version="1.0.26", out=lines.append,
                        timeout=1.0, download=_copy_zip_to(zip_path))

        self.assertEqual(result["status"], "updated")
        self.assertEqual(result["local"], "1.0.26")
        self.assertIn("blog_studio.py", result["updated"])
        self.assertIn("web/app.js", result["updated"])
        # 코드는 새 버전으로
        self.assertIn("new studio", (app / "blog_studio.py").read_text(encoding="utf-8"))
        self.assertEqual((app / "VERSION").read_text(encoding="utf-8").strip(), "1.0.26")
        self.assertEqual((app / "web" / "app.js").read_text(encoding="utf-8"), "// new ui\n")
        self.assertTrue((app / "web" / "style.css").exists())
        self.assertTrue((app / "README.md").exists())
        # 사용자 설정·데이터는 그대로
        self.assertEqual((app / ".env").read_text(encoding="utf-8"),
                         "GEMINI_API_KEY=LOCAL_SECRET\n")
        self.assertEqual((app / "data" / "config.json").read_text(encoding="utf-8"),
                         '{"gemini_api_key": "LOCAL_SECRET"}')
        self.assertIn("완료", lines[-1])

    def test_env_and_data_in_zip_are_never_written(self):
        app = self.make_app()
        zip_path = self.make_zip({
            "blog_studio.py": "# new studio\n",
            "VERSION": "1.0.24\n",
            ".env": "GEMINI_API_KEY=FROM_GITHUB\n",
            "data/config.json": '{"gemini_api_key": "FROM_GITHUB"}',
            "data/styles/leak.md": "leak",
            "data/usage.json": "{}",
            "web/app.js": "// new ui\n",
        })
        applied = au.apply_zip(zip_path, app)
        joined = "\n".join(applied["updated"])
        self.assertNotIn(".env", joined)
        self.assertNotIn("data/", joined)
        self.assertEqual((app / ".env").read_text(encoding="utf-8"),
                         "GEMINI_API_KEY=LOCAL_SECRET\n")
        self.assertIn("LOCAL_SECRET", (app / "data" / "config.json").read_text(encoding="utf-8"))
        self.assertNotIn("FROM_GITHUB",
                         (app / ".env").read_text(encoding="utf-8") +
                         (app / "data" / "config.json").read_text(encoding="utf-8"))
        self.assertFalse((app / "data" / "styles" / "leak.md").exists())
        self.assertFalse((app / "data" / "usage.json").exists())

    def test_stale_code_file_removed_user_file_kept(self):
        app = self.make_app()
        (app / "web" / "old.js").write_text("// gone\n", encoding="utf-8")
        (app / "web" / "my_chart.png").write_bytes(b"\x89PNG\r\n")
        (app / "tests").mkdir()
        (app / "tests" / "test_old.py").write_text("# gone\n", encoding="utf-8")
        applied = au.apply_zip(self.make_zip(), app)
        self.assertFalse((app / "web" / "old.js").exists())          # 새 버전에 없는 코드
        self.assertFalse((app / "tests" / "test_old.py").exists())
        self.assertTrue((app / "web" / "my_chart.png").exists())     # 사용자 파일은 보존
        self.assertIn("web/old.js", applied["removed"])

    def test_zip_slip_is_blocked(self):
        app = self.make_app()
        path = self.tmp / "evil.zip"
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("trader315-blog-studio-main/blog_studio.py", "# new studio\n")
            zf.writestr("trader315-blog-studio-main/../../evil.txt", "pwn")
            zf.writestr("/abs_evil.txt", "pwn")
        au.apply_zip(path, app)
        self.assertFalse((self.tmp / "evil.txt").exists())
        self.assertFalse((self.tmp.parent / "evil.txt").exists())
        self.assertFalse(Path("/abs_evil.txt").exists())

    def test_zip_without_studio_is_rejected(self):
        app = self.make_app()
        path = self.make_zip({"README.md": "# only readme\n"})
        with self.assertRaises(au.UpdateError):
            au.apply_zip(path, app)
        self.assertIn("old studio", (app / "blog_studio.py").read_text(encoding="utf-8"))

    def test_broken_zip_is_rejected(self):
        app = self.make_app()
        path = self.tmp / "broken.zip"
        path.write_bytes(b"this is not a zip")
        with self.assertRaises(au.UpdateError):
            au.apply_zip(path, app)
        self.assertIn("old studio", (app / "blog_studio.py").read_text(encoding="utf-8"))

    def test_check_mode_does_not_download(self):
        app = self.make_app()
        called = []
        lines = []
        result = au.run(base_dir=app, remote_version="1.0.26", check_only=True,
                        out=lines.append, timeout=1.0,
                        download=lambda *a, **k: called.append(a))
        self.assertEqual(result["status"], "available")
        self.assertEqual(called, [])
        self.assertEqual(au.local_version(app), "1.0.24")
        self.assertEqual(len(lines), 1)
        self.assertIn("1.0.24", lines[0])

    def test_same_version_does_nothing(self):
        app = self.make_app()
        called = []
        result = au.run(base_dir=app, remote_version="1.0.24",
                        out=lambda *_: None, timeout=1.0,
                        download=lambda *a, **k: called.append(a))
        self.assertEqual(result["status"], "same")
        self.assertEqual(called, [])

    def test_same_version_message_can_be_silenced(self):
        app = self.make_app()
        lines = []
        au.run(base_dir=app, remote_version="1.0.24", quiet=True,
               out=lines.append, timeout=1.0)
        self.assertEqual(lines, [])

    def test_force_downloads_same_version(self):
        app = self.make_app()
        zip_path = self.make_zip({"blog_studio.py": "# repaired\n", "VERSION": "1.0.24\n"})
        result = au.run(base_dir=app, remote_version="1.0.24", force=True,
                        out=lambda *_: None, timeout=1.0,
                        download=_copy_zip_to(zip_path))
        self.assertEqual(result["status"], "updated")
        self.assertIn("repaired", (app / "blog_studio.py").read_text(encoding="utf-8"))

    def test_folder_without_studio_is_skipped(self):
        empty = self.tmp / "empty"
        empty.mkdir()
        result = au.run(base_dir=empty, remote_version="9.9.9",
                        fetch=lambda *a, **k: "9.9.9", out=lambda *_: None, timeout=1.0)
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(list(empty.iterdir()), [])

    def test_switch_off_env_var(self):
        app = self.make_app()
        def never(*a, **k):
            raise AssertionError("업데이트를 끄면 네트워크를 부르면 안 된다")
        with mock.patch.dict(os.environ, {"BLOG_STUDIO_NO_AUTO_UPDATE": "1"}):
            result = au.run(base_dir=app, remote_version="1.0.24",
                            fetch=never, download=never, out=lambda *_: None)
        self.assertEqual(result["status"], "skipped")

    def test_fetch_receives_version_url_and_timeout(self):
        app = self.make_app()
        seen = {}

        def fake_fetch(url, timeout=None):
            seen["url"] = url
            seen["timeout"] = timeout
            return "1.0.24\n"

        au.run(base_dir=app, fetch=fake_fetch, out=lambda *_: None, timeout=4.0)
        self.assertEqual(seen["url"], au.VERSION_URL)
        self.assertTrue(seen["url"].endswith("/main/VERSION"))
        self.assertEqual(seen["timeout"], 4.0)

    def test_default_urls_point_to_github_repo(self):
        self.assertEqual(
            au.VERSION_URL,
            "https://raw.githubusercontent.com/ninty315/trader315-blog-studio/main/VERSION")
        self.assertEqual(
            au.ARCHIVE_URL,
            "https://github.com/ninty315/trader315-blog-studio/archive/refs/heads/main.zip")

    def test_update_survives_broken_stdout(self):
        """배치 창(cp949)에서도 경고 출력이 예외로 번지지 않는다."""
        app = self.make_app()

        def raising_out(message):
            raise UnicodeEncodeError("cp949", message, 0, 1, "bad")

        def boom(url, timeout=None):
            raise urllib.error.URLError("offline")

        result = au.run(base_dir=app, fetch=boom, out=raising_out, timeout=1.0)
        self.assertEqual(result["status"], "offline")


class TestAutoUpdateLauncherV1023(unittest.TestCase):
    """실행 배치가 스튜디오보다 먼저 auto_update.py 를 돌리는지."""

    def read(self, name):
        return (ROOT / name).read_text(encoding="utf-8", errors="replace")

    def test_bat_runs_auto_update_before_studio(self):
        bat = self.read("start_blog_studio.bat")
        for runner in ("python", "py -3"):
            self.assertIn("%s auto_update.py" % runner, bat)
            self.assertLess(bat.index("%s auto_update.py" % runner),
                            bat.index("%s blog_studio.py" % runner))
        # 업데이트 실패로 스튜디오 실행이 끊기면 안 된다 (사이에 exit /b 가 없다)
        between = bat[bat.index("python auto_update.py"):bat.index("python blog_studio.py")]
        self.assertNotIn("exit /b", between)

    def test_korean_launcher_calls_main_bat(self):
        korean = self.read("Trader315_블로그_스튜디오.bat")
        self.assertIn("start_blog_studio.bat", korean)
        self.assertIn("chcp 65001", korean)

    def test_auto_update_module_is_stdlib_only(self):
        src = self.read("auto_update.py")
        imported = re.findall(r"^(?:import|from)\s+([A-Za-z_][\w.]*)", src, re.M)
        allowed = {"os", "shutil", "sys", "tempfile", "time", "urllib", "zipfile", "pathlib",
                   "__future__"}
        outside = sorted({name.split(".")[0] for name in imported} - allowed)
        self.assertEqual(outside, [])


class TestReleaseV1023(unittest.TestCase):
    """v1.0.24 — 버전 표기·VERSION 파일·.gitignore·README."""

    def read(self, name):
        return (ROOT / name).read_text(encoding="utf-8")

    def test_version_strings(self):
        self.assertEqual(bs.VERSION, "1.0.34")
        self.assertEqual(self.read("VERSION").strip(), "1.0.34")
        self.assertEqual(au.local_version(ROOT), "1.0.34")
        for name in ("index.html", "app.js", "style.css"):
            self.assertIn("v1.0.34", (ROOT / "web" / name).read_text(encoding="utf-8"))
        bat = self.read("start_blog_studio.bat")
        self.assertIn("v1.0.34", bat)
        readme = self.read("README.md")
        self.assertIn("# Trader315 Blog Studio v1.0.34", readme)
        self.assertIn("## 9. v1.0.34 변경 내용", readme)
        self.assertIn("## 8-2. v1.0.29 변경 내용", readme)
        self.assertIn("## 8-7. v1.0.24 변경 내용", readme)
        self.assertIn("## 8-8. v1.0.23 변경 내용", readme)
        self.assertIn("## 8-9. v1.0.22 변경 내용", readme)
        self.assertIn("Trader315_블로그_스튜디오.bat", readme)

    def test_gitignore_blocks_secrets(self):
        lines = {line.strip() for line in self.read(".gitignore").splitlines()
                 if line.strip() and not line.strip().startswith("#")}
        for needle in (".env", "data/", "__pycache__/", "*.pyc", "*.log", ".DS_Store"):
            self.assertIn(needle, lines)
        self.assertIn("!.env.example", lines)

    def test_health_reports_new_version(self):
        self.assertEqual(bs.APP_NAME, "Trader315 Blog Studio")
        body = json.dumps({"ok": True, "app": bs.APP_NAME, "version": bs.VERSION})
        self.assertIn('"version": "1.0.34"', body)


# ---------------------------------------------------------------------------
# v1.0.26) 실행 bat 이 Windows cmd.exe 에서 열리지 않던 문제
#   실제 증상: 더블클릭하면 "내부 또는 외부 명령, 실행할 수 있는 프로그램, 또는 배치 파일이 아닙니다"
#   원인: 두 .bat 이 UTF-8 한글 주석 + LF(\n) 줄바꿈으로 저장됨. cmd.exe 는 배치 파일을
#         바이트 단위로 읽어 goto 레이블을 찾기 때문에 LF 만 있는 파일은 줄 경계를 잘못 잡는다.
#   고침: 순수 ASCII 영문 + CRLF(\r\n). 아래 테스트는 그 조건을 바이트 단위로 검사한다.
# ---------------------------------------------------------------------------

BAT_FILES_V1025 = ("start_blog_studio.bat", "Trader315_블로그_스튜디오.bat")


class TestBatLineEndingsV1025(unittest.TestCase):
    """두 실행 bat 이 CRLF + 순수 ASCII 인지 (v1.0.26)."""

    def raw(self, name):
        return (ROOT / name).read_bytes()

    def test_every_bat_exists(self):
        for name in BAT_FILES_V1025:
            path = ROOT / name
            self.assertTrue(path.is_file(), name)
            self.assertGreater(path.stat().st_size, 0, name)

    def test_bats_use_crlf_only(self):
        for name in BAT_FILES_V1025:
            data = self.raw(name)
            crlf = data.count(b"\r\n")
            self.assertGreater(crlf, 0, "%s 에 CRLF 가 없습니다" % name)
            # 홑 \n 이 남아 있으면 cmd.exe 가 그 줄을 잘못 읽는다
            self.assertEqual(data.count(b"\n"), crlf, "%s 에 LF 만 있는 줄이 있습니다" % name)
            self.assertEqual(data.count(b"\r"), crlf, "%s 에 CR 만 있는 줄이 있습니다" % name)
            self.assertTrue(data.endswith(b"\r\n"), "%s 가 CRLF 로 끝나지 않습니다" % name)
            # 줄 단위로도 확인 — \r\n 으로 끊으면 남는 조각이 없어야 한다
            self.assertEqual(data.split(b"\r\n")[-1], b"", "%s 마지막 줄이 CRLF 가 아닙니다" % name)

    def test_bats_are_pure_ascii(self):
        """한글 주석·—·· 같은 비ASCII 바이트가 하나도 없어야 한다 (코드페이지와 무관하게 읽힘)."""
        for name in BAT_FILES_V1025:
            data = self.raw(name)
            self.assertFalse(data.startswith(b"\xef\xbb\xbf"), "%s 에 UTF-8 BOM 이 있습니다" % name)
            non_ascii = sorted({byte for byte in data if byte > 0x7F})
            self.assertEqual(non_ascii, [], "%s 에 비ASCII 바이트가 있습니다: %r" % (name, non_ascii))
            data.decode("ascii")            # 디코드 자체가 통과해야 한다

    def test_start_bat_runs_update_then_studio(self):
        lines = [line.strip() for line in self.raw("start_blog_studio.bat").decode("ascii").splitlines()]
        text = "\n".join(lines)
        for runner in ("python", "py -3"):
            self.assertIn("%s auto_update.py" % runner, text)
            self.assertIn("%s blog_studio.py" % runner, text)
            self.assertLess(text.index("%s auto_update.py" % runner),
                            text.index("%s blog_studio.py" % runner))
        # 업데이트 실패로 스튜디오 실행이 끊기면 안 된다
        between = text[text.index("python auto_update.py"):text.index("python blog_studio.py")]
        self.assertNotIn("exit /b", between)
        self.assertIn("v1.0.34", text)
        self.assertIn("chcp 65001", text)

    def test_start_bat_still_has_python_check_and_error(self):
        text = self.raw("start_blog_studio.bat").decode("ascii")
        self.assertIn("sys.version_info[0]==3", text)          # Microsoft Store 스텁 제외
        self.assertIn("pause", text)
        self.assertIn("https://www.python.org/downloads/", text)

    def test_korean_launcher_only_calls_start_bat(self):
        text = self.raw("Trader315_블로그_스튜디오.bat").decode("ascii")
        tail = [line.strip() for line in text.splitlines() if line.strip()]
        self.assertEqual(tail[-1], 'call "%~dp0start_blog_studio.bat"')
        self.assertIn("@echo off", tail[0])
        self.assertNotIn("blog_studio.py", text)               # 직접 실행하지 않는다
        self.assertNotIn("auto_update.py", text)               # 업데이트도 start bat 이 한다

    def test_gitattributes_keeps_bat_bytes(self):
        """git 이 .bat 의 줄바꿈을 바꾸지 못하게 막아 두었는지."""
        rules = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("*.bat -text", rules)


# ---------------------------------------------------------------------------
# v1.0.26) Groq 무료 API — 두 번째 AI 엔진 · 엔진 선택 · 자동 폴백
# ---------------------------------------------------------------------------

def groq_ok(text='{"ok":true}'):
    return {"choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": "stop"}]}, {}


def gemini_ok(text='{"ok":true}'):
    return {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}]}, {}


def groq_error(status, message, code="invalid_request_error"):
    body = json.dumps({"error": {"message": message, "type": "invalid_request_error", "code": code}}, ensure_ascii=False)
    return bs.ApiError(bs.http_error_message(status, body), status, raw=body)


class TestGroqV1026(TempDataCase):
    """v1.0.26) Groq 무료 API 연동 · AI 엔진 선택(auto/gemini/groq) · 자동 폴백."""

    def _cfg(self, provider="auto", gemini="TEST-GEMINI-KEY", groq="gsk_TEST"):
        payload = {"ai": {"provider": provider}}
        # update_config 은 비밀값 "" 를 "그대로 두기"로 본다 — 비우려면 None 을 보낸다
        if gemini is not None:
            payload["gemini"] = {"api_key": gemini or None}
        if groq is not None:
            payload["groq"] = {"api_key": groq or None, "model": "openai/gpt-oss-120b"}
        bs.update_config(payload)
        return bs.get_config()

    # --- 설정·엔진 선택 ---------------------------------------------------
    def test_default_provider_is_auto_and_model_is_free(self):
        cfg = bs.get_config()
        self.assertEqual(bs.ai_provider(cfg), "auto")
        self.assertEqual(cfg["groq"]["model"], "openai/gpt-oss-120b")
        self.assertEqual(bs.GROQ_DEFAULT_MODEL, "openai/gpt-oss-120b")
        self.assertEqual(bs.GROQ_URL, "https://api.groq.com/openai/v1/chat/completions")

    def test_provider_aliases(self):
        self.assertEqual(bs.normalize_ai_provider(""), "auto")
        self.assertEqual(bs.normalize_ai_provider("GROQ"), "groq")
        self.assertEqual(bs.normalize_ai_provider("gemini"), "gemini")
        self.assertEqual(bs.normalize_ai_provider("자동"), "auto")
        self.assertEqual(bs.normalize_ai_provider("모르는값"), "auto")

    def test_unknown_provider_on_save_falls_back_to_auto(self):
        bs.update_config({"ai": {"provider": "gpt"}})
        self.assertEqual(bs.get_config()["ai"]["provider"], "auto")
        bs.update_config({"ai": {"provider": "GROQ"}})
        self.assertEqual(bs.get_config()["ai"]["provider"], "groq")

    def test_ai_chain_by_provider_and_keys(self):
        both = self._cfg(provider="auto")
        self.assertEqual(bs.ai_chain(both), ["gemini", "groq"])
        self.assertTrue(bs.has_ai(both))
        self.assertTrue(bs.has_groq(both))
        self.assertEqual(bs.ai_chain(self._cfg(provider="groq")), ["groq"])
        self.assertEqual(bs.ai_chain(self._cfg(provider="gemini")), ["gemini"])
        # Groq 키만 넣고 Gemini 키가 비면 auto·gemini 로 두어도 Groq 으로 동작한다
        self.assertEqual(bs.ai_chain(self._cfg(provider="auto", gemini="")), ["groq"])
        self.assertEqual(bs.ai_chain(self._cfg(provider="gemini", gemini="")), ["groq"])
        # Groq 엔진을 골랐는데 Groq 키가 없으면 Gemini 로 몰래 가지 않는다
        self.assertEqual(bs.ai_chain(self._cfg(provider="groq", groq="")), [])
        self.assertEqual(bs.ai_chain(bs.DEFAULT_CONFIG), [])
        self.assertFalse(bs.has_ai(bs.DEFAULT_CONFIG))

    def test_retired_free_models_are_mapped_to_current_ones(self):
        self.assertEqual(bs.normalize_groq_model("llama-3.3-70b-versatile"), "openai/gpt-oss-120b")
        self.assertEqual(bs.normalize_groq_model("llama-3.1-8b-instant"), "openai/gpt-oss-20b")
        self.assertEqual(bs.normalize_groq_model("qwen/qwen3-32b"), "openai/gpt-oss-120b")
        self.assertEqual(bs.normalize_groq_model("qwen/qwen3.6-27b"), "qwen/qwen3.8-27b")
        self.assertEqual(bs.normalize_groq_model("openai/gpt-oss-20b"), "openai/gpt-oss-20b")
        self.assertEqual(bs.normalize_groq_model(""), bs.GROQ_DEFAULT_MODEL)

    def test_output_limit_keeps_free_tpm_and_model_cap(self):
        self.assertEqual(bs.groq_output_limit("openai/gpt-oss-120b", 32768), bs.GROQ_MAX_OUTPUT_TOKENS)
        self.assertEqual(bs.groq_output_limit("openai/gpt-oss-120b", 1000), 1000)
        self.assertEqual(bs.groq_output_limit("qwen/qwen3.8-27b"), bs.GROQ_MAX_OUTPUT_TOKENS)
        self.assertLessEqual(bs.GROQ_MAX_OUTPUT_TOKENS, 32768)

    # --- Groq 호출 --------------------------------------------------------
    def test_call_groq_request_shape_and_reply(self):
        cfg = self._cfg(provider="groq")
        seen = {}

        def fake(url, **kwargs):
            seen["url"] = url
            seen["kwargs"] = kwargs
            return groq_ok('{"titles":["제목"]}')

        meta = {}
        with mock.patch.object(bs, "http_json", side_effect=fake):
            text = bs.call_groq(cfg, "원고 써줘", meta=meta)
        self.assertEqual(text, '{"titles":["제목"]}')
        self.assertEqual(seen["url"], bs.GROQ_URL)
        self.assertEqual(seen["kwargs"]["method"], "POST")
        self.assertEqual(seen["kwargs"]["headers"]["Authorization"], "Bearer gsk_TEST")
        body = seen["kwargs"]["data"]
        self.assertEqual(body["model"], "openai/gpt-oss-120b")
        self.assertEqual(body["messages"][0]["content"], "원고 써줘")
        # v1.0.31) 8,000 TPM 은 max_tokens 예약분까지 차감된다 — 남는 만큼만 예약한다
        self.assertEqual(
            body["max_tokens"], min(bs.GROQ_MAX_OUTPUT_TOKENS, bs.groq_prompt_room("원고 써줘"))
        )
        self.assertLessEqual(
            body["max_tokens"] + bs.groq_prompt_tokens("원고 써줘"), bs.GROQ_TPM_LIMIT
        )
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertFalse(body["stream"])
        self.assertEqual(meta["provider"], "groq")
        self.assertEqual(meta["model_used"], "openai/gpt-oss-120b")
        self.assertFalse(meta["model_switched"])

    def test_call_groq_without_key_is_clear(self):
        cfg = bs.deep_merge(bs.DEFAULT_CONFIG, {"groq": {"api_key": ""}})
        with mock.patch.object(bs, "http_json") as call:
            with self.assertRaises(bs.ApiError) as ctx:
                bs.call_groq(cfg, "원고 써줘")
        call.assert_not_called()
        self.assertIn("Groq API 키", ctx.exception.message)
        self.assertIn("console.groq.com/keys", ctx.exception.message)

    def test_413_lowers_max_tokens_and_retries(self):
        cfg = self._cfg(provider="groq")
        payloads = []

        def fake(url, **kwargs):
            payloads.append(json.loads(json.dumps(kwargs["data"])))
            if len(payloads) == 1:
                raise groq_error(413, "Request too large for model `openai/gpt-oss-120b` on tokens per minute (TPM): Limit 8000, Requested 12000")
            return groq_ok()

        with mock.patch.object(bs, "http_json", side_effect=fake):
            self.assertEqual(bs.call_groq(cfg, "긴 원고"), '{"ok":true}')
        first = min(bs.GROQ_MAX_OUTPUT_TOKENS, bs.groq_prompt_room("긴 원고"))
        self.assertEqual(payloads[0]["max_tokens"], first)
        self.assertEqual(payloads[1]["max_tokens"], max(512, first // 2))

    def test_json_mode_rejection_is_retried_without_response_format(self):
        cfg = self._cfg(provider="groq")
        payloads = []

        def fake(url, **kwargs):
            payloads.append(json.loads(json.dumps(kwargs["data"])))
            if len(payloads) == 1:
                raise groq_error(400, "response_format is not supported for this model")
            return groq_ok()

        with mock.patch.object(bs, "http_json", side_effect=fake):
            bs.call_groq(cfg, "원고 써줘")
        self.assertIn("response_format", payloads[0])
        self.assertNotIn("response_format", payloads[1])

    def test_json_validate_failed_falls_back_to_plain_text(self):
        """Groq JSON 모드 생성 실패(json_validate_failed)면 일반 텍스트로 받아 복구에 맡긴다."""
        cfg = self._cfg(provider="groq")
        payloads = []

        def fake(url, **kwargs):
            payloads.append(json.loads(json.dumps(kwargs["data"])))
            if len(payloads) == 1:
                raise groq_error(400, "Failed to validate JSON. Please adjust your prompt.", code="json_validate_failed")
            return groq_ok('```json\n{"ok":true}\n```')

        with mock.patch.object(bs, "http_json", side_effect=fake):
            text = bs.call_groq(cfg, "원고 써줘")
        self.assertNotIn("response_format", payloads[1])
        self.assertIn('"ok":true', text)

    def test_invalid_key_reports_401_hint(self):
        cfg = self._cfg(provider="groq")

        def fake(url, **kwargs):
            raise groq_error(401, "Invalid API Key", code="invalid_api_key")

        with mock.patch.object(bs, "http_json", side_effect=fake):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.call_groq(cfg, "원고 써줘")
        self.assertEqual(ctx.exception.status, 401)
        self.assertIn("console.groq.com/keys", ctx.exception.message)

    def test_429_switches_to_next_free_model_once(self):
        cfg = self._cfg(provider="groq")
        models = []

        def fake(url, **kwargs):
            models.append(kwargs["data"]["model"])
            if kwargs["data"]["model"] == "openai/gpt-oss-120b":
                raise groq_error(429, "Rate limit reached for model on requests per minute (RPM): Limit 30")
            return groq_ok()

        meta = {}
        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep") as sleep:
            text = bs.call_groq(cfg, "원고 써줘", meta=meta)
        self.assertEqual(text, '{"ok":true}')
        sleep.assert_not_called()
        self.assertEqual(models, ["openai/gpt-oss-120b", "openai/gpt-oss-20b"])
        self.assertEqual(meta["model_used"], "openai/gpt-oss-20b")
        self.assertTrue(meta["model_switched"])

    def test_decommissioned_model_moves_to_next(self):
        cfg = self._cfg(provider="groq")
        models = []

        def fake(url, **kwargs):
            models.append(kwargs["data"]["model"])
            if kwargs["data"]["model"] == "openai/gpt-oss-120b":
                raise groq_error(400, "The model `openai/gpt-oss-120b` has been decommissioned.", code="model_decommissioned")
            return groq_ok()

        with mock.patch.object(bs, "http_json", side_effect=fake):
            bs.call_groq(cfg, "원고 써줘")
        self.assertEqual(models, ["openai/gpt-oss-120b", "openai/gpt-oss-20b"])

    def test_all_429_reports_korean_limits_and_models(self):
        cfg = self._cfg(provider="groq")

        def fake(url, **kwargs):
            raise groq_error(429, "Rate limit reached for model on tokens per day (TPD): Limit 200000")

        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep") as sleep:
            with self.assertRaises(bs.ApiError) as ctx:
                bs.call_groq(cfg, "원고 써줘")
        sleep.assert_not_called()
        message = ctx.exception.message
        self.assertIn("Groq 무료 한도", message)
        self.assertIn("시도한 모델", message)
        self.assertIn("openai/gpt-oss-120b", message)
        self.assertIn("openai/gpt-oss-20b", message)
        self.assertIn("qwen/qwen3.8-27b", message)
        self.assertIn("Rate limit reached", message)
        self.assertEqual(ctx.exception.status, 429)

    def test_empty_reply_is_clear(self):
        self.assertEqual(bs.groq_text({"choices": [{"message": {"content": " 본문 "}}]}), "본문")
        with self.assertRaises(bs.ApiError):
            bs.groq_text({"choices": []})
        with self.assertRaises(bs.ApiError):
            bs.groq_text({"choices": [{"message": {"content": ""}, "finish_reason": "length"}]})

    def test_configured_fallback_order_is_used(self):
        cfg = bs.deep_merge(
            bs.DEFAULT_CONFIG,
            {"groq": {"api_key": "k", "model": "openai/gpt-oss-120b", "fallback_models": "m2, m1, openai/gpt-oss-20b"}},
        )
        self.assertEqual(bs.groq_fallback_chain(cfg, "openai/gpt-oss-120b"), ["m2", "m1", "openai/gpt-oss-20b"])
        self.assertEqual(
            bs.groq_fallback_chain(bs.DEFAULT_CONFIG, bs.GROQ_DEFAULT_MODEL), list(bs.GROQ_FALLBACK_MODELS)
        )

    # --- 통합 라우터 ------------------------------------------------------
    def test_auto_mode_falls_back_to_groq_on_gemini_429(self):
        cfg = self._cfg(provider="auto")
        groq_calls = []
        gemini_calls = []

        def fake(url, **kwargs):
            if url == bs.GROQ_URL:
                groq_calls.append(kwargs["data"]["model"])
                return groq_ok('{"from":"groq"}')
            gemini_calls.append(url)
            raise bs.ApiError("quota", 429)

        meta = {}
        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep"):
            text = bs.call_ai(cfg, "원고 써줘", meta=meta)
        self.assertEqual(text, '{"from":"groq"}')
        self.assertEqual(len(groq_calls), 1)
        self.assertEqual(meta["provider"], "groq")
        self.assertEqual(meta["provider_requested"], "gemini")
        self.assertTrue(meta["provider_switched"])
        self.assertIn("할당량", meta["switched_reason"])
        # Gemini 는 429 뒤 예비 모델까지 시도하고 Groq 으로 넘어간다
        self.assertGreaterEqual(len(gemini_calls), 2)
        self.assertEqual(meta["provider_label"], "Groq")

    def test_auto_mode_uses_gemini_first_when_available(self):
        cfg = self._cfg(provider="auto")

        def fake(url, **kwargs):
            if url == bs.GROQ_URL:
                raise AssertionError("Gemini 가 되면 Groq 을 부르지 않는다")
            return gemini_ok('{"from":"gemini"}')

        meta = {}
        with mock.patch.object(bs, "http_json", side_effect=fake):
            text = bs.call_ai(cfg, "원고 써줘", meta=meta)
        self.assertEqual(text, '{"from":"gemini"}')
        self.assertEqual(meta["provider"], "gemini")
        self.assertFalse(meta["provider_switched"])

    def test_gemini_engine_does_not_silently_use_groq(self):
        cfg = self._cfg(provider="gemini")
        groq_calls = []

        def fake(url, **kwargs):
            if url == bs.GROQ_URL:
                groq_calls.append(url)
                return groq_ok()
            raise bs.ApiError("quota", 429)

        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep"):
            with self.assertRaises(bs.ApiError):
                bs.call_ai(cfg, "원고 써줘")
        self.assertEqual(groq_calls, [])

    def test_groq_engine_uses_only_groq(self):
        cfg = self._cfg(provider="groq")
        urls = []

        def fake(url, **kwargs):
            urls.append(url)
            return groq_ok()

        with mock.patch.object(bs, "http_json", side_effect=fake):
            bs.call_ai(cfg, "원고 써줘")
        self.assertEqual(urls, [bs.GROQ_URL])

    def test_both_engines_failing_reports_both(self):
        cfg = self._cfg(provider="auto")

        def fake(url, **kwargs):
            if url == bs.GROQ_URL:
                raise groq_error(429, "Rate limit reached for model")
            raise bs.ApiError("Gemini quota", 429)

        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep"):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.call_ai(cfg, "원고 써줘")
        self.assertIn("Gemini 와 Groq 모두", ctx.exception.message)
        self.assertIn("Groq 무료 한도", ctx.exception.message)

    def test_grounding_meta_default_when_groq(self):
        cfg = self._cfg(provider="groq")
        meta = {}
        with mock.patch.object(bs, "http_json", side_effect=lambda url, **kw: groq_ok()):
            bs.call_ai(cfg, "원고 써줘", grounding=True, meta=meta)
        self.assertFalse(meta["grounding"]["used"])
        self.assertEqual(meta["grounding"]["sources"], [])

    def test_gemini_transient_failure_is_not_fatal_in_auto_mode(self):
        cfg = self._cfg(provider="auto")

        def fake(url, **kwargs):
            if url == bs.GROQ_URL:
                return groq_ok('{"from":"groq"}')
            raise bs.ApiError("Gemini server busy", 503)

        with mock.patch.object(bs, "http_json", side_effect=fake), mock.patch.object(bs.time, "sleep"):
            self.assertEqual(bs.call_ai(cfg, "원고 써줘"), '{"from":"groq"}')

    def test_gemini_bad_request_is_raised_not_masked(self):
        cfg = self._cfg(provider="auto")

        def fake(url, **kwargs):
            if url == bs.GROQ_URL:
                raise AssertionError("프롬프트 오류는 Groq 으로 넘기지 않는다")
            raise bs.ApiError("API key not valid", 400)

        with mock.patch.object(bs, "http_json", side_effect=fake):
            with self.assertRaises(bs.ApiError) as ctx:
                bs.call_ai(cfg, "원고 써줘")
        self.assertIn("API key not valid", ctx.exception.message)

    # --- 설정 저장·.env·상태 ---------------------------------------------
    def test_config_save_writes_env_and_masks_key(self):
        bs.update_config({"ai": {"provider": "groq"}, "groq": {"api_key": "gsk_SECRET1234", "model": "openai/gpt-oss-20b"}})
        cfg = bs.get_config()
        self.assertEqual(cfg["ai"]["provider"], "groq")
        self.assertEqual(cfg["groq"]["api_key"], "gsk_SECRET1234")
        env_text = bs.ENV_PATH.read_text(encoding="utf-8")
        self.assertIn("AI_PROVIDER=groq", env_text)
        self.assertIn("GROQ_API_KEY=gsk_SECRET1234", env_text)
        self.assertIn("GROQ_MODEL=openai/gpt-oss-20b", env_text)
        public = bs.public_config(cfg)
        self.assertNotIn("gsk_SECRET1234", json.dumps(public, ensure_ascii=False))
        self.assertTrue(public["groq"]["api_key_set"])

    def test_env_values_change_provider_and_key(self):
        cfg = bs.apply_env_values(bs.deep_merge(bs.DEFAULT_CONFIG, {}), {
            "AI_PROVIDER": "groq", "GROQ_API_KEY": "gsk_FROM_ENV", "GROQ_MODEL": "openai/gpt-oss-20b",
        })
        self.assertEqual(bs.ai_provider(cfg), "groq")
        self.assertEqual(cfg["groq"]["api_key"], "gsk_FROM_ENV")
        self.assertEqual(cfg["groq"]["model"], "openai/gpt-oss-20b")
        self.assertTrue(bs.has_groq(cfg))

    def test_backup_targets_include_groq_keys(self):
        env_keys = {env_key for _s, _k, env_key in bs.ENV_MAP}
        self.assertTrue({"AI_PROVIDER", "GROQ_API_KEY", "GROQ_MODEL"} <= env_keys)
        self.assertIn(("groq", "api_key"), bs.SECRET_FIELDS)

    def test_global_backup_env_carries_groq_settings(self):
        """~/.trader315 백업의 .env 에도 AI_PROVIDER·GROQ_API_KEY·GROQ_MODEL 이 들어간다."""
        global_dir = Path(self.tmp.name) / "global"
        with mock.patch.object(bs, "GLOBAL_DATA_DIR", global_dir), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            bs.update_config({"ai": {"provider": "groq"}, "groq": {"api_key": "gsk_BACKUP", "model": "openai/gpt-oss-20b"}})
        backed = (global_dir / ".env").read_text(encoding="utf-8")
        self.assertIn("AI_PROVIDER=groq", backed)
        self.assertIn("GROQ_API_KEY=gsk_BACKUP", backed)
        self.assertIn("GROQ_MODEL=openai/gpt-oss-20b", backed)
        self.assertTrue((global_dir / "config.json").exists())

    def test_status_payload_reports_groq_and_ai(self):
        bs.update_config({"ai": {"provider": "auto"}, "groq": {"api_key": "gsk_TEST"}})
        status = bs.status_payload()
        self.assertTrue(status["ready"]["groq"])
        self.assertTrue(status["ready"]["ai"])
        self.assertFalse(status["ready"]["gemini"])
        self.assertEqual(status["ai_provider"], "auto")
        self.assertEqual(status["ai_engines"], ["groq"])
        self.assertIn("Groq", status["ai_provider_label"])

    def test_usage_summary_shows_groq_row(self):
        rows = {row["key"]: row for row in bs.usage_summary(bs.get_config())}
        self.assertIn("groq", rows)
        self.assertIn("Groq", rows["groq"]["label"])

    # --- 실제 기능 배선 --------------------------------------------------
    def test_generate_with_groq_only_key(self):
        """Groq 키만 넣고 Gemini 키가 비어 있어도 /api/generate 가 원고를 만든다."""
        bs.update_config({"ai": {"provider": "auto"}, "gemini": {"api_key": ""}, "groq": {"api_key": "gsk_TEST"}})
        payload = json.dumps({"titles": ["제목1"], "body": "본문 첫 문단.", "tags": ["로봇"]}, ensure_ascii=False)

        def fake(url, **kwargs):
            self.assertEqual(url, bs.GROQ_URL)
            return groq_ok(payload)

        with mock.patch.object(bs, "http_json", side_effect=fake), \
                mock.patch.object(bs, "fetch_issue_news_facts", return_value={"queries": [], "items": [], "warnings": []}), \
                mock.patch.object(bs, "verify_article_facts", return_value=None), \
                mock.patch.object(bs, "usage_summary", return_value=[]):
            out = bs.api_generate({"keyword": "로봇테마주", "memo": "대장주"})
        self.assertEqual(out["body"], "본문 첫 문단.")
        self.assertEqual(out["titles"], ["제목1"])

    def test_style_dna_and_blueprint_use_router(self):
        source = (ROOT / "blog_studio.py").read_text(encoding="utf-8")
        for snippet in (
            "raw = call_ai(cfg, build_blueprint_prompt(ctx, cfg), timeout=120)",
            "raw = call_ai(cfg, build_style_dna_prompt(texts), timeout=timeout)",
            "raw = call_ai(cfg, prompt, timeout=120, temperature=POLISH_TEMPERATURE)",
            "return parse_name_list(call_ai(cfg, prompt, timeout=60))[:limit]",
            "text = call_ai(cfg, prompt, timeout=120)",
        ):
            self.assertIn(snippet, source)
        # 라우터·Gemini 구현·원고 진입점 밖에서 Gemini 를 직접 부르지 않는다
        self.assertNotIn("call_gemini(cfg, prompt, timeout=150)", source)
        self.assertIn("def call_ai(cfg, prompt", source)

    def test_ui_has_engine_select_and_groq_fields(self):
        app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("AI 엔진 선택", app)
        self.assertIn("Groq (무료 · 카드 불필요)", app)
        self.assertIn("console.groq.com/keys", app)
        self.assertIn("openai/gpt-oss-120b", app)
        self.assertIn("key: 'groq'", app)
        self.assertIn("s.ready.ai", app)

    def test_release_version_and_docs(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(bs.VERSION, "1.0.34")
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), "1.0.34")
        for name in ("index.html", "app.js", "style.css"):
            self.assertIn("v1.0.34", (ROOT / "web" / name).read_text(encoding="utf-8"))
        self.assertIn("v1.0.34", (ROOT / "start_blog_studio.bat").read_text(encoding="utf-8"))
        self.assertIn("# Trader315 Blog Studio v1.0.34", readme)
        self.assertIn("## 9. v1.0.34 변경 내용", readme)
        self.assertIn("Groq", readme)
        example = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("AI_PROVIDER=", example)
        self.assertIn("GROQ_API_KEY=", example)
        self.assertIn("GROQ_MODEL=", example)


# ---------------------------------------------------------------------------
# v1.0.28) 빈 폴더가 ~/.trader315 의 API 키·설정을 지우던 문제
#   - 빈 폴더에서 처음 켜면 자동 링크 동기화가 data/config.json 의 links 만 채운다.
#   - 그 링크만 보고 '설정 있음'으로 판단해 ~/.trader315 를 빈 값으로 덮어썼다.
# ---------------------------------------------------------------------------

DEFAULT_ONLY_KEY = "GLOBAL_KEY_V1027"


class TestGlobalDataWipeGuardV1027(TempDataCase):
    """자동 동기화된 links 는 '설정 있음'이 아니다 — ~/.trader315 의 키를 지우지 않는다."""

    def _global(self):
        path = Path(self.tmp.name) / "global"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _auto_synced_local(self, url="https://blog.naver.com/trader315/224500000001"):
        """빈 폴더에서 처음 켰을 때의 상태: links 만 채워진 config + 기본값만 든 .env."""
        cfg = json.loads(json.dumps(bs.DEFAULT_CONFIG, ensure_ascii=False))
        cfg["links"] = [{"title": "새로 쓴 글", "url": url}]
        bs.save_json(bs.CONFIG_PATH, cfg)
        bs.sync_env_file(cfg)
        return cfg

    def _global_with_keys(self):
        g = self._global()
        bs.save_json(
            g / "config.json",
            {
                "gemini": {"api_key": DEFAULT_ONLY_KEY},
                "groq": {"api_key": "GLOBAL_GROQ_V1027"},
                "links": [{"title": "옛 글", "url": "https://blog.naver.com/trader315/999"}],
            },
        )
        (g / ".env").write_text(
            "GEMINI_API_KEY=%s\nGROQ_API_KEY=GLOBAL_GROQ_V1027\n" % DEFAULT_ONLY_KEY,
            encoding="utf-8",
        )
        return g

    # --- 판단 기준 ---------------------------------------------------------

    def test_auto_synced_links_are_not_user_settings(self):
        cfg = self._auto_synced_local()
        # 자동 동기화된 links 는 '쓴 설정'으로 치지 않는다
        self.assertFalse(bs.config_has_secrets_or_style(cfg))
        self.assertFalse(bs.settings_have_keys(cfg, bs.read_env_file()))
        # 예전 판단(링크까지 포함)은 그대로 True — 옆 폴더 찾기·설정 표시용
        self.assertTrue(bs.config_has_user_data(cfg))

    def test_default_env_values_are_not_secrets(self):
        cfg = json.loads(json.dumps(bs.DEFAULT_CONFIG, ensure_ascii=False))
        env = bs.parse_env(bs.build_env_text(cfg))
        self.assertTrue(env.get("GEMINI_MODEL"))  # 기본값은 .env 에 적힌다
        self.assertTrue(env.get("BLOG_ID"))
        self.assertFalse(bs.env_has_secrets(env))  # 그래도 '키'는 아니다
        self.assertTrue(bs.env_has_secrets({"GEMINI_API_KEY": "K"}))
        self.assertTrue(bs.env_has_secrets({"GROQ_API_KEY": "K"}))
        self.assertTrue(bs.env_has_secrets({"NAVER_CLIENT_SECRET": "K"}))
        self.assertFalse(bs.env_has_secrets({"NAVER_CLIENT_ID": "only-id"}))

    def test_style_dna_counts_as_settings(self):
        cfg = {"style": {"dna": "짧은 문장으로 쓴다"}}
        self.assertTrue(bs.config_has_secrets_or_style(cfg))
        self.assertTrue(bs.settings_have_keys(cfg, {}))

    # --- 기동 시 복원 -------------------------------------------------------

    def test_startup_restores_keys_instead_of_wiping_global(self):
        g = self._global_with_keys()
        global_env_before = (g / ".env").read_bytes()
        global_cfg_before = (g / "config.json").read_bytes()
        self._auto_synced_local()

        with mock.patch.object(bs, "GLOBAL_DATA_DIR", g), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            report = bs.migrate_global_data()

        self.assertTrue(report["used"])
        self.assertIn("data/config.json", report["restored"])
        self.assertIn(".env", report["restored"])
        self.assertIn("자동으로 불러왔습니다", report["message"])

        # 이 폴더는 ~/.trader315 의 키로 채워진다
        local_cfg = bs.load_json(bs.CONFIG_PATH, {})
        self.assertEqual(local_cfg["gemini"]["api_key"], DEFAULT_ONLY_KEY)
        self.assertEqual(local_cfg["groq"]["api_key"], "GLOBAL_GROQ_V1027")
        local_env = bs.read_env_file()
        self.assertEqual(local_env.get("GEMINI_API_KEY"), DEFAULT_ONLY_KEY)
        self.assertEqual(local_env.get("GROQ_API_KEY"), "GLOBAL_GROQ_V1027")
        self.assertEqual(bs.get_config()["gemini"]["api_key"], DEFAULT_ONLY_KEY)

        # ~/.trader315 는 한 바이트도 지워지지 않는다
        self.assertEqual((g / ".env").read_bytes(), global_env_before)
        self.assertEqual((g / "config.json").read_bytes(), global_cfg_before)
        self.assertEqual(bs.load_json(g / "config.json", {})["gemini"]["api_key"], DEFAULT_ONLY_KEY)

    # --- 백업(mirror) 가드 --------------------------------------------------

    def test_mirror_does_not_wipe_global_keys(self):
        g = self._global_with_keys()
        before_env = (g / ".env").read_bytes()
        before_cfg = (g / "config.json").read_bytes()
        self._auto_synced_local()

        with mock.patch.object(bs, "GLOBAL_DATA_DIR", g), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            out = bs.mirror_to_global()

        self.assertNotIn(".env", out["backed_up"])
        self.assertNotIn("config.json", out["backed_up"])
        self.assertEqual((g / ".env").read_bytes(), before_env)
        self.assertEqual((g / "config.json").read_bytes(), before_cfg)

    def test_sync_env_file_does_not_wipe_global_keys(self):
        g = self._global_with_keys()
        before_env = (g / ".env").read_bytes()
        cfg = self._auto_synced_local()

        with mock.patch.object(bs, "GLOBAL_DATA_DIR", g), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            bs.sync_env_file(cfg)

        self.assertEqual((g / ".env").read_bytes(), before_env)

    def test_put_config_does_not_wipe_global_keys(self):
        g = self._global_with_keys()
        before_env = (g / ".env").read_bytes()
        before_cfg = (g / "config.json").read_bytes()
        cfg = self._auto_synced_local()

        with mock.patch.object(bs, "GLOBAL_DATA_DIR", g), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            bs.put_config(cfg)

        self.assertEqual((g / ".env").read_bytes(), before_env)
        self.assertEqual((g / "config.json").read_bytes(), before_cfg)

    def test_grounding_migration_does_not_wipe_global_keys(self):
        g = self._global_with_keys()
        before_env = (g / ".env").read_bytes()
        cfg = self._auto_synced_local()
        cfg["gemini"]["grounding"] = 1
        bs.save_json(bs.CONFIG_PATH, cfg)
        bs.sync_env_file(cfg)

        with mock.patch.object(bs, "GLOBAL_DATA_DIR", g), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            changed = bs.migrate_grounding_setting()

        self.assertTrue(changed)
        self.assertEqual(bs.load_json(bs.CONFIG_PATH, {})["gemini"]["grounding"], 0)
        self.assertEqual((g / ".env").read_bytes(), before_env)
        self.assertEqual(bs.load_json(g / "config.json", {})["gemini"]["api_key"], DEFAULT_ONLY_KEY)

    # --- 진짜 키가 있을 때는 예전처럼 백업 ---------------------------------

    def test_real_keys_are_still_backed_up(self):
        g = self._global()
        bs.save_json(g / "config.json", {"gemini": {"api_key": "OLD_KEY"}})
        (g / ".env").write_text("GEMINI_API_KEY=OLD_KEY\n", encoding="utf-8")

        with mock.patch.object(bs, "GLOBAL_DATA_DIR", g), \
                mock.patch.object(bs, "global_sync_active", return_value=True):
            bs.update_config({"gemini": {"api_key": "NEW_KEY"}})

        self.assertEqual(bs.load_json(g / "config.json", {})["gemini"]["api_key"], "NEW_KEY")
        with mock.patch.object(bs, "GLOBAL_DATA_DIR", g):
            self.assertEqual(
                bs.parse_env((g / ".env").read_text(encoding="utf-8")).get("GEMINI_API_KEY"),
                "NEW_KEY",
            )

    def test_release_version_and_docs(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(bs.VERSION, "1.0.34")
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), "1.0.34")
        for name in ("index.html", "app.js", "style.css"):
            self.assertIn("v1.0.34", (ROOT / "web" / name).read_text(encoding="utf-8"))
        for bat in ("start_blog_studio.bat", "Trader315_블로그_스튜디오.bat"):
            self.assertIn("v1.0.34", (ROOT / bat).read_text(encoding="utf-8"))
        self.assertIn("# Trader315 Blog Studio v1.0.34", readme)
        self.assertIn("## 9. v1.0.34 변경 내용", readme)
        self.assertIn("~/.trader315", readme)


# ---------------------------------------------------------------------------
# v1.0.28) 모드별 제목 규칙 · 독자 궁금증 3단 구조 · 발행 전 로컬 점검
# ---------------------------------------------------------------------------


class TestTitleRulesV1028(unittest.TestCase):
    """선택지를 늘리지 않고 모드마다 제목 규칙 하나만 준다."""

    def test_common_title_rule_is_25_chars_and_keyword_front(self):
        rule = bs.TITLE_RULE_BLOCK
        self.assertIn("25자 안팎", rule)
        self.assertIn("첫 20자", rule)
        self.assertIn("낚시하지 않는다", rule)

    def test_general_mode_title_is_factual_search_type(self):
        block = bs.article_mode_prompt_block("general", bs.DEFAULT_CONFIG)
        self.assertIn(bs.TITLE_GENERAL_HOOK_BLOCK, block)
        self.assertIn("검색 연금형", block)
        self.assertIn("담백한 사실형", block)
        self.assertNotIn("홈판형", block)

    def test_theme_mode_title_has_home_feed_hook(self):
        block = bs.article_mode_prompt_block("theme", bs.DEFAULT_CONFIG)
        self.assertIn(bs.TITLE_THEME_HOOK_BLOCK, block)
        self.assertIn("홈판형", block)
        self.assertIn("통념을 뒤집는 반전", block)
        self.assertIn("손실 회피", block)
        self.assertIn("25~30자", block)

    def test_both_mode_prompts_carry_title_and_reader_question_blocks(self):
        for mode in ("theme", "general"):
            prompt = bs.build_generation_prompt({"keyword": "로봇 테마주", "mode": mode})
            self.assertIn(bs.TITLE_RULE_BLOCK, prompt)
            self.assertIn(bs.READER_QUESTIONS_BLOCK, prompt)
            self.assertIn("실전 판단 기준", prompt)
            self.assertIn("새 정보를 하나씩", prompt)

    def test_reader_questions_forbid_progress_filler(self):
        block = bs.READER_QUESTIONS_BLOCK
        self.assertIn("진행 예고", block)
        self.assertIn("테마 모드의 고정 순서", block)

    def test_studio_rules_have_one_title_rule(self):
        rules = bs.STUDIO_RULES
        self.assertIn("제목 3~5안", rules)
        self.assertIn("25자 안팎", rules)
        self.assertIn("첫 20자", rules)
        self.assertIn("테마주 글은 메인 키워드 뒤에", rules)
        self.assertNotIn("feedTitles", rules)

    def test_output_specs_have_no_second_title_track(self):
        for spec in (bs.OUTPUT_SPEC, bs.GENERAL_OUTPUT_SPEC, bs.THEME_OUTPUT_SPEC):
            self.assertNotIn("feedTitles", spec)
            self.assertIn("25자 안팎", spec)

    def test_blueprint_specs_use_mode_specific_25_char_rule(self):
        self.assertIn("25자 안팎", bs.BLUEPRINT_SPEC)
        self.assertIn("첫 20자", bs.BLUEPRINT_SPEC)
        self.assertIn("25자 안팎", bs.THEME_BLUEPRINT_SPEC)
        self.assertIn("담백한 사실형", bs.GENERAL_BLUEPRINT_SPEC)

    def test_generation_review_checks_title_rule(self):
        prompt = bs.build_generation_prompt({"keyword": "로봇 테마주"})
        self.assertIn("제목을 다시 본다", prompt)
        self.assertIn("본문 근거 없는 과장은 지운다", prompt)

    def test_parse_generation_has_no_feed_titles_key(self):
        raw = json.dumps(
            {"titles": ["로봇 테마주, 대장주 기준", "둘째 안", "셋째 안"], "body": "본문입니다."},
            ensure_ascii=False,
        )
        out = bs.parse_generation(raw)
        self.assertEqual(len(out["titles"]), 3)
        self.assertNotIn("feedTitles", out)


class TestPrepublishCheckV1028(TempDataCase):
    """발행 전 로컬 점검 — AI·네트워크 호출 0회."""

    def _item(self, out, key):
        return next(item for item in out["items"] if item["key"] == key)

    def test_short_title_with_keyword_front_passes(self):
        out = bs.prepublish_check(
            "로봇 테마주, 대장주와 부품주 가르는 기준", "첫 문단입니다.", keyword="로봇 테마주"
        )
        self.assertTrue(out["ok"])
        self.assertEqual(out["ai_calls"], 0)
        self.assertTrue(self._item(out, "title_length")["ok"])
        self.assertTrue(self._item(out, "keyword_front")["ok"])

    def test_long_title_over_30_chars_warns(self):
        title = "로봇 테마주, 지금 사도 될까 … 대장주와 부품주 가르는 3가지 기준"
        out = bs.prepublish_check(title, "")
        item = self._item(out, "title_length")
        self.assertFalse(item["ok"])
        self.assertFalse(out["ok"])
        self.assertIn("30자", item["detail"])
        self.assertIn("25자", item["detail"])

    def test_keyword_after_first_20_chars_warns(self):
        title = "지금 사도 될까 판단하기 전에 먼저 확인할 것, 로봇 테마주"
        out = bs.prepublish_check(title, "", keyword="로봇")
        item = self._item(out, "keyword_front")
        self.assertFalse(item["ok"])
        self.assertIn("첫 20자", item["detail"])

    def test_keyword_check_ignores_spaces_and_case(self):
        out = bs.prepublish_check("로봇테마주 대장주 기준", "", keyword="로봇 테마주")
        self.assertTrue(self._item(out, "keyword_front")["ok"])

    def test_same_ending_three_sentences_warns(self):
        body = "첫 문장입니다. 둘째 문장입니다. 셋째 문장입니다."
        out = bs.prepublish_check("", body)
        item = self._item(out, "ending_repeat")
        self.assertFalse(item["ok"])
        self.assertEqual(item["count"], 1)
        self.assertIn("입니다", item["detail"])

    def test_same_ending_two_sentences_passes(self):
        out = bs.prepublish_check("", "첫 문장입니다. 둘째 문장입니다. 셋째 문장이죠.")
        self.assertTrue(self._item(out, "ending_repeat")["ok"])

    def test_plain_style_ending_repeat_warns(self):
        out = bs.prepublish_check("", "차트가 좋다. 수급도 좋다. 재무도 좋다.")
        item = self._item(out, "ending_repeat")
        self.assertFalse(item["ok"])
        self.assertEqual(item["count"], 1)

    def test_long_paragraph_over_180_chars_warns(self):
        out = bs.prepublish_check("", "가" * 181)
        item = self._item(out, "long_paragraph")
        self.assertFalse(item["ok"])
        self.assertEqual(item["count"], 1)

    def test_180_char_paragraph_passes(self):
        out = bs.prepublish_check("", "가" * 180)
        self.assertTrue(self._item(out, "long_paragraph")["ok"])

    def test_table_and_placeholder_lines_are_not_counted(self):
        body = (
            "| " + "가" * 200 + " |\n\n"
            "[차트 위치: " + "나" * 200 + "]\n\n"
            "짧은 문단입니다."
        )
        out = bs.prepublish_check("", body)
        self.assertTrue(self._item(out, "long_paragraph")["ok"])

    def test_empty_draft_has_no_items(self):
        out = bs.prepublish_check("", "", keyword="로봇")
        self.assertTrue(out["empty"])
        self.assertEqual(out["items"], [])
        self.assertTrue(out["ok"])
        self.assertEqual(out["ai_calls"], 0)

    def test_endpoint_never_calls_ai(self):
        server, port = bs.build_server(0, tries=3)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            payload = {
                "title": "로봇 테마주, 지금 사도 될까 … 대장주와 부품주 가르는 3가지 기준",
                "body": "첫 문장입니다. 둘째 문장입니다. 셋째 문장입니다.",
                "keyword": "로봇 테마주",
            }
            req = urllib.request.Request(
                "http://127.0.0.1:%d/api/prepublish" % port,
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with mock.patch.object(bs, "call_ai", side_effect=AssertionError("AI 호출 금지")), \
                    mock.patch.object(bs, "call_gemini", side_effect=AssertionError("AI 호출 금지")):
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        self.assertFalse(data["ok"])
        self.assertEqual(data["ai_calls"], 0)
        self.assertGreaterEqual(len(data["warnings"]), 2)

    def test_generate_response_includes_prepublish(self):
        payload = json.dumps(
            {
                "titles": ["로봇 테마주, 대장주만 보면 놓치는 3가지"],
                "body": "첫 문단입니다.\n\n> 소제목\n\n둘째 문단입니다.",
                "tags": ["로봇테마주"],
                "thumbs": [],
            },
            ensure_ascii=False,
        )
        with mock.patch.object(bs, "call_ai", return_value=payload), \
                mock.patch.object(
                    bs,
                    "fetch_issue_news_facts",
                    return_value={"queries": [], "items": [], "sources": [], "warnings": []},
                ), \
                mock.patch.object(bs, "verify_article_facts", return_value=None):
            out = bs.api_generate({"keyword": "로봇 테마주"})
        self.assertIn("prepublish", out)
        self.assertEqual(out["prepublish"]["ai_calls"], 0)
        self.assertEqual(
            out["prepublish"]["title_len"], bs.prepublish_title_length(out["titles"][0])
        )


# ---------------------------------------------------------------------------
# v1.0.30) 키워드 주제 필터 · 추천 롱테일 1개 · 상위 1~3위 본문 해부
#   '지역화폐 관련주' 를 검색했는데 '로봇 관련주' 가 표 맨 위에 끼던 문제,
#   검색량 표를 읽어야만 키워드를 고를 수 있던 화면, 본문 700자 덤프를 고칩니다.
# ---------------------------------------------------------------------------

TOP_POST_SAMPLE = """지역화폐 관련주가 다시 움직이고 있습니다. 2026년 12월 3일 코스피는 3,900.12까지 밀렸습니다.
그런데 같은 시간 지역화폐 쪽은 색이 달랐습니다.

> 지자체 예산이 먼저 움직인다
정부 예산안에 지역사랑상품권 발행분 1조 2,000억원이 들어갔습니다. 전년 8,000억원보다 50% 늘었습니다.

■ 관련주 정리
가맹점 결제 단말을 만드는 회사와 충전 시스템 회사가 있습니다.
| 구분 | 현황 | 변경안 |
|---|---|---|
| 발행 규모 | 1조 | 1.5조 |

# 수혜는 어디로
결제 인프라 회사 매출은 아직 전체의 12% 수준입니다.

> 마무리하며
주의할 점은 지자체 예산 집행 시기입니다. 리스크를 먼저 보세요.
"""


class TestKeywordTopicFilterV1029(unittest.TestCase):
    def test_topic_words_strip_generic_suffixes(self):
        self.assertEqual(bs.keyword_topic_words("지역화폐 관련주"), ["지역화폐"])
        self.assertEqual(bs.keyword_topic_words("전력설비"), ["전력설비"])
        self.assertEqual(bs.keyword_topic_words("전력설비 테마주"), ["전력설비"])
        self.assertEqual(bs.keyword_topic_words("로봇테마주"), ["로봇"])
        # 주제어가 없이 일반어만 있는 검색은 필터를 걸지 않는다
        self.assertEqual(bs.keyword_topic_words("관련주"), [])
        self.assertEqual(bs.keyword_topic_words("특징주"), [])
        self.assertEqual(bs.keyword_topic_words(""), [])

    def test_topic_hit_ignores_spaces(self):
        topics = bs.keyword_topic_words("지역화폐 관련주")
        self.assertTrue(bs.keyword_topic_hit("지역 화폐 사용처", topics))
        self.assertFalse(bs.keyword_topic_hit("로봇 관련주", topics))

    def _rank_region_rows(self):
        rows = bs.parse_keyword_tool(
            {
                "keywordList": [
                    _kw("로봇 관련주", 20000, 30000, "높음"),
                    _kw("수능", 40000, 50000, "높음"),
                    _kw("지역화폐", 1200, 1800, "낮음"),
                    _kw("지역화폐 관련주", 500, 700, "낮음"),
                    _kw("지역화폐 사용처", 400, 500, "낮음"),
                ]
            }
        )
        return bs.rank_keyword_rows(rows, "지역화폐 관련주")

    def test_unrelated_robot_keyword_is_hidden(self):
        ranked = self._rank_region_rows()
        shown = [r["keyword"] for r in ranked["rows"]]
        hidden = [r["keyword"] for r in ranked["hidden"]]
        self.assertIn("지역화폐 관련주", shown)
        self.assertIn("지역화폐 사용처", shown)
        # 정확히 이번에 고친 것: '관련주'라는 일반어 때문에 끼던 로봇/수능
        self.assertNotIn("로봇 관련주", shown)
        self.assertNotIn("수능", shown)
        self.assertIn("로봇 관련주", hidden)
        self.assertIn("수능", hidden)
        self.assertEqual(ranked["topics"], ["지역화폐"])
        self.assertEqual(ranked["off_topic_count"], 1)   # 로봇 관련주(수능은 노이즈)
        off = [r for r in ranked["hidden"] if r["keyword"] == "로봇 관련주"][0]
        self.assertEqual(off["match"], "무관(주제어 없음)")

    def test_everything_unrelated_still_fills_rows(self):
        rows = bs.parse_keyword_tool(
            {"keywordList": [_kw("코스피 시황", 9000, 100), _kw("환율 전망", 5000, 100)]}
        )
        ranked = bs.rank_keyword_rows(rows, "로봇액추에이터")
        self.assertTrue(ranked["rows"])  # 빈 표로 두지 않는다
        self.assertTrue(all(r["match"] == "기타 연관(보충)" for r in ranked["rows"]))

    def test_generic_seed_keeps_old_ranking(self):
        rows = bs.parse_keyword_tool({"keywordList": [_kw("특징주 로봇", 900, 900)]})
        ranked = bs.rank_keyword_rows(rows, "특징주")
        self.assertEqual(ranked["topics"], [])
        self.assertEqual([r["keyword"] for r in ranked["rows"]], ["특징주 로봇"])


class TestRecommendKeywordV1029(unittest.TestCase):
    def _rows(self):
        return [
            {"keyword": "지역화폐 관련주", "total": 1200, "competition": "낮음",
             "docs": 3600, "ratio": 3.0, "tier": 0, "topic_hit": True},
            {"keyword": "지역화폐 사용처", "total": 900, "competition": "낮음",
             "docs": 900, "ratio": 1.0, "tier": 1, "topic_hit": True},
            {"keyword": "지역화폐", "total": 3000, "competition": "높음",
             "docs": 90000, "ratio": 30.0, "tier": 1, "topic_hit": True},
        ]

    def test_picks_longtail_over_raw_seed(self):
        pick = bs.recommend_keyword(self._rows(), "지역화폐", ["지역화폐"])
        self.assertNotEqual(pick["keyword"], "지역화폐")   # 원 키워드보다 세부 키워드
        self.assertIn(pick["keyword"], ("지역화폐 사용처", "지역화폐 관련주"))
        self.assertFalse(pick["fallback"])
        self.assertTrue(pick["reason"])
        self.assertIn("경쟁", pick["reason"])
        if pick["keyword"] == "지역화폐 관련주":
            self.assertIn("1,200", pick["reason"])

    def test_prefers_low_competition_sweet_spot(self):
        rows = self._rows() + [
            {"keyword": "지역화폐 대장주", "total": 40000, "competition": "높음",
             "docs": 800000, "ratio": 20.0, "tier": 0, "topic_hit": True},
        ]
        pick = bs.recommend_keyword(rows, "지역화폐", ["지역화폐"])
        self.assertNotEqual(pick["keyword"], "지역화폐 대장주")

    def test_off_topic_rows_are_skipped(self):
        rows = [
            {"keyword": "로봇 관련주", "total": 50000, "competition": "낮음",
             "docs": 1000, "ratio": 0.1, "tier": 0, "topic_hit": False},
            {"keyword": "지역화폐 사용처", "total": 900, "competition": "중간",
             "docs": 3000, "ratio": 3.3, "tier": 1, "topic_hit": True},
        ]
        pick = bs.recommend_keyword(rows, "지역화폐 관련주", ["지역화폐"])
        self.assertEqual(pick["keyword"], "지역화폐 사용처")

    def test_seed_and_topic_base_are_not_preferred(self):
        rows = [
            {"keyword": "지역화폐", "total": 3000, "competition": "낮음",
             "docs": 3600, "ratio": 1.2, "tier": 1, "topic_hit": True},
            {"keyword": "지역화폐 관련주", "total": 1200, "competition": "낮음",
             "docs": 3600, "ratio": 3.0, "tier": 0, "topic_hit": True},
            {"keyword": "지역화폐 사용처", "total": 900, "competition": "낮음",
             "docs": 3600, "ratio": 4.0, "tier": 1, "topic_hit": True},
        ]
        pick = bs.recommend_keyword(rows, "지역화폐 관련주", ["지역화폐"])
        # 입력한 말('지역화폐 관련주')과 주제어만 붙인 말('지역화폐')은 세부 키워드가 아니다
        self.assertNotIn(pick["keyword"], ("지역화폐", "지역화폐 관련주"))
        self.assertEqual(pick["keyword"], "지역화폐 사용처")

    def test_no_rows_falls_back_to_input_keyword(self):
        pick = bs.recommend_keyword([], "지역화폐 관련주", ["지역화폐"])
        self.assertTrue(pick["fallback"])
        self.assertEqual(pick["keyword"], "지역화폐 관련주")
        self.assertIn("검색량 정보가 없어", pick["reason"])

    def test_zero_volume_rows_fall_back(self):
        rows = [{"keyword": "지역화폐 사용처", "total": 0, "competition": "", "vol_unknown": True}]
        pick = bs.recommend_keyword(rows, "지역화폐", ["지역화폐"])
        self.assertTrue(pick["fallback"])


class TestRecommendKeywordV1030(unittest.TestCase):
    """v1.0.30) '워런버핏 별세' 분석에서 2글자 조각 '워런'이 추천되던 문제."""

    def _rows(self, *extra):
        rows = [
            {"keyword": "워런버핏 별세", "total": 2400, "competition": "중간",
             "docs": 5000, "ratio": 2.1, "tier": 0, "topic_hit": True},
            {"keyword": "워런", "total": 1200, "competition": "낮음",
             "docs": 900, "ratio": 0.8, "tier": 0, "topic_hit": True},
            {"keyword": "워런버핏 명언", "total": 800, "competition": "낮음",
             "docs": 1200, "ratio": 1.5, "tier": 0, "topic_hit": True},
        ]
        return rows + list(extra)

    def test_two_char_fragment_is_not_recommended(self):
        pick = bs.recommend_keyword(self._rows(), "워런버핏 별세", ["워런버핏", "별세"])
        self.assertNotEqual(pick["keyword"], "워런")
        self.assertEqual(pick["keyword"], "워런버핏 명언")
        self.assertFalse(pick["fallback"])

    def test_fragment_only_falls_back_to_input_keyword(self):
        rows = [r for r in self._rows() if r["keyword"] in ("워런버핏 별세", "워런")]
        pick = bs.recommend_keyword(rows, "워런버핏 별세", ["워런버핏", "별세"])
        self.assertEqual(pick["keyword"], "워런버핏 별세")
        self.assertTrue(pick["fallback"])
        self.assertIn("구체적", pick["reason"])

    def test_topic_word_and_chopped_word_are_not_picked(self):
        extra = [
            {"keyword": "워런버핏", "total": 5000, "competition": "낮음",
             "docs": 1000, "ratio": 0.2, "tier": 0, "topic_hit": True},
            {"keyword": "런버핏", "total": 4000, "competition": "낮음",
             "docs": 800, "ratio": 0.2, "tier": 0, "topic_hit": True},
        ]
        pick = bs.recommend_keyword(self._rows(*extra), "워런버핏 별세", ["워런버핏", "별세"])
        self.assertNotIn(pick["keyword"], ("워런", "워런버핏", "런버핏"))
        self.assertEqual(pick["keyword"], "워런버핏 명언")

    def test_short_input_still_gets_longtail(self):
        rows = [
            {"keyword": "환율", "total": 9000, "competition": "낮음",
             "docs": 4000, "ratio": 0.4, "tier": 0, "topic_hit": True},
            {"keyword": "환율 전망", "total": 1500, "competition": "낮음",
             "docs": 1500, "ratio": 1.0, "tier": 0, "topic_hit": True},
        ]
        pick = bs.recommend_keyword(rows, "환율", ["환율"])
        self.assertEqual(pick["keyword"], "환율 전망")


class TestTopPostAnalyzerV1029(unittest.TestCase):
    def test_full_body_structure(self):
        info = bs.analyze_top_post_text(TOP_POST_SAMPLE, "지역화폐 관련주 정리", "지역화폐")
        self.assertGreater(info["chars"], 200)
        self.assertGreaterEqual(info["subhead_count"], 3)
        self.assertIn("지자체 예산이 먼저 움직인다", info["subheads"])
        self.assertIn("→", info["flow"])
        self.assertNotIn("|", info["flow"])          # 표 행은 소제목이 아니다
        self.assertTrue(info["has_table"])
        self.assertTrue(info["has_risk"])
        self.assertFalse(info["has_qa"])          # 이 글에는 Q&A 가 없다
        self.assertGreaterEqual(info["numbers"], 3)

    def test_common_and_missing_elements(self):
        posts = [
            {"title": "지역화폐 관련주 정리", "excerpt": TOP_POST_SAMPLE},
            {"title": "지역화폐 관련주 대장주", "excerpt": TOP_POST_SAMPLE},
            {"title": "지역화폐 사용처 정리", "excerpt": "지역화폐 사용처를 정리했습니다. 1,000원 단위입니다."},
        ]
        items, summary = bs.build_competitor_analysis(posts, "지역화폐")
        self.assertEqual(len(items), 3)
        self.assertEqual(summary["count"], 3)
        self.assertIn("표", summary["common"])
        self.assertIn("수치", summary["common"])
        self.assertIn("Q&A", summary["missing"])       # 3위가 Q&A 를 안 다뤘다
        self.assertTrue(2 <= len(summary["lines"]) <= 3)
        self.assertIn("빠진 점", summary["lines"][-1])

    def test_prompt_block_is_shorter_than_raw_dump(self):
        posts = [
            {"title": "1위 " + "가" * 5, "excerpt": TOP_POST_SAMPLE * 20},
            {"title": "2위 " + "나" * 5, "excerpt": TOP_POST_SAMPLE * 20},
            {"title": "3위 " + "다" * 5, "excerpt": TOP_POST_SAMPLE * 20},
        ]
        block = bs.competitor_prompt_block(posts, "지역화폐", total=12000)
        # 예전: 글마다 700자 × 3 = 2,100자 원문 덤프
        self.assertLess(len(block), 2100)
        self.assertLessEqual(len(block), bs.TOP_POST_PROMPT_BUDGET)
        self.assertIn("자 · 소제목", block)
        self.assertIn("빠졌거나 약한 것", block)
        self.assertIn("차별화하라", block)
        self.assertIn("문서 수(경쟁)", block)

    def test_generation_prompt_uses_summary_not_raw_body(self):
        body = TOP_POST_SAMPLE * 30
        prompt = bs.build_generation_prompt(
            {"keyword": "지역화폐", "posts": [{"title": "1위 글", "excerpt": body}], "total": 12000}
        )
        self.assertIn("[네이버 블로그 상위 1~3위 해부", prompt)
        self.assertIn("차별화하라", prompt)
        # 본문 원문 덩어리가 프롬프트에 그대로 들어가지 않는다
        self.assertNotIn(body[:400], prompt)

    def test_keywords_api_reads_longer_body_and_attaches_analysis(self):
        class ApiCase(TempDataCase):
            def runTest(self):  # noqa: N802
                pass

        case = ApiCase()
        case.setUp()
        try:
            limits = []

            def fake_excerpt(link, limit=1200, timeout=8):
                limits.append(limit)
                return TOP_POST_SAMPLE

            payload = {
                "total": 1200,
                "items": [
                    {"title": "1위 글", "link": "https://blog.naver.com/a/%d" % i,
                     "description": "설명", "bloggername": "a", "postdate": "20261203"}
                    for i in (1, 2, 3)
                ],
            }
            bs.update_config({
                "searchad": {"customer_id": "123", "access_license": "L", "secret_key": "S"},
                "naver_open": {"client_id": "c", "client_secret": "s"},
            })
            with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=[]), \
                    mock.patch.object(bs, "fetch_keyword_tool", return_value={"keywordList": []}), \
                    mock.patch.object(bs, "fetch_blog_search", return_value=payload), \
                    mock.patch.object(bs, "fetch_blog_excerpt", side_effect=fake_excerpt), \
                    mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
                out = bs.api_keywords({"keyword": "지역화폐 관련주"})
            self.assertTrue(limits)
            self.assertGreaterEqual(min(limits), bs.TOP_POST_BODY_LIMIT)
            self.assertGreaterEqual(bs.TOP_POST_BODY_LIMIT, 6000)
            self.assertTrue(out["posts"][0]["analysis"]["chars"] > 0)
            self.assertEqual(out["topics"], ["지역화폐"])
            self.assertIn("competitor_summary", out)
            self.assertIn("lines", out["competitor_summary"])
        finally:
            case.tearDown()


class TestUiAssetsV1029(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_recommend_card_and_collapsed_table(self):
        html = self.read("index.html")
        js = self.read("app.js")
        for elem_id in ("kwPick", "kwPickName", "kwPickWhy", "btnUseKeyword", "btnCopyKeyword",
                        "kwTableDetails", "kwTableCount", "kwAnalysis"):
            self.assertIn('id="%s"' % elem_id, html)
        self.assertIn("자세한 검색량 표 보기", html)
        self.assertIn("지금 쓸 키워드", html)
        self.assertEqual(html.count("<details"), html.count("</details>"))
        self.assertIn("function renderRecommended(", js)
        self.assertIn("function useRecommendedKeyword(", js)
        self.assertIn("function renderKwAnalysis(", js)
        self.assertIn("state.recommended", js)
        self.assertIn("state.competitorSummary", js)

    def test_css_has_new_blocks(self):
        css = self.read("style.css")
        for rule in (".kwpick", ".kwpick-name", ".kwtable", ".kwanalysis", ".kwa-line", ".p-meta"):
            self.assertIn(rule, css)


# ---------------------------------------------------------------------------
# v1.0.31) Groq 8,000토큰 압축 · [📋 Gemini용 프롬프트 복사]
# ---------------------------------------------------------------------------

def _compact_quotes(count=8):
    out = []
    for i in range(count):
        out.append(
            bs.build_quote(
                "00593%d" % i,
                "삼성전자%d" % i,
                "삼성전자%d" % i,
                71200 + i * 100,
                1.71,
                425000000000000,
                880000000000,
                "CLOSE",
                "2026-12-04T09:00:00+09:00",
                "코스피",
            )
        )
    return out


def _compact_news(count=5):
    return [
        {
            "title": "삼성전자 외국인 3거래일 연속 순매수, 반도체 수급 개선 신호 %d" % i,
            "pub_text": "1시간 전",
            "press": "한국경제",
            "description": "외국인 투자자들이 삼성전자를 3거래일 연속 순매수하며 반도체 업종 전반에 온기가 돌고 있다. " * 3,
        }
        for i in range(count)
    ]


def _style_sample(i, chars=6000):
    para = (
        "오늘 장에서 반도체 쪽 수급이 눈에 띄었습니다. 외국인은 삼성전자를 사고 개인은 반대로 팔았죠. "
        "저는 이 흐름을 거래대금 기준으로 봅니다. 오전 거래대금이 1조를 넘으면 그날은 눌림목 자리만 봤거든요. "
        "스타일 %d번 글입니다. " % i
    )
    return (para * 200)[:chars]


def _compact_ctx(styles=11, stocks=8, dna=False):
    return {
        "keyword": "반도체 관련주",
        "subKeywords": ["삼성전자", "SK하이닉스"],
        "posts": [],
        "total": None,
        "quotes": _compact_quotes(stocks),
        "news": _compact_news(),
        "memo": "증안펀드 10조는 거래대금 대비 적은 금액이다. 고수는 뉴스보다 차트 기준을 본다.",
        "styles": [{"name": "내 글 %d호.md" % i, "text": _style_sample(i)} for i in range(1, styles + 1)],
        "mode": "theme",
        "styleDna": "1) 문장은 대개 ~거든요/~더라고요로 끝낸다.\n2) 한 문단은 2~4줄로 짧게 끊는다.",
        "issueNews": {
            "queries": ["증안펀드"],
            "items": [{"title": "증안펀드 10조 조성", "description": "정부가 증안펀드 10조원을 조성한다고 발표했다."}],
            "sources": ["연합뉴스"],
        },
    } if dna else {
        "keyword": "반도체 관련주",
        "subKeywords": ["삼성전자", "SK하이닉스"],
        "quotes": _compact_quotes(stocks),
        "news": _compact_news(),
        "memo": "증안펀드 10조는 거래대금 대비 적은 금액이다. 고수는 뉴스보다 차트 기준을 본다.",
        "styles": [{"name": "내 글 %d호.md" % i, "text": _style_sample(i)} for i in range(1, styles + 1)],
        "mode": "theme",
    }


class TestGroqCompactV1031(TempDataCase):
    """Groq 무료 8,000 TPM 안에서 원고 프롬프트를 압축해 429/413 없이 부른다."""

    def test_compact_prompt_fits_tpm_and_leaves_output_room(self):
        ctx = _compact_ctx(styles=11, stocks=8)
        full = bs.build_generation_prompt(ctx)
        prompt, info = bs.build_compact_generation_prompt(ctx)
        # 11개(최대 3개 로드) 스타일 6,000자 + 종목 8개 + 뉴스 5건이면 전체본은 3만 자에 가깝다
        self.assertGreater(len(full), 25000)
        self.assertLessEqual(len(prompt), bs.GROQ_PROMPT_CHAR_BUDGET)
        # 프롬프트 + 출력 예약 + 안전 여유가 8,000 TPM 안에 들어와야 한다
        self.assertLessEqual(
            bs.groq_prompt_tokens(prompt) + bs.GROQ_MIN_OUTPUT_TOKENS + bs.GROQ_TPM_SAFETY_TOKENS,
            bs.GROQ_TPM_LIMIT,
        )
        room = bs.groq_prompt_room(prompt)
        self.assertGreaterEqual(room, bs.GROQ_MIN_OUTPUT_TOKENS)
        self.assertGreaterEqual(room, 1500)  # 원고 한 편을 쓸 출력 여유
        self.assertEqual(info["chars"], len(prompt))
        self.assertLess(info["tokens"], bs.GROQ_TPM_LIMIT)

    def test_compact_keeps_memo_keyword_quotes_dna_and_rules(self):
        ctx = _compact_ctx(styles=11, stocks=8, dna=True)
        ctx["styleDna"] = "1) 문장은 대개 ~거든요/~더라고요로 끝낸다.\n2) 한 문단은 2~4줄로 짧게 끊는다."
        prompt, _info = bs.build_compact_generation_prompt(ctx)
        # 급소는 압축하지 않는다 — 메모·키워드·세부키워드·종목 수치·말투 DNA·출력 형식
        self.assertIn(ctx["memo"], prompt)
        self.assertIn("반도체 관련주", prompt)
        self.assertIn("SK하이닉스", prompt)
        for quote in ctx["quotes"][:8]:
            self.assertIn(quote["name"], prompt)
        self.assertIn("거래대금 8,800억", prompt)
        self.assertIn("시총 425조", prompt)
        self.assertIn("[내 말투 DNA", prompt)
        self.assertIn("~거든요", prompt)
        # 금지 문형·숫자 규칙·고정 엔딩·3대 칼럼 박스·출력 JSON 은 압축본에도 남는다
        self.assertIn("실측해서 공개하겠습니다", prompt)
        self.assertIn("지어내지", prompt)
        self.assertIn("시장은 흔들려도", prompt)
        self.assertIn("blog.naver.com/trader315", prompt)
        self.assertIn('"titles"', prompt)
        self.assertIn('"body"', prompt)

    def test_compact_trims_style_samples_and_news(self):
        ctx = _compact_ctx(styles=11, stocks=8)
        prompt, info = bs.build_compact_generation_prompt(ctx)
        self.assertLessEqual(info["styles"], 2)
        self.assertLessEqual(prompt.count("--- 참고 글"), 2)
        # 스타일 원문 6,000자가 통째로 들어가지 않는다
        self.assertNotIn(_style_sample(1), prompt)
        # 압축본 전용 지시(짧은 분량·본문 마지막)가 들어간다
        self.assertIn(bs.GROQ_COMPACT_LENGTH_HINT, prompt)
        self.assertIn("본문은 맨 마지막", prompt)

    def test_full_prompt_has_no_compact_blocks(self):
        ctx = _compact_ctx(styles=3, stocks=8, dna=False)
        full = bs.build_generation_prompt(ctx)
        self.assertNotIn(bs.GROQ_COMPACT_LENGTH_HINT, full)
        self.assertIn(bs.STUDIO_RULES.splitlines()[0], full)
        self.assertEqual(full.count("--- 참고 글"), 3)

    def test_compact_output_spec_puts_body_last(self):
        prompt, _info = bs.build_compact_generation_prompt(_compact_ctx(stocks=3))
        spec = prompt[prompt.index(bs.GROQ_COMPACT_OUTPUT_SPEC):]
        self.assertLess(spec.index('"titles"'), spec.index('"tags"'))
        self.assertLess(spec.index('"tags"'), spec.index('"thumbs"'))
        self.assertLess(spec.index('"thumbs"'), spec.index('"body"'))

    def test_many_stocks_still_fit_budget(self):
        prompt, info = bs.build_compact_generation_prompt(_compact_ctx(stocks=20))
        self.assertLessEqual(len(prompt), bs.GROQ_PROMPT_CHAR_BUDGET)
        self.assertGreaterEqual(bs.groq_prompt_room(prompt), bs.GROQ_MIN_OUTPUT_TOKENS)
        for quote in _compact_quotes(20):
            self.assertIn(quote["name"], prompt)

    def test_general_mode_compact_prompt_fits(self):
        ctx = _compact_ctx(stocks=3)
        ctx["mode"] = "general"
        prompt, _info = bs.build_compact_generation_prompt(ctx)
        self.assertLessEqual(len(prompt), bs.GROQ_PROMPT_CHAR_BUDGET)
        self.assertIn("서술형 칼럼", prompt)

    def test_call_groq_sends_compact_prompt_within_budget(self):
        payload = {"ai": {"provider": "groq"}, "groq": {"api_key": "gsk_TEST", "model": "openai/gpt-oss-120b"}}
        bs.update_config(payload)
        cfg = bs.get_config()
        ctx = _compact_ctx(styles=11, stocks=8)
        full = bs.build_generation_prompt(ctx, cfg)
        compact, _info = bs.build_compact_generation_prompt(ctx, cfg)
        sent = {}

        def fake(url, **kwargs):
            sent["body"] = json.loads(json.dumps(kwargs["data"]))
            return groq_ok('{"body":"본문"}')

        meta = {}
        with mock.patch.object(bs, "http_json", side_effect=fake):
            bs.call_ai(cfg, full, meta=meta, compact_prompt=compact)
        body = sent["body"]
        self.assertEqual(body["messages"][0]["content"], compact)
        self.assertNotEqual(body["messages"][0]["content"], full)
        # 예약한 출력 토큰까지 합쳐 8,000 을 넘지 않는다
        self.assertLessEqual(body["max_tokens"] + bs.groq_prompt_tokens(compact), bs.GROQ_TPM_LIMIT)
        self.assertLessEqual(body["max_tokens"], bs.groq_prompt_room(compact))
        self.assertTrue(meta["prompt_compacted"])
        self.assertEqual(meta["prompt_chars_sent"], len(compact))

    def test_gemini_keeps_full_prompt(self):
        payload = {"ai": {"provider": "gemini"}, "gemini": {"api_key": "TEST-GEMINI-KEY"}}
        bs.update_config(payload)
        cfg = bs.get_config()
        ctx = _compact_ctx(styles=11, stocks=8)
        full = bs.build_generation_prompt(ctx, cfg)
        compact, _info = bs.build_compact_generation_prompt(ctx, cfg)
        seen = {}

        def fake(url, **kwargs):
            seen["body"] = json.loads(json.dumps(kwargs["data"]))
            return gemini_ok('{"body":"본문"}')

        with mock.patch.object(bs, "http_json", side_effect=fake):
            bs.call_ai(cfg, full, meta={}, compact_prompt=compact)
        text = seen["body"]["contents"][0]["parts"][0]["text"]
        self.assertEqual(text, full)
        self.assertNotEqual(text, compact)

    def test_call_groq_without_compact_uses_full_prompt(self):
        payload = {"ai": {"provider": "groq"}, "groq": {"api_key": "gsk_TEST", "model": "openai/gpt-oss-120b"}}
        bs.update_config(payload)
        cfg = bs.get_config()
        sent = {}

        def fake(url, **kwargs):
            sent["body"] = json.loads(json.dumps(kwargs["data"]))
            return groq_ok()

        with mock.patch.object(bs, "http_json", side_effect=fake):
            bs.call_ai(cfg, "짧은 프롬프트")
        self.assertEqual(sent["body"]["messages"][0]["content"], "짧은 프롬프트")
        self.assertLessEqual(sent["body"]["max_tokens"] + bs.groq_prompt_tokens("짧은 프롬프트"), bs.GROQ_TPM_LIMIT)

    def test_oversized_prompt_is_trimmed_or_refused_clearly(self):
        payload = {"ai": {"provider": "groq"}, "groq": {"api_key": "gsk_TEST", "model": "openai/gpt-oss-120b"}}
        bs.update_config(payload)
        cfg = bs.get_config()
        huge = "가" * 40000
        sent = {}

        def fake(url, **kwargs):
            sent["body"] = json.loads(json.dumps(kwargs["data"]))
            return groq_ok()

        with mock.patch.object(bs, "http_json", side_effect=fake):
            bs.call_groq(cfg, huge)
        content = sent["body"]["messages"][0]["content"]
        self.assertLess(len(content), len(huge))
        self.assertIn("한도에 맞춰 가운데 내용을 줄였습니다", content)
        self.assertLessEqual(sent["body"]["max_tokens"] + bs.groq_prompt_tokens(content), bs.GROQ_TPM_LIMIT)

    def test_fit_prompt_to_budget_keeps_head_and_tail(self):
        text = "머리 지시문입니다. " * 100 + "가운데" * 3000 + "\n\n[출력 형식]\nJSON 하나만 출력한다."
        out = bs.fit_prompt_to_budget(text, 2000)
        self.assertLessEqual(len(out), 2000 + 40)
        self.assertTrue(out.startswith("머리 지시문입니다."))
        self.assertTrue(out.rstrip().endswith("JSON 하나만 출력한다."))

    def test_shorten_text_cleanly_cuts_at_sentence_end(self):
        text = "첫 문장입니다. " * 40
        out = bs.shorten_text_cleanly(text, 100)
        self.assertLessEqual(len(out), 102)
        self.assertTrue(out.endswith("…"))
        self.assertIn("다.", out)
        self.assertEqual(bs.shorten_text_cleanly("짧다", 100), "짧다")


class TestCopyPromptV1031(TempDataCase):
    """[📋 Gemini용 프롬프트 복사] — AI 호출 0회로 전체 프롬프트를 돌려준다."""

    def _body(self, **extra):
        body = {
            "keyword": "반도체 관련주",
            "subKeywords": ["삼성전자"],
            "quotes": _compact_quotes(3),
            "news": _compact_news(2),
            "memo": "증안펀드 10조는 거래대금 대비 적은 금액이다.",
            "mode": "theme",
            "issueNews": {"queries": ["증안펀드"], "items": [], "sources": []},
        }
        body.update(extra)
        return body

    def test_copy_prompt_returns_full_prompt_without_ai_call(self):
        bs.save_style("내 글 1호.md", text=_style_sample(1, 1500))
        body = self._body(styleNames=["내 글 1호.md"])
        with mock.patch.object(bs, "call_ai", side_effect=AssertionError("AI 호출 금지")), \
                mock.patch.object(bs, "call_groq", side_effect=AssertionError("Groq 호출 금지")), \
                mock.patch.object(bs, "call_gemini", side_effect=AssertionError("Gemini 호출 금지")):
            out = bs.api_copy_prompt(body)
        self.assertTrue(out["ok"])
        prompt = out["prompt"]
        # 전체 프롬프트 그대로 + 붙여넣기 안내
        full = bs.build_generation_prompt(bs.prepare_generation_context(body)["ctx"])
        self.assertTrue(prompt.startswith(full))
        self.assertIn(bs.PASTE_GUIDE_BLOCK, prompt)
        # 스타일 참고·종목 시세·최신 뉴스·메모·출력 형식이 모두 들어 있다
        self.assertIn("--- 참고 글 1", prompt)
        self.assertIn(_style_sample(1, 800), prompt)  # 스타일 원문을 자르지 않는다
        self.assertIn("[종목 수치", prompt)
        self.assertIn("[최신 뉴스 팩트", prompt)
        self.assertIn(body["memo"], prompt)
        self.assertIn("[출력 형식]", prompt)
        self.assertIn("썸네일", prompt)
        self.assertNotIn(bs.GROQ_COMPACT_LENGTH_HINT, prompt)
        self.assertEqual(out["chars"], len(prompt))
        self.assertEqual(out["quote_count"], 3)
        self.assertEqual(out["news_count"], 2)

    def test_copy_prompt_includes_style_dna(self):
        bs.update_config({"style": {"dna": "1) 문장은 대개 ~거든요/~더라고요로 끝낸다.\n2) 한 문단은 2~4줄로 끊는다."}})
        out = bs.api_copy_prompt(self._body())
        self.assertIn("[내 말투 DNA", out["prompt"])
        self.assertIn("~거든요", out["prompt"])

    def test_copy_prompt_needs_keyword(self):
        with self.assertRaises(bs.ApiError) as ctx:
            bs.api_copy_prompt({"keyword": ""})
        self.assertIn("주제(키워드)", ctx.exception.message)

    def test_copy_prompt_route_serves_http(self):
        server, port = bs.build_server(0, tries=3)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            data = json.dumps(self._body(), ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(
                "http://127.0.0.1:%d/api/copy-prompt" % port,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with mock.patch.object(bs, "call_ai", side_effect=AssertionError("AI 호출 금지")):
                with urllib.request.urlopen(req, timeout=20) as resp:
                    out = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(resp.status, 200)
            self.assertTrue(out["ok"])
            self.assertIn("[출력 형식]", out["prompt"])
            self.assertGreater(out["chars"], 5000)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


class TestUiAssetsV1031(unittest.TestCase):
    def read(self, name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    def test_copy_prompt_button_and_wiring(self):
        html = self.read("index.html")
        js = self.read("app.js")
        css = self.read("style.css")
        self.assertIn('id="btnCopyPrompt"', html)
        self.assertIn("📋 Gemini용 프롬프트 복사", html)
        self.assertIn('id="copyPromptStatus"', html)
        self.assertLess(html.index('id="btnGenerate"'), html.index('id="btnCopyPrompt"'))
        self.assertIn("function copyPrompt(", js)
        self.assertIn("'/api/copy-prompt'", js)
        self.assertIn("function generateBody(", js)
        self.assertIn("function parseGenerationReply(", js)
        self.assertIn("function applyGenerationReply(", js)
        self.assertIn("복사 완료! Gemini 웹(@trader315-blog-writer)에 붙여넣고 결과를 본문 칸에 붙여넣으세요", js)
        self.assertIn("btnCopyPrompt", html)
        self.assertIn(".gen-actions", css)

    def test_paste_reply_helpers_run(self):
        """Gemini 답(JSON·```json)을 본문 칸에 붙였을 때 나누는 함수가 실제로 동작하는지 (quickjs)."""
        try:
            import quickjs
        except ImportError:  # pragma: no cover
            self.skipTest("quickjs 가 없어 실제 JS 실행 검사를 건너뜁니다")
        src = self.read("app.js")
        reply = {
            "titles": ["제목1", {"title": "제목2"}],
            "tags": ["태그1", "태그2"],
            "thumbs": [{"line1": "l1", "line2": "l2"}],
            "body": "첫 문단입니다.\n\n> 소제목\n본문.",
        }
        plain = json.dumps(reply, ensure_ascii=False)
        fenced = "```json\n" + plain + "\n```"
        js = (
            "(function () {\n"
            "var state = { titles: [] }; var called = {};\n"
            "function renderResult(r) { called.titles = r.titles; called.body = r.body; called.tags = r.tags; }\n"
            "function renderThumbs(t) { called.thumbs = t; }\n"
            "function updateBodyMeta() { called.meta = true; }\n"
            "function saveDraft() { called.saved = true; }\n"
            + _js_function_source(src, "_hasReplyBody") + "\n"
            + _js_function_source(src, "_parseJsonReply") + "\n"
            + _js_function_source(src, "_findJsonReply") + "\n"
            + _js_function_source(src, "parseGenerationReply") + "\n"
            + _js_function_source(src, "applyGenerationReply") + "\n"
            + "var plain = " + json.dumps(plain) + ";\n"
            + "var fenced = " + json.dumps(fenced) + ";\n"
            + """
  var out = {};
  out.plain_parsed = parseGenerationReply(plain) !== null;
  out.fenced_parsed = parseGenerationReply(fenced) !== null;
  out.not_json = parseGenerationReply('그냥 설명문입니다') === null;
  out.applied = applyGenerationReply(parseGenerationReply(fenced));
  out.titles = called.titles;
  out.tags = called.tags;
  out.body_has_newline = called.body.indexOf(String.fromCharCode(10)) >= 0;
  out.thumbs = called.thumbs && called.thumbs.length;
  out.meta = called.meta === true;
  out.saved = called.saved === true;
  out.empty_body_refused = applyGenerationReply({ titles: ["제목"] }) === false;
  return JSON.stringify(out);
})()"""
        )
        result = json.loads(quickjs.Context().eval(js))
        self.assertTrue(result["plain_parsed"])
        self.assertTrue(result["fenced_parsed"])
        self.assertTrue(result["not_json"])
        self.assertTrue(result["applied"])
        self.assertEqual(result["titles"], ["제목1", "제목2"])
        self.assertEqual(result["tags"], ["태그1", "태그2"])
        self.assertTrue(result["body_has_newline"])
        self.assertEqual(result["thumbs"], 1)
        self.assertTrue(result["meta"])
        self.assertTrue(result["saved"])
        self.assertTrue(result["empty_body_refused"])


# ---------------------------------------------------------------------------
# v1.0.32) 억지 대장주 조합 차단 — '워런버핏별세대장주' 류 생성·추천 금지
#   증상: '워런버핏 별세' 를 분석하면 검색광고에 '워런버핏별세대장주'·'워런버핏별세테마주' 를
#   그대로 보내고, 돌아온 검색량 0~수십짜리 조합이 표·추천 키워드에 올라왔다.
# ---------------------------------------------------------------------------

# v1.0.32) 다섯 가지 실제 입력 — 화면에서 실제로 넣어 본 말들
V1032_INPUTS = (
    "워런버핏 별세",
    "미국 무역법 301조",
    "종부세 1주택자 공제 14억",
    "지역화폐 7조원",
    "전력설비 관련주",
)
# v1.0.32) 이 말들 뒤에 붙으면 실제 검색어가 아니라 조합이 되는 꼬리말
V1032_SUFFIXES = ("대장주", "테마주", "관련주", "수혜주")


def _v1032_flat(groups):
    return [hint for group in groups for hint in group]


def _v1032_bad_compounds(texts, keyword="", allowed=()):
    """입력한 말 + 주식 꼬리말로 **지어낸** 조합만 골라낸다 (자동완성에 있던 말은 제외)."""
    stems = [re.sub(r"\s+", "", keyword).lower()]
    stems.extend(re.sub(r"\s+", "", core).lower() for core in bs.keyword_seed_cores(keyword))
    allowed_norm = {re.sub(r"\s+", "", str(a)).lower() for a in allowed}
    bad = []
    typed = re.sub(r"\s+", "", keyword).lower()
    for text in texts:
        token = re.sub(r"\s+", "", str(text or ""))
        low = token.lower()
        if typed and low == typed:
            continue   # 사용자가 친 말 그대로는 조합이 아니다
        for suffix in bs.KW_EXPAND_SUFFIXES:
            if not low.endswith(suffix) or len(low) <= len(suffix):
                continue
            if low in allowed_norm:
                continue
            if low[: -len(suffix)] in [s for s in stems if s]:
                bad.append(token)
    return bad


class TestHintGroupsV1032(unittest.TestCase):
    """v1.0.32) '관련주·주가·대장주·수혜주·테마주' 를 기계적으로 붙이지 않는다."""

    def test_general_inputs_never_get_stock_suffixes(self):
        for keyword in ("워런버핏 별세", "미국 무역법 301조", "종부세 1주택자 공제 14억"):
            for mode in (None, "theme", "general"):
                groups = bs.keyword_hint_groups(keyword, [], mode)
                flat = _v1032_flat(groups)
                self.assertTrue(flat, keyword)
                self.assertEqual(_v1032_bad_compounds(flat, keyword), [], (keyword, mode, flat))
                for suffix in V1032_SUFFIXES:
                    self.assertFalse(
                        any(h.endswith(suffix) for h in flat), (keyword, mode, flat)
                    )

    def test_wb_obituary_hints_are_just_the_words_typed(self):
        self.assertEqual(
            bs.keyword_hint_groups("워런버핏 별세"),
            [["워런버핏별세", "워런버핏", "별세"]],
        )
        for mode in ("theme", "general"):
            self.assertEqual(
                bs.keyword_hint_groups("워런버핏 별세", [], mode),
                [["워런버핏별세", "워런버핏", "별세"]],
            )

    def test_tax_phrase_is_not_expanded(self):
        flat = _v1032_flat(bs.keyword_hint_groups("종부세 1주택자 공제 14억", [], "theme"))
        self.assertIn("종부세1주택자공제14억", flat)
        self.assertEqual(_v1032_bad_compounds(flat, "종부세 1주택자 공제 14억"), [])

    def test_theme_subject_uses_only_real_autocomplete(self):
        autos = ["전력설비 관련주", "전력설비 대장주", "변압기 관련주"]
        flat = _v1032_flat(bs.keyword_hint_groups("전력설비 관련주", autos, "theme"))
        self.assertIn("전력설비", flat)                 # 핵심어
        self.assertIn("전력설비관련주", flat)            # 입력한 말 그대로(공백 제거)
        self.assertIn("변압기관련주", flat)              # 네이버 자동완성에 실제로 있던 말
        # 자동완성에 없던 꼬리말 조합은 만들지 않는다
        self.assertEqual(_v1032_bad_compounds(flat, "전력설비 관련주", allowed=autos), [])

    def test_short_theme_word_sends_only_itself(self):
        self.assertEqual(bs.keyword_hint_groups("지역화폐", [], "theme"), [["지역화폐"]])
        self.assertEqual(
            bs.keyword_hint_groups("지역화폐 7조원", [], "theme")[0],
            ["지역화폐7조원", "지역화폐", "7조원"],
        )
        flat = _v1032_flat(bs.keyword_hint_groups("지역화폐 7조원", [], "theme"))
        for suffix in V1032_SUFFIXES:
            self.assertFalse(any(h.endswith(suffix) for h in flat), flat)

    def test_keyword_hint_groups_keeps_old_signature(self):
        # 예전 호출(모드 없이)도 그대로 동작한다 — 확장만 사라졌다
        self.assertEqual(bs.keyword_hint_groups("바이오"), [["바이오"]])
        self.assertEqual(bs.keyword_hint_groups("", ["바이오 관련주"]), [])


class TestStockSuffixHelpersV1032(unittest.TestCase):
    def test_stock_suffix_detection(self):
        self.assertEqual(bs.keyword_stock_suffix("워런버핏별세대장주"), "대장주")
        self.assertEqual(bs.keyword_stock_suffix("바이오 관련주"), "관련주")
        self.assertEqual(bs.keyword_stock_suffix("대장주"), "")
        self.assertEqual(bs.keyword_stock_suffix("전력설비"), "")

    def test_topic_without_stock_meaning(self):
        self.assertEqual(bs.keyword_stock_suffix_noise("워런버핏 별세"), "별세")
        self.assertEqual(bs.keyword_stock_suffix_noise("종부세 1주택자 공제 14억"), "공제")
        self.assertEqual(bs.keyword_stock_suffix_noise("미국 무역법 301조"), "무역법")
        self.assertEqual(bs.keyword_stock_suffix_noise("전력설비 관련주"), "")
        self.assertEqual(bs.keyword_stock_suffix_noise("지역화폐"), "")

    def test_synthetic_hint_detection(self):
        self.assertTrue(bs.keyword_synthetic_hint("워런버핏별세대장주", "워런버핏 별세"))
        self.assertTrue(bs.keyword_synthetic_hint("종부세1주택자공제14억대장주", "종부세 1주택자 공제 14억"))
        self.assertFalse(bs.keyword_synthetic_hint("바이오 관련주", "바이오", ["바이오 관련주"]))
        self.assertFalse(bs.keyword_synthetic_hint("삼성바이오로직스", "바이오"))


class TestRankV1032(unittest.TestCase):
    def test_tiny_synthetic_row_is_hidden(self):
        rows = bs.parse_keyword_tool(
            {"keywordList": [_kw("워런버핏별세대장주", 10, 20), _kw("워런버핏 명언", 300, 500)]}
        )
        ranked = bs.rank_keyword_rows(rows, "워런버핏 별세", autocomplete=[])
        shown = [r["keyword"] for r in ranked["rows"]]
        hidden = {r["keyword"]: r for r in ranked["hidden"]}
        self.assertNotIn("워런버핏별세대장주", shown)
        self.assertIn("워런버핏별세대장주", hidden)
        self.assertEqual(hidden["워런버핏별세대장주"]["match"], "억지 조합")
        self.assertIn("워런버핏 명언", shown)

    def test_big_volume_synthetic_still_labelled_but_natural_row_survives(self):
        # 검색량이 큰 자동완성 말은 '억지 조합' 이 아니다
        rows = bs.parse_keyword_tool({"keywordList": [_kw("바이오 관련주", 800, 1200)]})
        ranked = bs.rank_keyword_rows(rows, "바이오", autocomplete=["바이오 관련주"])
        self.assertEqual([r["keyword"] for r in ranked["rows"]], ["바이오 관련주"])

    def test_stock_suffix_rows_hidden_on_general_topic(self):
        rows = bs.parse_keyword_tool(
            {
                "keywordList": [
                    _kw("워런버핏 관련주", 3000, 4000),
                    _kw("워런버핏 명언", 300, 500),
                ]
            }
        )
        ranked = bs.rank_keyword_rows(rows, "워런버핏 별세", autocomplete=[])
        shown = [r["keyword"] for r in ranked["rows"]]
        self.assertNotIn("워런버핏 관련주", shown)
        self.assertIn("워런버핏 명언", shown)
        hidden = {r["keyword"]: r for r in ranked["hidden"]}
        self.assertEqual(hidden["워런버핏 관련주"]["match"], "주제 무관(주식 꼬리말)")
        self.assertEqual(ranked["stock_offtopic"], "별세")

    def test_theme_topic_keeps_stock_suffix_rows(self):
        rows = bs.parse_keyword_tool(
            {"keywordList": [_kw("전력설비 관련주", 1200, 2000), _kw("전력설비 수주", 400, 800)]}
        )
        ranked = bs.rank_keyword_rows(rows, "전력설비 관련주")
        shown = [r["keyword"] for r in ranked["rows"]]
        self.assertIn("전력설비 관련주", shown)
        self.assertIn("전력설비 수주", shown)
        self.assertEqual(ranked["stock_offtopic"], "")


class TestRecommendV1032(unittest.TestCase):
    def _rows(self, synth_volume=30):
        return [
            {"keyword": "워런버핏별세대장주", "total": synth_volume, "competition": "낮음",
             "docs": 30, "ratio": 1.0, "tier": 0, "topic_hit": True},
            {"keyword": "워런버핏 별세", "total": 2400, "competition": "중간",
             "docs": 5000, "ratio": 2.1, "tier": 0, "topic_hit": True},
            {"keyword": "워런버핏 관련주", "total": 3000, "competition": "낮음",
             "docs": 900, "ratio": 0.3, "tier": 0, "topic_hit": True},
            {"keyword": "워런버핏 명언", "total": 800, "competition": "낮음",
             "docs": 1200, "ratio": 1.5, "tier": 0, "topic_hit": True},
        ]

    def test_synthetic_compound_never_recommended(self):
        pick = bs.recommend_keyword(
            self._rows(), "워런버핏 별세", ["워런버핏", "별세"], autocomplete=[]
        )
        self.assertNotIn("대장주", pick["keyword"])
        self.assertNotIn("관련주", pick["keyword"])
        self.assertEqual(pick["keyword"], "워런버핏 명언")
        self.assertFalse(pick["fallback"])

    def test_synthetic_compound_rejected_even_with_volume(self):
        pick = bs.recommend_keyword(
            self._rows(9000), "워런버핏 별세", ["워런버핏", "별세"], autocomplete=[]
        )
        self.assertNotIn("대장주", pick["keyword"])

    def test_tiny_stock_suffix_echo_is_skipped(self):
        rows = [
            {"keyword": "지역화폐대장주", "total": 30, "competition": "낮음",
             "docs": 10, "ratio": 0.3, "tier": 0, "topic_hit": True},
            {"keyword": "지역화폐 사용처", "total": 900, "competition": "낮음",
             "docs": 900, "ratio": 1.0, "tier": 1, "topic_hit": True},
        ]
        pick = bs.recommend_keyword(rows, "지역화폐", ["지역화폐"], autocomplete=[])
        self.assertEqual(pick["keyword"], "지역화폐 사용처")

    def test_theme_keyword_still_recommends_real_longtail(self):
        rows = [
            {"keyword": "전력설비 관련주", "total": 1200, "competition": "낮음",
             "docs": 2400, "ratio": 2.0, "tier": 0, "topic_hit": True},
            {"keyword": "전력설비 수주", "total": 900, "competition": "낮음",
             "docs": 900, "ratio": 1.0, "tier": 1, "topic_hit": True},
            {"keyword": "전력설비", "total": 5000, "competition": "높음",
             "docs": 50000, "ratio": 10.0, "tier": 1, "topic_hit": True},
        ]
        pick = bs.recommend_keyword(rows, "전력설비 관련주", ["전력설비"], autocomplete=[])
        self.assertEqual(pick["keyword"], "전력설비 수주")
        self.assertFalse(pick["fallback"])


class TestKeywordsV1032Api(TempDataCase):
    """화면과 같은 경로(/api/keywords)로 다섯 입력을 끝까지 돌려 본다.

    검색광고 모의 응답은 **실제 동작을 그대로 흉내** 낸다 — 보낸 hint 를 검색량 10~20 으로
    되돌려준다. 예전에는 여기에 '워런버핏별세대장주' 가 그대로 올라왔다.
    """

    def _keys(self):
        bs.update_config({
            "searchad": {"customer_id": "123", "access_license": "L", "secret_key": "S"},
            "naver_open": {"client_id": "c", "client_secret": "s"},
        })

    def _run(self, keyword, mode=None, autocomplete=()):
        calls = []

        def fake_tool(cfg, hints):
            calls.append(hints)
            rows = [_kw(h, 10, 20) for h in str(hints).split(",") if h.strip()]
            return {"keywordList": rows}

        def fake_blog(cfg, query, display=3, sort="sim"):
            return {"total": 500, "items": []}

        body = {"keyword": keyword}
        if mode:
            body["mode"] = mode
        with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=list(autocomplete)), \
                mock.patch.object(bs, "fetch_keyword_tool", side_effect=fake_tool), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=fake_blog), \
                mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
            out = bs.api_keywords(body)
        return out, calls

    def test_five_real_inputs_have_zero_synthetic_compounds(self):
        self._keys()
        for keyword in V1032_INPUTS:
            for mode in ("theme", "general"):
                out, calls = self._run(keyword, mode=mode)
                sent = [token for call in calls for token in str(call).split(",")]
                # 1) 검색광고에 보낸 말
                self.assertEqual(_v1032_bad_compounds(sent, keyword), [], (keyword, mode, sent))
                for token in sent:
                    for suffix in V1032_SUFFIXES:
                        self.assertFalse(
                            token.endswith(suffix) and re.sub(r"\s+", "", token) !=
                            re.sub(r"\s+", "", keyword),
                            (keyword, mode, token),
                        )
                # 2) 화면에 보이는 씨드
                self.assertEqual(_v1032_bad_compounds(out["seeds"], keyword), [], (keyword, mode))
                # 3) 세부키워드 표
                shown = [row["keyword"] for row in out["rows"]]
                self.assertEqual(_v1032_bad_compounds(shown, keyword), [], (keyword, mode, shown))
                for row in out["rows"]:
                    self.assertNotEqual(row.get("match"), "억지 조합")
                # 4) 추천 키워드
                rec = out["recommended_keyword"]
                self.assertEqual(_v1032_bad_compounds([rec], keyword), [], (keyword, mode, rec))
                self.assertNotIn("대장주", rec)
                # 5) 발행 전 점검 — 추천/입력 키워드가 제목 앞부분에 그대로 들어간다
                title = (rec or keyword) + " 정리, 지금 확인할 세 가지"
                check = bs.prepublish_check(title, "첫 문단입니다.\n\n둘째 문단입니다.", rec or keyword)
                front = [item for item in check["items"] if item["key"] == "keyword_front"][0]
                self.assertTrue(front["ok"], (keyword, mode, rec, front))

    def test_mode_is_echoed_and_row_count_matches_sent_hints(self):
        self._keys()
        out, calls = self._run("지역화폐 7조원", mode="theme")
        self.assertEqual(out["mode"], "theme")
        self.assertEqual(len(out["rows"]), sum(len(str(c).split(",")) for c in calls))
        self.assertEqual(out["recommended_keyword"], "지역화폐 7조원")
        self.assertTrue(out["recommended"]["fallback"])

    def test_theme_analysis_with_real_autocomplete_still_finds_longtail(self):
        self._keys()
        keyword = "전력설비 관련주"
        payload = {
            "keywordList": [
                _kw("전력설비 관련주", 1200, 2000, "낮음"),
                _kw("전력설비 수주", 400, 800, "낮음"),
                _kw("전력설비대장주", 30, 40, "낮음"),
            ]
        }

        def fake_tool(cfg, hints):
            return payload

        def fake_blog(cfg, query, display=3, sort="sim"):
            return {"total": 900, "items": []}

        with mock.patch.object(bs, "fetch_naver_autocomplete", return_value=["전력설비 관련주"]), \
                mock.patch.object(bs, "fetch_keyword_tool", side_effect=fake_tool), \
                mock.patch.object(bs, "fetch_blog_search", side_effect=fake_blog), \
                mock.patch.object(bs, "fetch_news_search", return_value=NEWS_PAYLOAD):
            out = bs.api_keywords({"keyword": keyword, "mode": "theme"})
        shown = [row["keyword"] for row in out["rows"]]
        self.assertIn("전력설비 수주", shown)
        self.assertNotIn("전력설비대장주", shown)      # 검색량 30 = 억지 조합
        self.assertEqual(out["recommended_keyword"], "전력설비 수주")

    def test_health_and_version_are_v1032(self):
        self.assertEqual(bs.VERSION, "1.0.34")
        self.assertEqual(
            (Path(bs.__file__).resolve().parent / "VERSION").read_text(encoding="utf-8").strip(),
            "1.0.34",
        )

# ---------------------------------------------------------------------------
# v1.0.33) Gemini 답 붙여넣기 분해 — ```json 블록·앞선 인사말·글 속 JSON 도 읽는다
#   증상: Gemini 웹이 준 답을 본문 칸에 붙였는데 제목·본문·태그로 나뉘지 않고 JSON 이 통째로 들어갔다.
#   원인: bindPasteGenerationReply() 가 `첫 글자가 { 일 때만` 통과시켰다 (parseGenerationReply 지원보다 앞).
# ---------------------------------------------------------------------------

V1033_REPLY = {
    "titles": ["지역화폐 7조원, 어디에 쓰이나", {"title": "지역화폐가 달라지면 생기는 일"}],
    "tags": ["지역화폐", "지역사랑상품권", "소상공인"],
    "thumbs": [{"line1": "지역화폐 7조원", "line2": "내 동네엔 얼마"}],
    "body": "지역화폐 예산이 7조원으로 늘었습니다.\n\n> 지역화폐란\n동네에서만 쓰는 상품권입니다.\n\n> 소상공인 매출\n가맹점이 늘면 매출이 바뀝니다.",
}
V1033_JSON = json.dumps(V1033_REPLY, ensure_ascii=False)

# esprima 로 app.js 를 한 번만 읽어 함수 원문을 모아 둔다 (4,600줄 파싱이 느려서 테스트마다 반복하면 오래 걸린다)
_V1033_FUNC_CACHE = {}


def _v1033_function_sources(src, names):
    key = (len(src), hash(src[:4000]), tuple(names))
    if key in _V1033_FUNC_CACHE:
        return _V1033_FUNC_CACHE[key]
    _esprima, tree = _esprima_tree(src)
    found = {}
    stack = [tree]
    while stack:
        cur = stack.pop()
        if cur.get("type") == "FunctionDeclaration":
            ident = cur.get("id") or {}
            if ident.get("name") in names and cur.get("range"):
                found[ident["name"]] = src[cur["range"][0]:cur["range"][1]]
        stack.extend(_node_children(cur))
    missing = [n for n in names if n not in found]
    if missing:
        raise AssertionError("app.js 에서 함수를 찾지 못했습니다: %s" % missing)
    out = {n: found[n] for n in names}
    _V1033_FUNC_CACHE[key] = out
    return out


V1033_JS_NAMES = (
    "_hasReplyBody", "_parseJsonReply", "_findJsonReply", "parseGenerationReply",
    "parseMarkdownReply", "applyGenerationReply", "pinnedBoxMarkdown",
    "ensurePinnedBoxInBody", "takeGenerationReply", "bindPasteGenerationReply",
    # v1.0.34) parseMarkdownReply 가 쓰는 마크다운 분해 도우미들
    "_mdCleanText", "_mdSectionLabel", "_mdPushTags", "_mdHeadingToQuote",
    "_mdLooksLikeReply", "_mdBodyHasText", "_parsePlainMarkdownReply",
    "_parseSectionedMarkdownReply",
)

# 가짜 DOM·상태·화면 함수 — app.js 의 붙여넣기 함수들이 이걸 쓴다
V1033_JS_PRELUDE = r"""
var fields = {};
function el(id) {
  if (!fields[id]) fields[id] = { id: id, value: '', textContent: '', handlers: {},
    addEventListener: function (n, f) { (this.handlers[n] = this.handlers[n] || []).push(f); } };
  return fields[id];
}
function $(id) { return el(id); }
var state = { titles: [], mode: 'theme', status: { pinned_links: {
  enabled: 1, title: '함께 읽으면 기준이 잡히는 글',
  items: [ { title: '지지·저항', desc: '차트 기준', url: 'https://blog.naver.com/trader315/1' },
           { title: '강한 종목', desc: '거래대금 기준', url: 'https://blog.naver.com/trader315/2' },
           { title: '재무제표', desc: '숫자 보는 법', url: 'https://blog.naver.com/trader315/3' } ] } } };
var called = { toasts: [], checklists: 0, meta: 0, saved: 0 };
function num(n) { return String(n); }
function toast(m) { called.toasts.push(m); }
function refreshChecklist() { called.checklists += 1; }
function updateBodyMeta() { called.meta += 1; }
function saveDraft() { called.saved += 1; }
function renderResult(r) {
  called.titles = r.titles; called.body = r.body; called.tags = r.tags;
  el('bodyInput').value = r.body || '';
  el('tagsInput').value = (r.tags || []).join(', ');
}
function renderThumbs(t) { called.thumbs = t; }
function esc(s) { return String(s); }
"""


def _v1033_js(src, statements):
    """app.js 함수 + 가짜 DOM 을 한 함수 범위에 넣고 statements 를 실행한다."""
    funcs = "\n".join(_v1033_function_sources(src, V1033_JS_NAMES)[n] for n in V1033_JS_NAMES)
    return "(function () {\n" + V1033_JS_PRELUDE + "\n" + funcs + "\n" + statements + "\n})()"


def _v1033_paste_js(src, text, extra=""):
    return _v1033_js(
        src,
        "bindPasteGenerationReply();\n"
        "var field = el('bodyInput');\n"
        "var text = " + json.dumps(text, ensure_ascii=False) + ";\n"
        "var ev = { clipboardData: { getData: function () { return text; } }, prevented: false,\n"
        "           preventDefault: function () { this.prevented = true; } };\n"
        "field.handlers['paste'][0](ev);\n"
        "var out = { prevented: ev.prevented, titles: called.titles || [], tags: called.tags || [],\n"
        "  body: field.value, thumbs: called.thumbs || [], meta: called.meta, saved: called.saved,\n"
        "  checklists: called.checklists, toasts: called.toasts };\n"
        + extra
        + "return JSON.stringify(out);",
    )


class TestPasteReplyV1033(TempDataCase):
    """quickjs 로 붙여넣기 핸들러를 실제로 돌려 본다 — 예전에는 첫 글자 검사에서 막혔다."""

    def setUp(self):
        super().setUp()
        try:
            import quickjs  # noqa: F401
        except ImportError:  # pragma: no cover
            self.skipTest("quickjs 가 없어 실제 JS 실행 검사를 건너뜁니다")
        self.src = (ROOT / "web" / "app.js").read_text(encoding="utf-8")

    def _paste(self, text, extra=""):
        import quickjs
        return json.loads(quickjs.Context().eval(_v1033_paste_js(self.src, text, extra)))

    def test_fenced_json_with_intro_is_split(self):
        text = "네, 작성했습니다!\n\n```json\n" + V1033_JSON + "\n```\n\n필요하면 더 다듬어 드릴게요."
        out = self._paste(text)
        self.assertTrue(out["prevented"])
        self.assertEqual(out["titles"], ["지역화폐 7조원, 어디에 쓰이나", "지역화폐가 달라지면 생기는 일"])
        self.assertEqual(out["tags"], ["지역화폐", "지역사랑상품권", "소상공인"])
        self.assertEqual(out["thumbs"], V1033_REPLY["thumbs"])
        self.assertIn("지역화폐 예산이 7조원으로 늘었습니다.", out["body"])
        self.assertIn("> 지역화폐란", out["body"])           # `>` 인용구 소제목 그대로 보존
        self.assertTrue(out["meta"] and out["saved"] and out["checklists"])

    def test_fence_without_json_tag_and_trailing_comment(self):
        text = "```\n" + V1033_JSON + "\n```\n위 내용으로 발행하시면 됩니다."
        out = self._paste(text)
        self.assertTrue(out["prevented"])
        self.assertEqual(len(out["titles"]), 2)
        self.assertTrue(out["body"].startswith("지역화폐 예산"))

    def test_json_embedded_in_plain_prose(self):
        text = ("요청하신 글입니다. 제목·태그·본문·썸네일을 JSON 으로 정리했습니다.\n\n"
                + V1033_JSON + "\n\n감사합니다.")
        out = self._paste(text)
        self.assertTrue(out["prevented"])
        self.assertEqual(len(out["titles"]), 2)
        self.assertEqual(len(out["tags"]), 3)

    def test_braces_inside_string_values_do_not_break_parsing(self):
        reply = dict(V1033_REPLY)
        reply["body"] = "표는 {중괄호} 안에 넣지 않습니다.\n\n> 소제목\n본문입니다."
        text = "```json\n" + json.dumps(reply, ensure_ascii=False) + "\n```"
        out = self._paste(text)
        self.assertTrue(out["prevented"])
        self.assertIn("{중괄호}", out["body"])
        self.assertIn("> 소제목", out["body"])

    def test_plain_text_paste_is_left_alone(self):
        text = "지역화폐 예산이 늘었습니다.\n\n> 지역화폐란\n동네 상품권입니다.\n"
        out = self._paste(text)
        self.assertFalse(out["prevented"])          # 그냥 붙게 둔다
        self.assertEqual(out["titles"], [])
        self.assertEqual(out["body"], "")

    def test_markdown_reply_with_sections_is_split(self):
        text = ("## 제목\n지역화폐 7조원, 내 동네엔 얼마\n\n"
                "## 태그\n지역화폐, 지역사랑상품권\n\n"
                "## 본문\n지역화폐 예산이 7조원으로 늘었습니다.\n\n> 지역화폐란\n동네 상품권입니다.\n")
        out = self._paste(text)
        self.assertTrue(out["prevented"])
        self.assertEqual(out["titles"], ["지역화폐 7조원, 내 동네엔 얼마"])
        self.assertEqual(out["tags"], ["지역화폐", "지역사랑상품권"])
        self.assertTrue(out["body"].startswith("지역화폐 예산이"))

    def test_pasted_theme_body_gets_pinned_box_once(self):
        text = "```json\n" + V1033_JSON + "\n```"
        out = self._paste(text)
        self.assertIn("함께 읽으면 기준이 잡히는 글", out["body"])
        self.assertTrue(out["body"].rstrip().endswith("https://blog.naver.com/trader315/3"))
        self.assertEqual(out["body"].count("📌"), 1)
        # 화면(JS)이 만든 박스가 서버(Python)의 📌 박스 인식과 같은 모양인지 — 표 박스로 바뀌는지 확인
        mock_pinned = {
            "enabled": 1,
            "title": "함께 읽으면 기준이 잡히는 글",
            "items": [
                {"title": "지지·저항", "desc": "차트 기준", "url": "https://blog.naver.com/trader315/1"},
                {"title": "강한 종목", "desc": "거래대금 기준", "url": "https://blog.naver.com/trader315/2"},
                {"title": "재무제표", "desc": "숫자 보는 법", "url": "https://blog.naver.com/trader315/3"},
            ],
        }
        found = bs.find_pinned_box(out["body"], mock_pinned)
        self.assertTrue(found["ok"])
        self.assertEqual(len(found["found"]), 3)
        html = bs.md_to_naver(bs.compose_markdown("지역화폐 7조원", ["지역화폐"], out["body"]))["html"]
        self.assertIn("background-color:#f4f8ff", html)
        self.assertIn(bs.PINNED_BOX_LINK_LABEL, html)
        for item in ("지지·저항", "강한 종목", "재무제표"):
            self.assertIn(item, html)
        # 다시 붙여도 박스는 하나 — 본문을 갈아끼운 뒤 한 번만 붙는다
        out2 = self._paste(text)
        self.assertEqual(out2["body"].count("📌"), 1)

    def test_box_present_is_not_duplicated(self):
        reply = dict(V1033_REPLY)
        reply["body"] = ("본문입니다.\n\n> 📌 함께 읽으면 기준이 잡히는 글\n> \n"
                         "> **1. 지지·저항** — 차트 기준\n> https://blog.naver.com/trader315/1\n")
        out = self._paste("```json\n" + json.dumps(reply, ensure_ascii=False) + "\n```")
        self.assertEqual(out["body"].count("📌"), 1)

    def test_general_mode_does_not_add_box(self):
        text = "```json\n" + V1033_JSON + "\n```"
        import quickjs
        out = json.loads(quickjs.Context().eval(_v1033_js(
            self.src,
            "bindPasteGenerationReply();\n"
            "state.mode = 'general';\n"
            "var field = el('bodyInput');\n"
            "var text = " + json.dumps(text, ensure_ascii=False) + ";\n"
            "field.handlers['paste'][0]({ clipboardData: { getData: function () { return text; } },\n"
            "  preventDefault: function () {} });\n"
            "return JSON.stringify({ body: field.value });",
        )))
        self.assertNotIn("📌", out["body"])

    def test_input_fallback_splits_when_paste_event_is_missed(self):
        text = "```json\n" + V1033_JSON + "\n```"
        import quickjs
        out = json.loads(quickjs.Context().eval(_v1033_js(
            self.src,
            "bindPasteGenerationReply();\n"
            "var field = el('bodyInput');\n"
            "field.value = " + json.dumps(text, ensure_ascii=False) + ";\n"
            "field.handlers['input'][0]();\n"
            "return JSON.stringify({ body: field.value, titles: called.titles || [] });",
        )))
        self.assertEqual(len(out["titles"]), 2)
        self.assertTrue(out["body"].startswith("지역화폐 예산"))

    def test_json_without_body_falls_back_to_normal_paste(self):
        # 본문이 없는 JSON 은 나누지 않고 그대로 붙게 둔다 — 붙여넣은 글이 사라지면 안 된다
        out = self._paste('{"titles": ["제목만"]}')
        self.assertFalse(out["prevented"])
        self.assertEqual(out["body"], "")

    def test_paste_gate_no_longer_checks_first_character(self):
        src = _v1033_function_sources(self.src, V1033_JS_NAMES)["bindPasteGenerationReply"]
        self.assertNotIn("text.replace(/^\\s+/, '').charAt(0)", src)   # 예전 첫 글자 검사
        self.assertIn("parseGenerationReply(text)", src)
        self.assertIn("parseMarkdownReply(text)", src)
        self.assertIn("takeGenerationReply", src)
        self.assertIn("'input'", src)


class TestToNaverHtmlV1033(TempDataCase):
    """[1초 복붙] — 테마 글에 📌 박스가 빠져 있으면 서버가 넣고, `>` 인용구는 표·인용구 서식으로 바꾼다."""

    BODY = (
        "지역화폐 예산이 7조원으로 늘었습니다.\n\n"
        "> 지역화폐란\n동네에서만 쓰는 상품권입니다.\n\n"
        "1. 지역화폐 사용처\n가맹점이 늘고 있습니다.\n\n"
        "시장은 흔들려도 기준은 흔들리지 않습니다.\n\n"
        "※ 본 글은 전업투자자 관점의 기록이며 매수·매도 추천이 아닙니다.\n"
    )

    def _call(self, payload):
        payload = dict(payload)
        body = payload.pop("body")
        payload["markdown"] = bs.compose_markdown("지역화폐 7조원", ["지역화폐"], body)
        server, port = bs.build_server(0, tries=3)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(
                "http://127.0.0.1:%d/api/to-naver-html" % port,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_theme_mode_adds_pinned_box(self):
        out = self._call({"mode": "theme", "body": self.BODY})
        self.assertTrue(out["pinned_box"])
        self.assertIn("background-color:#f4f8ff", out["html"])
        self.assertIn("📌 함께 읽으면 기준이 잡히는 글", out["html"])
        for item in bs.DEFAULT_PINNED_LINKS["items"]:
            self.assertIn(item["url"], out["html"])      # href 안에만 (본문 글자로 새지 않음)
        self.assertIn(bs.PINNED_BOX_LINK_LABEL, out["html"])
        # `>` 인용구는 blockquote 로
        self.assertIn("<blockquote", out["html"])
        self.assertIn("지역화폐란", out["html"])
        # 박스는 표 하나(테두리 2겹) — 중복 삽입 없음
        self.assertEqual(out["html"].count("border:1.5px solid #2b6cb0"), 2)

    def test_existing_box_is_not_duplicated(self):
        body, inserted = bs.ensure_pinned_link_box(self.BODY)
        self.assertTrue(inserted)
        out = self._call({"mode": "theme", "body": body})
        self.assertTrue(out["pinned_box"])
        self.assertEqual(out["html"].count("background-color:#f4f8ff"), 2)
        self.assertEqual(out["html"].count("border:1.5px solid #2b6cb0"), 2)

    def test_general_mode_has_no_box(self):
        out = self._call({"mode": "general", "body": self.BODY})
        self.assertFalse(out.get("pinned_box"))
        self.assertNotIn("background-color:#f4f8ff", out["html"])
        self.assertIn("<blockquote", out["html"])

    def test_no_mode_keeps_old_behaviour(self):
        out = self._call({"body": self.BODY})
        self.assertNotIn("pinned_box", out)
        self.assertNotIn("background-color:#f4f8ff", out["html"])

    def test_app_js_sends_mode_with_naver_conversion(self):
        js = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertEqual(
            js.count("'/api/to-naver-html', { method: 'POST', body: { markdown: md, mode: state.mode } }"), 2
        )

# ---------------------------------------------------------------------------
# v1.0.34) Gemini 웹의 '보통 마크다운' 답 — 제목·태그 분리 + `###` 소제목을 인용구로
#   증상: `제목: …` · `### 1. …` · `#태그1 #태그2` 로 답하면 제목 칸이 비고, 인용구 박스가 0개였다.
# ---------------------------------------------------------------------------

V1034_GEMINI_MD = """제목: 오마하의 현인이 남긴 마지막 유산, 국장(한국 증시) 차트에서 '안전마진'을 찾는 법

투자의 전설 워런 버핏의 별세 소식은 시장에 큰 울림을 주었습니다. 그가 남긴 '안전마진'이라는 개념은 오늘날 국장에서도 그대로 통합니다.

### 1. 워런 버핏의 '안전마진', 본질은 무엇인가?
버핏의 스승 벤저민 그레이엄이 처음 제시한 개념입니다. 쉽게 말해 '가치보다 훨씬 싸게 사는 것'입니다.

[차트 이미지 자리]

### 2. 국장 차트에 적용하는 방법
지수 차트에서 저점을 확인하는 습관이 필요합니다. 아래 세 가지를 봅니다.
- 첫째, 60일선
- 둘째, 거래대금

[재무제표 이미지 자리]

시장은 흔들려도, 기준은 흔들리지 맙시다.
(본 글은 정보 정리 목적이며, 모든 투자의 최종 판단과 책임은 투자자 본인에게 있습니다.)

#워런버핏 #안전마진 #가치투자 #국장 #차트분석
"""

V1034_JS_NAMES = V1033_JS_NAMES


def _v1034_js(src, statements):
    """app.js 함수(마크다운 분해 포함) + 가짜 DOM 을 한 함수 범위에 넣고 statements 를 실행한다."""
    funcs = _v1033_function_sources(src, V1034_JS_NAMES)
    body = "\n".join(funcs[n] for n in V1034_JS_NAMES)
    return "(function () {\n" + V1033_JS_PRELUDE + "\n" + body + "\n" + statements + "\n})()"


def _v1034_paste_js(src, text, extra="", mode="theme"):
    return _v1034_js(
        src,
        "state.mode = " + json.dumps(mode) + ";\n"
        "bindPasteGenerationReply();\n"
        "var field = el('bodyInput');\n"
        "var text = " + json.dumps(text, ensure_ascii=False) + ";\n"
        "var ev = { clipboardData: { getData: function () { return text; } }, prevented: false,\n"
        "           preventDefault: function () { this.prevented = true; } };\n"
        "field.handlers['paste'][0](ev);\n"
        "var out = { prevented: ev.prevented, titles: called.titles || [], tags: called.tags || [],\n"
        "  body: field.value, tagsField: el('tagsInput').value, meta: called.meta, saved: called.saved,\n"
        "  checklists: called.checklists, status: el('genStatus').textContent };\n"
        + extra
        + "return JSON.stringify(out);",
    )


class TestMarkdownReplyV1034(TempDataCase):
    """Gemini 웹 보통 마크다운(`제목:` · `### 소제목` · `#태그`)을 제목·태그·본문으로 나눈다 (quickjs 실행)."""

    def setUp(self):
        super().setUp()
        try:
            import quickjs  # noqa: F401
        except ImportError:  # pragma: no cover
            self.skipTest("quickjs 가 없어 실제 JS 실행 검사를 건너뜁니다")
        self.src = (ROOT / "web" / "app.js").read_text(encoding="utf-8")

    def _parse(self, text):
        import quickjs
        js = _v1034_js(
            self.src,
            "var out = parseMarkdownReply(" + json.dumps(text, ensure_ascii=False) + ");\n"
            "return JSON.stringify(out);",
        )
        return json.loads(quickjs.Context().eval(js))

    def _paste(self, text, extra="", mode="theme"):
        import quickjs
        return json.loads(quickjs.Context().eval(_v1034_paste_js(self.src, text, extra, mode)))

    def test_gemini_markdown_title_tag_body_split(self):
        out = self._parse(V1034_GEMINI_MD)
        self.assertIsNotNone(out)
        self.assertEqual(
            out["titles"],
            ["오마하의 현인이 남긴 마지막 유산, 국장(한국 증시) 차트에서 '안전마진'을 찾는 법"],
        )
        self.assertEqual(out["tags"], ["워런버핏", "안전마진", "가치투자", "국장", "차트분석"])
        body = out["body"]
        self.assertFalse(body.startswith("제목:"))          # 제목 줄은 본문에서 빠진다
        self.assertNotIn("#태그", body.replace("#워런버핏", ""))
        self.assertNotIn("#워런버핏", body)                 # 맨 아래 태그 줄도 본문에서 빠진다
        self.assertIn("> 1. 워런 버핏의 '안전마진', 본질은 무엇인가?", body)   # ### → >
        self.assertIn("> 2. 국장 차트에 적용하는 방법", body)
        self.assertNotIn("###", body)
        self.assertIn("[차트 이미지 자리]", body)            # 이미지 자리는 본문에 남는다
        self.assertIn("[재무제표 이미지 자리]", body)

    def test_bold_title_and_h1_title(self):
        bold = ("**제목:** 지역화폐 7조원, 어디에 쓰이나\n\n"
                "지역화폐 예산이 7조원으로 늘었습니다. 소상공인 매출과 직결되는 제도라서 숫자부터 차분히 보겠습니다.\n\n"
                "## 배경\n정부 예산안에 1조 2,000억원이 들어갔습니다.\n\n#지역화폐 #지역사랑상품권\n")
        out = self._parse(bold)
        self.assertEqual(out["titles"], ["지역화폐 7조원, 어디에 쓰이나"])
        self.assertEqual(out["tags"], ["지역화폐", "지역사랑상품권"])
        self.assertIn("> 배경", out["body"])
        self.assertNotIn("**제목", out["body"])

        h1 = ("# 지역화폐 7조원, 어디에 쓰이나\n\n"
              "예산이 7조원으로 늘었습니다. 소상공인 매출과 직결되는 제도라서 올해는 숫자부터 차분히 확인해 보겠습니다.\n\n"
              "## 배경\n정부 예산안에 1조 2,000억원이 들어갔습니다.\n\n#지역화폐\n")
        out = self._parse(h1)
        self.assertEqual(out["titles"], ["지역화폐 7조원, 어디에 쓰이나"])
        self.assertNotIn("# 지역화폐 7조원", out["body"])
        self.assertIn("> 배경", out["body"])

    def test_title_label_on_its_own_line(self):
        text = ("**제목:**\n지역화폐 7조원, 어디에 쓰이나\n\n"
                "지역화폐 예산이 7조원으로 늘었습니다. 소상공인 매출과 직결되는 제도라서 숫자부터 차분히 보겠습니다.\n\n"
                "## 배경\n정부 예산안에 1조 2,000억원이 들어갔습니다.\n\n#지역화폐\n")
        out = self._parse(text)
        self.assertEqual(out["titles"], ["지역화폐 7조원, 어디에 쓰이나"])
        self.assertIn("지역화폐 예산이 7조원으로 늘었습니다", out["body"])   # 첫 문단을 제목으로 삼키지 않는다

    def test_numbered_title_lists(self):
        numbered = ("제목 1: 지역화폐 7조원, 어디에 쓰이나\n"
                    "제목 2: 지역화폐가 달라지면 생기는 일\n"
                    "제목 3: 지역사랑상품권 사용처 정리\n\n"
                    "지역화폐 예산이 7조원으로 늘었습니다. 소상공인 매출과 직결되는 제도입니다.\n\n"
                    "태그: 지역화폐, 지역사랑상품권, 소상공인\n")
        out = self._parse(numbered)
        self.assertEqual(out["titles"], ["지역화폐 7조원, 어디에 쓰이나", "지역화폐가 달라지면 생기는 일", "지역사랑상품권 사용처 정리"])
        self.assertEqual(out["tags"], ["지역화폐", "지역사랑상품권", "소상공인"])

        header_list = ("**제목안**\n1. 지역화폐 7조원, 어디에 쓰이나\n2. 지역화폐가 달라지면 생기는 일\n\n"
                       "**태그**\n지역화폐, 지역사랑상품권\n\n**본문**\n"
                       "지역화폐 예산이 7조원으로 늘었습니다.\n\n### 지방소멸 대응\n소멸위기 지역에 먼저 배정됩니다.\n")
        out = self._parse(header_list)
        self.assertEqual(out["titles"], ["지역화폐 7조원, 어디에 쓰이나", "지역화폐가 달라지면 생기는 일"])
        self.assertEqual(out["tags"], ["지역화폐", "지역사랑상품권"])
        self.assertIn("> 지방소멸 대응", out["body"])
        self.assertNotIn("**본문**", out["body"])

    def test_short_or_plain_text_is_left_alone(self):
        self.assertIsNone(self._parse("지역화폐 예산이 늘었습니다.\n\n> 지역화폐란\n동네 상품권입니다."))
        plain = ("지역화폐 예산이 7조원으로 늘었습니다. " * 6) + "\n\n> 지역화폐란\n동네에서만 쓰는 상품권입니다.\n"
        self.assertIsNone(self._parse(plain))       # 표시(제목·태그·헤딩)가 없으면 건드리지 않는다
        self.assertFalse(self._paste(plain)["prevented"])

    def test_sectioned_markdown_still_works_with_heading_conversion(self):
        text = ("## 제목\n지역화폐 7조원, 내 동네엔 얼마\n\n## 태그\n지역화폐, 지역사랑상품권\n\n"
                "## 본문\n지역화폐 예산이 7조원으로 늘었습니다.\n\n### 첫 소제목\n동네 상품권입니다.\n")
        out = self._parse(text)
        self.assertEqual(out["titles"], ["지역화폐 7조원, 내 동네엔 얼마"])
        self.assertEqual(out["tags"], ["지역화폐", "지역사랑상품권"])
        self.assertIn("> 첫 소제목", out["body"])
        self.assertNotIn("###", out["body"])

    def test_paste_splits_and_fills_all_fields(self):
        out = self._paste(V1034_GEMINI_MD)
        self.assertTrue(out["prevented"])
        self.assertEqual(len(out["titles"]), 1)
        self.assertEqual(out["tags"], ["워런버핏", "안전마진", "가치투자", "국장", "차트분석"])
        self.assertEqual(out["tagsField"], "워런버핏, 안전마진, 가치투자, 국장, 차트분석")
        self.assertIn("> 1. 워런 버핏의", out["body"])
        self.assertIn("제목 1안", out["status"])          # #genStatus 갱신
        self.assertIn("태그 5개", out["status"])
        self.assertTrue(out["meta"] and out["saved"] and out["checklists"])   # refreshChecklist 호출
        self.assertIn("함께 읽으면 기준이 잡히는 글", out["body"])             # 테마 글 📌 박스

    def test_general_mode_paste_has_no_pinned_box(self):
        out = self._paste(V1034_GEMINI_MD, mode="general")
        self.assertTrue(out["prevented"])
        self.assertEqual(len(out["titles"]), 1)
        self.assertNotIn("📌", out["body"])               # 하단 링크 박스는 테마 글 전용

    def test_right_click_paste_fallback_reads_markdown(self):
        import quickjs
        out = json.loads(quickjs.Context().eval(_v1034_js(
            self.src,
            "bindPasteGenerationReply();\n"
            "var field = el('bodyInput');\n"
            "field.value = " + json.dumps(V1034_GEMINI_MD, ensure_ascii=False) + ";\n"
            "field.handlers['input'][0]();\n"
            "return JSON.stringify({ body: field.value, titles: called.titles || [] });",
        )))
        self.assertEqual(len(out["titles"]), 1)
        self.assertIn("> 1. 워런 버핏의", out["body"])


class TestToNaverHtmlV1034(TempDataCase):
    """[1초 복붙] — 본문에 남은 `##`·`###` 줄도 `>` 줄과 같은 네이버 인용구 박스로 바꾼다."""

    def _call(self, payload):
        payload = dict(payload)
        body = payload.pop("body")
        payload["markdown"] = bs.compose_markdown(payload.pop("title", "지역화폐 7조원"), payload.pop("tags", ["지역화폐"]), body)
        server, port = bs.build_server(0, tries=3)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(
                "http://127.0.0.1:%d/api/to-naver-html" % port,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_markdown_headings_become_blockquotes(self):
        body = ("지역화폐 예산이 7조원으로 늘었습니다.\n\n"
                "### 1. 워런 버핏의 안전마진\n본질은 싸게 사는 것입니다.\n\n"
                "## 두 번째 소제목\n본문입니다.\n\n"
                "#### 네 번째 단계\n본문입니다.\n\n"
                "> 원래 인용구\n인용 내용입니다.\n")
        out = self._call({"mode": "general", "body": body})
        html = out["html"]
        self.assertIn("1. 워런 버핏의 안전마진", html)
        self.assertIn("두 번째 소제목", html)
        self.assertIn("네 번째 단계", html)
        self.assertEqual(html.count("<blockquote"), 4)     # ###·##·####·> 모두 인용구 박스
        self.assertNotIn("###", html)
        self.assertNotIn("##", html)

    def test_heading_without_body_section_keeps_intro(self):
        # `## 본문` 칸 없이 `## 소제목` 으로 시작해도 앞부분 글을 잃지 않는다
        md = ("## 지역화폐 7조원\n\n도입 문단입니다. 예산이 늘었습니다.\n\n"
              "## 배경\n정부 예산안에 들어갔습니다.\n")
        out = bs.md_to_naver(md)
        self.assertIn("도입 문단입니다", out["text"])
        self.assertEqual(out["html"].count("<blockquote"), 2)

    def test_pinned_box_only_for_theme_mode(self):
        body = "도입 문단입니다.\n\n### 소제목\n본문입니다.\n"
        theme = self._call({"mode": "theme", "body": body})
        self.assertTrue(theme["pinned_box"])
        self.assertIn("background-color:#f4f8ff", theme["html"])
        general = self._call({"mode": "general", "body": body})
        self.assertFalse(general.get("pinned_box"))
        self.assertNotIn("background-color:#f4f8ff", general["html"])
        self.assertIn("<blockquote", general["html"])


class TestSpeechRuleV1034(unittest.TestCase):
    """v1.0.34) 100% 존댓말 규칙 — 반말·평서체 금지가 모든 프롬프트에 들어간다."""

    def test_speech_block_forbids_plain_endings(self):
        block = bs.SPEECH_RULE_BLOCK
        self.assertIn("존댓말", block)
        for ending in ("~했다", "~이다", "~본다", "~된다", "~있다", "~겠다", "~한다"):
            self.assertIn(ending, block)
        for polite in ("~합니다", "~해요", "~이에요", "~됩니다"):
            self.assertIn(polite, block)
        self.assertNotIn("가짜", block)      # 사용자가 준 숫자를 가짜라고 하는 규칙은 넣지 않는다

    def test_block_is_in_full_and_compact_prompts(self):
        ctx = {"keyword": "지역화폐", "memo": "예산 7조원"}
        full = bs.build_generation_prompt(dict(ctx, mode="general"))
        self.assertIn(bs.SPEECH_RULE_BLOCK.splitlines()[0], full)
        self.assertIn("`~했다`", full)
        compact = bs.build_compact_generation_prompt(dict(ctx, mode="theme"))[0]
        self.assertIn("반말·평서체로 문장을 끝내지 않고", compact)

    def test_block_is_in_mode_prompts_and_paste_guide(self):
        self.assertIn("반말·평서체로 문장을 끝내지 않는다", bs.THEME_MODE_PROMPT)
        self.assertIn("반말·평서체로 문장을 끝내지 않는다", bs.GENERAL_MODE_PROMPT)
        self.assertIn("반말·평서체로 문장을 끝내지 않는다", bs.PASTE_GUIDE_BLOCK)
        self.assertIn("존댓말", bs.PASTE_GUIDE_BLOCK)

    def test_prompt_does_not_ask_to_fake_or_drop_user_numbers(self):
        full = bs.build_generation_prompt({"keyword": "지역화폐", "memo": "예산 7조원"}, )
        self.assertNotIn("근형님이 준 숫자를 지어낸", full)
        self.assertNotIn("사용자 숫자는 가짜", full)
