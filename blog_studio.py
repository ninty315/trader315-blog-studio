#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Trader315 Blog Studio v1.0.34
===========================
네이버 블로그(blog.naver.com/trader315) 전용 로컬 원고 스튜디오.

- 파이썬 3.9+ 표준 라이브러리만 사용합니다. (외부 패키지 0개)
- 실행: python blog_studio.py    또는    start_blog_studio.bat
- 브라우저: http://127.0.0.1:8766
- API 키/원고/사용량은 이 폴더의 data/ 안에만 저장됩니다. (외부 전송 없음)

기능
1) 키워드 분석 : 네이버 검색광고(keywordstool) + 네이버 블로그 검색 상위 1~3위
   - 블로그 검색은 NAVER API HUB(2026-07-31 이관)와 구 개발자센터(레거시) 중 골라 씁니다.
2) 내 스타일   : 직접 쓴 글 .txt/.md 업로드/선택/삭제
3) 종목 수치   : 네이버 금융에서 글 쓰는 시점의 현재가·등락률·시총·거래대금
4) AI 원고     : Gemini 로 제목 3안 + 본문 + 태그 15개
5) 무료 사진   : Unsplash / Pexels 3장
6) 1초 복붙    : 네이버 스마트에디터 ONE 용 HTML 변환 + 클립보드 복사
7) 내부 링크 자동 동기화 (v1.0.2) : 내 네이버 블로그 RSS/모바일 글 목록에서 최신 글을
   최대 20개까지 긁어와 내부 링크 후보에 자동으로 채웁니다. (시작 시 1회 + 버튼으로 수동)
   - 네트워크가 막히거나 블로그 ID 가 없으면 조용히 기존 목록을 그대로 둡니다.
8) 원클릭 스타일 학습 (v1.0.3) : 내 블로그 글 주소 하나로 스마트에디터 ONE 구조를 그대로 뽑아
   인용구 → `> 소제목`, 사진 → `[사진 위치]`, 링크 → `[참고 링크: URL]`, 볼드/문단/빈 줄을 살려
   data/styles/ 에 .md 로 저장합니다. 내부 링크 목록의 글 옆 [학습에 추가] 버튼도 같은 일을 합니다.
9) 오늘 핫이슈 (v1.0.3) : 네이버 뉴스 검색 API(API HUB / 레거시)로 오늘 증시·테마 뉴스를 읽어
   핵심 키워드 5개를 칩으로 띄웁니다. 키가 없거나 막히면 경제지 RSS 로 안전하게 넘어갑니다.
10) 뉴스 팩트 (v1.0.3) : 키워드 분석 때 최신 뉴스 3~5건을 함께 보여주고, AI 원고 프롬프트에도
   넣어 최신 맥락이 담긴 글을 씁니다. 뉴스를 못 가져와도 원고 생성은 그대로 진행됩니다.
11) 홈판 체크리스트·썸네일 문구 (v1.0.3) : 제목 3안·본문·태그 15개와 함께 썸네일 2줄 문구 2안을
   받고, 결과 화면에서 첫 3줄 훅·`>` 소제목·사진 자리·내부 링크·고정 엔딩·면책 문구를 자동 점검합니다.
12) 세부키워드 정확도 (v1.0.4) : 네이버 검색창 자동완성(ac.search.naver.com)을 함께 모아
   keywordstool 시드로 보강하고(v1.0.32 부터는 입력한 말·핵심어·자동완성만 보냅니다 —
   '대장주·관련주'를 지어 붙이지 않음), 주제 포함 +
   주식/경제 맥락으로 관련도 점수를 매겨 정렬합니다. 알바·수능·계산기 같은 노이즈와
   상관없는 일반 연관어는 기본 목록에서 숨기고 [제외된 키워드 보기]로만 보입니다.
   오늘 핫이슈 5선도 특징주·코스피·증시 같은 뭉뚱그린 말을 뒤로 미룹니다.
13) 정책·거시 빅이슈 속보 (v1.0.5) : 국무회의·주가부양·공매도·배당세제·연준·관세처럼 증시를
   통째로 흔드는 정책 뉴스를 4갈래 쿼리로 모아, 최근 24시간(밤사이 포함) 기사만 제목 토큰
   겹침(Jaccard)으로 클러스터링해 여러 언론사가 동시에 다룬 굵직한 이슈 Top 5~7개로 보여줍니다.
   카드에서 [이 주제로 키워드 분석] / [이 이슈로 글감 넣기] 로 바로 이어지고, 서버가 켜져 있는
   동안 15분(900초)마다 백그라운드에서 자동 재수집합니다. 뉴스 API 키가 없거나 실패하면
   경제지 RSS 로 폴백하며 서버는 죽지 않습니다.
14) 검색광고 hintKeywords · 핫이슈 노이즈 (v1.0.6) : 검색광고 keywordstool 은 hintKeywords 에
   공백이 섞이면 HTTP 400(hintKeywords 파라미터가 유효하지 않습니다)을 돌려줍니다. 그래서
   보내기 전에 낱말 사이 공백·구두점을 걷어내고('로봇 테마주' → '로봇', '로봇테마주'), 일반
   꼬리말(테마주·관련주…)을 뺀 핵심어를 먼저 보냅니다. 오늘 핫이슈에서는 '특징주와 테마주'·
   '시장분석 특징주와' 같은 지면 머리글 조합을 걸러 반도체·바이오 같은 진짜 주제가 올라옵니다.
   이상한 토큰 하나로 분석 전체가 죽지 않도록 핵심어 재시도 → 자동완성 폴백까지 둡니다.
15) 썸네일 이미지 복사 (v1.0.7) : `썸네일 문구 2안` 카드를 브라우저 Canvas 로 직접 그립니다.
   다크 네이비 그라데이션(#0b1324→#172542) 위에 흰색 메인 문구 + 민트(#34d399) 서브 문구 +
   blog.naver.com/trader315 워터마크를 얹은 1000×1000 PNG 이고, 카드를 누르면 클립보드로
   이미지가 복사됩니다(막히면 PNG 자동 저장). 키움 HTS 차트를 Ctrl+V 로 붙이면 같은 카드의
   배경으로 깔리고 어두운 오버레이 위에 문구가 합성됩니다. 서버·외부 패키지는 쓰지 않습니다.
16) 관련주 자동 찾기 (v1.0.7) : ③번 종목 수치에서 [🔍 관련주 자동 찾기] 를 누르면 테마명
   (2차전지·로봇·반도체·화장품…)으로 네이버 금융 테마 목록(265개)에서 일치하는 테마를 찾아
   최대 20종목의 시총·거래대금을 실측으로 붙입니다. 테마에서 못 찾으면 뉴스 검색 + 주식
   자동완성(+Gemini 키가 있을 때)로 상장사 이름을 추려 시세를 붙입니다. 종목 입력은 한 번에
   25개까지 받고, AI 원고에는 종목이 많으면 3~4개로 줄이지 말고 역할별로 빠짐없이 정리하도록
   지시합니다.
17) 내부 링크 지도 & 역연결 도우미 (v1.0.8) : 내 블로그 발행 글 전체를 스캔해 글마다
   나가는/들어오는 내부 링크와 고립된 글을 표로 보여줍니다. 새 글(또는 ④번 에디터 글,
   직접 입력한 제목·키워드)을 고르고 [내부 링크 연결 점검]을 누르면 과거 글 본문을 문단까지
   읽어 ‘어느 소제목 아래 어느 문단 뒤에 넣으면 좋은지’ + 1초 복사용 연결 멘트를 찾아주고,
   새 글 맨 아래에 붙일 📌 함께 보면 좋은 글 모음 박스까지 만듭니다. Gemini 키가 있으면
   문맥·삽입 위치·멘트를 다듬고, 없으면 문단 키워드 매칭으로 그대로 동작합니다.
18) AI 응답 복구 (v1.0.9) : Gemini 가 본문에 이스케이프 안 된 큰따옴표를 넣거나 출력 한도에
   걸려 JSON 끝을 잘라 보내도, 따옴표·잘린 괄호를 되살리고 최상위 키(titles/body/tags/thumbs)
   경계로 값을 잘라내 제목·태그·썸네일까지 살립니다. 어느 경우에도 본문의 리터럴 \n 은
   실제 줄바꿈으로 풀리고, 출력 한도를 16384 토큰으로 올려 긴 원고가 잘리지 않습니다.
19) 원고 팩트·시세 자동 검증 (v1.0.10) : AI 원고가 나오면 바로 본문을 스캔해서
   - ③번에 넣지 않았어도 본문에 나온 종목(이름(000000)·상장사 이름)을 네이버 금융에서 찾아
     시총·등락률·최근 1개월 최대 거래대금을 실측합니다.
   - 본문의 시총·거래대금이 실측값과 다르면(5%·10% 초과) 실측값으로 그 자리에서 고칩니다.
     거래대금은 ‘최근 1개월(20~22거래일) 중 가장 큰 날’의 값이고, 오늘 값이 더 크면 오늘 값입니다.
     장 시작 전 0원은 ‘장 시작 전’으로 구분해 엉뚱한 값으로 덮어쓰지 않습니다.
   - 실제 +5% 이상인데 ‘소강·잔잔·보합·약세’, 실제 -4% 이하인데 ‘급등·강세’로 쓴 문장을 잡아
     경고하고, [✨ 모순 문장 AI 보정] 한 번으로 실측 등락률에 맞게 문장만 고칩니다.
   - 📷 [사진 자리] 같은 스튜디오 내부 안내 문구가 본문에 남았는지도 함께 확인합니다.
20) 뉴스 목록 DOM 버그 수정 (v1.0.11) : 키워드 분석에서 뉴스가 0건이면 부모 박스(#newsBox)의
   innerHTML 을 통째로 비워 그 안의 목록(#newsList)까지 DOM 에서 사라졌고, 그 다음 뉴스가 있는
   키워드를 검색하면 "Cannot set properties of null (setting 'innerHTML')" 오류로 분석 뒤 화면
   갱신이 멈췄습니다. 이제는 목록 요소(#newsList)만 비우고, 부모·목록 요소가 없어도 조용히
   넘어갑니다. 부모를 비워 자식 ID 를 날리는 같은 모양의 코드가 다른 render* 함수에 없는지도
   테스트(app.js DOM 안전성 검사)로 전수 점검합니다.
21) 상위노출 구조 (v1.0.12) : 네이버 블로그 검색 1~3위 글 3곳과 테마주 2위 글을 직접 뜯어본
   공식을 원고 생성에 자동으로 넣습니다.
   - 제목 3~5안: `[메인 이슈/검색 키워드], [1년 내내 검색되는 세부키워드·질문]` 조합. 단발 뉴스 제목 금지.
   - 첫 3줄: "안녕하세요"·날씨·기분 잡담 금지. 첫 문장이 독자의 착각을 찌르고 3줄 안에 결론·이득 제시.
   - 도입 직후 상단 비교표 1개(테마·종목 글이면 `종목 | 포지션/사업 위치 | 최근 실적·수치 | 확인할 핵심 변수`).
   - 실제 금액으로 계산한 예시 1개, 앞 30%만 이슈·뒤 70%는 기준·계산법·활용법.
   - `> 이런 경우엔 얘기가 달라집니다` 리스크·반전 변수 2~3가지 블록.
   - 맨 아래 `> 자주 묻는 질문` 아래 `Q.` / `A.` 2~3개 (네이버 AI 브리핑 인용·롱테일 유입용).
   - 홈판 체크리스트에 `상단 비교표`·`하단 Q&A` 항목을 추가하고, `리스크 변수 블록`은 배지로 알려줍니다.
   - 1초 복붙(md→HTML)이 마크다운 표를 네이버 스마트에디터 표로 바꿔 줍니다. (v1.0.12)
22) 종목별 개별 풀이 복원 (v1.0.13) : 테마·종목 글에서 원고가 밸류체인 표 하나로 종목 설명을
   뭉뚱그리고 끝나던 문제를 고쳤습니다. 표는 3초 요약 지도일 뿐이고, 표 바로 뒤 본문에서 전달받은
   종목을 하나씩 소제목으로 떼어내 사업 위치·시총/거래대금·차트 흐름·모멘텀을 개별로 풀어 씁니다.
   - 글 설계도(테마·종목 글)의 3번 칸이 `종목별 개별 풀이` 로 바뀌고, Gemini 설계도가 이 칸을 빼면
     표 바로 뒤에 되살립니다. 설계도 프롬프트에도 이 칸을 반드시 넣으라고 명시했습니다.
   - 종목이 여러 개인 글(예: 5종목 이상)은 글자 수 상한을 3,200~4,800자까지 늘렸습니다.
     글자 수를 맞추려고 종목 설명을 빼지 못하게 했습니다.
23) 전 종목 누락 방지 (v1.0.14) : 20종목을 넣어도 AI가 표·본문에 5~6개만 추려 쓰던 문제를
   세 겹으로 막았습니다.
   - 분량·토큰: 종목 수에 따라 목표 글자 수를 자동으로 늘립니다(2~9종목 3,200~4,800자,
     10~14종목 4,500~7,500자, 15종목 이상 4,500~9,500자). 10종목 이상이면 Gemini 출력 한도도
     16384 → 32768 토큰으로 올려 JSON 이 잘리지 않게 합니다.
   - 프롬프트: `stock_prompt_block()`·설계도 프롬프트·원고 프롬프트에 "전달된 종목은 총 N개
     (목록)"를 적고, N개 전부를 상단 비교표에 행으로 넣고 표 아래 본문에서도 N개 전부 하나씩
     소제목(`> 종목명`)으로 개별 풀이하라고 강제합니다. 종목이 많으면 2~3줄 핵심 위주로 씁니다.
   - 사후 검증·자동 보완: 원고가 나오면 표·본문 각각에 모든 종목이 들어갔는지 검사하고,
     빠진 종목이 있으면 그 종목만 1회 추가 생성해 기존 표 행과 본문 소제목 자리에 자연스럽게
     합쳐 넣습니다. 결과 화면에는 `종목 반영: 20 / 20개` 로 표시됩니다.
24) 이슈 뉴스 팩트 검색 (v1.0.15) : '내 생각 · 꼭 들어갈 내용' 에 적은 이슈를 원고 생성 **전에**
   실제로 검색합니다. 사용자가 "텍사스주에 800억인가 그거" 처럼 불확실하게 적은 수치를 그대로
   사실처럼 배껴 쓰던 문제를 고쳤습니다.
   - 검색어 추출: 메모에서 지시문·조사를 걷어내고 핵심 이슈 1~3개를 뽑습니다(Gemini 가 있으면
     더 다듬고, 실패하면 규칙 기반으로 동작). "텍사스" 처럼 지역만 남으면 "텍사스 데이터센터" 로
     짝을 만들어 검색합니다.
   - 실제 검색: 네이버 뉴스 검색 API + 구글 뉴스 RSS(키 불필요)에서 기사 제목·발행일·요약을 모아
     프롬프트 맨 앞 `[실제 뉴스 팩트]` 블록으로 넣습니다. 기사에 없는 수치는 쓰지 말고, 사용자가
     '?'·'인가'·'쯤'으로 적은 숫자는 기사에서 확인된 때만 쓰라고 강제합니다. 기사를 못 찾으면
     숫자를 지어내지 않고 확인 불가로 처리합니다.
   - Google Search Grounding(`tools: google_search`)도 시도하고, 모델이 거부하면 자동으로
     일반 호출로 돌아갑니다(그 모델은 기억해 두고 다음부터 바로 일반 호출).
25) 반복 클리셰·문장 복사 금지 (v1.0.15) : 모든 글 도입이 "실측해서 공개하겠습니다" 로 시작하고
   과거 글 문장이 그대로 다시 들어가던 문제를 고쳤습니다.
   - `STUDIO_RULES` 에서 반전·예고 연출 지시를 빼고, "실측해서 공개하겠습니다"·"모두
     공개하겠습니다"·"오늘 전부 공개하겠습니다"·"끝까지 읽어보시면"·"하지만 많은 투자자가 ~
     손실을 봅니다"·"단순 뉴스만 보고 놓치는" 을 금지 문형으로 명시했습니다.
   - 내가 쓴 글 샘플은 `[문체 참고 전용 — 문장 복사 엄금]` 블록으로 감싸 "과거 글의 문장·숫자·
     도입부 표현을 그대로 옮기지 말고 말투·문장 길이·줄바꿈 리듬만 닮게 쓰라"고 못박았습니다.
   - 원고가 나오면 체크리스트가 `AI 클리셰 문형`·`과거 글 문장 복사`·`불확실 수치 차단` 을
     자동으로 검사합니다.
26) 자동 사후 다듬기 (v1.0.16) : 체크리스트가 ! 로 잡아만 주고 고쳐 주지 않던 문제를 고쳤습니다.
   - 원고 생성 직후(`POST /api/generate`) 체크리스트를 다시 보고, `AI 클리셰 문형`·`AI 교과서 어미`·
     `과거 글 문장 복사`·`불확실 수치 차단` 중 하나라도 걸리면 Gemini 를 1회 불러 걸린 문장만 교정합니다
     (`auto_polish_draft`). 표·종목 개수·소제목·전체 구조·실측 시총/거래대금·고정 엔딩·면책은
     건드리지 않으며, 다듬은 원고가 표·종목·분량을 흔들면 원고를 되돌립니다.
   - 이미 화면에 띄운 글도 `[✨ 걸린 항목 자동 다듬기]` 버튼(`POST /api/polish`)으로 한 번에 고칩니다.
   - 메모에 `?`·`~인가`로 적은 숫자(예: `800억`)는 프롬프트에 넣을 때
     `(미검증 수치—실제 기사에 없으면 절대 쓰지 말 것)` 를 붙여 1차 생성부터 유입을 줄입니다.
   - 프롬프트 최상단에 `[근거 없는 팩트·숫자 생성 절대 금지]` 원칙을 고정했습니다. 본문의 모든
     뉴스·계약·납품·규모·주가·시총·거래대금은 `[실제 뉴스 팩트]`·`[종목 수치]` 에 있는 값만 쓰고,
     없는 내용은 추측하지 않습니다. 교정 프롬프트에도 같은 원칙과 "근거 없는 수치는 삭제·기사 팩트로 대체"를 넣었습니다.
27) 다듬기 오탐·503 재시도·번호 소제목 (v1.0.17) : v1.0.16 을 쓰면서 사진 3장과 함께 제보받은 세 가지를 고쳤습니다.
   - 고정 엔딩(`> 시장은 흔들려도, 기준은 흔들리지 맙시다`)·마무리 문장("반드시 아래 글을 읽고 또 읽고
     외우세요")·면책 문구처럼 규칙상 모든 글에 고정으로 들어가는 문장은 `과거 글 문장 복사` 검사 대상에서 제외했습니다.
     이 문장을 두고 다듬기가 "AI가 고칠 문장을 돌려주지 않았습니다"로 끝나던 문제가 사라집니다.
     표·소제목·사진 자리 줄에만 보이는 문장도 같은 이유로 뺍니다(다듬기는 그 줄을 고치지 않습니다).
   - Gemini 가 HTTP 503(모델 과부하)을 돌려주면 1.5초 → 3초 쉬었다 다시 보내고, 그래도 안 되면
     예비 모델(`gemini-3.6-flash` 등)로 1회 더 시도합니다(`gemini_fallback_model`).
     v1.0.21) 429(할당량 초과)는 재시도하지 않고 바로 '한도 초과' 안내로 끝냅니다.
     다듬기 응답은 `edits`·`changes`·{"원문": "고친 문장"} 모양으로 와도 받고, old/new 의 따옴표·
     띄어쓰기·말줄임표가 조금 달라도 원고에서 찾아 적용합니다.
   - 네이버 `[1초 복붙]` 에서 종목 번호가 전부 `1.` 로 나오던 문제: 본문 중간에 문단·이미지 자리로 끊긴
     한 줄짜리 번호 줄(종목 소제목)은 `<ol>` 대신 숫자를 그대로 살린 굵은 문단
     (`<p><strong>15. NHN(181710)</strong></p>`)으로 바꿉니다. `<ol>` 은 1부터 이어지는 진짜 목록에만
     씁니다 — 네이버 스마트에디터는 `<ol>` 을 만나면 안에 있던 번호를 버리고 1부터 다시 매깁니다.
   - 원고·설계도 프롬프트에도 "번호 소제목을 쓸 때는 `1.`, `2.`, `3.` … 차례로 올려 쓴다"를 넣었습니다.
28) 종목 차트 · 재무제표 이미지 (v1.0.18) : ③번 종목을 누르거나 종목명·코드를 검색하면
   - 왼쪽에 **최근 1년(약 260거래일) 실제 일봉 캔들**(네이버 금융 fchart) + 20일 이동평균선 +
     거래량 + 수평선 그리기/지우기 + 1년 최고가 대비 현황을 그리고,
   - 오른쪽에 **13개 핵심 재무제표**(매출액·영업이익·당기순이익·자본금·유보율·부채비율·ROE·
     PER·PBR·ROE/PER·배당DPS·배당수익률·배당성향)를 연간 4열 + 분기 4열로 보여줍니다
     (네이버 금융 기업실적분석 표 + 컨센서스(E) 열).
   - 차트·재무표 각각 위에 **[📋 이미지 복사]** 를 두어, 누르면 종목명·코드·기준일이 들어간
     고해상도 PNG 가 클립보드에 바로 들어갑니다. 네이버 에디터에서 `Ctrl+V` 만 하면 됩니다
     (외부 CDN 없이 브라우저 `<canvas>` 로 그리고, 막히면 PNG 저장으로 폴백).
   - 본문의 `[재무제표 이미지 자리]` 도 `[사진/차트 자리]` 와 같이 파란 자리 박스로 바꿉니다.
29) 글 모드 분리 · 하단 3대 링크 · 데이터 영구 보존 (v1.0.19) : 테마 글과 일반 칼럼이 같은 양식으로
   섞이던 문제와, 새 zip 을 받을 때마다 .env·data/config.json 을 손으로 복사하던 문제를 고쳤습니다.
   - ④번 맨 위에 `[🔥 테마·관련주 글]`(기본) / `[📝 일반 경제·투자 글]` 토글을 두고, 모드에 따라
     프롬프트·추천 구조·체크리스트를 완전히 나눕니다.
     · 테마 모드: 도입 3줄 → 밸류체인 표 → 전 종목 번호 소제목(`1.` `2.` …) 개별 풀이 + `[차트 위치]`·
       `[재무제표 이미지 자리]` → 리스크 → 전업투자자 기준 → 마무리·고정 엔딩 → 📌 하단 3대 칼럼 박스.
     · 일반 모드: 밸류체인 표·종목 개별 분석 강제 없이 서술형 문단 + `>` 인용구 소제목 + 차트/자료 1~2곳.
   - 하단 3대 칼럼 박스는 `config.json` 의 `pinned_links` 에서 제목·문구·URL 을 바꿀 수 있고,
     [API 설정]에서 편집합니다. `[1초 복붙]` 에서는 카드형 표 박스로 들어갑니다.
30) 하단 3대 칼럼 박스를 1칸 표로 · 테마 글 오늘 밤 두 편 양식 · Gemini 예비 모델 (v1.0.20)
   - 네이버 스마트에디터 ONE 은 일반 `<div>`·`<blockquote>` 의 배경·테두리 CSS 를 붙여넣을 때
     깎아 버리지만, `<table>` 의 `border`·`background-color`·`padding` 은 그대로 남깁니다.
     그래서 📌 하단 3대 칼럼 박스를 **1행 1열 표(1칸 표)** 로 바꿨습니다. 연한 파란 배경
     (`#f4f8ff`)·파란 테두리(`1.5px solid #2b6cb0`)가 유지되고, 항목마다 지저분한 raw URL 대신
     `1. 제목` + 짧은 설명 + `보러가기 →` 링크로 들어갑니다. (내부 저장은 지금처럼 마크다운 인용구)
   - 🔥 테마·관련주 글 프롬프트를 2026-12-02 밤에 올린 전력기기·핵융합 두 편에 맞췄습니다.
     ① 도입은 뉴스 핵심 3~4줄로 바로(반전·예고 도입 금지), ② 종목마다
     `1. 종목명(코드) — 한 줄 설명` → `[차트 위치]` → `시가총액 OOO억, 거래대금 OOO억` →
     사업 2~3줄 + 실전 코멘트 → `[재무제표 위치]` → 재무 한 줄 평 순서를 고정합니다.
   - Gemini 예비 모델에서 이미 내려간 `gemini-2.5-flash-lite`(HTTP 404)를 빼고
     `gemini-3.5-flash-lite` → `gemini-2.5-flash` → `gemini-2.0-flash` 순으로 바꿨습니다.
   - `~/.trader315`(Windows: `C:\\Users\\{사용자}\\.trader315`)에 config·.env·styles·usage 를 자동
     미러링합니다. 새 버전 폴더가 비어 있으면 기동할 때 자동 복원하고 상단 배너로 알리며,
     `~/.trader315` 가 없으면 옆의 이전 `Trader315_BlogStudio_v*` 폴더에서 찾아옵니다.
31) 글 1편 = Gemini 1회 호출 · 이슈 뉴스 최신순 (v1.0.21)
   - 원고 생성 1편에 Gemini 를 딱 1번 부릅니다.
     ① '내 생각' 이슈 뉴스 검색어는 Gemini 없이 로컬 정제 규칙으로만 뽑습니다. (지시어·시간표현·
        '늘린다는' 같은 서술어를 걷어내고 `지역화폐 7조원` 처럼 핵심어+숫자만 남깁니다)
     ② Google Search Grounding 은 기본 꺼짐입니다. 스튜디오가 네이버·구글 뉴스를 직접 조회하므로
        필요 없고, 무료 티어에서 Grounding 미지원 모델이 HTTP 429 를 내던 주원인이었습니다.
     ③ 생성 직후 자동 다듬기(auto_polish_draft)와 빠진 종목 자동 보완(supplement_missing_stocks)
        2차 호출을 자동으로 하지 않습니다. 다듬기는 화면의 [✨ 걸린 항목 자동 다듬기]를 누를 때만
        1회 돕니다. 프롬프트의 [전 종목 필수] 지시는 그대로라 1차 생성에서 전 종목을 씁니다.
   - HTTP 429 는 일시 과부하(503)가 아니므로 같은 모델을 다시 부르지 않습니다(1.5·3초 재시도 없음).
     v1.0.24) 다만 아직 안 쓴 예비 모델로는 1회씩 넘어갑니다 — 아래 34번.
     예비 모델은 `gemini-3.6-flash` → `gemini-3.8-flash` → `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` 순입니다.
   - 이슈 뉴스 최신순: 네이버 뉴스는 `sort=date`, 구글 뉴스 RSS 는 `when:14d`, 1년 넘은 기사는 제외.
     결과가 0건이면 `지역화폐 7조원` → `지역화폐` 처럼 앞 핵심 명사로 1회 완화해 다시 찾습니다.
32) 차트·재무제표 이미지 글자 확대 (v1.0.22) : 네이버 블로그 모바일에서 복사 이미지의
   표·수치가 읽히지 않던 문제를 고쳤습니다. 1600px PNG 가 모바일 본문에서 1/4 로 줄어 표 17px
   글자가 4px 수준으로 뭉개지던 것을, 재무표 항목·수치 25px(행 높이 54→66px, 항목 열 220→264px),
   차트 종목명 52px·눈금/범례 24px·종가 48px 로 키우고 여백과 캔버스 높이(차트 1000→1100px)를
   다시 잡았습니다. 칸 폭을 재서 긴 값은 글자를 1px 씩 줄여 그리므로 `3,008,709`·`1,234.56배`도
   칸을 넘지 않습니다. 화면 미리보기의 글자 크기는 그대로입니다.
33) 깃허브 자동 업데이트 (v1.0.23) : 실행 배치(`start_blog_studio.bat` /
   `Trader315_블로그_스튜디오.bat`)가 스튜디오를 켜기 전에 `auto_update.py` 를 먼저 돌립니다.
   깃허브 공개 저장소 `ninty315/trader315-blog-studio` 의 `VERSION` 을 4초 안에 조회해
   새 버전이 있으면 `main.zip` 을 받아 **코드 파일만** 덮어씁니다(blog_studio.py·auto_update.py·
   VERSION·web/·tests/·README·.env.example·실행 bat). `.env`·`data/`·`~/.trader315` 는
   절대 건드리지 않고, 네트워크가 막히면 경고 한 줄만 남기고 지금 버전 그대로 실행됩니다.
   손으로 확인만 하려면 `python auto_update.py --check`.
34) 429 시 다른 모델 자동 전환 (v1.0.24) : 원고를 쓸 때 주 모델(`gemini-2.5-flash` 등)이
   HTTP 429(할당량 초과)로 막혀도 글쓰기가 멈추지 않습니다.
   - 429 는 같은 모델을 다시 부르지 않습니다(1.5초·3초 재시도 없음 — 무료 쿼터만 더 탐).
   - 대신 `GEMINI_FALLBACK_MODELS`(`gemini-3.6-flash` → `gemini-3.8-flash` → `gemini-3.5-flash-lite`
     → `gemini-3.1-flash-lite`)에서 아직 안 쓴 모델로 즉시 1회씩만 넘어갑니다. [API 설정]의
     `fallback_models` 로 순서를 바꿀 수 있습니다.
   - 성공한 모델은 응답 메타(`model_used`·`model_requested`·`model_switched`)에 남고,
     전환할 때마다 검은 창에 `[Gemini] ... 429 → ... 로 전환` 한 줄이 찍힙니다.
   - 모든 후보가 429 면 안내 문구 뒤에 구글 원문 사유(quotaMetric·quotaId·quotaValue·limit)와
     한도 종류(분당 RPM / 일일 RPD / 프로젝트 할당량 0)를 붙여, 키 발급으로 풀리는 문제인지
     오늘은 기다려야 하는 문제인지 바로 알 수 있습니다.
35) 실행 bat 을 ASCII + CRLF 로 고침 (v1.0.25) : `start_blog_studio.bat` ·
   `Trader315_블로그_스튜디오.bat` 이 UTF-8 한글 주석 + LF 줄바꿈으로 저장돼 있어 Windows
   `cmd.exe` 더블클릭에서 "내부 또는 외부 명령, 실행할 수 있는 프로그램, 또는 배치 파일이 아닙니다"
   로 멈췄습니다. 두 파일을 **순수 ASCII 영문 + CRLF(\r\n)** 로 다시 썼습니다. 하는 일은 그대로이고
   (`py` 런처 분기 · Microsoft Store 스텁 제외 검사 · `auto_update.py` → `blog_studio.py` 순서),
   `.gitattributes` 의 `*.bat -text` 로 git 이 줄바꿈을 바꾸지 못하게 막았습니다.
36) Groq 무료 API 연동 (v1.0.26) : Gemini 무료 한도(429)가 막혀도 글쓰기가 멈추지 않도록
   두 번째 AI 엔진으로 **Groq**(https://api.groq.com/openai/v1/chat/completions)을 붙였습니다.
   무료 플랜은 카드 등록 없이 구글 로그인만 하면 키가 나옵니다(console.groq.com/keys).
   - 표준 라이브러리 `urllib.request` 만 씁니다. `call_groq()` 가 OpenAI 호환 요청을 보내고,
     `call_ai()` 가 [API 설정]의 AI 엔진(자동/Gemini/Groq)에 따라 부를 곳을 고릅니다.
     원고 생성·제목·구조 추천·종목 자동 찾기·말투 DNA·자동 다듬기가 모두 이 라우터를 탑니다.
   - 무료 티어는 분당 8,000토큰·하루 200,000토큰이라 max_tokens 를 8,192 로 두고,
     413(요청이 큼)이 오면 4,096 → 2,048 → 1,024 로 낮춰 다시 보냅니다.
   - 429·413·일시 오류면 같은 모델을 다시 부르지 않고 예비 모델로 1회씩 넘어갑니다.
     무료 채팅 모델이 바뀌어(2026-08-16 llama-3.3-70b-versatile·llama-3.1-8b-instant 종료)
     기본은 `openai/gpt-oss-120b`, 예비는 `openai/gpt-oss-20b`·`qwen/qwen3.8-27b` 입니다.
     설정에 예전 이름이 남아 있으면 새 모델로 바꿔 부릅니다.
   - `.env`·`~/.trader315` 백업에 `AI_PROVIDER`·`GROQ_API_KEY`·`GROQ_MODEL` 이 함께 들어갑니다.
37) 빈 폴더가 ~/.trader315 의 키를 지우던 문제 수정 (v1.0.27) : 빈 폴더에서 처음 켜면 자동 링크
   동기화가 `data/config.json` 의 links 만 채우는데, 그것만으로 '설정 있음'으로 판단해
   `mirror_to_global()` 이 ~/.trader315 의 config.json·.env 를 빈 값으로 덮어썼습니다.
   - 이제 '설정 있음'은 **API 키(SECRET_FIELDS)·말투 DNA·.env 의 키 값**만 보고 판단합니다.
     (`config_has_secrets_or_style()` · `env_has_secrets()` · `settings_have_keys()`)
   - 이 폴더에 키가 없고 ~/.trader315 에 키가 있으면 덮어쓰지 않고 **복원**합니다.
   - `mirror_to_global()`·`sync_env_file()`·`migrate_grounding_setting()` 는 기존 ~/.trader315 의
     키·말투를 빈 값으로 지우지 않습니다 (`_copy_config_safely()` · `_copy_env_safely()`).
38) 모드별 제목 규칙·독자 궁금증 3단 구조·발행 전 로컬 점검 (v1.0.28) : @nal._.aram 블로그 방식에서
   가져온 세 가지를 원고 1회 호출(AI 추가 호출 0회) 안에서 처리합니다.
   - **모드별 제목 규칙**: 📝 일반 글은 25자 안팎·메인 키워드를 첫 20자 안에 둔 담백한 사실형,
     🔥 테마주 글은 메인 키워드를 앞에 두고 숫자·통념 반전·손실 회피 훅을 붙인 홈판형(25~30자).
   - **독자 궁금증 3단 구조**: 본문이 ① 왜 중요한가+핵심 답 → ② 구체 근거·종목·사례 →
     ③ 실전 판단 기준 순서로 답하고, 소제목마다 새 정보만 더하며 진행 예고·목차로 칸을 채우지 않는다.
   - **발행 전 로컬 점검**: 파이썬만으로 제목 30자 초과·메인 키워드 뒤배치(첫 20자),
     같은 어미 3문장 연속, 180자 넘는 모바일 긴 문단을 잡아 화면에 `통과`/`고칠 것`으로 보여줍니다.
     `/api/generate` 응답의 `prepublish` 와 `POST /api/prepublish`(AI·네트워크 0회)가 같은 함수를 씁니다.
39) 키워드 주제 필터·추천 1개·상위 1~3위 본문 해부 (v1.0.29) : 원고 1회 호출(AI 추가 호출 0회),
   네이버 검색 API 추가 호출 0회 그대로입니다.
   - **주제 필터**: '지역화폐 관련주'·'전력설비'처럼 주제어가 있는 검색에서 '관련주'라는 일반어 때문에
     '로봇 관련주'·'수능' 같은 무관 키워드가 표 맨 위에 섞이던 문제를 고쳤습니다. 일반 꼬리말
     (관련주·테마주·대장주·수혜주·주가·전망…)을 뺀 **주제어가 들어 있지 않은 키워드는 숨기고**,
     남는 게 하나도 없을 때만 기존처럼 연관어로 표를 채웁니다(`keyword_topic_words`).
   - **추천 키워드 1개**: 표를 다 읽지 않아도 되도록 검색량·경쟁·문서수를 점수로 매겨
     `recommended_keyword` 하나와 한 줄 이유를 골라 맨 위에 크게 보여줍니다(`recommend_keyword`).
     검색량 표는 기본으로 접어 두고 [자세한 검색량 표 보기]로 폅니다.
   - **상위 1~3위 본문 해부**: 본문을 글마다 1,200자 → 7,000자까지 읽되(HTTP 3회 그대로),
     파이썬만으로 글자 수·소제목 흐름·표/Q&A/수치 유무·1~3위 공통점·빠진 점을 뽑습니다
     (`analyze_top_post_text`·`build_competitor_analysis`). 프롬프트에는 원문 2,100자 덤프 대신
     이 요약(수백 자)과 "뻔한 설명은 줄이고 빠진 실전 수치·기준·독자 질문을 채워라" 지시만 넣어
     Groq 입력 토큰을 줄였습니다. 같은 요약 2~3줄을 1단계 화면에도 보여줍니다.
   - 예시 문구에 박혀 있던 '로봇·로보티즈·휴림로봇'을 [주제]·[종목명] 자리 표시자로 바꿔,
     작은 모델이 무관한 글에 '로봇'을 흘리지 않게 했습니다.
40) 추천 키워드가 2글자 조각을 고르던 문제 (v1.0.30) : '워런버핏 별세' 를 분석하면 '워런' 이 추천되던
   것을 고쳤습니다. AI·네트워크 추가 호출 0회(파이썬 계산만 바뀜).
   - 원 키워드·주제어가 3글자 이상인데 후보가 1~2글자면 조각으로 보고 후보에서 뺍니다
     (`_keyword_is_fragment`). 주제어 한 낱말보다 짧은 한 낱말('워런' ⊂ '워런버핏')도 뺍니다.
   - 입력한 키워드와 같거나 주제어만 붙인 말은 세부 키워드로 고르지 않고, 그런 행밖에 없으면
     조각 대신 **입력한 키워드를 그대로** 돌려줍니다(fallback).
   - 두 낱말 이상이거나 입력한 키워드보다 긴 롱테일만 후보로 남기고, 점수가 같으면 긴 쪽을 고릅니다.
41) Groq 8,000토큰 안전 압축 (v1.0.31) : Groq 무료 티어는 `프롬프트 + max_tokens 예약분` 을
   한꺼번에 8,000토큰으로 계산하고, 넘으면 413/429 로 **즉시** 거절합니다.
   스타일 3개(각 6,000자)·종목 8개·뉴스 5건이면 프롬프트만 약 2만 토큰이라 무조건 실패했습니다.
   - Groq 로 부를 때만 `build_compact_generation_prompt()` 가 **압축본**(8,600자 ≈ 5,500토큰)을 만든다.
     문체 샘플 1~2개(각 450~900자)·뉴스 설명 40~90자·상위 글 요약은 필요할 때만.
   - 메모(내 생각)·키워드·종목 수치·말투 DNA·고정 엔딩·3대 칼럼 박스·출력 JSON 규칙은 그대로 넣는다.
   - 출력은 **제목·태그·썸네일 먼저, 본문 맨 마지막** 순서로 받아 잘려도 핵심이 살아남는다.
   - `call_groq()` 는 남는 토큰만큼만 `max_tokens` 를 예약하고(8,000 − 프롬프트 − 300),
     그래도 넘치면 `fit_prompt_to_budget()` 이 머리·꼬리만 남긴다. Gemini API 는 전체 프롬프트 그대로.
42) 📋 Gemini용 프롬프트 복사 (v1.0.31) : `POST /api/copy-prompt` 가 **AI 호출 0회**로
   `/api/generate` 와 같은 재료(`prepare_generation_context`)·같은 함수(`build_generation_prompt`)로
   **전체 프롬프트**를 만들어 돌려줍니다. 끝에 `[붙여넣기 안내]`(JSON 하나로만 답하기)를 붙입니다.
   화면은 [AI 원고 생성] 아래 **[📋 Gemini용 프롬프트 복사]** 로 클립보드에 넣고,
   Gemini 웹(@trader315-blog-writer)의 답(JSON 또는 ```json 코드블록)을 **본문 칸에 붙여넣으면**
   제목·본문·태그·썸네일로 자동으로 나뉘어 들어갑니다.
43) 억지 대장주 조합 차단 (v1.0.32) : '워런버핏 별세' 를 분석하면 검색광고에 '워런버핏별세대장주'·
   '워런버핏별세테마주' 를 **그대로 보내고**, 검색광고가 그 말을 다시 돌려주니 검색량 0~수십짜리
   조합이 표·추천 키워드·발행 전 점검 제목까지 올라왔습니다.
   - `keyword_hint_groups()` 는 이제 '관련주·주가·대장주·수혜주·테마주' 를 **절대 붙이지 않습니다**.
     보내는 것은 (1) 사용자가 입력한 말 + 핵심어 + 네이버 자동완성 일반어, (2) 자동완성 중
     주식 맥락어뿐입니다. 주식 꼬리말은 사용자가 직접 붙입니다.
   - `keyword_stock_suffix_noise()` : 별세·명언·뜻·공제·세법·연금·법령·금리·환율 같은
     인물·세금·법령·거시 주제에서는 '…대장주/관련주' 를 뜻 없는 꼬리말로 보고 표에서 숨깁니다.
   - `keyword_synthetic_hint()` : 입력한 말에 꼬리말을 붙여 만든 조합(검색량 100 미만,
     자동완성에 없던 말)은 표에 '억지 조합' 으로 숨기고 `recommend_keyword()` 는 절대 고르지 않습니다.
   - `/api/keywords` 는 화면이 보내는 글 모드(`mode`)를 함께 받아 응답에 돌려줍니다(AI 호출 0회).
"""

from __future__ import annotations

import base64
import copy
import email.utils
import hashlib
import hmac
import html as html_lib
import json
import mimetypes
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_NAME = "Trader315 Blog Studio"
VERSION = "1.0.34"
DEFAULT_PORT = 8766
KST = timezone(timedelta(hours=9))
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
DATA_DIR = BASE_DIR / "data"
STYLES_DIR = DATA_DIR / "styles"
PHOTO_DIR = DATA_DIR / "photos"
CONFIG_PATH = DATA_DIR / "config.json"
USAGE_PATH = DATA_DIR / "usage.json"
LINKS_SYNC_PATH = DATA_DIR / "links_sync.json"
HOT_ISSUE_PATH = DATA_DIR / "hot_issues.json"
MACRO_NEWS_PATH = DATA_DIR / "macro_news.json"
ENV_PATH = BASE_DIR / ".env"

# v1.0.19) PC 고정 사용자 데이터 폴더. 새 버전 zip 을 풀어도 여기의 설정·API 키·스타일을
#  자동으로 다시 불러오므로, 매번 .env·data/config.json 을 손으로 복사할 필요가 없다.
#  Windows: C:\Users\{사용자}\.trader315   ·   mac/linux: ~/.trader315
GLOBAL_DATA_DIR = Path.home() / ".trader315"
GLOBAL_STYLES_SUBDIR = "styles"
GLOBAL_CONFIG_NAME = "config.json"
GLOBAL_ENV_NAME = ".env"
GLOBAL_USAGE_NAME = "usage.json"
# 테스트가 실제 홈 폴더를 건드리지 않도록 끌 수 있는 스위치
_GLOBAL_SYNC_ENABLED = True
_MIGRATION_REPORT = {
    "checked": False,
    "used": False,
    "restored": [],
    "backed_up": [],
    "source": "",
    "global_dir": "",
    "message": "",
}

_LOCK = threading.RLock()

# ---------------------------------------------------------------------------
# 기본값
# ---------------------------------------------------------------------------

DEFAULT_LINKS = [
    {
        "title": "강한 종목 고르는 4가지 기준 (3호)",
        "url": "https://blog.naver.com/trader315/224488296633",
    },
    {
        "title": "재무 1초 확인 — 종목명 앞 코·거·신·증 읽기",
        "url": "https://blog.naver.com/trader315/224488194974",
    },
    {
        "title": "증거금률 40% & 반대매매 유예, 자동 아닙니다",
        "url": "https://blog.naver.com/trader315/224488249819",
    },
]

# v1.0.19) 글 모드 — ④번 AI 원고 생성이 완전히 다른 양식으로 동작한다.
#  theme   : 테마·관련주 글 (기본) — 밸류체인 표 + 전 종목 개별 풀이 + 하단 3대 칼럼 박스
#  general : 일반 경제·투자 글 — 표·종목 강제 없이 서술형 칼럼
ARTICLE_MODE_THEME = "theme"
ARTICLE_MODE_GENERAL = "general"
ARTICLE_MODES = (ARTICLE_MODE_THEME, ARTICLE_MODE_GENERAL)
ARTICLE_MODE_LABELS = {
    ARTICLE_MODE_THEME: "🔥 테마·관련주 글",
    ARTICLE_MODE_GENERAL: "📝 일반 경제·투자 글",
}
ARTICLE_MODE_ALIASES = {
    "theme": ARTICLE_MODE_THEME,
    "stock": ARTICLE_MODE_THEME,
    "stocks": ARTICLE_MODE_THEME,
    "related": ARTICLE_MODE_THEME,
    "테마": ARTICLE_MODE_THEME,
    "관련주": ARTICLE_MODE_THEME,
    "general": ARTICLE_MODE_GENERAL,
    "column": ARTICLE_MODE_GENERAL,
    "economy": ARTICLE_MODE_GENERAL,
    "normal": ARTICLE_MODE_GENERAL,
    "일반": ARTICLE_MODE_GENERAL,
    "칼럼": ARTICLE_MODE_GENERAL,
}


# v1.0.19) 테마 글 맨 아래 고정 삽입하는 '필수 기준 3대 칼럼' 박스 기본값.
#  [API 설정]에서 제목·문구·URL 을 바꾸면 data/config.json 의 pinned_links 에 저장된다.
DEFAULT_PINNED_LINKS = {
    "enabled": 1,
    "title": "함께 읽으면 기준이 잡히는 글",
    "items": [
        {
            "title": "지지·저항선 잡는 법",
            "desc": "지지와 저항을 알면 차트가 편안해집니다",
            "url": "https://blog.naver.com/trader315/224488249819",
        },
        {
            "title": "강한 종목을 고르는 기준",
            "desc": "대장주와 주도주를 선별하는 4가지 원칙",
            "url": "https://blog.naver.com/trader315/224488296633",
        },
        {
            "title": "재무제표 1초 만에 보는 법",
            "desc": "종목명 앞 코·거·신·증과 핵심 팩트체크",
            "url": "https://blog.naver.com/trader315/224488194974",
        },
    ],
}

DEFAULT_CONFIG = {
    "blog": {"blog_id": "trader315", "url": "https://blog.naver.com/trader315"},
    # v1.0.26) AI 엔진 선택 — auto(Gemini 먼저, 429 면 Groq) / gemini / groq
    #          Groq 키만 넣고 Gemini 키가 비어 있으면 auto·gemini 로 두어도 Groq 으로 동작한다.
    "ai": {"provider": "auto"},
    "gemini": {
        "api_key": "",
        "model": "gemini-2.5-flash",
        "daily_limit": 250,
        "minute_limit": 10,
        # v1.0.21) Google Search Grounding — 0(기본)/1. 스튜디오가 뉴스를 직접 조회하므로 기본은 끈다.
        #          (무료 티어에서 Grounding 미지원 모델이 HTTP 429 를 내던 주원인)
        "grounding": 0,
    },
    # v1.0.26) Groq 무료 API — 카드 등록 없이 쓸 수 있는 두 번째 AI 엔진
    "groq": {
        "api_key": "",
        "model": "openai/gpt-oss-120b",
        "fallback_models": "",
    },
    "searchad": {"customer_id": "", "access_license": "", "secret_key": ""},
    "naver_open": {
        "naver_api_mode": "apihub",
        "client_id": "",
        "client_secret": "",
        "daily_limit": 25000,
    },
    "unsplash": {"access_key": "", "hourly_limit": 50},
    "pexels": {"api_key": "", "hourly_limit": 200},
    "links": DEFAULT_LINKS,
    "options": {"photo_source": "auto", "excerpt_chars": 1200},
    # v1.0.15) 내 말투 DNA — 직접 쓴 글에서 뽑은 문체 규칙(사용자가 직접 고칠 수 있다)
    "style": {"dna": "", "updated": "", "sources": 0},
    # v1.0.19) 테마 글 맨 아래 고정 3대 칼럼 박스 (제목·문구·URL 편집 가능)
    "pinned_links": DEFAULT_PINNED_LINKS,
}

# .env 키 이름 ↔ config 경로 (이 파일이 있으면 config.json 보다 우선)
ENV_MAP = [
    # v1.0.26) AI 엔진 선택과 Groq 무료 키 — .env·~/.trader315 백업에도 함께 들어간다
    ("ai", "provider", "AI_PROVIDER"),
    ("groq", "api_key", "GROQ_API_KEY"),
    ("groq", "model", "GROQ_MODEL"),
    ("groq", "fallback_models", "GROQ_FALLBACK_MODELS"),
    ("gemini", "api_key", "GEMINI_API_KEY"),
    ("gemini", "model", "GEMINI_MODEL"),
    ("gemini", "daily_limit", "GEMINI_DAILY_LIMIT"),
    ("gemini", "minute_limit", "GEMINI_MINUTE_LIMIT"),
    ("gemini", "grounding", "GEMINI_GROUNDING"),
    ("searchad", "customer_id", "NAVER_AD_CUSTOMER_ID"),
    ("searchad", "access_license", "NAVER_AD_ACCESS_LICENSE"),
    ("searchad", "secret_key", "NAVER_AD_SECRET_KEY"),
    ("naver_open", "naver_api_mode", "NAVER_API_MODE"),
    ("naver_open", "client_id", "NAVER_CLIENT_ID"),
    ("naver_open", "client_secret", "NAVER_CLIENT_SECRET"),
    ("naver_open", "daily_limit", "NAVER_OPEN_DAILY_LIMIT"),
    ("unsplash", "access_key", "UNSPLASH_ACCESS_KEY"),
    ("unsplash", "hourly_limit", "UNSPLASH_HOURLY_LIMIT"),
    ("pexels", "api_key", "PEXELS_API_KEY"),
    ("pexels", "hourly_limit", "PEXELS_HOURLY_LIMIT"),
    ("blog", "blog_id", "BLOG_ID"),
    ("blog", "url", "BLOG_URL"),
]

SECRET_FIELDS = [
    ("gemini", "api_key"),
    ("groq", "api_key"),
    ("searchad", "access_license"),
    ("searchad", "secret_key"),
    ("naver_open", "client_secret"),
    ("unsplash", "access_key"),
    ("pexels", "api_key"),
]

# v1.0.27) SECRET_FIELDS 가 .env 에서 쓰는 키 이름. '.env' 는 빈 키·기본값(GEMINI_MODEL,
#  BLOG_ID, 각종 한도)까지 전부 적어 두므로, '값이 있는 줄이 하나라도 있으면 설정 있음'으로
#  보면 새 폴더도 언제나 '설정 있음'이 되어 ~/.trader315 를 빈 값으로 덮어썼다.
SECRET_ENV_KEYS = tuple(
    env_key
    for section, field, env_key in ENV_MAP
    if (section, field) in set(SECRET_FIELDS)
)


def normalize_article_mode(value, default=ARTICLE_MODE_THEME):
    """'theme' / 'general' 로 정규화한다. 모르는 값이면 default.

    v1.0.19) default="" 로 부르면 '모드 미지정'(v1.0.18 방식 그대로)을 뜻한다.
    화면은 항상 mode 를 보내고, 예전 API 호출·테스트는 모드를 보내지 않아도 그대로 동작한다.
    """
    key = str(value or "").strip().lower()
    if not key:
        return default
    return ARTICLE_MODE_ALIASES.get(key, default)


def article_mode(value):
    """모드 값이 없으면 빈 문자열 — '예전 방식'과 구분하려고 쓴다."""
    return normalize_article_mode(value, default="")


def is_general_mode(mode):
    return article_mode(mode) == ARTICLE_MODE_GENERAL


def is_theme_mode(mode):
    return article_mode(mode) == ARTICLE_MODE_THEME

# ---------------------------------------------------------------------------
# 네이버 검색 API 발급 방식 (2026-07-31 이관)
#  - apihub : NAVER API HUB (console.ncloud.com > Application Services)
#             https://naverapihub.apigw.ntruss.com/search/v1/blog
#             헤더 X-NCP-APIGW-API-KEY-ID / X-NCP-APIGW-API-KEY
#  - legacy : 구 개발자센터(developers.naver.com) 키 (2027-06-30 까지 사용 가능)
#             https://openapi.naver.com/v1/search/blog.json
#             헤더 X-Naver-Client-Id / X-Naver-Client-Secret
# ---------------------------------------------------------------------------

NAVER_MODE_APIHUB = "apihub"
NAVER_MODE_LEGACY = "legacy"
NAVER_MODES = (NAVER_MODE_APIHUB, NAVER_MODE_LEGACY)
NAVER_APIHUB_BASE = "https://naverapihub.apigw.ntruss.com"
NAVER_APIHUB_BLOG_API = NAVER_APIHUB_BASE + "/search/v1/blog"
NAVER_LEGACY_BLOG_API = "https://openapi.naver.com/v1/search/blog.json"
NAVER_APIHUB_NEWS_API = NAVER_APIHUB_BASE + "/search/v1/news"
NAVER_LEGACY_NEWS_API = "https://openapi.naver.com/v1/search/news.json"
# 검색 API 한도: 하루 25,000건 · 한 달 775,000건 (일 최대 25,000건)
NAVER_APIHUB_MONTH_LIMIT = 775000
NAVER_API_MODE_LABELS = {
    NAVER_MODE_APIHUB: "NAVER API HUB",
    NAVER_MODE_LEGACY: "구 개발자센터",
}
NAVER_MODE_ALIASES = {
    "apihub": NAVER_MODE_APIHUB,
    "api-hub": NAVER_MODE_APIHUB,
    "api_hub": NAVER_MODE_APIHUB,
    "hub": NAVER_MODE_APIHUB,
    "ncloud": NAVER_MODE_APIHUB,
    "ncp": NAVER_MODE_APIHUB,
    "legacy": NAVER_MODE_LEGACY,
    "openapi": NAVER_MODE_LEGACY,
    "developer": NAVER_MODE_LEGACY,
    "developers": NAVER_MODE_LEGACY,
    "old": NAVER_MODE_LEGACY,
}


def normalize_naver_api_mode(value, default=NAVER_MODE_APIHUB):
    """'apihub' / 'legacy' 로 정규화한다. 모르는 값이면 default."""
    key = str(value or "").strip().lower()
    return NAVER_MODE_ALIASES.get(key, default)


def naver_api_mode(cfg=None):
    """현재 설정의 네이버 검색 API 발급 방식. 기본값은 신규 사용자용 NAVER API HUB."""
    cfg = cfg or get_config()
    return normalize_naver_api_mode((cfg.get("naver_open") or {}).get("naver_api_mode"))


def naver_search_endpoint(mode):
    if normalize_naver_api_mode(mode) == NAVER_MODE_APIHUB:
        return NAVER_APIHUB_BLOG_API
    return NAVER_LEGACY_BLOG_API


def naver_news_endpoint(mode):
    """블로그 검색과 같은 발급 방식(apihub/legacy)의 뉴스 검색 주소."""
    if normalize_naver_api_mode(mode) == NAVER_MODE_APIHUB:
        return NAVER_APIHUB_NEWS_API
    return NAVER_LEGACY_NEWS_API


def naver_search_headers(mode, nv):
    nv = nv or {}
    if normalize_naver_api_mode(mode) == NAVER_MODE_APIHUB:
        return {
            "X-NCP-APIGW-API-KEY-ID": str(nv.get("client_id") or ""),
            "X-NCP-APIGW-API-KEY": str(nv.get("client_secret") or ""),
        }
    return {
        "X-Naver-Client-Id": str(nv.get("client_id") or ""),
        "X-Naver-Client-Secret": str(nv.get("client_secret") or ""),
    }


def naver_key_hint(mode):
    if normalize_naver_api_mode(mode) == NAVER_MODE_APIHUB:
        return (
            "네이버 클라우드 플랫폼 콘솔(console.ncloud.com) > Services > Application Services > "
            "NAVER API HUB > Application 등록 > [인증 정보] 에서 Client ID · Client Secret"
        )
    return "developers.naver.com > 애플리케이션 등록 (사용 API: 검색) 에서 Client ID · Client Secret"


SAMPLE_STYLE_NAME = "00_근형님_기본_스타일가이드_4호기준.md"

SAMPLE_STYLE_TEXT = """# 근형님 글쓰기 스타일 가이드 (테마·관련주 글 기준)

> 이 파일은 대시보드가 처음 켜질 때 자동으로 들어가는 기본 스타일입니다.
> 근형님이 직접 쓴 글을 .txt/.md 로 올리면 그 글이 더 강하게 학습됩니다.
> ※ 예시의 [주제]·[종목명]은 자리 표시자입니다. 실제 글에는 그 글의 주제·종목을 넣습니다.

## 1. 전체 구조 (이 순서를 그대로 따른다)

1. **도입 훅 (3~4문장)**
   - 날짜 + 지수/업종의 실제 수치로 시작한다. (예: "2026년 O월 O일, 코스피는 장중 O,OOO.OO까지 밀리며…")
   - 바로 "그런데 같은 시간 [주제] 쪽은 색이 달랐습니다."로 반전을 만든다.
   - "오늘은 ~를 전부 실측해서 ~만 남겨봤습니다. 그리고 마지막에 제가 ~하는 법까지 모두 공개하겠습니다."로 예고하며 끝낸다.
2. **`>` 인용구 소제목** — 한 줄. (예: `> 오늘 시장, [주제] 쪽 색이 달랐습니다`)
   - ■ 기호 소제목은 쓰지 않는다. 인용구만 쓴다.
3. **항목별 설명** — 종목/대상마다 2~4문단. 마지막에 "시총 OOO, 거래대금 OOO." 두 숫자만 남긴다.
4. **"그 전에 잠깐!"** — 중간에 한 번 멈춰서 기준을 짚어준다. (독자가 숨 고르는 구간)
5. **핵심 공개** — "자 이제 대장주를 알아보기" 처럼 뒤에서 기준을 공개한다.
6. **`> 마무리하며`** — 리스크 한 줄 + "반드시 아래 글을 읽고 또 읽고 외우세요" + 내부 링크
7. **고정 엔딩** — `> 시장은 흔들려도, 기준은 흔들리지 맙시다`
8. **면책 한 줄** — "※ 본 글은 전업투자자 관점의 기준 정리 및 데이터 분석이며, 특정 종목 매수·매도 추천이 아닙니다. (데이터 기준: YYYY년 M월 D일)"

## 2. 숫자 규칙
- 숫자는 **시가총액 + 거래대금 두 개만** 쓴다.
- 현재가·등락률·52주 최고/최저·PER·PBR·목표가는 본문에 쓰지 않는다. (표에만 필요하면 표로)
- 차트는 숫자 대신 **사람 말**로 설명한다.
  - "7월 말 저점을 안 깨고 버티는 평화로운 차트"
  - "지수보다 아주아주 강한 모습", "하락이 있었나 싶을 정도로"
- 거래대금이 왜 중요한지 한 번은 말로 짚는다. ("주가는 속여도 거래대금은 못 속입니다")

## 3. 문체
- 기본은 ~합니다 체. 문단 중간에 ~죠 / ~네요 / ~어요 를 섞어 딱딱해지지 않게 한다.
- 한 문단 2~4줄. 문장은 짧게 끊는다.
- 말 걸기 표현을 2~3번 넣는다: "그 전에 잠깐!", "당연하죠?", "자 이제", "어쩔수 없습니다", "많이 오른 놈이 장땡"
- 이모지·특수문자·감탄부호 남발 금지. 느낌표는 한 글에 2개 이하.

## 4. 내부 링크
- 기존 글 링크를 **글 중간에 2~3회** 자연스럽게 넣는다. (맨 끝에만 몰아넣지 않는다)
- 링크는 URL 한 줄로 그대로 노출한다. (예: https://blog.naver.com/trader315/224488296633)
- 링크 앞에는 반드시 이유를 붙인다. ("재무가 좋은 녀석들을 1초만에 확인하는 방법은 아래 글에…")

## 5. 사진/차트
- 사진은 문단 사이에 3~10장. 각 사진 아래에 **한 줄 캡션**을 붙인다.
  - 예: "7월말 저점도 안깨고 평화로운 [종목명]", "이달부터 달라진 모습의 [종목명]"
- 차트 캡처는 근형님이 직접 HTS에서 찍는다. 원고에는 위치만 표시한다.
  - `[차트 위치: 코스피 일봉 — 7월 말 저점과 10월 계단식 하락]`
  - `[사진 위치: [주제] 핵심 부품 클로즈업]`

## 6. 금지
- 매수/매도 추천, 목표가, "지금 사라" 류의 단정 금지
- 확인되지 않은 수치·출처 없는 통계 금지 (없으면 빼는 게 낫다)
- "AI가 쓴 티" 나는 상투구 금지 ("결론적으로", "이처럼", "매우 중요합니다" 반복)
- 이 파일에 예시로 적힌 주제·종목을 다른 글에 옮겨 쓰지 않는다. 예시는 톤만 참고한다.

## 7. 참고 — 도입부 톤 기준

2026년 O월 O일, 코스피는 장중 O,OOO.OO까지 밀리며 2거래일 연속 매도 사이드카가 발동됐습니다.
직전 고점 O,OOO.OO에서 계산하면 -OO%, 지수가 반토막 난 거죠.

그런데 같은 시간 [주제] 쪽은 색이 달랐습니다. [종목A] +O.OO%, [종목B] +O.OO%, [종목C] +O.OO%로
지수와 반대로 움직였고, [종목D]는 상한가(+30%)까지 찍었네요.

오늘은 [주제] 테마에 묶인 종목 OO개를 전부 실측해서, 돈이 마르지 않는 O개만 남겨봤습니다.
그리고 마지막에 제가 진짜 대장주를 찾는 법까지 모두 공개하겠습니다.
"""

# ---------------------------------------------------------------------------
# 공용 유틸
# ---------------------------------------------------------------------------


class ApiError(Exception):
    """사용자에게 그대로 보여줄 수 있는 오류."""

    def __init__(self, message, status=400, hint="", raw=""):
        super().__init__(message)
        self.message = message
        self.status = status
        self.hint = hint
        # v1.0.24) 상대 서버가 보낸 원문 본문(예: 구글 429 의 quotaId·limit JSON).
        #           화면 문구에는 200자만 들어가므로, 사유를 자세히 보여줄 때 원문을 다시 읽는다.
        self.raw = raw


def now_kst():
    return datetime.now(KST)


def today_start_ts():
    n = now_kst()
    return n.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def deep_merge(base, override):
    """base 를 기준으로 override 를 깊게 병합한 새 dict 를 돌려준다."""
    if not isinstance(base, dict):
        return override
    out = {}
    for k, v in base.items():
        if k in (override or {}) and isinstance(v, dict) and isinstance(override[k], dict):
            out[k] = deep_merge(v, override[k])
        elif k in (override or {}):
            out[k] = copy.deepcopy(override[k])
        else:
            out[k] = copy.deepcopy(v)
    for k, v in (override or {}).items():
        if k not in out:
            out[k] = copy.deepcopy(v)
    return out


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return json.loads(json.dumps(default, ensure_ascii=False))


def save_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def ensure_dirs():
    for d in (DATA_DIR, STYLES_DIR, PHOTO_DIR, WEB_DIR):
        Path(d).mkdir(parents=True, exist_ok=True)
    sample = Path(STYLES_DIR) / SAMPLE_STYLE_NAME
    if not any(Path(STYLES_DIR).glob("*.md")) and not any(Path(STYLES_DIR).glob("*.txt")):
        with open(sample, "w", encoding="utf-8") as f:
            f.write(SAMPLE_STYLE_TEXT)


def decode_text_bytes(raw):
    """윈도우 메모장(cp949) 파일까지 받아주는 텍스트 디코더."""
    if isinstance(raw, str):
        return raw
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", "replace")


def normalize_newlines(text):
    return str(text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\u200b", "")


# ---------------------------------------------------------------------------
# 설정 — data/config.json + 루트 .env 동기화
# ---------------------------------------------------------------------------

ENV_HEADER = """# ============================================================
# Trader315 Blog Studio 설정 파일 (.env)
# - 앱이 켜질 때 이 파일의 값이 data/config.json 보다 우선 적용됩니다.
# - 집 PC ↔ 노트북 이동은 이 파일 하나만 복사하면 끝입니다.
# - API 키가 들어 있으니 남에게 보내거나 공개 저장소에 올리지 마세요.
# ============================================================
"""


def env_escape(value):
    """값을 .env 한 줄로 안전하게 쓴다."""
    s = "" if value is None else str(value)
    if s == "":
        return ""
    if re.search(r"[\s#\"'\\\n\r]", s):
        s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "")
        return '"%s"' % s
    return s


def parse_env(text):
    """KEY=VALUE 형식 .env 파서.

    - 빈 줄, # 주석, export 접두사 허용
    - "값" / '값' 따옴표 허용, 큰따옴표 안의 \\n \\" \\\\ 이스케이프 해제
    - 값 뒤의 인라인 주석(#) 제거 (공백 + # 인 경우만)
    """
    out = {}
    for raw in normalize_newlines(text).split("\n"):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.lower().startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            quote = value[0]
            value = value[1:-1]
            if quote == '"':
                value = (
                    value.replace("\\n", "\n")
                    .replace('\\"', '"')
                    .replace("\\\\", "\\")
                )
        else:
            idx = value.find(" #")
            if idx >= 0:
                value = value[:idx].rstrip()
            idx = value.find("\t#")
            if idx >= 0:
                value = value[:idx].rstrip()
        out[key.upper()] = value
    return out


def format_links_env(links):
    items = []
    for link in links or []:
        if not isinstance(link, dict):
            continue
        url = str(link.get("url") or "").strip()
        if not url:
            continue
        items.append("%s|%s" % (str(link.get("title") or "").strip(), url))
    return ";;".join(items)


def parse_links_env(value):
    links = []
    for chunk in str(value or "").split(";;"):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "|" in chunk:
            title, url = chunk.split("|", 1)
        else:
            title, url = "", chunk
        url = url.strip()
        if re.match(r"^https?://", url):
            links.append({"title": title.strip(), "url": url})
    return links


def build_env_text(cfg):
    """현재 설정 전체를 .env 텍스트로 만든다 (내보내기/동기화 공용)."""
    lines = [ENV_HEADER.rstrip("\n"), ""]
    for section, key, env_key in ENV_MAP:
        value = (cfg.get(section) or {}).get(key, "")
        lines.append("%s=%s" % (env_key, env_escape(value)))
    lines.append("")
    lines.append("# 내부 링크 후보: 제목|URL 을 ;; 로 구분")
    lines.append("INTERNAL_LINKS=%s" % env_escape(format_links_env(cfg.get("links"))))
    return "\n".join(lines) + "\n"


def read_env_file():
    try:
        path = Path(ENV_PATH)
        if not path.exists():
            return {}
        return parse_env(decode_text_bytes(path.read_bytes()))
    except OSError:
        return {}


def apply_env_values(cfg, env):
    """env 에 값이 있는 항목만 config 위에 덮어쓴다."""
    for section, key, env_key in ENV_MAP:
        if env_key not in env:
            continue
        raw = str(env.get(env_key) or "").strip()
        if not raw:
            continue
        default = (DEFAULT_CONFIG.get(section) or {}).get(key)
        target = cfg.setdefault(section, {})
        if isinstance(default, int):
            try:
                target[key] = max(0, int(float(raw.replace(",", ""))))
            except ValueError:
                continue
        else:
            target[key] = raw
    if env.get("INTERNAL_LINKS"):
        links = parse_links_env(env["INTERNAL_LINKS"])
        if links:
            cfg["links"] = links
    return cfg


def sync_env_file(cfg):
    """config.json 과 .env 를 같은 내용으로 맞춘다."""
    try:
        with open(ENV_PATH, "w", encoding="utf-8") as f:
            f.write(build_env_text(cfg))
        # v1.0.19) .env 도 ~/.trader315 에 함께 백업
        # v1.0.27) 단, 키가 빈 .env 로 ~/.trader315 의 키를 지우지는 않는다
        if global_sync_active():
            paths = _global_paths()
            try:
                paths["dir"].mkdir(parents=True, exist_ok=True)
                _copy_env_safely(ENV_PATH, paths["env"])
            except OSError:
                pass
        return True
    except OSError:
        return False


def env_info():
    env = read_env_file()
    return {
        "path": str(ENV_PATH),
        "exists": Path(ENV_PATH).exists(),
        "keys": sorted(env.keys()),
        "count": len([k for k, v in env.items() if str(v).strip()]),
    }


def resolve_loaded_naver_mode(raw_cfg, env, cfg):
    """저장된 발급 방식이 없으면 v1.0 에서 쓰던 개발자센터 키를 레거시로 이어 쓴다.

    - api_mode 가 config.json / .env 어느 쪽에도 저장돼 있지 않고
    - 이미 Client ID · Secret 이 들어 있으면 (v1.0 에서 발급한 개발자센터 키)
    → 레거시로 인식해 v1.0.1 로 올린 뒤에도 검색이 그대로 돌아간다.
    새로 설치한 사용자는 키가 없으므로 기본값 NAVER API HUB 가 된다.
    """
    raw_open = raw_cfg.get("naver_open") if isinstance(raw_cfg, dict) else None
    explicit = (raw_open or {}).get("naver_api_mode") if isinstance(raw_open, dict) else None
    if not str(explicit or "").strip():
        explicit = env.get("NAVER_API_MODE")
    if str(explicit or "").strip():
        return normalize_naver_api_mode(explicit)
    nv = cfg.get("naver_open") or {}
    if str(nv.get("client_id") or "").strip() and str(nv.get("client_secret") or "").strip():
        return NAVER_MODE_LEGACY
    return NAVER_MODE_APIHUB


def get_config():
    with _LOCK:
        raw = load_json(CONFIG_PATH, {})
        env = read_env_file()
    raw_cfg = raw if isinstance(raw, dict) else {}
    cfg = deep_merge(DEFAULT_CONFIG, raw_cfg)
    if env:
        cfg = apply_env_values(cfg, env)
    cfg.setdefault("naver_open", {})["naver_api_mode"] = resolve_loaded_naver_mode(raw_cfg, env, cfg)
    return cfg


# v1.0.21) v1.0.15~20 은 Grounding 기본값이 1 이었고 그 값이 .env·config.json 에 저장됐다.
#           무료 티어 429 의 주원인이라 기동 때 한 번만 0 으로 내린다. 플래그를 남겨 두어
#           이후 사용자가 직접 켰다면 다시 건드리지 않는다.
GROUNDING_MIGRATION_FLAG = "grounding_v1021"


def migrate_grounding_setting(force=False):
    """예전 기본값(1)으로 남은 Google Search Grounding 을 0 으로 한 번 내린다 (v1.0.21).

    반환: 이번에 바꿨는지 여부. .env 는 GEMINI_GROUNDING 줄만 바꾸고 나머지는 그대로 둔다.
    """
    raw = load_json(CONFIG_PATH, {})
    raw = raw if isinstance(raw, dict) else {}
    had_config = bool(raw)
    gem = raw.get("gemini") if isinstance(raw.get("gemini"), dict) else {}
    if gem.get(GROUNDING_MIGRATION_FLAG) and not force:
        return False
    gem = dict(gem)
    gem["grounding"] = 0
    gem[GROUNDING_MIGRATION_FLAG] = 1
    raw["gemini"] = gem
    try:
        save_json(CONFIG_PATH, raw)
        # 기존 설정이 있던 경우에만 ~/.trader315 백업도 같이 맞춘다
        # (빈 폴더에서 처음 도는 경우 부분 설정으로 백업을 덮어쓰지 않기 위해)
        if had_config:
            mirror_to_global()
    except OSError:
        return False
    try:
        path = Path(ENV_PATH)
        if path.exists():
            text = decode_text_bytes(path.read_bytes())
            new_text, count = re.subn(r"(?mi)^(\s*GEMINI_GROUNDING\s*=).*$", lambda m: m.group(1) + "0", text)
            if count:
                path.write_text(new_text, encoding="utf-8")
    except OSError:
        pass
    return True


def put_config(cfg):
    save_json(CONFIG_PATH, cfg)
    # v1.0.19) 화면에서 설정을 저장할 때마다 ~/.trader315 에도 실시간 백업
    mirror_to_global()


def mask_secret(value):
    if not value:
        return ""
    s = str(value)
    if len(s) <= 4:
        return "••••"
    return "••••••••" + s[-4:]


def public_config(cfg=None):
    cfg = cfg or get_config()
    out = json.loads(json.dumps(cfg, ensure_ascii=False))
    for section, field in SECRET_FIELDS:
        if section in out and field in out[section]:
            has = bool(out[section][field])
            out[section][field] = mask_secret(out[section][field])
            out[section][field + "_set"] = has
    return out


def update_config(payload):
    """payload 의 값만 반영한다. 비밀값이 '••' 또는 '' 이면 기존 값을 유지하고,
    None 이면 삭제(비우기)한다."""
    cfg = get_config()
    if not isinstance(payload, dict):
        raise ApiError("설정 형식이 올바르지 않습니다.", 400)
    secret_set = set(SECRET_FIELDS)
    for section, values in payload.items():
        if section == "links":
            if isinstance(values, list):
                clean = []
                for item in values[:30]:
                    if not isinstance(item, dict):
                        continue
                    title = str(item.get("title") or "").strip()
                    url = str(item.get("url") or "").strip()
                    if url:
                        clean.append({"title": title, "url": url})
                cfg["links"] = clean
            continue
        if section == "pinned_links":
            # v1.0.19) 테마 글 맨 아래 3대 칼럼 박스 — 제목·문구·URL·켜기/끄기
            if isinstance(values, dict):
                cfg["pinned_links"] = clean_pinned_links(
                    values, fallback=cfg.get("pinned_links") or DEFAULT_PINNED_LINKS
                )
            continue
        if section not in DEFAULT_CONFIG or not isinstance(values, dict):
            continue
        target = cfg.setdefault(section, {})
        for key, value in values.items():
            if key not in DEFAULT_CONFIG.get(section, {}) and key not in target:
                continue
            if (section, key) == ("ai", "provider"):
                # v1.0.26) AI 엔진은 auto / gemini / groq 만 받는다. 모르는 값이면 auto.
                if value is None:
                    target[key] = AI_PROVIDER_AUTO
                else:
                    provider = normalize_ai_provider(value, default="")
                    if provider:
                        target[key] = provider
                continue
            if (section, key) == ("naver_open", "naver_api_mode"):
                # 드롭다운에서 온 apihub / legacy 만 받는다. 모르는 값이면 기존 설정 유지.
                if value is None:
                    target[key] = NAVER_MODE_APIHUB
                else:
                    mode = normalize_naver_api_mode(value, default="")
                    if mode:
                        target[key] = mode
                continue
            if (section, key) in secret_set:
                if value is None:
                    target[key] = ""
                elif isinstance(value, str) and (value.strip() == "" or value.startswith("•")):
                    continue
                else:
                    target[key] = str(value).strip()
                continue
            if value is None:
                target[key] = ""
            elif isinstance(DEFAULT_CONFIG[section].get(key), int):
                try:
                    target[key] = max(0, int(value))
                except (TypeError, ValueError):
                    continue
            elif isinstance(DEFAULT_CONFIG[section].get(key), str):
                target[key] = str(value).strip()
            else:
                target[key] = value
    put_config(cfg)
    sync_env_file(cfg)
    return cfg


# ---------------------------------------------------------------------------
# v1.0.19) 테마 글 맨 아래 고정 '3대 필수 칼럼' 박스
# v1.0.20) 네이버 스마트에디터 ONE 대응: 인용구 대신 1칸 표(1행 1열 table)로 보낸다.
# ---------------------------------------------------------------------------

PINNED_BOX_ICON = "📌"
# v1.0.20) 네이버 에디터는 <div>·<blockquote> 의 배경·테두리 CSS 를 붙여넣을 때 깎아 버리지만,
#          <table> 의 border·background-color·padding 은 그대로 남긴다(비교표 복붙에서 확인).
#          그래서 하단 3대 칼럼 박스는 '1칸 표'로 만들고, 제목·링크를 칸 안에 넣는다.
PINNED_BOX_TABLE_STYLE = (
    "width:100%;margin:26px 0 28px;border-collapse:collapse;"
    "border:1.5px solid #2b6cb0;background-color:#f4f8ff;"
)
PINNED_BOX_CELL_STYLE = (
    "border:1.5px solid #2b6cb0;background-color:#f4f8ff;padding:18px 20px;"
    "font-size:15px;line-height:1.95;color:#1f2a3a;vertical-align:top;"
)
PINNED_BOX_HEAD_STYLE = "font-size:16px;color:#1a3b6d;"
PINNED_BOX_LINK_STYLE = "color:#1d4ed8;font-weight:700;text-decoration:underline;"
PINNED_BOX_LINK_LABEL = "보러가기 →"
# v1.0.20) 예전 기본 제목은 표 박스 제목으로 바꿔 준다(사용자가 직접 고친 제목은 그대로 둔다).
PINNED_BOX_LEGACY_TITLES = ("전업투자자의 필수 기준 3대 칼럼",)


def _pinned_flag(value, default=True):
    if value is None:
        return bool(default)
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("0", "false", "off", "no", "n", ""):
        return False
    if text in ("1", "true", "on", "yes", "y"):
        return True
    return bool(default)


def clean_pinned_links(source, fallback=None):
    """pinned_links 설정을 화면·프롬프트가 쓰는 모양으로 다듬는다.

    - title 은 60자, 각 항목은 제목·설명·http(s) URL 만 남긴다.
    - items 가 비거나 모두 잘못되면 fallback(기본값)으로 돌아간다.
    """
    base = fallback if isinstance(fallback, dict) else DEFAULT_PINNED_LINKS
    data = source if isinstance(source, dict) else {}
    title = re.sub(r"\s+", " ", str(data.get("title") or base.get("title") or "")).strip()
    title = title.replace(PINNED_BOX_ICON, "").strip()[:60]
    if title in PINNED_BOX_LEGACY_TITLES:
        title = DEFAULT_PINNED_LINKS["title"]
    raw_items = data.get("items") if isinstance(data.get("items"), list) else None
    items = []
    for item in raw_items if raw_items is not None else (base.get("items") or []):
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "").strip()
        if not re.match(r"^https?://", url):
            continue
        items.append(
            {
                "title": re.sub(r"\s+", " ", str(item.get("title") or "")).strip()[:80],
                "desc": re.sub(r"\s+", " ", str(item.get("desc") or item.get("description") or "")).strip()[:120],
                "url": url,
            }
        )
        if len(items) >= 5:
            break
    if not items:
        items = [dict(item) for item in (base.get("items") or DEFAULT_PINNED_LINKS["items"])]
    return {
        "enabled": _pinned_flag(data.get("enabled"), base.get("enabled", 1)),
        "title": title or DEFAULT_PINNED_LINKS["title"],
        "items": items,
    }


def pinned_links_config(value=None):
    """value 가 설정 전체(config)면 cfg['pinned_links'] 를, pinned_links 자체면 그대로 쓴다."""
    if isinstance(value, dict) and "items" in value and "pinned_links" not in value:
        return clean_pinned_links(value)
    cfg = value if isinstance(value, dict) else get_config()
    return clean_pinned_links((cfg or {}).get("pinned_links"))


def pinned_enabled(value=None):
    return bool(pinned_links_config(value).get("enabled"))


def build_pinned_links_markdown(value=None):
    """테마 글 본문에 그대로 들어가는 📌 3대 칼럼 박스 (마크다운 인용구)."""
    data = pinned_links_config(value)
    if not data.get("enabled"):
        return ""
    items = data.get("items") or []
    if not items:
        return ""
    lines = ["%s **%s**" % (PINNED_BOX_ICON, data["title"]), ""]
    for index, item in enumerate(items, 1):
        head = "**%d. %s**" % (index, item.get("title") or "") if item.get("title") else "**%d.**" % index
        if item.get("desc"):
            head += " — " + item["desc"]
        lines.append(head)
        lines.append(item.get("url") or "")
        if index < len(items):
            lines.append("")
    return "\n".join("> " + line if line else ">" for line in lines)


def parse_pinned_box(quote_lines):
    """`>` 인용구 묶음이 📌 3대 칼럼 박스인지 보고, 맞으면 제목·항목으로 나눈다."""
    lines = [re.sub(r"^\s*>\s?", "", str(x)).strip() for x in (quote_lines or [])]
    first_at = next((i for i, line in enumerate(lines) if line), None)
    if first_at is None or PINNED_BOX_ICON not in lines[first_at]:
        return None
    title = strip_md(lines[first_at]).replace(PINNED_BOX_ICON, "").strip()
    items = []
    current = None
    for index, raw in enumerate(lines):
        if index == first_at or not raw:
            continue
        m = re.match(r"^\s*\*{0,2}\s*(\d+)[.)]\s*(.+)$", raw)
        if m:
            text = pinned_plain_text(m.group(2))
            desc = ""
            for sep in (" — ", " – ", " - "):
                if sep in text:
                    text, desc = text.split(sep, 1)[0].strip(), text.split(sep, 1)[1].strip()
                    break
            current = {"number": int(m.group(1)), "title": text, "desc": desc, "url": ""}
            items.append(current)
            continue
        urls = URL_RE.findall(raw)
        if urls:
            if current and not current["url"]:
                current["url"] = urls[0]
            continue
        if current and not current["url"] and not current["desc"]:
            current["desc"] = pinned_plain_text(raw)
    if not items:
        return None
    return {"title": title, "items": items}


def find_pinned_box(body, value=None):
    """본문 안 📌 박스에 설정된 링크가 몇 개나 들어갔는지."""
    data = pinned_links_config(value)
    urls = [item.get("url") for item in (data.get("items") or []) if item.get("url")]
    found = []
    in_box = False
    for line in normalize_newlines(body).split("\n"):
        text = line.strip()
        if text.startswith(">"):
            if PINNED_BOX_ICON in text:
                in_box = True
            if in_box:
                for url in urls:
                    if url in text and url not in found:
                        found.append(url)
        elif in_box:
            in_box = False
    return {
        "found": found,
        "total": len(urls),
        "missing": [url for url in urls if url not in found],
        "ok": bool(urls) and len(found) == len(urls),
    }


def ensure_pinned_link_box(body, value=None):
    """테마 글 맨 하단에 📌 3대 칼럼 박스가 없으면 설정값 그대로 붙인다.

    v1.0.19) 자리는 고정 엔딩·면책 문구 **뒤, 맨 하단**이다. 모델이 빠뜨리거나 URL 을 바꿔 쓴
    경우에도 설정값 그대로 한 번은 들어가게 한다.
    Returns: (new_body, inserted)
    """
    data = pinned_links_config(value)
    box = build_pinned_links_markdown(data)
    if not box:
        return body, False
    found = find_pinned_box(body, data)
    if found["total"] and found["ok"]:
        return body, False
    lines = normalize_newlines(body).split("\n")
    # 잘못 들어간 📌 인용구 박스는 지우고 설정값으로 다시 맨 하단에 넣는다.
    cleaned, skipping = [], False
    for line in lines:
        text = line.strip()
        if text.startswith(">") and PINNED_BOX_ICON in text:
            skipping = True
            continue
        if skipping and text.startswith(">"):
            continue
        skipping = False
        cleaned.append(line)
    before = [line for line in cleaned]
    while before and not before[-1].strip():
        before.pop()
    merged = before + [""] + box.split("\n")
    return "\n".join(merged).strip() + "\n", True


# ---------------------------------------------------------------------------
# v1.0.19) ~/.trader315 — 새 zip 으로 바꿔도 설정·API 키·스타일이 살아남는 자동 보관
# ---------------------------------------------------------------------------


def global_data_dir():
    override = str(os.environ.get("TRADER315_GLOBAL_DIR") or "").strip()
    return Path(override).expanduser() if override else Path(GLOBAL_DATA_DIR).expanduser()


def _global_paths():
    root = global_data_dir()
    return {
        "dir": root,
        "config": root / GLOBAL_CONFIG_NAME,
        "env": root / GLOBAL_ENV_NAME,
        "styles": root / GLOBAL_STYLES_SUBDIR,
        "usage": root / GLOBAL_USAGE_NAME,
    }


def global_sync_active():
    """지금 이 실행에서 ~/.trader315 자동 백업·복원을 해도 되는지.

    실제 앱은 `BASE_DIR/data` 를 쓰므로 켜지고, 테스트·임시 폴더에서 돌 때는
    사용자의 진짜 홈 폴더를 건드리지 않도록 꺼진다.
    """
    if not _GLOBAL_SYNC_ENABLED:
        return False
    if str(os.environ.get("TRADER315_FORCE_GLOBAL_SYNC") or "").strip() == "1":
        return True
    try:
        return Path(DATA_DIR).resolve() == (Path(BASE_DIR) / "data").resolve()
    except OSError:
        return False


def _same_file(a, b):
    try:
        return Path(a).resolve() == Path(b).resolve()
    except OSError:
        return False


def _copy_file(src, dst):
    """내용이 다를 때만 복사한다. 실패는 조용히 넘긴다(권한·잠금)."""
    src, dst = Path(src), Path(dst)
    if _same_file(src, dst):
        return False
    try:
        data = src.read_bytes()
    except OSError:
        return False
    try:
        if dst.exists() and dst.read_bytes() == data:
            return False
    except OSError:
        pass
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, dst)
        return True
    except OSError:
        return False


def _copy_config_safely(src, dst):
    """config.json 복사 — 기존 파일의 API 키·말투를 빈 설정으로 덮어쓰지 않는다 (v1.0.27).

    지금 폴더에 자동 동기화된 links 만 있고 API 키·말투가 없는데 ~/.trader315 에는 있으면
    통째로 덮어쓰지 않고 False 를 돌려준다(복원 경로가 대신 처리한다).
    """
    src, dst = Path(src), Path(dst)
    if not src.exists():
        return False
    if dst.exists() and not _same_file(src, dst):
        old_cfg = load_json(dst, {})
        new_cfg = load_json(src, {})
        if config_has_secrets_or_style(old_cfg) and not config_has_secrets_or_style(new_cfg):
            return False
    return _copy_file(src, dst)


def _copy_env_safely(src, dst):
    """'.env' 복사 — 기존 파일의 API 키를 빈 .env 로 덮어쓰지 않는다 (v1.0.27)."""
    src, dst = Path(src), Path(dst)
    if not src.exists():
        return False
    if dst.exists() and not _same_file(src, dst):
        try:
            old_env = parse_env(decode_text_bytes(dst.read_bytes()))
            new_env = parse_env(decode_text_bytes(src.read_bytes()))
        except OSError:
            return False
        if env_has_secrets(old_env) and not env_has_secrets(new_env):
            return False
    return _copy_file(src, dst)


def _style_files(directory):
    try:
        return sorted(
            p for p in Path(directory).iterdir() if p.is_file() and p.suffix.lower() in (".md", ".txt")
        )
    except OSError:
        return []


def config_has_secrets_or_style(raw):
    """config.json 에 API 키·말투 DNA 가 실제로 들어 있는지 (v1.0.27).

    자동 동기화된 links·기본 핀 링크는 '사용자 설정'으로 치지 않는다. 이 구분이 없으면
    빈 폴더에서 링크만 동기화돼도 '설정 있음'이 되어 ~/.trader315 의 키가 지워졌다.
    """
    if not isinstance(raw, dict):
        return False
    for section, field in SECRET_FIELDS:
        values = raw.get(section)
        if isinstance(values, dict) and str(values.get(field) or "").strip():
            return True
    style = raw.get("style")
    if isinstance(style, dict) and str(style.get("dna") or "").strip():
        return True
    return False


def env_has_secrets(env):
    """'.env' 에 API 키 값이 실제로 들어 있는지 (v1.0.27).

    GEMINI_MODEL·BLOG_ID·한도처럼 앱이 스스로 적어 두는 기본값은 빼고, 진짜 키만 본다.
    """
    if not isinstance(env, dict):
        return False
    for env_key in SECRET_ENV_KEYS:
        if str(env.get(env_key) or "").strip():
            return True
    return False


def settings_have_keys(raw, env):
    """이 폴더(또는 ~/.trader315)에 꼭 남겨야 할 '진짜 설정'이 있는지 (v1.0.27).

    API 키(config·.env) 또는 말투 DNA 만 센다. 자동 동기화된 links 는 세지 않는다.
    """
    return config_has_secrets_or_style(raw) or env_has_secrets(env)


def config_has_user_data(raw):
    """config.json 이 '빈 기본 템플릿'이 아니라 실제로 쓴 설정인지."""
    if not isinstance(raw, dict):
        return False
    if config_has_secrets_or_style(raw):
        return True
    links = raw.get("links")
    if isinstance(links, list) and links:
        urls = sorted(str((item or {}).get("url") or "") for item in links if isinstance(item, dict))
        if urls != sorted(str(item.get("url") or "") for item in DEFAULT_LINKS):
            return True
    pinned = raw.get("pinned_links")
    if isinstance(pinned, dict) and pinned:
        try:
            if json.dumps(pinned, ensure_ascii=False, sort_keys=True) != json.dumps(
                DEFAULT_PINNED_LINKS, ensure_ascii=False, sort_keys=True
            ):
                return True
        except (TypeError, ValueError):
            return True
    return False


def env_has_user_data(env):
    if not isinstance(env, dict):
        return False
    for _section, _field, env_key in ENV_MAP:
        if str(env.get(env_key) or "").strip():
            return True
    if str(env.get("INTERNAL_LINKS") or "").strip():
        return True
    return False


def mirror_to_global():
    """현재 폴더의 설정·.env·스타일·사용량을 ~/.trader315 로 미러링한다.

    v1.0.27) API 키·말투가 없는 상태로 ~/.trader315 의 키·말투를 지우지 않는다.
    (빈 폴더가 켜지면서 링크만 동기화된 상태에서 백업을 통째로 날리지 않도록)
    """
    if not global_sync_active():
        return {"backed_up": [], "global_dir": ""}
    paths = _global_paths()
    try:
        paths["dir"].mkdir(parents=True, exist_ok=True)
    except OSError:
        return {"backed_up": [], "global_dir": str(paths["dir"])}
    backed = []
    if _copy_config_safely(CONFIG_PATH, paths["config"]):
        backed.append("config.json")
    if _copy_env_safely(ENV_PATH, paths["env"]):
        backed.append(".env")
    for src in _style_files(STYLES_DIR):
        if _copy_file(src, paths["styles"] / src.name):
            backed.append("styles/" + src.name)
    if _copy_file(USAGE_PATH, paths["usage"]):
        backed.append("usage.json")
    return {"backed_up": backed, "global_dir": str(paths["dir"])}


def _restore_styles(global_styles):
    restored = []
    for src in _style_files(global_styles):
        dst = Path(STYLES_DIR) / src.name
        if dst.exists():
            continue
        if _copy_file(src, dst):
            restored.append("styles/" + src.name)
    return restored


def find_sibling_backup_dir():
    """~/.trader315 가 없을 때 옆의 이전 Trader315_BlogStudio_v* 폴더를 찾는다."""
    try:
        root = Path(BASE_DIR).resolve().parent
        here = Path(BASE_DIR).resolve()
    except OSError:
        return None
    candidates = []
    for path in root.glob("Trader315_BlogStudio*"):
        try:
            if not path.is_dir() or path.resolve() == here:
                continue
            cfg = path / "data" / GLOBAL_CONFIG_NAME
            env = path / ".env"
            if not cfg.exists() and not env.exists():
                continue
            score = cfg.stat().st_mtime if cfg.exists() else 0
            candidates.append((score, path))
        except OSError:
            continue
    candidates.sort(key=lambda item: item[0], reverse=True)
    for _score, path in candidates:
        raw = load_json(path / "data" / GLOBAL_CONFIG_NAME, {})
        env = {}
        try:
            if (path / ".env").exists():
                env = parse_env(decode_text_bytes((path / ".env").read_bytes()))
        except OSError:
            env = {}
        if config_has_user_data(raw) or env_has_user_data(env):
            return path
    return None


def migrate_global_data(force=False):
    """기동 시 ~/.trader315 ↔ 현재 폴더를 맞춘다.

    1) 현재 폴더에 API 키·말투가 없고 ~/.trader315 에 있으면 → 자동 복원 (v1.0.27)
    2) ~/.trader315 도 비어 있으면 → 옆의 이전 버전 폴더에서 찾아와 채운다
    3) 현재 폴더에 설정이 있으면 → ~/.trader315 로 자동 백업 (빈 값으로는 안 덮어쓴다)

    v1.0.27) '이 폴더가 비었는지'를 자동 동기화된 links 로 판단하지 않는다. 예전에는
    빈 폴더에서 링크만 동기화돼도 '설정 있음'이 되어, ~/.trader315 의 키·.env 를
    빈 값으로 덮어썼다.
    """
    global _MIGRATION_REPORT
    paths = _global_paths()
    report = {
        "checked": True,
        "used": False,
        "restored": [],
        "backed_up": [],
        "source": "",
        "global_dir": str(paths["dir"]),
        "message": "",
    }
    if not global_sync_active():
        _MIGRATION_REPORT = report
        return report
    try:
        paths["dir"].mkdir(parents=True, exist_ok=True)
    except OSError:
        _MIGRATION_REPORT = report
        return report

    local_cfg = load_json(CONFIG_PATH, {})
    local_env = read_env_file()
    # v1.0.27) API 키·말투만 본다 — 자동 동기화된 links 는 '설정 있음'이 아니다
    local_has_keys = settings_have_keys(local_cfg, local_env)

    global_cfg = load_json(paths["config"], {}) if paths["config"].exists() else {}
    try:
        global_env = parse_env(decode_text_bytes(paths["env"].read_bytes())) if paths["env"].exists() else {}
    except OSError:
        global_env = {}
    global_meaningful = bool(config_has_user_data(global_cfg) or env_has_user_data(global_env))
    global_has_keys = settings_have_keys(global_cfg, global_env)

    if not global_meaningful:
        sibling = find_sibling_backup_dir()
        if sibling:
            copied = []
            if _copy_file(sibling / "data" / GLOBAL_CONFIG_NAME, paths["config"]):
                copied.append("config.json")
            if _copy_file(sibling / ".env", paths["env"]):
                copied.append(".env")
            for src in _style_files(sibling / "data" / "styles"):
                if _copy_file(src, paths["styles"] / src.name):
                    copied.append("styles/" + src.name)
            report["source"] = str(sibling)
            if copied:
                global_cfg = load_json(paths["config"], {}) if paths["config"].exists() else {}
                try:
                    global_env = (
                        parse_env(decode_text_bytes(paths["env"].read_bytes()))
                        if paths["env"].exists()
                        else {}
                    )
                except OSError:
                    global_env = {}
                global_meaningful = bool(
                    config_has_user_data(global_cfg) or env_has_user_data(global_env)
                )
                global_has_keys = settings_have_keys(global_cfg, global_env)

    if (not local_has_keys) and global_has_keys:
        # v1.0.27) 이 폴더에 API 키가 없으면 지우지 않고 ~/.trader315 에서 '복원'한다.
        restored = []
        if config_has_user_data(global_cfg) and _copy_config_safely(paths["config"], CONFIG_PATH):
            restored.append("data/config.json")
        if env_has_user_data(global_env) and _copy_env_safely(paths["env"], ENV_PATH):
            restored.append(".env")
        restored.extend(_restore_styles(paths["styles"]))
        report["used"] = bool(restored)
        report["restored"] = restored
        report["message"] = (
            "기존 설정과 API 키를 자동으로 불러왔습니다 (%s)" % paths["dir"] if restored else ""
        )
        report["source"] = report["source"] or str(paths["dir"])
    else:
        backed = mirror_to_global()
        report["backed_up"] = backed.get("backed_up") or []
        report["source"] = str(paths["dir"])
        # 새 zip 에 config/.env 는 그대로 있고 스타일만 빠진 경우도 메워 준다
        extra = _restore_styles(paths["styles"]) if global_meaningful else []
        if extra:
            report["restored"] = extra
            report["used"] = True
            report["message"] = "학습한 스타일 %d개를 %s 에서 불러왔습니다" % (len(extra), paths["dir"])
    _MIGRATION_REPORT = report
    return report


def global_data_info():
    """[API 설정]·상태 화면에 보여줄 ~/.trader315 현황."""
    paths = _global_paths()
    return {
        "dir": str(paths["dir"]),
        "enabled": bool(global_sync_active()),
        "config": paths["config"].exists(),
        "env": paths["env"].exists(),
        "styles": len(_style_files(paths["styles"])),
        "migration": dict(_MIGRATION_REPORT),
    }


# ---------------------------------------------------------------------------
# 사용량 게이지
# ---------------------------------------------------------------------------


def _month_key(ts=None):
    """한국 시간 기준 'YYYY-MM'."""
    return datetime.fromtimestamp(ts if ts is not None else time.time(), KST).strftime("%Y-%m")


def record_call(service, ok=True):
    with _LOCK:
        usage = load_json(USAGE_PATH, {})
        if not isinstance(usage, dict):
            usage = {}
        arr = usage.get(service)
        if not isinstance(arr, list):
            arr = []
        arr.append({"t": round(time.time(), 3), "ok": bool(ok)})
        cutoff = time.time() - 48 * 3600
        usage[service] = [e for e in arr if isinstance(e, dict) and e.get("t", 0) >= cutoff]
        # 월 단위 카운터 (NAVER API HUB 검색은 월 775,000건 기준) — 이벤트는 48시간만 남기므로 따로 센다.
        monthly = usage.get("_monthly")
        if not isinstance(monthly, dict):
            monthly = {}
        month = _month_key()
        slot = monthly.get(service)
        if not isinstance(slot, dict) or str(slot.get("month") or "") != month:
            slot = {"month": month, "n": 0}
        try:
            slot["n"] = int(slot.get("n") or 0) + 1
        except (TypeError, ValueError):
            slot["n"] = 1
        monthly[service] = slot
        usage["_monthly"] = monthly
        save_json(USAGE_PATH, usage)
        # v1.0.19) 사용량도 ~/.trader315 에 조용히 백업 (실패해도 그냥 넘어간다)
        if global_sync_active():
            try:
                _copy_file(USAGE_PATH, _global_paths()["usage"])
            except OSError:
                pass


def monthly_count(usage, service, month=None):
    """이번 달 누적 호출 수 (usage.json 의 _monthly 집계)."""
    monthly = (usage or {}).get("_monthly")
    slot = monthly.get(service) if isinstance(monthly, dict) else None
    if not isinstance(slot, dict):
        return 0
    if str(slot.get("month") or "") != (month or _month_key()):
        return 0
    try:
        return max(0, int(slot.get("n") or 0))
    except (TypeError, ValueError):
        return 0


def _count(events, since):
    n = 0
    for e in events:
        try:
            if float(e.get("t", 0)) >= since:
                n += 1
        except (TypeError, ValueError):
            continue
    return n


def usage_summary(cfg=None):
    cfg = cfg or get_config()
    usage = load_json(USAGE_PATH, {})
    now = time.time()
    hour_ago = now - 3600
    day_start = today_start_ts()
    nmode = naver_api_mode(cfg)
    naver_label = (
        "네이버 검색 (API HUB)" if nmode == NAVER_MODE_APIHUB else "네이버 검색 (구 개발자센터)"
    )
    naver_month = monthly_count(usage, "naver_open")
    naver_month_limit = NAVER_APIHUB_MONTH_LIMIT if nmode == NAVER_MODE_APIHUB else None
    specs = [
        ("gemini", "Gemini", cfg["gemini"].get("daily_limit"), cfg["gemini"].get("minute_limit"), "분당", 60),
        # v1.0.26) Groq 무료 — 한도가 토큰 기준이라 호출 횟수만 표시한다
        ("groq", "Groq (무료)", None, None, None, None),
        ("naver_open", naver_label, cfg["naver_open"].get("daily_limit"), None, None, None),
        ("searchad", "네이버 검색광고", None, None, None, None),
        ("unsplash", "Unsplash", None, cfg["unsplash"].get("hourly_limit"), "시간당", 3600),
        ("pexels", "Pexels", None, cfg["pexels"].get("hourly_limit"), "시간당", 3600),
    ]
    out = []
    for key, label, day_limit, short_limit, short_label, short_window in specs:
        events = usage.get(key) if isinstance(usage.get(key), list) else []
        day = _count(events, day_start)
        short = _count(events, now - (short_window or 3600)) if short_window else 0
        pct = 0
        limit_used = None
        if day_limit:
            pct = min(100, round(day / float(day_limit) * 100)) if day_limit else 0
            limit_used = "day"
        elif short_limit:
            pct = min(100, round(short / float(short_limit) * 100))
            limit_used = "short"
        item = {
            "key": key,
            "label": label,
            "day": day,
            "day_limit": day_limit,
            "short": short,
            "short_limit": short_limit,
            "short_label": short_label,
            "pct": pct,
            "limit_used": limit_used,
        }
        if key == "naver_open":
            item.update(
                {
                    "mode": nmode,
                    "mode_label": NAVER_API_MODE_LABELS.get(nmode, ""),
                    "month": naver_month,
                    "month_limit": naver_month_limit,
                    "month_pct": (
                        min(100, round(naver_month / float(naver_month_limit) * 100))
                        if naver_month_limit
                        else None
                    ),
                }
            )
        out.append(item)
    return out


# ---------------------------------------------------------------------------
# HTTP 헬퍼
# ---------------------------------------------------------------------------


def _short(text, n=240):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text[:n]


def http_error_message(status, raw):
    body = _short(raw, 200)
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            # NAVER API HUB 게이트웨이 오류: {"error": {"errorCode":..., "message":..., "details":...}}
            err = data.get("error")
            if isinstance(err, dict):
                parts = [
                    str(err.get(k)).strip()
                    for k in ("message", "details")
                    if str(err.get(k) or "").strip()
                ]
                if parts:
                    body = _short(" · ".join(parts), 200)
            else:
                for key in ("errorMessage", "message", "error", "detail"):
                    if data.get(key):
                        body = _short(data.get(key), 200)
                        break
    except ValueError:
        pass
    if status in (401, 403):
        return "키가 올바르지 않거나 권한이 없습니다. (HTTP %d) %s" % (status, body)
    if status == 404:
        return (
            "요청한 주소나 모델을 찾지 못했습니다. (HTTP 404) API 설정의 모델 이름을 확인해 주세요. %s" % body
        )
    if status == 429:
        return "호출 한도를 넘었습니다. 잠시 뒤에 다시 시도해 주세요. (HTTP 429) %s" % body
    if status >= 500:
        return "상대 서버에 문제가 있습니다. 잠시 뒤 다시 시도해 주세요. (HTTP %d) %s" % (status, body)
    return "요청이 거부됐습니다. (HTTP %d) %s" % (status, body)


def http_request(url, method="GET", headers=None, data=None, timeout=20, max_bytes=2_000_000):
    hdrs = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
    }
    if headers:
        hdrs.update({k: v for k, v in headers.items() if v is not None})
    body = None
    if data is not None:
        if isinstance(data, (dict, list)):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json; charset=utf-8")
        elif isinstance(data, str):
            body = data.encode("utf-8")
        else:
            body = data
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(max_bytes + 1)[:max_bytes]
            return resp.status, raw.decode("utf-8", "replace"), dict(resp.headers)
    except urllib.error.HTTPError as e:
        try:
            raw = e.read(40000).decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            raw = ""
        raise ApiError(http_error_message(e.code, raw), status=e.code, raw=raw)
    except urllib.error.URLError as e:
        raise ApiError("인터넷 연결을 확인해 주세요. (%s)" % getattr(e, "reason", e), status=0)
    except TimeoutError:
        raise ApiError("서버 응답이 늦어 시간 초과됐습니다. 잠시 뒤 다시 시도해 주세요.", status=0)


def http_json(url, **kwargs):
    status, text, headers = http_request(url, **kwargs)
    try:
        return json.loads(text), headers
    except ValueError:
        raise ApiError("서버가 JSON 이 아닌 응답을 보냈습니다. 잠시 뒤 다시 시도해 주세요.", status=0)


# ---------------------------------------------------------------------------
# 1) 네이버 검색광고 — 키워드 도구 (HMAC-SHA256 서명)
# ---------------------------------------------------------------------------

SEARCHAD_HOST = "https://api.searchad.naver.com"
SEARCHAD_URI = "/keywordstool"


def searchad_signature(secret_key, timestamp, method, uri):
    message = "%s.%s.%s" % (timestamp, method, uri)
    digest = hmac.new(
        str(secret_key).encode("utf-8"), message.encode("utf-8"), hashlib.sha256
    ).digest()
    return base64.b64encode(digest).decode("ascii")


def searchad_headers(cfg, method="GET", uri=SEARCHAD_URI, timestamp=None):
    sa = cfg.get("searchad") or {}
    ts = str(timestamp if timestamp is not None else int(time.time() * 1000))
    return {
        "X-Timestamp": ts,
        "X-API-KEY": sa.get("access_license") or "",
        "X-Customer": str(sa.get("customer_id") or ""),
        "X-Signature": searchad_signature(
            sa.get("secret_key") or "", ts, method, uri
        ),
    }


def _num(value):
    """'< 10' 같은 표기를 (숫자, 근사여부) 로 바꾼다."""
    if value is None:
        return 0, False
    if isinstance(value, bool):
        return int(value), False
    if isinstance(value, (int, float)):
        return int(value), False
    s = str(value).strip().replace(",", "")
    approx = s.startswith("<")
    s = s.lstrip("<").strip()
    if not s or s == "-":
        return 0, approx
    try:
        return int(float(s)), approx
    except ValueError:
        return 0, approx


def parse_keyword_tool(payload):
    rows = []
    for item in (payload or {}).get("keywordList") or []:
        if not isinstance(item, dict):
            continue
        keyword = str(item.get("relKeyword") or "").strip()
        if not keyword:
            continue
        pc, pc_approx = _num(item.get("monthlyPcQcCnt"))
        mobile, mo_approx = _num(item.get("monthlyMobileQcCnt"))
        clicks_pc, _ = _num(item.get("monthlyAvePcClkCnt"))
        clicks_mo, _ = _num(item.get("monthlyAveMobileClkCnt"))
        depth, _ = _num(item.get("plAvgDepth"))
        rows.append(
            {
                "keyword": keyword,
                "pc": pc,
                "mobile": mobile,
                "total": pc + mobile,
                "approx": bool(pc_approx or mo_approx),
                "competition": str(item.get("compIdx") or "").strip(),
                "depth": depth,
                "clicks": clicks_pc + clicks_mo,
                "docs": None,
                "ratio": None,
            }
        )
    rows.sort(key=lambda r: (-r["total"], r["keyword"]))
    return rows


def has_searchad(cfg):
    sa = cfg.get("searchad") or {}
    return bool(
        str(sa.get("customer_id") or "").strip()
        and str(sa.get("access_license") or "").strip()
        and str(sa.get("secret_key") or "").strip()
    )


# ---------------------------------------------------------------------------
# 1-A) hintKeywords 정리 (v1.0.6)
#   SearchAd keywordstool 은 hintKeywords 에 공백이 섞이면
#   HTTP 400 "hintKeywords 파라미터가 유효하지 않습니다" 를 돌려준다.
#   ('특징주와 테마주'·'시장분석 특징주와' 같은 칩을 누르면 분석 전체가 죽던 원인)
#   → 낱말 사이 공백·구두점을 걷어내고, 일반 꼬리말을 뺀 핵심어를 먼저 보낸다.
# ---------------------------------------------------------------------------

SEARCHAD_HINT_MAX = 5
# hintKeywords 에 넣을 수 있는 문자만 남긴다 (공백·따옴표·괄호·쉼표 등은 400 원인)
SEARCHAD_HINT_DROP = re.compile(r"[^0-9A-Za-z가-힣&.\-]")
# 여러 낱말이 한 덩어리로 들어왔을 때 떼어내는 일반 꼬리말
SEARCHAD_HINT_TAIL = (
    "테마주", "관련주", "대장주", "수혜주", "특징주", "주가", "종목", "시황",
    "마감", "전망", "분석", "뉴스", "속보", "오늘", "정리", "특징", "테마", "증시",
)


def searchad_hint_token(value):
    """낱말 하나 → SearchAd 가 받는 모양 (공백·구두점 없음, 2글자 미만은 버림)."""
    text = SEARCHAD_HINT_DROP.sub("", str(value or "")).strip(".-&")
    return text if len(text) >= 2 else ""


def searchad_hint_variants(value):
    """'로봇 테마주' → ['로봇', '로봇테마주'] — 핵심어 먼저, 공백만 붙인 말 다음."""
    raw = str(value or "")
    parts = [p for p in re.split(r"[\s,;|/]+", raw) if p]
    if not parts:
        return []
    out = []
    if len(parts) > 1:
        core = "".join(
            searchad_hint_token(p) for p in parts if p.strip() not in SEARCHAD_HINT_TAIL
        )
        core = searchad_hint_token(core)
        if core:
            out.append(core)
    joined = searchad_hint_token("".join(parts))
    if joined and joined not in out:
        out.append(joined)
    return out


def sanitize_hint_keywords(values, limit=SEARCHAD_HINT_MAX):
    """hintKeywords 로 보낼 목록 — 공백 없음 · 중복 없음 · 5개 이하 (v1.0.6)."""
    if isinstance(values, str):
        candidates = re.split(r"[,\n]+", values)
    else:
        candidates = list(values or [])
    out = []
    for value in candidates:
        for token in searchad_hint_variants(value):
            if token and token not in out:
                out.append(token)
    return out[: max(1, int(limit or SEARCHAD_HINT_MAX))]


def build_searchad_hint_query(hints):
    """hintKeywords 쿼리 문자열 — 공백이 없고, 있어도 %20 으로 인코딩한다('+' 금지)."""
    return urllib.parse.urlencode(
        {"hintKeywords": ",".join(hints), "showDetail": "1"},
        quote_via=urllib.parse.quote,
    )


def _searchad_hint_error(exc):
    """hintKeywords 때문에 거부된 400 인지."""
    message = str(getattr(exc, "message", exc) or "")
    return getattr(exc, "status", None) == 400 and "hintKeywords" in message


def _searchad_keywordstool(cfg, hints):
    url = SEARCHAD_HOST + SEARCHAD_URI + "?" + build_searchad_hint_query(
        list(hints or [])[:SEARCHAD_HINT_MAX]
    )
    data, _ = http_json(url, headers=searchad_headers(cfg), timeout=25)
    record_call("searchad")
    return data


def fetch_keyword_tool(cfg, keyword):
    if not has_searchad(cfg):
        raise ApiError(
            "네이버 검색광고 API 키가 없습니다. [API 설정]에서 Customer ID · Access License · Secret Key 를 넣어 주세요.",
            400,
        )
    hints = sanitize_hint_keywords(keyword)
    if not hints:
        raise ApiError(
            "검색광고에 물어볼 키워드가 없습니다. 한글·영문 2글자 이상으로 넣어 주세요.",
            400,
        )
    try:
        return _searchad_keywordstool(cfg, hints)
    except ApiError as exc:
        # v1.0.6) 이상한 토큰 하나 때문에 키워드 분석 전체를 죽이지 않는다 — 핵심어 하나로 재시도
        if not _searchad_hint_error(exc):
            raise
        if len(hints) > 1:
            try:
                return _searchad_keywordstool(cfg, [hints[0]])
            except ApiError as retry_exc:
                if not _searchad_hint_error(retry_exc):
                    raise retry_exc
        raise ApiError(
            "검색광고가 '%s' 를 hintKeywords 로 받지 않았습니다. 공백·특수문자를 뺀 낱말로 다시 시도해 주세요. (%s)"
            % (hints[0], exc.message),
            400,
            hint="예: '로봇 테마주' → '로봇', '반도체'",
        )


# ---------------------------------------------------------------------------
# 1-B) 네이버 검색창 자동완성 + 세부키워드 관련도 (v1.0.4)
#   keywordstool 만 쓰면 '총 검색량' 순으로 무관한 광고주 연관어(수능 과목·알바·계산기)가
#   위로 올라온다. 그래서 (1) 실제 네이버 검색창 자동완성을 함께 모아 시드를 보강하고,
#   (2) 주제 포함 여부 + 주식/경제 맥락으로 관련도를 매겨 정렬·필터한다.
# ---------------------------------------------------------------------------

NAVER_AC_HOST = "https://ac.search.naver.com/nx/ac"
NAVER_AC_HEADERS = {
    "Referer": "https://www.naver.com/",
    "Accept": "application/json, text/javascript, */*; q=0.01",
}

# 검색량 조회 시드를 보강할 주식 맥락 접미사
KW_EXPAND_SUFFIXES = ("관련주", "주가", "대장주", "수혜주", "테마주")

# 강한 주식 맥락(이 말이 있으면 세부키워드로 바로 쓴다)
KW_STRONG_TERMS = (
    "관련주", "대장주", "수혜주", "테마주", "주가", "특징주", "주식", "종목",
)
# 약한 주식·경제 맥락
KW_CONTEXT_TERMS = KW_STRONG_TERMS + (
    "전망", "실적", "목표주가", "배당", "ETF", "상한가", "급등", "급락", "반등",
    "신고가", "공매도", "공모주", "상장", "시총", "거래량", "매수", "매도",
    "영업이익", "매출", "수출", "수주", "계약", "차트", "증시", "코스피", "코스닥",
    "증권", "리포트", "투자", "외국인", "기관", "PER", "PBR", "배당금", "주주",
    "컨센서스", "모멘텀", "수익성", "밸류에이션", "공급",
)
# 어디에 붙어도 쓸모없는 검색 의도(구직·시험·사전·계산기 …)
KW_NOISE_ALWAYS = (
    "알바", "아르바이트", "채용", "구인", "구직", "연봉", "시험", "수능", "모의고사",
    "기출", "윤리와사상", "생활과윤리", "한국사", "생명과학", "지구과학", "뜻", "맞춤법",
    "나무위키", "위키백과", "사전", "계산기", "동의어", "반의어", "유의어", "영어로",
    "한자", "유래", "학원", "과외", "인강", "자격증", "면접", "자소서", "이력서",
    "레포트", "숙제", "퀴즈", "토렌트", "다운로드", "웹툰", "드라마", "예능", "로또",
    "운세", "꿈해몽", "레시피", "맛집", "숙소", "항공권", "날씨", "미세먼지",
)
# 교과·수험 과목은 단어로 떨어질 때만 노이즈 (LG화학·물리치료 를 죽이지 않는다)
KW_NOISE_SUBJECT = (
    "화학", "물리", "지리", "국어", "영어", "수학", "과학", "사회", "생물", "윤리",
    "physics", "chemistry", "biology", "math", "science",
)
KW_TIER_LABELS = {0: "주제+주식", 1: "주제 포함", 2: "주식 맥락", 3: "기타 연관", 4: "노이즈"}
KW_SEED_STRIP_SUFFIX = ("테마주", "관련주", "대장주", "수혜주", "특징주", "주가", "종목")
# 주제어에 붙어도 내용을 더해주지 않는 꼬리말 (오늘·뉴스·마감 …)
KW_GENERIC_TAIL = (
    "오늘", "금일", "최신", "속보", "뉴스", "실시간", "마감", "시황", "증시", "장중",
    "장초", "종가", "시초가", "정리", "총정리", "순위", "모음", "종류", "의미", "확인",
    "보는법", "방법", "기준", "현재", "지금", "내일", "오전", "오후", "테마", "종목",
)
# 주제어 없이 이것만 있는 키워드(검색량은 많아도 세부키워드로는 쓸모없다)
KW_PURE_GENERIC = set(KW_STRONG_TERMS) | {
    "관련주", "대장주", "수혜주", "테마주", "주가", "주식", "종목", "특징주",
}

# v1.0.32) 주식 꼬리말(KW_EXPAND_SUFFIXES)이 붙은 말을 추천·표에 올릴 최소 검색량.
#  검색광고는 보낸 hint 를 검색량 0~수십으로 그대로 돌려주므로, 이보다 작으면
#  사람이 실제로 검색하는 말이 아니라 우리가 만든 조합으로 본다.
KW_STOCK_SUFFIX_MIN_VOLUME = 100

# v1.0.32) '대장주·관련주' 꼬리말이 뜻이 없는 주제 — 인물·사전·세금·법령·거시.
#  '워런버핏 별세 대장주'·'종부세 공제 대장주' 는 검색어가 아니라 억지 조합이다.
KW_NO_STOCK_TOPIC = (
    "별세", "사망", "타계", "부고", "장례", "명언", "어록", "일화", "프로필",
    "나이", "재산", "순자산", "뜻", "의미", "유래", "어원", "계산", "계산기",
    "공제", "세액공제", "소득공제", "세법", "세금", "종부세", "재산세", "양도세",
    "상속세", "증여세", "부가세", "취득세", "등록세", "연말정산", "연금", "IRP",
    "ISA", "퇴직금", "실업급여", "건강보험", "법안", "개정", "시행령", "시행규칙",
    "규제", "관세", "무역법", "301조", "232조", "금리", "환율", "물가",
    "소비자물가", "GDP", "고용", "실업률", "경기침체",
)


def _kw_term_hit(text, term):
    """영문 약어(ETF·PER)는 단어 경계로, 한글은 포함 여부로 본다. (AIDC ≠ AI)"""
    term = str(term or "")
    if not term:
        return False
    text = str(text or "")
    if re.fullmatch(r"[A-Za-z0-9&.\-]+", term):
        return bool(
            re.search(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", text, re.I)
        )
    return term in text


def parse_naver_autocomplete(payload):
    """ac.search.naver.com 응답 → 자동완성 문자열 목록.

    실제 응답: {"query": [...], "answer": [], "items": [[["바이오더마", "0"], …]]}
    (예전 응답의 answer[0][].key 형태도 같이 읽는다)
    """
    out = []
    for block in (payload or {}).get("items") or []:
        for row in block or []:
            if isinstance(row, (list, tuple)) and row:
                text = str(row[0] or "").strip()
            elif isinstance(row, dict):
                text = str(row.get("key") or row.get("query") or "").strip()
            else:
                continue
            if text and text not in out:
                out.append(text)
    for block in (payload or {}).get("answer") or []:
        for row in block or []:
            if isinstance(row, dict):
                text = str(row.get("key") or "").strip()
            elif isinstance(row, (list, tuple)) and row:
                text = str(row[0] or "").strip()
            else:
                continue
            if text and text not in out:
                out.append(text)
    return out


def fetch_naver_autocomplete(keyword, timeout=6, limit=20):
    """네이버 검색창 자동완성 — 키 없이 부를 수 있는 공개 JSON."""
    query = str(keyword or "").strip()
    if not query:
        return []
    params = {
        "q": query, "con": "1", "frm": "nv", "ans": "2", "r_format": "json",
        "r_enc": "UTF-8", "r_unicode": "0", "t_koreng": "1", "run": "2",
        "rev": "4", "q_enc": "UTF-8", "st": "100",
    }
    url = NAVER_AC_HOST + "?" + urllib.parse.urlencode(params)
    data, _ = http_json(url, headers=NAVER_AC_HEADERS, timeout=timeout)
    return parse_naver_autocomplete(data)[: max(1, int(limit or 20))]


def keyword_stock_suffix(kw):
    """'…대장주/관련주/테마주/수혜주/주가' 로 끝나면 그 꼬리말을 돌려준다 (v1.0.32)."""
    text = re.sub(r"\s+", "", str(kw or "")).lower()
    for suffix in KW_EXPAND_SUFFIXES:
        if len(text) > len(suffix) and text.endswith(suffix):
            return suffix
    return ""


def keyword_stock_suffix_noise(keyword):
    """이 주제에 '대장주·관련주' 꼬리말이 어울리지 않으면 그 이유 단어 (v1.0.32).

    '워런버핏 별세'·'종부세 1주택자 공제 14억' 처럼 인물·세금·법령·거시 주제에서는
    '…대장주' 가 실제 검색어가 아니라 억지 조합이다. '' 이면 이 주제엔 꼬리말이 어울린다.
    """
    text = str(keyword or "")
    if not text:
        return ""
    for term in KW_NO_STOCK_TOPIC:
        if _kw_term_hit(text, term):
            return term
    return ""


def keyword_synthetic_hint(kw, keyword="", autocomplete=None):
    """입력한 말에 주식 꼬리말을 기계적으로 붙여 만든 말인지 (v1.0.32).

    '워런버핏 별세' → '워런버핏별세대장주'  True
    '바이오 관련주'  (네이버 자동완성에 실제로 있던 말)  False
    """
    text = re.sub(r"\s+", "", str(kw or "")).lower()
    suffix = keyword_stock_suffix(text)
    if not suffix:
        return False
    for item in autocomplete or []:
        if re.sub(r"\s+", "", str(item or "")).lower() == text:
            return False   # 네이버가 실제로 제안한 말이면 억지 조합이 아니다
    stem = text[: -len(suffix)]
    stems = [re.sub(r"\s+", "", str(keyword or "")).lower()]
    stems.extend(re.sub(r"\s+", "", c).lower() for c in keyword_seed_cores(keyword))
    return stem in [s for s in stems if s]


def keyword_seed_cores(keyword):
    """입력 키워드 → 비교용 핵심어 목록 (공백 제거).

    '로봇테마주' → ['로봇테마주', '로봇']  /  '바이오' → ['바이오']
    """
    raw = str(keyword or "").strip()
    parts = [p for p in re.split(r"[\s,]+", raw) if p]
    cores = []

    def add(value):
        value = re.sub(r"\s+", "", value)
        if len(value) >= 2 and value not in cores:
            cores.append(value)

    add(raw)
    for part in parts:
        add(part)
        for suffix in KW_SEED_STRIP_SUFFIX:
            if len(part) > len(suffix) + 1 and part.endswith(suffix):
                add(part[: -len(suffix)])
                break
    return cores


# v1.0.29) 주제어에서 떼어낼 일반 꼬리말 — 이것만 있는 단어는 "주제어"가 아니다.
KW_TOPIC_STRIP = (
    "관련주", "테마주", "대장주", "수혜주", "특징주", "주가", "전망", "종목",
    "주식", "테마", "시황", "급등", "상한가", "뉴스", "오늘", "정리",
)
# 꼬리말을 떼고 남은 말이 이것뿐이면 주제어 없음으로 본다 (예: '전망' → '')
KW_TOPIC_STOPWORDS = set(KW_TOPIC_STRIP) | {
    "무슨", "어떤", "관련", "최신", "현재", "내일", "요즘", "지금",
}


def keyword_topic_words(keyword):
    """검색어에서 **주제어만** 남긴다 — 일반 꼬리말·수식어는 버린다 (v1.0.29).

    '지역화폐 관련주' → ['지역화폐']   /   '로봇테마주' → ['로봇']
    '전력설비'        → ['전력설비']   /   '관련주'      → []  (주제어 없음)

    이 목록이 비면 주제 필터를 걸지 않는다(기존 관련도 순위만 쓴다).
    """
    raw = str(keyword or "").strip()
    if not raw:
        return []
    tokens = [t for t in re.split(r"[\s,·/+&]+", raw) if t]
    out = []
    for token in tokens:
        token = re.sub(r"[\"'()\[\]{}<>~]+", "", token).strip()
        if not token:
            continue
        for suffix in sorted(KW_TOPIC_STRIP, key=len, reverse=True):
            # 꼬리말을 떼고 2글자 이상 남을 때만 뗀다 ('주가'·'테마' 자체를 지우지 않게)
            if token.endswith(suffix) and len(token) - len(suffix) >= 2:
                token = token[: -len(suffix)]
                break
        token = token.strip()
        if len(token) < 2 or token in KW_TOPIC_STOPWORDS:
            continue
        if token not in out:
            out.append(token)
    return out


def keyword_topic_hit(keyword, topic_words):
    """이 키워드가 주제어를 품고 있는지 — 공백을 지우고 부분 일치로 본다."""
    key = re.sub(r"\s+", "", str(keyword or "")).lower()
    if not key:
        return False
    for word in topic_words or []:
        target = re.sub(r"\s+", "", str(word or "")).lower()
        if target and target in key:
            return True
    return False


def keyword_noise_hit(keyword, seed_key=""):
    """투자·경제 블로그와 무관한 검색 의도면 그 이유(단어)를 돌려준다.

    키워드 자체가 주제어를 품고 있으면(예: 주제 '화학') 노이즈로 보지 않는다.
    """
    text = str(keyword or "").strip()
    if not text:
        return ""
    low = text.lower()
    seed_low = re.sub(r"\s+", "", str(seed_key or "")).lower()
    spaced = [p.lower() for p in re.split(r"\s+", text) if p]
    for term in KW_NOISE_ALWAYS:
        t = term.lower()
        if t and t not in seed_low and t in low:
            return term
    for term in KW_NOISE_SUBJECT:
        t = term.lower()
        if not t or t in seed_low:
            continue
        if t in spaced or low == t or re.fullmatch(re.escape(t) + r"[0-9ⅠⅡⅰⅱ]?", low):
            return term
    return ""


def keyword_match(keyword, cores):
    """관련도 등급(0 좋음 ~ 4 노이즈)과 근거를 계산한다."""
    text = str(keyword or "")
    key = re.sub(r"\s+", "", text).lower()
    seed_hit = any(c.lower() in key for c in (cores or []) if c)
    strong = [t for t in KW_STRONG_TERMS if _kw_term_hit(text, t)]
    context = [t for t in KW_CONTEXT_TERMS if _kw_term_hit(text, t)]
    if seed_hit and strong:
        tier = 0
    elif seed_hit:
        tier = 1
    elif key in KW_PURE_GENERIC:
        # '관련주'·'주가'처럼 주제어 없이 맥락 단어만 있는 말은 세부키워드로 쓸모가 없다
        tier = 3
    elif strong or context:
        tier = 2
    else:
        tier = 3
    # '오늘 특징주'·'특징주 뉴스'처럼 주제어 + 꼬리말만 남은 말은
    # '특징주 로봇'처럼 내용이 더해진 말보다 뒤로 민다.
    generic_tail = bool(seed_hit and _kw_is_generic_tail(_kw_residual(key, cores)))
    if generic_tail and tier < 2:
        tier += 1
    return {
        "tier": tier,
        "seed": seed_hit,
        "strong": strong,
        "context": context,
        "generic_tail": generic_tail,
    }


def _kw_residual(key, cores):
    """주제어를 빼고 남은 꼬리 (공백 제거 상태)."""
    text = str(key or "")
    for core in sorted([c for c in (cores or []) if c], key=len, reverse=True):
        text = text.replace(core.lower(), " ")
    return re.sub(r"\s+", "", text)


def _kw_is_generic_tail(residual):
    """남은 꼬리가 일반어(오늘·뉴스·마감 …)만으로 이루어졌는지."""
    rest = str(residual or "")
    if not rest:
        return False
    words = sorted(KW_GENERIC_TAIL, key=len, reverse=True)
    changed = True
    while rest and changed:
        changed = False
        for word in words:
            if rest.startswith(word):
                rest = rest[len(word):]
                changed = True
                break
    return rest == ""


def rank_keyword_rows(rows, keyword, limit=40, autocomplete=None):
    """세부키워드를 관련도 우선으로 정렬하고 노이즈·무관어는 숨긴다.

    - 1순위: 주제어 + 주식/경제 맥락 (바이오 관련주)
    - 2순위: 주제어 포함 (바이오주, 삼성바이오로직스)
    - 3순위: 주식/경제 맥락만 (코스피 전망)   ← v1.0.29 부터는 **주제어가 없으면 숨김**
    - 숨김: 그 밖의 연관어 · 노이즈(알바·수능·계산기 …)

    v1.0.29) '지역화폐 관련주' 처럼 주제어가 있는 검색에서는 '관련주'라는 일반어 때문에
    '로봇 관련주'가 표 맨 위에 섞였습니다. 이제 일반 꼬리말을 뺀 주제어
    (`keyword_topic_words`)가 들어 있지 않은 키워드는 **숨깁니다**. 주제어가 붙은
    키워드가 하나도 남지 않을 때만(신조어·브랜드) 검색량 높은 연관어로 표를 채웁니다.

    v1.0.32) 입력한 말에 '대장주·관련주'를 기계적으로 붙인 조합이 검색량 0~수십으로
    되돌아온 행은 표에 올리지 않고('억지 조합'), 인물·세금·법령·거시 주제에서는
    주식 꼬리말이 붙은 행을 아예 숨깁니다('주제 무관(주식 꼬리말)').

    반환: {rows, hidden, cores, topics, hidden_count, noise_count, off_topic_count,
          stock_offtopic}
    """
    cores = keyword_seed_cores(keyword)
    seed_key = cores[0] if cores else str(keyword or "")
    topics = keyword_topic_words(keyword)   # v1.0.29) 주제어(일반 꼬리말 제거)
    stock_offtopic = keyword_stock_suffix_noise(keyword)   # v1.0.32) '' 이면 꼬리말이 어울리는 주제
    shown, hidden = [], []
    for raw in rows or []:
        row = dict(raw)
        text = str(row.get("keyword") or "")
        noise = keyword_noise_hit(text, seed_key)
        info = keyword_match(text, cores)
        total = int(row.get("total") or 0)
        row["synthetic"] = keyword_synthetic_hint(text, keyword, autocomplete)
        tiny_synthetic = bool(row["synthetic"] and total < KW_STOCK_SUFFIX_MIN_VOLUME)
        suffix_offtopic = bool(stock_offtopic and keyword_stock_suffix(text))
        if tiny_synthetic or suffix_offtopic:
            row["tier"] = 4
            row["match"] = "억지 조합" if tiny_synthetic else "주제 무관(주식 꼬리말)"
            row["noise"] = noise or row["match"]
        else:
            row["tier"] = 4 if noise else info["tier"]
            row["match"] = KW_TIER_LABELS[row["tier"]]
            row["noise"] = noise
        row["seed_hit"] = bool(info["seed"])
        row["topic_hit"] = keyword_topic_hit(text, topics) if topics else bool(info["seed"])
        (hidden if row["tier"] >= 3 else shown).append(row)

    order = lambda r: (int(r.get("tier") or 0), -int(r.get("total") or 0), str(r.get("keyword") or ""))
    shown.sort(key=order)
    hidden.sort(key=order)

    # v1.0.29) 주제어가 들어 있지 않은 키워드는 표에서 뺀다 — '로봇 관련주'가 '지역화폐' 표에 끼지 않게
    off_topic_count = 0
    if topics:
        off_topic = [r for r in shown if not r.get("topic_hit")]
        for row in off_topic:
            row["match"] = "무관(주제어 없음)"
        off_topic_count = len(off_topic)
        shown = [r for r in shown if r.get("topic_hit")]
        hidden = off_topic + hidden
        hidden.sort(key=order)

    # 주제 관련 키워드가 하나도 없으면(신조어·브랜드) 무관어에서 검색량 높은 것만 보충한다
    if not shown:
        fillers = [
            r for r in hidden
            if not r.get("noise") and re.sub(r"\s+", "", str(r.get("keyword") or "")) not in KW_PURE_GENERIC
        ][:3]
        for row in fillers:
            row["match"] = "기타 연관(보충)"
            shown.append(row)
        hidden = [r for r in hidden if r not in fillers]
        shown.sort(key=order)

    noise_count = sum(1 for r in hidden if r.get("noise"))
    return {
        "rows": shown[: max(1, int(limit or 40))],
        "hidden": hidden,
        "cores": cores,
        "topics": topics,
        "hidden_count": len(hidden),
        "noise_count": noise_count,
        "off_topic_count": off_topic_count,
        "stock_offtopic": stock_offtopic,
    }


def _kw_volume_text(value):
    """검색량 12000 -> '12,000' (표와 같은 느낌으로)"""
    try:
        return "{:,}".format(int(value or 0))
    except (TypeError, ValueError):
        return "0"


def _keyword_is_fragment(kw, kw_norm, ref_norm, topic_norms):
    """주제어를 잘라낸 조각 키워드인지 — '워런버핏 별세' 의 '워런' (v1.0.30).

    - 원 키워드·주제어가 3글자 이상인데 후보가 1~2글자면 조각으로 본다.
    - 후보가 한 낱말인데 주제어 한 낱말보다 짧으면 그 주제어의 앞/뒤 조각이다.
    """
    if not kw_norm:
        return True
    if len(ref_norm) > 2 and len(kw_norm) <= 2:
        return True
    if len(str(kw or "").split()) == 1 and any(len(kw_norm) < len(n) for n in topic_norms):
        return True
    return False


def recommend_keyword(rows, keyword, topics=None, autocomplete=None):
    """검색량 표에서 **지금 바로 쓸 세부 키워드 1개**와 한 줄 이유를 고른다 (v1.0.30).

    고르는 순서(점수 합산):
    - 주제어를 품은 키워드만 (topics 가 있을 때)
    - **조각 키워드 제외** — '워런버핏 별세' 에서 '워런' 같은 1~2글자 낱말,
      주제어 한 낱말보다 짧은 한 낱말은 후보에서 뺀다(`_keyword_is_fragment`).
    - **원 키워드·주제어만 붙인 말은 세부 키워드가 아니다** — 그런 행밖에 없으면
      2글자 조각을 고르지 않고 **입력한 키워드를 그대로** 돌려준다(fallback).
    - 검색량이 500~10,000 인 세부 키워드에 가장 높은 점수 (0·너무 큰 검색량은 감점)
    - 경쟁률(낮음 > 중간 > 높음), 문서÷검색량 비율이 낮을수록 가산
    - 원 키워드 자체보다 내용이 더해진 롱테일('지역화폐 사용처')에 가산

    v1.0.32) '대장주·관련주·테마주·수혜주·주가' 꼬리말이 붙은 말은
      (1) 검색량이 KW_STOCK_SUFFIX_MIN_VOLUME(100) 미만이거나
      (2) 인물·세금·법령·거시 주제(`keyword_stock_suffix_noise`)이거나
      (3) 입력한 말에 꼬리말을 기계적으로 붙인 조합(`keyword_synthetic_hint`)
    이면 고르지 않는다.
    반환: {keyword, reason, volume, competition, docs, ratio, score, fallback}
    """
    seed_raw = str(keyword or "").strip()
    stock_offtopic = keyword_stock_suffix_noise(seed_raw)   # v1.0.32)
    seed_norm = re.sub(r"\s+", "", seed_raw).lower()
    topic_words = [str(t or "").strip() for t in (topics or keyword_topic_words(keyword))]
    topic_norms = [re.sub(r"\s+", "", t).lower() for t in topic_words]
    topic_norms = [t for t in topic_norms if t]
    # 주제어만 붙인 말('지역화폐 관련주' → '지역화폐')도 "원 키워드"로 본다 — 둘 다 세부 키워드는 아니다
    topic_base = "".join(topic_norms)
    ref_norm = topic_base or seed_norm
    best, best_norm, best_score = None, "", None
    looked = 0   # 검색량이 있는 행을 하나라도 봤는지 — 폴백 이유를 가르는 데 쓴다
    for raw in rows or []:
        row = dict(raw or {})
        kw = str(row.get("keyword") or "").strip()
        if not kw or row.get("noise"):
            continue
        if int(row.get("tier") or 0) > 2:
            continue
        if topics and not row.get("topic_hit"):
            continue
        if re.sub(r"\s+", "", kw) in KW_PURE_GENERIC:
            continue
        total = int(row.get("total") or 0)
        if not total or row.get("vol_unknown"):
            continue
        looked += 1
        comp = str(row.get("competition") or "")
        ratio = row.get("ratio")
        # v1.0.30) 2글자 조각('워런')·주제어를 잘라낸 낱말은 후보에서 뺀다
        kw_norm = re.sub(r"\s+", "", kw).lower()
        if _keyword_is_fragment(kw, kw_norm, ref_norm, topic_norms):
            continue
        # v1.0.32) 주식 꼬리말을 붙인 말 — 검색량이 확인되고 주제에 어울릴 때만 고른다
        if keyword_stock_suffix(kw) and (stock_offtopic or total < KW_STOCK_SUFFIX_MIN_VOLUME):
            continue
        if row.get("synthetic"):
            continue
        if kw_norm in {seed_norm, topic_base} or kw_norm == ref_norm:
            continue
        # 세부 키워드다운 것만 — 원 키워드·주제어보다 길거나, 두 낱말 이상
        if len(kw.split()) < 2 and len(kw_norm) <= len(ref_norm):
            continue

        score = 0.0
        # 검색량 — 너무 작으면 안 보이고, 너무 크면 대형 블로그에 밀린다
        if 500 <= total <= 10000:
            score += 3.0
        elif 200 <= total < 500 or 10000 < total <= 30000:
            score += 2.0
        elif 100 <= total < 200:
            score += 1.0
        elif total > 30000:
            score += 0.5
        else:
            score += 0.3
        # 경쟁률
        if comp == "낮음":
            score += 2.0
        elif comp == "중간":
            score += 1.0
        elif comp == "높음":
            score -= 0.5
        # 문서 수 ÷ 검색량 (낮을수록 상위노출이 쉬움)
        try:
            if ratio is not None:
                r = float(ratio)
                if r <= 1:
                    score += 1.2
                elif r <= 3:
                    score += 0.6
                elif r >= 10:
                    score -= 0.8
        except (TypeError, ValueError):
            pass
        # 롱테일 — 원 키워드(입력한 말·주제어)보다 내용이 더해진 말
        if len(kw_norm) > len(ref_norm):
            score += 1.0
        score += 0.2 * max(0, len(kw.split()) - 1)
        # 주제어 뒤에 붙은 일반 꼬리말만 있는 키워드('지역화폐 관련주')는 조금 낮게
        if re.fullmatch(r".{2,}(관련주|테마주|대장주|수혜주|특징주|주가)", kw_norm):
            score -= 0.2

        # 같은 점수면 더 긴(구체적인) 키워드를 고른다
        if (best_score is None or score > best_score + 1e-9
                or (abs(score - best_score) <= 1e-9 and len(kw_norm) > len(best_norm))):
            best, best_norm, best_score = row, kw_norm, score

    if not best:
        reason = ("입력한 키워드가 이미 가장 구체적이라 그대로 씁니다" if looked
                  else "검색량 정보가 없어 입력한 키워드를 그대로 씁니다")
        return {
            "keyword": seed_raw,
            "reason": reason,
            "score": 0.0,
            "fallback": True,
        }

    total = int(best.get("total") or 0)
    comp = str(best.get("competition") or "")
    docs = best.get("docs")
    reason_bits = []
    if total:
        reason_bits.append("월 검색 " + _kw_volume_text(total))
    if comp:
        reason_bits.append("경쟁 " + comp)
    if docs:
        reason_bits.append("문서 " + _kw_volume_text(docs) + "개")
    head = " · ".join(reason_bits)
    tail = "바로 쓰기 좋은 세부 키워드"
    if comp == "낮음" or total >= 500:
        tail = "경쟁 적고 바로 쓰기 좋은 세부 키워드"
    return {
        "keyword": str(best.get("keyword") or "").strip(),
        "reason": (head + " — " + tail) if head else tail,
        "volume": total,
        "competition": comp,
        "docs": docs,
        "ratio": best.get("ratio"),
        "score": round(best_score, 2),
        "fallback": False,
    }


def keyword_hint_cores(keyword):
    """키워드 → 검색광고에 보낼 공백 없는 핵심 시드 (v1.0.6).

    '로봇 테마주' → ['로봇', '로봇테마주']  /  '바이오' → ['바이오']
    """
    raw = str(keyword or "").strip()
    if not raw:
        return []
    out = list(sanitize_hint_keywords([raw]))
    for token in keyword_seed_cores(raw):
        token = searchad_hint_token(token)
        if token and token not in out:
            out.append(token)
    return out


def keyword_hint_groups(keyword, autocomplete=None, article_mode=None):
    """keywordstool 에 넘길 hintKeywords 묶음 — 호출당 5개까지, 공백 없는 토큰만 (v1.0.6).

    v1.0.32) '관련주·주가·대장주·수혜주·테마주'를 기계적으로 붙이던 확장을 **완전히 없앴다**.
    검색광고는 보낸 hint 를 검색량 0~수십으로 그대로 돌려주기 때문에, '워런버핏 별세' 에
    '대장주'를 붙여 보내면 '워런버핏별세대장주' 같은 억지 조합이 표와 추천 키워드에
    올라왔다. 이제 보내는 것은 두 묶음뿐이다:
      1) 사용자가 입력한 말 + 핵심어 + 네이버 자동완성 일반어
      2) 네이버 자동완성 중 주식 맥락어 (사람들이 실제로 검색하는 말)
    주식 꼬리말은 사용자가 직접 붙인다. `article_mode` 는 예전 호출과의 호환을 위해
    받아만 두고, 확장 여부를 가르지 않는다.
    """
    base = str(keyword or "").strip()
    if not base:
        return []
    cores = keyword_hint_cores(base)
    # v1.0.32) '관련주'·'대장주'처럼 주제어 없는 일반어만 남은 핵심어는 보내지 않는다 —
    #          검색량만 잡아먹고 표에는 무관한 행을 데려온다.
    specific = [c for c in cores if re.sub(r"\s+", "", c) not in KW_PURE_GENERIC]
    cores = specific or cores
    autos = []
    for item in autocomplete or []:
        text = str(item or "").strip()
        if text and text != base and text not in autos:
            autos.append(text)
    invest = [a for a in autos if any(_kw_term_hit(a, t) for t in KW_STRONG_TERMS)]
    plain = [a for a in autos if a not in invest]

    def uniq(seq):
        out = []
        for value in seq:
            value = str(value or "").strip()
            if value and value not in out:
                out.append(value)
        return out

    first = sanitize_hint_keywords(uniq(cores + [base] + plain))
    # v1.0.32) 두 번째 묶음은 **자동완성에 실제로 있던 주식 맥락어**만 — 지어낸 꼬리말은 없다
    second = sanitize_hint_keywords(uniq(invest[:5]))
    groups = [first]
    if second and second != first:
        groups.append(second)
    return [g for g in groups if g]


def autocomplete_hint_rows(autocomplete, limit=20):
    """검색량을 못 받을 때 자동완성만으로 세부키워드 표를 채울 행 (v1.0.6)."""
    rows = []
    for item in autocomplete or []:
        text = str(item or "").strip()
        if not text:
            continue
        rows.append(
            {
                "keyword": text,
                "pc": 0,
                "mobile": 0,
                "total": 0,
                "approx": True,
                "competition": "",
                "depth": 0,
                "clicks": 0,
                "docs": None,
                "ratio": None,
                "vol_unknown": True,
            }
        )
        if len(rows) >= max(1, int(limit or 20)):
            break
    return rows


def merge_keyword_rows(row_lists):
    """여러 번 조회한 세부키워드를 키워드 기준으로 합친다(검색량은 큰 값 유지)."""
    merged = {}
    for rows in row_lists or []:
        for row in rows or []:
            key = str(row.get("keyword") or "")
            if not key:
                continue
            current = merged.get(key)
            if current is None or int(row.get("total") or 0) > int(current.get("total") or 0):
                merged[key] = dict(row)
    return list(merged.values())


def fetch_keyword_rows(cfg, keyword, autocomplete=None, article_mode=None):
    """보강 시드까지 넘겨 세부키워드를 모은다.

    v1.0.6) 한 묶음이 거부돼도 분석 전체를 멈추지 않는다 — 다른 묶음을 계속 시도하고,
    전부 실패하면 자동완성 목록으로 표를 메운 뒤 경고만 남긴다.
    v1.0.32) 검색광고에 보내는 말은 `keyword_hint_groups` 가 정한다 — 사용자가 입력한 말 +
    핵심어 + **진짜 자동완성**뿐이다(지어낸 '…대장주' 없음).
    """
    groups = keyword_hint_groups(keyword, autocomplete, article_mode)
    collected, warnings, first_error = [], [], None
    for hints in groups:
        try:
            payload = fetch_keyword_tool(cfg, ",".join(hints))
        except ApiError as exc:
            if first_error is None:
                first_error = exc
            warnings.append(
                "검색광고 조회를 건너뜁니다(%s) — %s" % (", ".join(hints[:2]), exc.message)
            )
            continue
        collected.append(parse_keyword_tool(payload))
    if collected:
        return merge_keyword_rows(collected), warnings
    fallback = autocomplete_hint_rows(autocomplete)
    if fallback:
        warnings.append(
            "검색광고 검색량을 받지 못해 네이버 자동완성 목록으로 표를 채웠습니다. "
            "검색량은 – 로 표시됩니다."
        )
        return fallback, warnings
    if first_error is not None:
        raise first_error
    return [], warnings



# ---------------------------------------------------------------------------
# 2) 네이버 검색 API — 블로그 검색 (문서 수 + 상위 1~3위)
#    apihub : NAVER API HUB (기본값) / legacy : 구 개발자센터
# ---------------------------------------------------------------------------

NAVER_BLOG_API = NAVER_LEGACY_BLOG_API  # v1.0 호환용 이름


def has_naver_open(cfg):
    nv = cfg.get("naver_open") or {}
    return bool(str(nv.get("client_id") or "").strip() and str(nv.get("client_secret") or "").strip())


def fetch_blog_search(cfg, query, display=3, sort="sim"):
    mode = naver_api_mode(cfg)
    if not has_naver_open(cfg):
        raise ApiError(
            "%s 키가 없습니다. [API 설정]에서 Client ID · Client Secret 을 넣으면 "
            "문서 수와 상위 1~3위 분석이 켜집니다. (%s)"
            % (NAVER_API_MODE_LABELS.get(mode, "네이버 검색 API"), naver_key_hint(mode)),
            400,
        )
    nv = cfg.get("naver_open") or {}
    params = {
        "query": query,
        "display": max(1, min(100, int(display))),
        "start": 1,
        "sort": sort,
    }
    if mode == NAVER_MODE_APIHUB:
        params["format"] = "json"
    url = naver_search_endpoint(mode) + "?" + urllib.parse.urlencode(params)
    try:
        data, _ = http_json(url, headers=naver_search_headers(mode, nv), timeout=15)
    except ApiError as e:
        if e.status in (401, 403):
            raise ApiError(
                "%s (발급 방식: %s — [API 설정]의 발급 방식과 키가 맞는지 확인해 주세요)"
                % (e.message, NAVER_API_MODE_LABELS.get(mode, mode)),
                e.status,
                hint=naver_key_hint(mode),
            )
        raise
    record_call("naver_open")
    return data


def clean_naver_text(value):
    text = re.sub(r"<[^>]+>", "", str(value or ""))
    return html_lib.unescape(text).strip()


def parse_blog_items(payload):
    items = []
    for item in (payload or {}).get("items") or []:
        if not isinstance(item, dict):
            continue
        items.append(
            {
                "title": clean_naver_text(item.get("title")),
                "link": str(item.get("link") or ""),
                "description": clean_naver_text(item.get("description")),
                "blogger": clean_naver_text(item.get("bloggername")),
                "postdate": str(item.get("postdate") or ""),
                "excerpt": "",
            }
        )
    try:
        total = int((payload or {}).get("total") or 0)
    except (TypeError, ValueError):
        total = 0
    return {"total": total, "items": items}


def blog_view_url(link):
    m = re.search(r"blog\.naver\.com/([^/?#]+)/(\d{6,})", str(link or ""))
    if m:
        return "https://m.blog.naver.com/PostView.naver?blogId=%s&logNo=%s&navType=by" % (
            m.group(1),
            m.group(2),
        )
    return str(link or "")


def extract_blog_text(html_text):
    if not html_text:
        return ""
    text = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", html_text)
    for marker in ("se-main-container", "postViewArea", "se_component_wrap"):
        idx = text.find(marker)
        if idx > 0:
            seg = text[idx : idx + 400000]
            newline = seg.find("\n")
            if 0 <= newline < 300:
                seg = seg[newline + 1 :]
            text = seg
            break
    # 잘린 태그 조각 제거 ("se-main-container\">" 같은 것)
    gt = text.find(">")
    if 0 <= gt < 200:
        text = text[gt + 1 :]
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</(p|div|h[1-6]|li|blockquote|tr|section)>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html_lib.unescape(text)
    out = []
    for line in text.split("\n"):
        line = re.sub(r"[ \t\u00a0]+", " ", line).strip()
        if not line:
            continue
        if len(line) <= 1:
            continue
        if re.search(r'</?[a-z]|="[^"]*"|class=|style=', line, re.I):
            continue
        out.append(line)
    return "\n".join(out)


def fetch_blog_excerpt(link, limit=1200, timeout=8):
    url = blog_view_url(link)
    if not url.startswith("http"):
        return ""
    try:
        _, text, _ = http_request(url, timeout=timeout, max_bytes=900000)
    except ApiError:
        return ""
    return extract_blog_text(text)[: max(0, int(limit))]


# ---------------------------------------------------------------------------
# 2-A-2) 상위 1~3위 본문 해부 — 파이썬만으로 (v1.0.29)
#   AI 호출 0회, 네이버 검색 API 추가 호출 0회(이미 받는 3장을 더 길게 읽기만 한다).
#   글마다 최대 7,000자를 읽어 글자 수·소제목 흐름·표/Q&A/수치 유무를 뽑고,
#   1~3위 공통점과 빠진 점을 정리해 프롬프트에는 **원문 대신 이 요약**만 넣는다.
#   (예전: 글마다 700자×3=2,100자 원문 덤프 → 지금: 600~900자 요약)
# ---------------------------------------------------------------------------

TOP_POST_BODY_LIMIT = 7000      # 대회 글 한 편에서 읽을 본문 글자 수
TOP_POST_PROMPT_BUDGET = 1500   # 프롬프트에 넣을 해부 블록 최대 글자 수

_SUBHEAD_MARKS = "■▶◆●◇▷▪•※★☞□○◎"
_SENTENCE_TAIL = re.compile(r"(다|요|죠|네요|습니다|니다|이다|했다|한다|았습니다|었습니다)$")
_TOP_ELEMENT_LABELS = (
    ("table", "표"),
    ("qa", "Q&A"),
    ("numbers", "수치"),
    ("risk", "리스크·주의"),
    ("example", "금액 계산 예시"),
    ("link", "링크·출처"),
)


def _post_lines(text):
    return [ln.strip() for ln in normalize_newlines(str(text or "")).split("\n") if ln.strip()]


def _line_is_subhead(line):
    """짧은 줄이 소제목처럼 생겼는지 (마크다운·기호·번호·짧은 명사구)."""
    s = str(line or "").strip()
    if not s or len(s) > 40:
        return False
    if s.startswith("|") or s.count("|") >= 2:   # 표 행은 소제목이 아니다
        return False
    if "http" in s or "@" in s:
        return False
    if s.startswith("#") or s.startswith(">"):
        return True
    if s[0] in _SUBHEAD_MARKS:
        return True
    if re.match(r"^(\d{1,2}[.)]\s*|[①-⑳]\s*|[가-힣][.)]\s*)", s) and len(s) <= 34:
        return not _SENTENCE_TAIL.search(s.rstrip(".!? "))
    if len(s) <= 22 and not re.search(r"[.!?]$", s) and not _SENTENCE_TAIL.search(s):
        return bool(re.search(r"[가-힣]", s)) and "http" not in s and "@" not in s
    return False


def _clean_subhead(line):
    s = re.sub(r"^[#>\-*" + re.escape(_SUBHEAD_MARKS) + r"\s]+", "", str(line or "").strip())
    s = re.sub(r"^\d{1,2}[.)]\s*", "", s)
    s = s.strip(" ])】>")
    return s


def analyze_top_post_text(text, title="", keyword=""):
    """상위 글 본문 하나를 파이썬으로만 해부한다 (AI 0회).

    반환: 글자 수·줄 수·소제목 목록·흐름·수치 개수·표/Q&A/리스크/예시/링크 유무
    """
    raw = normalize_newlines(str(text or ""))
    lines = _post_lines(raw)
    chars = len(re.sub(r"\s+", "", raw))
    subheads = []
    for line in lines:
        if not _line_is_subhead(line):
            continue
        clean = _clean_subhead(line)
        if 2 <= len(clean) <= 24 and clean not in subheads:
            subheads.append(clean)
    numbers = len(
        re.findall(r"\d[\d,.]*\s*(?:%|억|조|원|만|배|개|건|곳|명|포인트|pt|p)(?![가-힣])", raw)
    )
    low = raw.lower()
    return {
        "title": str(title or "").strip(),
        "chars": chars,
        "lines": len(lines),
        "subheads": subheads[:8],
        "subhead_count": len(subheads),
        "flow": " → ".join(subheads[:3]),
        "numbers": numbers,
        "has_table": bool(re.search(r"\|[^\n|]{1,30}\|[^\n|]{1,30}\|", raw))
        or "| --- |" in raw or "|---|" in raw.replace(" ", ""),
        "has_qa": bool(re.search(r"(?m)^\s*(?:Q\s*[.:)]|Q\d|질문\s*[:.])", raw))
        or "자주 묻는 질문" in raw or "q&a" in low,
        "has_risk": any(w in raw for w in ("리스크", "주의", "유의", "위험", "손절", "변수", "반대매매")),
        "has_example": any(w in raw for w in ("예를 들어", "만약", "계산하면", "가정하면", "이라고 치면")),
        "has_link": "http" in low or "blog.naver.com" in low,
    }


def _title_topic_tokens(title):
    out = []
    for token in re.findall(r"[가-힣A-Za-z0-9]{2,}", str(title or "")):
        if token in KW_PURE_GENERIC or token in KW_GENERIC_TAIL or token in KW_TOPIC_STOPWORDS:
            continue
        if token not in out:
            out.append(token)
    return out


def build_competitor_analysis(posts, keyword=""):
    """상위 1~3위 글에 로컬 해부 결과를 붙이고, 공통점·빠진 점·화면용 2~3줄을 만든다.

    반환: (items, summary)
      items   — 글마다 analyze_top_post_text 결과 + rank
      summary — {lines(화면용), common, missing, avg_chars, avg_subheads, elements, count}
    """
    items = []
    for index, post in enumerate([p for p in (posts or []) if isinstance(p, dict)][:3], 1):
        info = post.get("analysis") if isinstance(post.get("analysis"), dict) else None
        if not info:
            info = analyze_top_post_text(
                post.get("excerpt") or post.get("body") or "", post.get("title") or "", keyword
            )
        info = dict(info)
        info["rank"] = index
        info["title"] = str(post.get("title") or "").strip()
        info.setdefault("chars", 0)
        if not info.get("chars"):
            # 본문을 못 읽은 글(차단·타임아웃)은 해부에서 뺀다 — '0자'가 통계를 망치지 않게
            continue
        items.append(info)

    count = len(items)
    summary = {
        "count": count,
        "items": items,
        "avg_chars": int(round(sum(i.get("chars") or 0 for i in items) / count)) if count else 0,
        "avg_subheads": int(round(sum(i.get("subhead_count") or 0 for i in items) / count)) if count else 0,
        "common": [],
        "missing": [],
        "elements": {},
        "lines": [],
    }
    if not count:
        return items, summary

    need = 1 if count == 1 else 2
    for key, label in _TOP_ELEMENT_LABELS:
        hits = 0
        if key == "numbers":
            hits = sum(1 for i in items if int(i.get("numbers") or 0) >= 3)
        else:
            hits = sum(1 for i in items if i.get("has_" + key))
        summary["elements"][key] = hits
        if hits >= need:
            summary["common"].append(label)
        if hits <= (0 if count == 1 else 1):
            summary["missing"].append(label)

    # 제목에서 여러 글에 함께 쓰인 말 (검색 의도 확인)
    token_hits = {}
    for item in items:
        for token in _title_topic_tokens(item.get("title")):
            token_hits[token] = token_hits.get(token, 0) + 1
    summary["title_terms"] = [t for t, n in sorted(token_hits.items(), key=lambda kv: -kv[1]) if n >= need][:5]

    lines = []
    if count:
        lines.append(
            "1~%d위 평균 %s자 · 소제목 평균 %d개 · 표 %d/%d · 수치 %d/%d · Q&A %d/%d"
            % (
                count,
                _kw_volume_text(summary["avg_chars"]),
                summary["avg_subheads"],
                summary["elements"]["table"], count,
                summary["elements"]["numbers"], count,
                summary["elements"]["qa"], count,
            )
        )
        flows = [
            "%d위 %s" % (i["rank"], i.get("flow") or "(소제목 못 찾음)") for i in items
        ]
        flow_line = " · ".join(flows)
        lines.append("흐름: " + _short(flow_line, 160))
        if summary["missing"]:
            lines.append(
                "빠진 점: " + " · ".join(summary["missing"]) + " — 이 부분을 채우면 차별화됩니다"
            )
        elif summary["common"]:
            lines.append("공통: " + " · ".join(summary["common"]) + " — 뻔한 설명은 줄이고 수치·기준으로 더 깊게")
    summary["lines"] = lines
    return items, summary


def competitor_prompt_block(posts, keyword="", total=None, summary=None):
    """AI 프롬프트에 넣을 [상위 1~3위 해부] 블록 — 원문 덤프 대신 압축 요약만."""
    items, summary = build_competitor_analysis(posts, keyword)
    if not items:
        return ""
    block = ["[네이버 블로그 상위 1~3위 해부 — 로컬 분석 요약. 원문 문장은 넣지 않으니 베끼지 않는다]"]
    for item in items:
        marks = []
        marks.append("표" if item.get("has_table") else "표없음")
        marks.append("Q&A" if item.get("has_qa") else "Q&A없음")
        marks.append("수치 %d개" % int(item.get("numbers") or 0))
        if item.get("has_risk"):
            marks.append("리스크")
        block.append(
            "%d위. %s — %s자 · 소제목 %d개 · %s"
            % (
                item["rank"],
                _short(item.get("title") or "", 40),
                _kw_volume_text(item.get("chars")),
                int(item.get("subhead_count") or 0),
                " · ".join(marks),
            )
        )
        if item.get("flow"):
            block.append("   - 흐름: %s" % _short(item["flow"], 80))
    if summary.get("title_terms"):
        block.append("- 1~3위 제목 공통어: %s" % ", ".join(summary["title_terms"]))
    if summary.get("common"):
        block.append("- 1~3위 공통: %s" % " · ".join(summary["common"]))
    if summary.get("missing"):
        block.append("- 빠졌거나 약한 것: %s" % " · ".join(summary["missing"]))
    if total:
        block.append("- 문서 수(경쟁): %s" % _kw_volume_text(total))
    block.append(
        "- 지시: 1~3위가 다룬 뻔한 설명(개념·용어 정리·뉴스 요약)은 줄이고, 빠진 실전 수치·기준"
        "·독자 질문을 채워 차별화하라. 구조만 참고하고 문장은 베끼지 않는다."
    )
    text = "\n".join(block)
    if len(text) > TOP_POST_PROMPT_BUDGET:
        text = text[:TOP_POST_PROMPT_BUDGET].rstrip() + "\n   …(요약 생략)"
    return text


# ---------------------------------------------------------------------------
# 2-B) 내부 링크 자동 동기화 — 내 네이버 블로그 최신 글 (v1.0.2)
#  1순위 : RSS   https://rss.blog.naver.com/{blog_id}.xml   (표준 라이브러리 XML 파서)
#  2순위 : 모바일 글 목록 API  m.blog.naver.com/api/blogs/{blog_id}/post-list
#          (RSS 가 막히거나 글 수가 적을 때 더 채운다. 최대 20개)
#  ※ 네트워크 오류·블로그 ID 미설정이면 조용히 기존 목록을 유지한다(서버는 절대 죽지 않음).
# ---------------------------------------------------------------------------

NAVER_RSS_URL = "https://rss.blog.naver.com/%s.xml"
NAVER_MOBILE_POST_LIST_URL = (
    "https://m.blog.naver.com/api/blogs/%s/post-list?categoryNo=0&itemCount=%d&page=1"
)
LINKS_SYNC_LIMIT = 20   # 한 번에 가져와 병합할 최대 글 수 (15~20)
LINKS_MAX_TOTAL = 80    # 내부 링크 목록 전체 상한 (자동 수집이 목록을 무한히 늘리지 않게)
# 블로그 주소에서 떼어내는 추적용 파라미터
_TRACKING_PARAMS = frozenset(
    [
        "fromRss",
        "trackingCode",
        "navType",
        "widgetType",
        "categoryNo",
        "parentCategoryNo",
        "currentPage",
        "page",
        "directAccess",
        "topReferrer",
        "isFromList",
    ]
)

_LINKS_SYNC_LOCK = threading.Lock()
_AUTO_SYNC_LOCK = threading.Lock()
_HOT_LOCK = threading.Lock()
_AUTO_SYNC_STATE = {"started": False, "done": False}


def normalize_blog_id(value):
    """'trader315' · 'https://blog.naver.com/trader315' · 'trader315.blog.me' → 'trader315'."""
    s = str(value or "").strip()
    if not s:
        return ""
    m = re.search(
        r"blog\.naver\.com/(?:Post(?:List|View)\.naver\?blogId=)?([A-Za-z0-9_.-]+)", s
    )
    if not m:
        m = re.search(r"^(?:https?://)?([A-Za-z0-9_.-]+)\.blog\.(?:me|naver\.com)", s, re.I)
    if m:
        s = m.group(1)
    s = s.strip().strip("/")
    return s if re.fullmatch(r"[A-Za-z0-9_.-]{1,60}", s) else ""


def canonical_blog_url(url, blog_id=""):
    """네이버 블로그 글 주소를 'https://blog.naver.com/{id}/{logNo}' 로 정규화한다.

    RSS 링크에는 ?fromRss=true&trackingCode=rss 가 붙고, 모바일 주소는
    m.blog.naver.com/PostView.naver?blogId=..&logNo=.. 형태라서 그대로 비교하면
    같은 글을 중복으로 보게 된다. 네이버 블로그가 아니면 추적 파라미터만 떼어낸다.
    """
    raw = str(url or "").strip()
    if not raw:
        return ""
    try:
        parsed = urllib.parse.urlparse(raw)
    except ValueError:
        return ""
    host = (parsed.hostname or "").lower()
    if host.endswith("blog.naver.com"):
        m = re.search(r"/([A-Za-z0-9_.-]+)/(\d{4,})(?:/|$)", parsed.path or "")
        if m:
            return "https://blog.naver.com/%s/%s" % (m.group(1), m.group(2))
        qs = urllib.parse.parse_qs(parsed.query)
        bid = normalize_blog_id((qs.get("blogId") or [""])[0])
        log_no = str((qs.get("logNo") or [""])[0]).strip()
        if bid and log_no.isdigit():
            return "https://blog.naver.com/%s/%s" % (bid, log_no)
        if blog_id and re.fullmatch(r"/?[A-Za-z0-9_.-]+/?", parsed.path or ""):
            return "https://blog.naver.com/%s" % normalize_blog_id(blog_id)
        return raw
    if not parsed.scheme:
        return ""
    pairs = [
        (k, v)
        for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
        if k not in _TRACKING_PARAMS
    ]
    return urllib.parse.urlunparse(
        parsed._replace(query=urllib.parse.urlencode(pairs), fragment="")
    )


def _clean_feed_text(value):
    """피드 제목에 섞인 태그·엔티티·과도한 공백을 정리한다."""
    text = re.sub(r"<[^>]+>", "", str(value or ""))
    text = html_lib.unescape(text)
    text = text.replace("\u200b", "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def _feed_date_text(value):
    """RSS pubDate 문자열 또는 모바일 addDate(epoch ms) → 'YYYY-MM-DD HH:MM' (한국 시간)."""
    s = str(value if value is not None else "").strip()
    if not s:
        return ""
    if re.fullmatch(r"\d{10,13}", s):
        ts = float(s) / (1000.0 if len(s) >= 13 else 1.0)
        try:
            return datetime.fromtimestamp(ts, KST).strftime("%Y-%m-%d %H:%M")
        except (OverflowError, OSError, ValueError):
            return ""
    m = re.search(
        r"(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})\s+(\d{1,2}):(\d{2})", s
    )
    if m:
        months = {
            "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
            "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
        }
        month = months.get(m.group(2).lower())
        if month:
            return "%s-%02d-%02d %02d:%s" % (
                m.group(3), month, int(m.group(1)), int(m.group(4)), m.group(5)
            )
    return s[:16]


def parse_blog_rss(xml_text, blog_id=""):
    """네이버 블로그 RSS(2.0) 문자열 → [{'title','url','published','source'}].

    CDATA 는 ElementTree 가 알아서 벗기고, XML 앞에 잡음이 있어도 한 번 더 시도한다.
    형식이 깨졌으면 빈 목록을 돌려준다(예외를 위로 던지지 않는다 — 호출부에서 폴백).
    """
    text = str(xml_text or "").lstrip("\ufeff \r\n\t")
    if not text:
        return []
    root = None
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        idx = text.find("<")
        if idx <= 0:
            return []
        try:
            root = ET.fromstring(text[idx:])
        except ET.ParseError:
            return []
    posts = []
    seen = set()
    for item in root.iter("item"):
        title = _clean_feed_text(item.findtext("title"))
        raw_link = (item.findtext("link") or "").strip() or (item.findtext("guid") or "").strip()
        url = canonical_blog_url(raw_link, blog_id)
        if not url.startswith("http") or url in seen:
            continue
        seen.add(url)
        posts.append(
            {
                "title": title or url,
                "url": url,
                "published": _feed_date_text(item.findtext("pubDate")),
                "source": "rss",
            }
        )
    return posts


def parse_mobile_post_list(payload, blog_id=""):
    """m.blog.naver.com post-list JSON → [{'title','url','published','source'}] (최신순)."""
    result = (payload or {}).get("result") if isinstance(payload, dict) else None
    items = (result or {}).get("items") if isinstance(result, dict) else None
    fallback_id = normalize_blog_id(blog_id)
    posts = []
    seen = set()
    for item in items or []:
        if not isinstance(item, dict):
            continue
        log_no = str(item.get("logNo") or "").strip()
        if not log_no.isdigit():
            continue
        bid = normalize_blog_id(item.get("domainIdOrBlogId")) or fallback_id
        if not bid:
            continue
        url = "https://blog.naver.com/%s/%s" % (bid, log_no)
        if url in seen:
            continue
        seen.add(url)
        title = _clean_feed_text(
            item.get("titleWithInspectMessage") or item.get("title") or item.get("briefContents")
        )
        posts.append(
            {
                "title": title or url,
                "url": url,
                "published": _feed_date_text(item.get("addDate")),
                "source": "mobile",
            }
        )
    return posts


def dedupe_links(links, blog_id=""):
    """같은 글(URL)은 하나만 남긴다. 정규화한 주소를 중복 판단 키로 쓴다."""
    out = []
    seen = set()
    for item in links or []:
        if not isinstance(item, dict):
            continue
        raw_url = str(item.get("url") or "").strip()
        if not raw_url.startswith("http"):
            continue
        key = canonical_blog_url(raw_url, blog_id) or raw_url
        if key in seen:
            continue
        seen.add(key)
        entry = {"title": _clean_feed_text(item.get("title")) or raw_url, "url": raw_url}
        for extra_key in ("published", "source"):
            if item.get(extra_key):
                entry[extra_key] = item[extra_key]
        out.append(entry)
    return out


def merge_internal_links(existing, fetched, limit=LINKS_MAX_TOTAL, blog_id=""):
    """기존 목록(사용자가 직접 넣은 링크)을 그대로 앞에 두고, 새 글만 뒤에 붙인다.

    - 기존 링크의 제목·주소는 손대지 않는다(수동 입력 보존).
    - 중복은 정규화 주소로 걸러낸다.
    - 반환: (병합 목록, 새로 추가된 항목 목록)
    """
    merged = []
    seen = set()
    for item in existing or []:
        if not isinstance(item, dict):
            continue
        raw_url = str(item.get("url") or "").strip()
        if not raw_url.startswith("http"):
            continue
        key = canonical_blog_url(raw_url, blog_id) or raw_url
        if key in seen:
            continue
        seen.add(key)
        merged.append({"title": str(item.get("title") or "").strip() or raw_url, "url": raw_url})
    added = []
    for item in fetched or []:
        if not isinstance(item, dict):
            continue
        raw_url = str(item.get("url") or "").strip()
        key = canonical_blog_url(raw_url, blog_id)
        if not key.startswith("http") or key in seen:
            continue
        seen.add(key)
        entry = {"title": str(item.get("title") or "").strip() or key, "url": key}
        merged.append(entry)
        added.append(entry)
    if limit and len(merged) > limit:
        merged = merged[:limit]
        kept = {l["url"] for l in merged}
        added = [a for a in added if a["url"] in kept]
    return merged, added


def _blog_fetch_error(blog_id, err):
    """불러오기 실패를 블로그 맥락의 한국어 문장으로 바꾼다 (404 = 블로그 ID 오타/비공개)."""
    if getattr(err, "status", 0) == 404:
        return (
            "블로그 ID '%s' 를 찾지 못했습니다. [API 설정] → 블로그 정보의 주소·ID 를 확인해 주세요."
            % blog_id
        )
    return str(getattr(err, "message", err) or err)


def fetch_blog_posts(blog_id=None, limit=LINKS_SYNC_LIMIT, timeout=12):
    """내 블로그 최신 글을 (목록, 출처) 로 돌려준다. 실패하면 ApiError.

    RSS 우선, 글 수가 적으면 모바일 글 목록으로 더 채운다(병합·중복 제거).
    """
    bid = normalize_blog_id(blog_id)
    if not bid:
        raise ApiError(
            "블로그 ID 가 설정되어 있지 않습니다. [API 설정] → 블로그 정보에서 trader315 처럼 넣어 주세요.",
            400,
        )
    try:
        limit = max(1, min(50, int(limit or LINKS_SYNC_LIMIT)))
    except (TypeError, ValueError):
        limit = LINKS_SYNC_LIMIT
    errors = []
    posts = []
    source = ""

    # 1순위 — RSS
    try:
        _, xml_text, _ = http_request(
            NAVER_RSS_URL % urllib.parse.quote(bid, safe=""),
            headers={"Accept": "application/rss+xml, application/xml, text/xml, */*"},
            timeout=timeout,
            max_bytes=1_500_000,
        )
        posts = parse_blog_rss(xml_text, bid)
        if posts:
            source = "rss"
    except ApiError as e:
        errors.append(_blog_fetch_error(bid, e))
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        errors.append(str(e))

    # 2순위 — 모바일 글 목록 (RSS 가 막혔거나 글이 적을 때)
    if len(posts) < limit:
        try:
            url = NAVER_MOBILE_POST_LIST_URL % (
                urllib.parse.quote(bid, safe=""),
                max(20, limit),
            )
            _, body, _ = http_request(
                url,
                headers={
                    "Accept": "application/json, text/plain, */*",
                    "Referer": "https://m.blog.naver.com/%s" % bid,
                },
                timeout=timeout,
                max_bytes=2_000_000,
            )
            more = parse_mobile_post_list(json.loads(body), bid)
            if more:
                posts = dedupe_links(posts + more, bid)
                source = (source + "+mobile") if source else "mobile"
        except ApiError as e:
            errors.append(_blog_fetch_error(bid, e))
        except ValueError:
            errors.append("모바일 글 목록 응답을 읽지 못했습니다.")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            errors.append(str(e))

    if not posts:
        seen_errors = []
        for err in errors:
            if err and err not in seen_errors:
                seen_errors.append(err)
        detail = " ".join(seen_errors) or "글이 없거나 모두 비공개일 수 있습니다."
        raise ApiError("블로그 글을 불러오지 못했습니다. %s" % detail, 502)
    return posts[:limit], source


def fetch_blog_posts_rss(blog_id=None, limit=LINKS_SYNC_LIMIT, timeout=12):
    """[v1.0.2] 내 블로그 최신 글 최대 15~20개의 [{'title','url'}].

    네이버 블로그 RSS(https://rss.blog.naver.com/{blog_id}.xml)를 먼저 읽고,
    부족하면 모바일 글 목록으로 채운다. 실패 시 ApiError(호출부에서 조용히 무시).
    """
    posts, _source = fetch_blog_posts(blog_id, limit=limit, timeout=timeout)
    return [{"title": p["title"], "url": p["url"]} for p in posts]


def links_sync_state():
    """마지막 동기화 결과 (data/links_sync.json). UI 표시용."""
    meta = load_json(LINKS_SYNC_PATH, {})
    if not isinstance(meta, dict):
        meta = {}
    return {
        "blog_id": str(meta.get("blog_id") or ""),
        "synced_at": str(meta.get("synced_at") or ""),
        "ok": bool(meta.get("ok")),
        "count": _safe_int(meta.get("count")),
        "added": _safe_int(meta.get("added")),
        "total": _safe_int(meta.get("total")),
        "source": str(meta.get("source") or ""),
        "error": str(meta.get("error") or ""),
    }


def _safe_int(value, default=0):
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return default


def _save_links_sync_state(state):
    try:
        save_json(
            LINKS_SYNC_PATH,
            {
                "blog_id": str(state.get("blog_id") or ""),
                "synced_at": str(state.get("synced_at") or ""),
                "ok": bool(state.get("ok")),
                "count": _safe_int(state.get("count")),
                "added": _safe_int(state.get("added")),
                "total": _safe_int(state.get("total")),
                "source": str(state.get("source") or ""),
                "error": str(state.get("error") or "")[:400],
            },
        )
    except OSError:
        pass


def sync_internal_links(cfg=None, limit=LINKS_SYNC_LIMIT):
    """내 블로그 최신 글을 내부 링크 목록에 병합해 저장한다 (절대 예외를 던지지 않는다).

    반환: {ok, blog_id, count, added, total, source, synced_at, error, added_urls, links}
    """
    cfg = cfg if isinstance(cfg, dict) else get_config()
    blog_cfg = cfg.get("blog") if isinstance(cfg.get("blog"), dict) else {}
    blog_id = normalize_blog_id(blog_cfg.get("blog_id"))
    current_links = list(cfg.get("links") or [])
    state = {
        "ok": False,
        "blog_id": blog_id,
        "synced_at": now_kst().strftime("%Y-%m-%d %H:%M"),
        "count": 0,
        "added": 0,
        "total": len(current_links),
        "source": "",
        "error": "",
        "added_urls": [],
        "links": current_links,
    }
    with _LINKS_SYNC_LOCK:
        if not blog_id:
            state["error"] = (
                "블로그 ID 가 없어 자동 동기화를 건너뜁니다. "
                "[API 설정] → 블로그 정보에서 trader315 처럼 넣어 주세요."
            )
            _save_links_sync_state(state)
            return state
        try:
            posts, source = fetch_blog_posts(blog_id, limit=limit)
        except ApiError as e:
            # 네트워크·블로그 오류 → 기존 목록 그대로 유지
            state["error"] = e.message
            _save_links_sync_state(state)
            return state
        except Exception as e:  # noqa: BLE001 — 어떤 경우에도 앱은 살아 있어야 한다
            state["error"] = "블로그 글을 불러오는 중 문제가 생겼습니다: %s" % e
            _save_links_sync_state(state)
            return state

        merged, added = merge_internal_links(current_links, posts, LINKS_MAX_TOTAL, blog_id)
        state.update(
            ok=True,
            count=len(posts),
            added=len(added),
            total=len(merged),
            source=source,
            added_urls=[a["url"] for a in added],
            links=merged,
        )
        if added:
            new_cfg = json.loads(json.dumps(cfg, ensure_ascii=False))
            new_cfg["links"] = merged
            try:
                put_config(new_cfg)
                # .env 의 INTERNAL_LINKS 가 config 를 덮어쓰므로 둘을 함께 맞춘다
                sync_env_file(new_cfg)
            except OSError as e:
                state["ok"] = False
                state["error"] = "링크는 가져왔지만 저장하지 못했습니다: %s" % e
        _save_links_sync_state(state)
        return state


def auto_sync_enabled():
    """자동 1회 동기화 사용 여부 (테스트/오프라인용 차단 스위치 BLOG_STUDIO_NO_AUTO_SYNC=1)."""
    flag = str(os.environ.get("BLOG_STUDIO_NO_AUTO_SYNC") or "").strip().lower()
    return flag not in ("1", "true", "yes", "on")


def start_auto_sync():
    """서버 시작/첫 화면 로드 시 백그라운드로 1회만 동기화한다 (논블로킹)."""
    if not auto_sync_enabled():
        return False
    with _AUTO_SYNC_LOCK:
        if _AUTO_SYNC_STATE["started"]:
            return False
        _AUTO_SYNC_STATE["started"] = True

    def worker():
        try:
            sync_internal_links()
        except Exception:  # noqa: BLE001 — 조용히 넘어간다
            pass
        finally:
            with _AUTO_SYNC_LOCK:
                _AUTO_SYNC_STATE["done"] = True

    threading.Thread(target=worker, name="links-sync", daemon=True).start()
    return True


def reset_auto_sync_state():
    """테스트용: 자동 동기화 1회 플래그를 되돌린다."""
    with _AUTO_SYNC_LOCK:
        _AUTO_SYNC_STATE["started"] = False
        _AUTO_SYNC_STATE["done"] = False


# ---------------------------------------------------------------------------
# 2-C) 오늘 뉴스 — 네이버 뉴스 검색 API + 경제지 RSS 폴백 (v1.0.3)
#  - 뉴스 API 는 블로그 검색과 같은 NAVER API HUB(또는 레거시) 키·한도를 씁니다.
#  - 키가 없거나 호출이 막히면 경제지 RSS 제목으로 넘어가서 오늘 핫이슈를 계속 만든다.
# ---------------------------------------------------------------------------

NEWS_DEFAULT_QUERY = "코스피 증시 특징주 테마"
NEWS_EXTRA_QUERY = "증시 테마주 급등"
NEWS_FALLBACK_FEEDS = [
    ("한국경제 증권", "https://www.hankyung.com/feed/finance"),
    ("한국경제 경제", "https://www.hankyung.com/feed/economy"),
    ("연합뉴스 경제", "https://www.yna.co.kr/rss/economy.xml"),
    ("동아일보 경제", "https://rss.donga.com/economy.xml"),
]
HOT_ISSUE_TTL_SEC = 15 * 60  # 같은 결과를 15분은 그대로 쓴다 (버튼을 다시 누르면 새로 긁음)
HOT_ISSUE_LIMIT = 5

PRESS_NAMES = {
    "hankyung.com": "한국경제",
    "mk.co.kr": "매일경제",
    "yna.co.kr": "연합뉴스",
    "chosun.com": "조선일보",
    "donga.com": "동아일보",
    "joins.com": "중앙일보",
    "joongang.co.kr": "중앙일보",
    "sedaily.com": "서울경제",
    "edaily.co.kr": "이데일리",
    "mt.co.kr": "머니투데이",
    "news1.kr": "뉴스1",
    "newsis.com": "뉴시스",
    "etnews.com": "전자신문",
    "fnnews.com": "파이낸셜뉴스",
    "heraldcorp.com": "헤럴드경제",
    "asiae.co.kr": "아시아경제",
    "sbs.co.kr": "SBS",
    "kbs.co.kr": "KBS",
    "mbc.co.kr": "MBC",
    "ytn.co.kr": "YTN",
    "naver.com": "네이버뉴스",
}


def press_name(url, fallback=""):
    """기사 주소의 도메인을 보고 언론사 이름을 붙인다. 모르면 도메인 그대로."""
    try:
        host = (urllib.parse.urlparse(str(url or "")).hostname or "").lower()
    except ValueError:
        host = ""
    if not host:
        return fallback
    for key, name in PRESS_NAMES.items():
        if host == key or host.endswith("." + key):
            return name
    return host[4:] if host.startswith("www.") else host


def _rfc822_ts(value):
    """뉴스 API·RSS 의 pubDate 문자열 → epoch 초 (한국 시간대 무시하고 UTC 기준)."""
    s = str(value or "").strip()
    if not s:
        return 0.0
    try:
        dt = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError, IndexError):
        return 0.0
    if dt is None:
        return 0.0
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=KST)
    return dt.timestamp()


def _ts_text(ts):
    if not ts:
        return ""
    try:
        return datetime.fromtimestamp(ts, KST).strftime("%Y-%m-%d %H:%M")
    except (OverflowError, OSError, ValueError):
        return ""


def clean_news_text(value):
    """뉴스 제목·요약의 <b> 태그·엔티티·말줄임표를 정리한다."""
    text = re.sub(r"<[^>]+>", "", str(value or ""))
    text = html_lib.unescape(text)
    text = text.replace("\u200b", "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def parse_news_items(payload, limit=0):
    """네이버 뉴스 검색 응답(API HUB·레거시 동일 형태) → 기사 목록.

    반환: [{title, link, original, description, press, pub_text, ts}]
    """
    items = (payload or {}).get("items") if isinstance(payload, dict) else None
    out = []
    seen = set()
    for item in items or []:
        if not isinstance(item, dict):
            continue
        title = clean_news_text(item.get("title"))
        link = str(item.get("link") or "").strip()
        original = str(item.get("originallink") or "").strip()
        url = original or link
        if not title or not url:
            continue
        key = re.sub(r"\s+", "", title)
        if key in seen:
            continue
        seen.add(key)
        ts = _rfc822_ts(item.get("pubDate"))
        out.append(
            {
                "title": title,
                "link": link or original,
                "original": original,
                "description": clean_news_text(item.get("description"))[:220],
                "press": press_name(url),
                "pub_text": _ts_text(ts),
                "ts": ts,
            }
        )
        if limit and len(out) >= limit:
            break
    return out


def fetch_news_search(cfg, query, display=5, sort="date", timeout=15, mode=None):
    """네이버 뉴스 검색 (블로그 검색과 같은 키·발급 방식). 실패하면 ApiError."""
    cfg = cfg if isinstance(cfg, dict) else get_config()
    if not has_naver_open(cfg):
        raise ApiError(
            "%s 키가 없어 뉴스 검색을 건너뜁니다. [API 설정]에서 넣으면 최신 뉴스가 함께 붙습니다."
            % NAVER_API_MODE_LABELS.get(naver_api_mode(cfg), "네이버 검색 API"),
            400,
        )
    nv = cfg.get("naver_open") or {}
    use_mode = normalize_naver_api_mode(mode or nv.get("naver_api_mode"))
    params = {
        "query": str(query or "").strip(),
        "display": max(1, min(100, int(display or 5))),
        "start": 1,
        "sort": "date" if str(sort).lower() != "sim" else "sim",
    }
    if use_mode == NAVER_MODE_APIHUB:
        params["format"] = "json"
    url = naver_news_endpoint(use_mode) + "?" + urllib.parse.urlencode(params)
    try:
        payload, _ = http_json(url, headers=naver_search_headers(use_mode, nv), timeout=timeout)
    except ApiError as e:
        if e.status in (401, 403) and use_mode == NAVER_MODE_APIHUB:
            raise ApiError(
                "%s\n· NAVER API HUB Application 에 '뉴스' 검색을 체크했는지, Client ID/Secret 이 맞는지 확인해 주세요."
                % e.message,
                status=e.status,
            )
        raise
    record_call("naver_open")
    return payload


def parse_news_rss(xml_text, press=""):
    """경제지 RSS → 기사 목록 (parse_news_items 와 같은 형태)."""
    text = str(xml_text or "").lstrip("\ufeff \r\n\t")
    if not text:
        return []
    root = None
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        idx = text.find("<")
        if idx <= 0:
            return []
        try:
            root = ET.fromstring(text[idx:])
        except ET.ParseError:
            return []
    out = []
    for item in root.iter("item"):
        title = clean_news_text(item.findtext("title"))
        link = (item.findtext("link") or "").strip()
        if not title or not link.startswith("http"):
            continue
        ts = _rfc822_ts(item.findtext("pubDate"))
        out.append(
            {
                "title": title,
                "link": link,
                "original": link,
                "description": clean_news_text(item.findtext("description"))[:220],
                "press": press_name(link) or press,
                "pub_text": _ts_text(ts),
                "ts": ts,
            }
        )
    return out


def fetch_news_rss(feeds=None, timeout=10):
    """경제지 RSS 여러 개를 병렬로 읽어 최신순으로 합친다. 전부 실패하면 ApiError."""
    feeds = feeds or NEWS_FALLBACK_FEEDS

    def one(feed):
        label, url = feed
        try:
            _, body, _ = http_request(
                url,
                headers={"Accept": "application/rss+xml, application/xml, text/xml, */*"},
                timeout=timeout,
                max_bytes=1_500_000,
            )
            return label, parse_news_rss(body, label)
        except ApiError:
            return label, []
        except Exception:  # noqa: BLE001 — 피드 하나가 깨져도 나머지로 계속
            return label, []

    items = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for _label, rows in pool.map(one, feeds):
            items.extend(rows)
    seen = set()
    merged = []
    for item in sorted(items, key=lambda x: -float(x.get("ts") or 0)):
        key = re.sub(r"\s+", "", item.get("title") or "")
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(item)
    if not merged:
        raise ApiError("경제지 RSS 에서도 오늘 뉴스를 읽지 못했습니다.", 502)
    return merged


# ---------------------------------------------------------------------------
# 2-D) 이슈 뉴스 팩트 검색 (v1.0.15)
#
#  '내 생각 · 꼭 들어갈 내용' 에 사용자가 적은 이슈(예: "스페이스X 블룸에너지",
#  "텍사스 데이터센터")를 검색 쿼리 1~3개로 뽑아, 원고를 쓰기 **전에** 네이버 뉴스 검색
#  API + 구글 뉴스 RSS 로 실제 기사 제목·발행일·요약을 모은다.
#   - 모은 기사는 프롬프트 맨 앞 [실제 뉴스 팩트] 블록으로 들어가고, 기사에 없는 수치
#     (특히 사용자가 '800억인가?' 처럼 물음표로 적은 숫자)는 쓰지 말라고 강제한다.
#   - 기사를 못 찾으면 숫자를 지어내지 않고 '확인 불가'로 처리하게 한다.
#   - 검색이 실패해도 원고 생성은 그대로 진행된다(서버는 절대 죽지 않는다).
# ---------------------------------------------------------------------------

GOOGLE_NEWS_RSS_URL = "https://news.google.com/rss/search?q=%s&hl=ko&gl=KR&ceid=KR:ko"
ISSUE_NEWS_MAX_QUERIES = 3
ISSUE_NEWS_DISPLAY = 5
ISSUE_NEWS_MAX_ITEMS = 6
# v1.0.21) 최근 기사를 우선 보여주는 창(45일)과, 아예 버리는 상한(1년)을 나눈다.
ISSUE_NEWS_MAX_AGE_DAYS = 45
ISSUE_NEWS_HARD_MAX_AGE_DAYS = 365
ISSUE_QUERY_MAX_TOKENS = 4
# v1.0.21) 구글 뉴스 RSS 는 최근 14일 조건을 붙여 오래된 기사가 섞이지 않게 한다.
GOOGLE_NEWS_RECENT_DAYS = 14
GOOGLE_NEWS_RECENT_QUALIFIER = "when:%dd" % GOOGLE_NEWS_RECENT_DAYS

# v1.0.21) '어제나온'·'오늘'·'최근' 같은 시간표현 — 검색어가 아니다.
ISSUE_TIME_WORDS = (
    "어젯밤", "어제", "오늘", "내일", "최근", "방금", "요즘", "이번", "지난", "당일", "현재",
    "그제", "엊그제", "올해", "작년", "내년", "아까", "방금전",
)

# v1.0.21) '7조원'·'18%' 처럼 규모를 나타내는 숫자+단위는 검색어로 쓴다.
#           (불확실한 숫자 — '인가'·'?'·'아마' — 는 그 전에 지운다. '2021년' 같은 연도는 제외)
ISSUE_NUMBER_KEYWORD_UNITS = (
    "조원", "억원", "만원", "천원", "조", "억", "만", "천", "원", "달러", "엔", "위안",
    "%", "퍼센트", "MW", "GW", "kW", "개", "명", "곳", "대", "척", "톤", "배",
)
ISSUE_NUMBER_KEYWORD_RE = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)(%s)" % "|".join(re.escape(u) for u in ISSUE_NUMBER_KEYWORD_UNITS)
)

# 지시문·군더더기 — 검색어로 쓰면 기사가 안 잡히는 말
ISSUE_NOISE_WORDS = set(
    """
    시작해줘 시작해 시작하자 시작으로 시작은 시작 좌음 써줘 써주세요 써봐 써줄래 적어줘 적어 넣어줘 넣어 넣자 빼줘 고쳐줘
    바꿔줘 찾아서 찾아줘 찾아봐 찾아 확인해줘 확인 정확하게 정확히 실제로 실제 뉴스로 기사로 알려줘 해줘 해주세요
    부탁해 느낌으로 스타일로 식으로 마무리 도입부 도입 처음 본문 글 글감 내용 부분 관점 생각 느낌 스타일
    그리고 그다음 그리고는 또한 한편 근데 그런데 그래서 하지만 요즘 최근 오늘 어제 이번 지난
    뉴스 기사 보도 소식 발표 관련 이슈 테마 이야기 얘기 질문 궁금 한번 다시 좀 잘 더 또 막 매우 아주
    그거 이거 저거 그것 이것 뭔가 약간 정도 그냥 이렇게 저렇게 어떻게 무엇 왜 언제 어디
    사실 금액 대비 수준 아무 말도 말 없이 있는 없는
    """.split()
)

# 토큰 끝에 붙은 조사 — 떼어 낸다(긴 것부터)
ISSUE_PARTICLES = (
    "에서는", "에게서", "이라고", "이라는", "으로서", "으로써", "에게는", "으로는", "까지는",
    "부터는", "보다는", "에서도", "이라고는", "이랑", "에는", "에도", "에만", "이라", "라는",
    "으로", "에서", "에게", "하고", "이며", "이고", "은", "는", "이", "가", "을", "를",
    "에", "의", "도", "만", "와", "과", "로", "나", "랑",
)

# 동사·형용사 꼬리 — 검색어가 될 수 없다
ISSUE_VERB_ENDINGS = (
    "해줘", "해요", "합니다", "했습니다", "하자", "해서", "하면", "하게", "하고", "한다",
    "됐다", "된다", "입니다", "이다", "같다", "싶다", "보자", "나서",
    "나선", "이어", "하며", "지만", "면서", "려고", "다면", "라면", "인가", "일까",
    "없이", "없는", "있는", "되는", "하는", "넣고", "되고", "보고", "주고", "가고", "오고",
    "받고", "인데", "하는데", "는데",
    # v1.0.21) '늘린다는'·'내린다' 처럼 서술어로 끝나는 낱말은 검색어가 아니다
    "다는", "한다", "된다", "린다", "난다", "온다", "간다", "준다", "든다", "졌다", "났다",
    "왔다", "줬다", "냈다", "들어", "이었다", "였다", "했습니다",
)

# 어느 나라·지역 이름 — 다른 낱말과 짝지어 검색어를 만든다 ("텍사스" + "데이터센터")
ISSUE_PLACE_WORDS = set(
    """
    미국 중국 일본 유럽 인도 대만 독일 프랑스 영국 캐나다 멕시코 브라질 사우디 러시아 우크라이나
    이스라엘 이란 텍사스 캘리포니아 뉴욕 워싱턴 실리콘밸리 서울 부산 대구 인천 광주 대전 울산 세종
    경기 강원 충북 충남 전북 전남 경북 경남 제주 한국 국내 해외 글로벌
    """.split()
)
ISSUE_PLACE_SUFFIXES = ("주", "시", "도")

# 산업·이슈 낱말 꼬리 — 지역과 짝지을 때 우선한다
ISSUE_DOMAIN_SUFFIXES = (
    "데이터센터", "연료전지", "반도체", "배터리", "중공업", "태양광", "자동차", "플랫폼",
    "센터", "에너지", "전지", "전자", "조선", "바이오", "제약", "로봇", "원전", "풍력",
    "공장", "수주", "납품", "공급", "투자", "정책", "세금", "관세", "금리", "실적",
    "매출", "영업이익", "가격", "요금", "전력", "발전", "수출", "계약", "인수", "합병",
    "상장", "공모", "유상증자", "감원", "파업", "화재", "소송", "규제", "허가",
)

# 숫자 + 단위 ("800억", "18%", "100MW")
ISSUE_NUMBER_RE = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*(조|억|만|천|원|달러|엔|위안|%|퍼센트|MW|GW|kW|개|명|곳|대|척|톤|배|년|개월|일|분기)"
)
# 숫자 뒤에 붙는 불확실 표시 ("800억인가", "800억쯤", "800억 정도")
ISSUE_UNCERTAIN_TAIL_RE = re.compile(
    r"^\s*(?:인가|인가요|인듯|인듯한|인지|일까|일지|쯤|정도|가량|아마|같|듯|쯤은|에서|선)"
)
ISSUE_UNCERTAIN_WORDS = ("아마", "아마도", "기억", "가물", "잘 모르", "정확히 모르", "아닌가", "인가")


def _issue_number_keyword(tok):
    """'7조원'·'18%' 처럼 숫자+단위는 검색어로 돌려주고, 나머지 숫자는 ""."""
    match = ISSUE_NUMBER_KEYWORD_RE.fullmatch(str(tok or "").strip())
    if not match:
        return ""
    return re.sub(r"\s+", "", match.group(1) + match.group(2))


def _issue_time_word(tok):
    """'어제나온'·'오늘이슈'처럼 시간표현으로 시작하는 낱말은 검색어가 아니다 (v1.0.21)."""
    tok = str(tok or "")
    if tok in ISSUE_TIME_WORDS:
        return True
    return any(tok.startswith(word) and len(tok) - len(word) <= 2 for word in ISSUE_TIME_WORDS)


def _issue_token(raw):
    """메모 낱말 하나 → 검색어로 쓸 수 있는 핵심어(없으면 "")."""
    tok = str(raw or "").strip()
    if not tok:
        return ""
    # v1.0.21) '어제나온'·'최근' 같은 시간표현은 지운다.
    if _issue_time_word(tok):
        return ""
    # 숫자로 시작하는 말 — '7조원' 같은 규모 표현만 살리고('2021년'·'3' 같은 숫자는 버린다)
    if re.match(r"^\d", tok):
        return _issue_number_keyword(tok)
    for particle in ISSUE_PARTICLES:
        if tok.endswith(particle) and len(tok) - len(particle) >= 2:
            tok = tok[: -len(particle)]
            break
    if _issue_time_word(tok):
        return ""
    if any(tok.endswith(end) for end in ISSUE_VERB_ENDINGS) and len(tok) <= 7:
        return ""
    if tok.endswith("고") and len(tok) <= 3:
        return ""
    if len(tok) < 2 or tok in ISSUE_NOISE_WORDS:
        return ""
    if tok[0].isdigit():
        return ""
    return tok


def _issue_place_word(tok):
    """지역 이름이면 다듬은 형태를 돌려준다('텍사스주' → '텍사스'). 아니면 ""."""
    tok = str(tok or "")
    if tok in ISSUE_PLACE_WORDS:
        return tok
    for suffix in ISSUE_PLACE_SUFFIXES:
        if tok.endswith(suffix) and len(tok) - len(suffix) >= 2:
            stem = tok[: -len(suffix)]
            if stem in ISSUE_PLACE_WORDS:
                return stem
    return ""


def uncertain_memo_numbers(memo):
    """메모에서 사용자가 '?'·'~인가'·'~쯤'으로 적은 불확실한 숫자 목록.

    예) "텍사스주에 800억인가 그거" → ["800억"]
    """
    text = str(memo or "")
    out = []
    for match in ISSUE_NUMBER_RE.finditer(text):
        tail = text[match.end(): match.end() + 8]
        head = text[max(0, match.start() - 8): match.start()]
        uncertain = bool(ISSUE_UNCERTAIN_TAIL_RE.match(tail))
        if not uncertain:
            # 같은 절에 물음표나 '아마'·'기억' 같은 말이 있으면 불확실로 본다
            window = head + match.group(0) + tail
            uncertain = ("?" in window) or any(word in window for word in ISSUE_UNCERTAIN_WORDS)
        raw = match.group(1) + match.group(2)
        raw = re.sub(r"\s+", "", raw)
        if uncertain and raw not in out:
            out.append(raw)
    return out


# v1.0.16) 메모에 '?'·'~인가'로 적힌 숫자는 프롬프트에서 이 표시를 붙여 1차 생성부터 유입을 줄인다
UNCERTAIN_NUMBER_NOTE = "(미검증 수치—실제 기사에 없으면 절대 쓰지 말 것)"


def mark_uncertain_memo_numbers(memo, marker=UNCERTAIN_NUMBER_NOTE):
    """메모의 불확실 숫자 뒤에 '(미검증 수치—실제 기사에 없으면 절대 쓰지 말 것)' 을 붙인다.

    예) "텍사스주에 800억인가 그거" → "텍사스주에 800억(미검증 수치—…)인가 그거"
    이미 표시가 붙은 숫자는 두 번 붙이지 않는다.
    """
    text = str(memo or "")
    if not text.strip():
        return text
    for number in sorted(uncertain_memo_numbers(text), key=len, reverse=True):
        if not number:
            continue
        out = []
        idx = 0
        while True:
            pos = text.find(number, idx)
            if pos < 0:
                out.append(text[idx:])
                break
            out.append(text[idx:pos])
            out.append(number)
            after = text[pos + len(number): pos + len(number) + len(marker) + 2]
            if not after.startswith(marker):
                out.append(marker)
            idx = pos + len(number)
        text = "".join(out)
    return text


def _issue_queries_rule_based(memo, limit=ISSUE_NEWS_MAX_QUERIES):
    """규칙 기반 검색어 추출 — Gemini 가 없거나 실패해도 이것만으로 동작한다."""
    text = str(memo or "")
    if not text.strip():
        return []
    # 불확실한 숫자는 검색어에서 지운다 (그 숫자로 검색하면 엉뚱한 기사가 잡힌다)
    for number in uncertain_memo_numbers(text):
        text = text.replace(number, " ")
    sentences = re.split(r"(?:[.?!。\n]+|그리고|그다음|또한|한편)", text)
    clusters = []
    for sentence in sentences:
        words = []
        for raw in re.findall(r"[0-9가-힣A-Za-z][0-9가-힣A-Za-z]*", sentence):
            tok = _issue_token(raw)
            if not tok:
                continue
            place = _issue_place_word(tok)
            words.append(place or tok)
        if words:
            clusters.append(words)
    domain_pool = []
    for index, cluster in enumerate(clusters):
        for word in cluster:
            if word in ISSUE_PLACE_WORDS:
                continue
            score = max([len(suffix) for suffix in ISSUE_DOMAIN_SUFFIXES if word.endswith(suffix)] or [0])
            if score:
                domain_pool.append((score, index, word))
    # 꼬리가 길게 맞는 낱말을 먼저 쓴다 ("블룸에너지" 보다 "데이터센터" 를 고른다)
    domain_pool.sort(key=lambda row: (-row[0], -row[1]))
    queries = []
    for cluster in clusters:
        heads = cluster[:ISSUE_QUERY_MAX_TOKENS]
        # 지역 이름 하나만 남은 조각은 다른 조각의 산업 낱말과 짝지어 검색어를 만든다
        if len(heads) == 1 and heads[0] in ISSUE_PLACE_WORDS:
            pair = next((word for _score, _idx, word in domain_pool if word != heads[0]), "")
            if pair:
                heads = [heads[0], pair]
        query = " ".join(heads).strip()
        if len(query) < 2 or query in queries:
            continue
        queries.append(query)
        if len(queries) >= limit:
            break
    return queries


def issue_search_queries(cfg, memo, keyword=""):
    """메모 → (검색어 1~3개, 'rule').

    v1.0.21) 원고 1편 = Gemini 1회를 지키기 위해 이슈 뉴스 검색어 추출에는 Gemini 를 쓰지 않는다.
    로컬 정제 규칙(_issue_queries_rule_based)만으로 핵심 키워드를 뽑는다.
    cfg·keyword 는 호출부와의 모양을 맞추기 위해서만 받는다.
    """
    return _issue_queries_rule_based(memo), "rule"


def _issue_relaxed_query(query):
    """'지역화폐 7조원' → '지역화폐' — 0건일 때 1회 완화할 앞 핵심 명사 (v1.0.21)."""
    for tok in re.findall(r"[0-9가-힣A-Za-z][0-9가-힣A-Za-z]*", str(query or "")):
        if len(tok) >= 2 and not tok[0].isdigit():
            return tok
    return ""


def parse_google_news_rss(xml_text):
    """구글 뉴스 RSS → 기사 목록 (parse_news_items 와 같은 형태). 키가 필요 없다."""
    text = str(xml_text or "").lstrip("\ufeff \r\n\t")
    if not text:
        return []
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        idx = text.find("<")
        if idx <= 0:
            return []
        try:
            root = ET.fromstring(text[idx:])
        except ET.ParseError:
            return []
    out = []
    for item in root.iter("item"):
        title = clean_news_text(item.findtext("title"))
        link = (item.findtext("link") or "").strip()
        if not title or not link.startswith("http"):
            continue
        source = clean_news_text(item.findtext("source"))
        if source and title.endswith(" - " + source):
            title = title[: -(len(source) + 3)].strip()
        # 구글 뉴스 요약은 제목을 그대로 다시 붙이는 경우가 많다 → 제목과 겹치면 지운다
        description = clean_news_text(item.findtext("description"))[:220]
        if description.startswith(title):
            description = description[len(title):].strip(" -|·,\t")
        if description == source:
            description = ""
        ts = _rfc822_ts(item.findtext("pubDate"))
        out.append(
            {
                "title": title,
                "link": link,
                "original": link,
                "description": description,
                "press": source or press_name(link),
                "pub_text": _ts_text(ts),
                "ts": ts,
            }
        )
    return out


def fetch_google_news_rss(query, timeout=10):
    """구글 뉴스 RSS 검색 — 키가 없어도 된다. 실패하면 ApiError.

    v1.0.21) 오래된 기사가 앞에 오지 않게 `when:14d`(최근 14일)를 붙인다.
    사용자가 검색어에 when: 을 직접 적었으면 건드리지 않는다.
    """
    text = str(query or "").strip()
    if not text:
        return []
    if "when:" not in text.lower():
        text = "%s %s" % (text, GOOGLE_NEWS_RECENT_QUALIFIER)
    url = GOOGLE_NEWS_RSS_URL % urllib.parse.quote(text, safe="")
    try:
        _, body, _ = http_request(
            url,
            headers={"Accept": "application/rss+xml, application/xml, text/xml, */*"},
            timeout=timeout,
            max_bytes=1_500_000,
        )
    except ApiError:
        raise
    record_call("google_news")
    return parse_google_news_rss(body)


def _issue_row_hits(item, query):
    """검색어 낱말 중 몇 개가 제목·요약에 들어 있는지."""
    tokens = [t for t in re.findall(r"[가-힣A-Za-z][가-힣A-Za-z0-9]*", str(query or "")) if len(t) >= 2]
    if not tokens:
        return 0
    haystack = (str(item.get("title") or "") + " " + str(item.get("description") or "")).lower()
    return sum(1 for token in tokens if token.lower() in haystack)


def merge_issue_news(
    items,
    max_items=ISSUE_NEWS_MAX_ITEMS,
    max_age_days=ISSUE_NEWS_MAX_AGE_DAYS,
    hard_max_age_days=ISSUE_NEWS_HARD_MAX_AGE_DAYS,
):
    """여러 검색어·여러 출처의 기사 → 중복 제거 + 검색어 적중도·최신순.

    최근 max_age_days 안의 기사를 우선하고, 그런 기사가 없을 때만 그보다 오래된 기사로 채운다.
    v1.0.21) hard_max_age_days(1년)를 넘긴 기사는 아예 버린다 — 2021·2024년 엉뚱한 기사가
    '최신 뉴스'로 올라오던 문제를 막는다.
    """
    by_key = {}
    for item in items or []:
        if not isinstance(item, dict):
            continue
        key = re.sub(r"[^0-9A-Za-z가-힣]", "", str(item.get("title") or ""))[:80].lower()
        if not key:
            continue
        prev = by_key.get(key)
        if prev is None:
            by_key[key] = item
            continue
        # 같은 기사가 여러 검색어에 걸리면 적중도·시각을 더 좋은 쪽으로 합친다
        prev["_hits"] = max(int(prev.get("_hits") or 0), int(item.get("_hits") or 0))
        if float(item.get("ts") or 0) > float(prev.get("ts") or 0):
            prev["ts"] = item.get("ts")
            prev["pub_text"] = item.get("pub_text") or prev.get("pub_text")
    cut = time.time() - max_age_days * 86400
    hard_cut = time.time() - max(1, int(hard_max_age_days or ISSUE_NEWS_HARD_MAX_AGE_DAYS)) * 86400
    fresh, old = [], []
    for item in by_key.values():
        ts = float(item.get("ts") or 0)
        if ts and ts < hard_cut:
            continue  # 1년 넘은 기사는 버린다
        (fresh if (not ts or ts >= cut) else old).append(item)
    pool = fresh or old
    # 검색어 낱말을 많이 담은 기사를 먼저 보여준다(같으면 최신순)
    pool.sort(key=lambda x: (-int(x.get("_hits") or 0), -float(x.get("ts") or 0)))
    limit = int(max_items or ISSUE_NEWS_MAX_ITEMS)
    return [{k: v for k, v in item.items() if k != "_hits"} for item in pool[:limit]]


def fetch_issue_news_facts(cfg=None, memo="", keyword="", timeout=10):
    """'내 생각' 이슈 → 실제 뉴스 팩트. 절대 예외를 밖으로 던지지 않는다(원고 생성 보호).

    반환: {queries, query_source, items, sources, warnings, uncertain}
    """
    cfg = cfg if isinstance(cfg, dict) else get_config()
    facts = {
        "queries": [],
        "query_source": "",
        "relaxed_query": "",
        "items": [],
        "sources": [],
        "warnings": [],
        "uncertain": uncertain_memo_numbers(memo),
    }
    memo_text = str(memo or "").strip()
    if not memo_text:
        return facts
    try:
        queries, how = issue_search_queries(cfg, memo_text, keyword)
    except Exception as exc:  # noqa: BLE001 — 검색어 추출이 실패해도 원고는 쓴다
        facts["warnings"].append("이슈 검색어를 뽑지 못했습니다: %s" % str(exc)[:120])
        return facts
    facts["queries"] = queries
    facts["query_source"] = how
    if not queries:
        facts["warnings"].append(
            "'내 생각'에서 뉴스 검색어를 찾지 못했습니다. 실제 기사 없이 쓰므로 수치를 만들지 않습니다."
        )
        return facts
    items, sources = _collect_issue_news(cfg, queries, facts["warnings"], timeout=timeout)
    facts["items"] = merge_issue_news(items)
    facts["sources"] = sources
    # v1.0.21) 0건이면 '지역화폐 7조원' → '지역화폐' 처럼 앞 핵심 명사로 1회만 완화해 다시 찾는다.
    if not facts["items"] and queries:
        relaxed = _issue_relaxed_query(queries[0])
        if relaxed and relaxed not in queries:
            facts["relaxed_query"] = relaxed
            more, more_sources = _collect_issue_news(cfg, [relaxed], facts["warnings"], timeout=timeout)
            if more:
                items.extend(more)
                for name in more_sources:
                    if name not in facts["sources"]:
                        facts["sources"].append(name)
                facts["items"] = merge_issue_news(items)
                facts["warnings"].append(
                    "검색어로 기사가 없어 '%s'로 1회 넓혀 다시 찾았습니다." % relaxed
                )
    if not facts["items"]:
        facts["warnings"].append(
            "이슈에 대한 실제 기사를 찾지 못했습니다. 기사에 없는 수치를 지어내지 말고 확인된 사실만 씁니다."
        )
    return facts


def _collect_issue_news(cfg, queries, warnings=None, timeout=10):
    """검색어 목록 → (기사 목록, 사용한 출처).

    네이버 뉴스는 sort=date(최신순), 구글 뉴스 RSS 는 when:14d 로 최근 기사를 먼저 본다.
    검색어 낱말이 하나도 안 걸린 기사는 리스트에서 뺀다.
    """
    warnings = warnings if isinstance(warnings, list) else []
    items, sources = [], []

    def scored(rows, query):
        """검색어 낱말이 하나라도 걸린 기사만 남기고, 몇 개 걸렸는지 붙인다."""
        out = []
        for source_row in rows or []:
            hits = _issue_row_hits(source_row, query)
            if hits <= 0:
                continue
            row = dict(source_row)
            row["_hits"] = hits
            out.append(row)
        return out

    for query in list(queries or []):
        try:
            rows = scored(fetch_google_news_rss(query, timeout=timeout), query)
            if rows:
                items.extend(rows)
                if "google_news" not in sources:
                    sources.append("google_news")
        except ApiError as e:
            warnings.append("구글 뉴스 검색 실패(%s): %s" % (query, e.message))
        if has_naver_open(cfg):
            try:
                rows = scored(
                    parse_news_items(
                        fetch_news_search(cfg, query, display=ISSUE_NEWS_DISPLAY, sort="date", timeout=timeout)
                    ),
                    query,
                )
                if rows:
                    items.extend(rows)
                    if "naver_news" not in sources:
                        sources.append("naver_news")
            except ApiError as e:
                warnings.append("네이버 뉴스 검색 실패(%s): %s" % (query, e.message))
    return items, sources


def issue_news_prompt_block(facts):
    """[실제 뉴스 팩트] 프롬프트 블록. 검색 결과가 없어도 '지어내지 말라'는 규칙은 넣는다."""
    facts = facts if isinstance(facts, dict) else {}
    items = [i for i in (facts.get("items") or []) if isinstance(i, dict)]
    queries = [str(q).strip() for q in (facts.get("queries") or []) if str(q).strip()]
    uncertain = [str(u).strip() for u in (facts.get("uncertain") or []) if str(u).strip()]
    block = ["[실제 뉴스 팩트 — 원고를 쓰기 전에 검색해 확인한 기사. 이 블록의 사실이 가장 우선한다]"]
    if queries:
        block.append("- 검색어: " + " / ".join(queries))
    if items:
        block.append("- 확인된 기사 (이 이슈에 가장 맞는 기사부터):")
        for index, item in enumerate(items[:ISSUE_NEWS_MAX_ITEMS], 1):
            head = str(item.get("title") or "").strip()
            when = str(item.get("pub_text") or "").strip()
            press = str(item.get("press") or "").strip()
            tail = " ".join(x for x in (press, when) if x)
            block.append("%d) %s%s" % (index, head, ("  (" + tail + ")") if tail else ""))
            summary = str(item.get("description") or "").strip()
            if summary:
                block.append("   - %s" % _short(summary, 180))
    else:
        block.append("- 검색 결과가 없습니다. 이 이슈에 대해 확인된 기사가 없습니다.")
    block.append("[사실 규칙 — 어기면 실패]")
    block.append("- 위 기사에 적힌 기업명·수치·날짜만 쓴다. 위 기사에 없는 숫자·발언·사건은 만들지 않는다.")
    block.append("- 도입은 위 기사의 확인된 사실로 바로 시작한다. 기사가 없으면 이슈를 단정하지 말고 확인되지 않았다고 쓴다.")
    block.append(
        "- 사용자가 '?', '~인가', '아마', '~쯤'으로 적은 숫자는 사실이 아니다. 그대로 옮겨 적지 말고, "
        "위 기사에서 확인된 수치로 바꾸거나 숫자를 빼고 쓴다."
    )
    if uncertain:
        block.append(
            "- 사용자가 불확실하게 적은 숫자: %s → 기사에 없으면 본문에 절대 쓰지 않는다."
            % ", ".join(uncertain)
        )
    block.append(
        "- '실측해서 공개하겠습니다'·'모두 공개하겠습니다'·'끝까지 읽어보시면' 같은 예고 문장으로 도입을 맺지 않는다."
    )
    return "\n".join(block)


def api_issue_news(body):
    """POST /api/issue-news — 원고 생성 전에 '내 생각' 이슈의 실제 기사를 미리 보여준다."""
    cfg = get_config()
    body = body if isinstance(body, dict) else {}
    facts = fetch_issue_news_facts(cfg, body.get("memo") or "", body.get("keyword") or "")
    facts["usage"] = usage_summary(cfg)
    facts["has_naver"] = has_naver_open(cfg)
    return facts


# --- 핫이슈 키워드 추출 ------------------------------------------------------

HOT_STOPWORDS = set(
    """
    증시 주식 주가 종목 종목들 투자 투자자 시장 시장은 오늘 어제 이번 지난 관련 상승 하락 급등 급락 마감 장중 장초
    최고 최저 기록 전망 분석 전문가 개미 개미들 증권 증권가 목표가 매수 매도 공시 실적 영업이익 순이익 대표 회장
    사장 이사 대통령 정부 국회 우리 지금 예정 가능 필요 때문 정도 경우 사실 문제 상황 영향 발표 결정 확인
    추가 진행 마련 또한 그리고 하지만 그런데 이제 다시 모두 이날 당시 이후 현재 지난해 올해 내년 오전 오후
    시간 하루 한달 만에 동안 기자 뉴스 속보 단독 종합 포토 영상 인터뷰 기획 특집 오늘의 시선
    복귀 돌아오자 회복 반등 부진 우려 기대 경고 조언 쇼크 반전 랠리 크래시 변동 매력 상승세 하락세 최악 돌파
    붕괴 논란 갈등 확대 축소 둔화 개선 악화 전환 진단 관측 전격 만장일치 효과 영향력 구간 흐름 움직임
    이유 배경 가능성 필요성 중요성 의미 수준 규모 한때 결국 여전히 벌써 이미 곧 또 왜 어떻게 무엇
    사람 사람들 관계 회사 기업 그룹 대형 주요 국내 해외 글로벌 세계 미국 일본 중국 유럽 한국 서울
    하루 종일 새벽 아침 점심 저녁 밤 주말 평일 연초 연말 분기 상반기 하반기 기록적 사상 최대치 최소치
    경제계 인사 알립니다 게시판 사설 칼럼 기고 비즈워치 재계팀 포토뉴스 화보 특별기획
    질주 급증 폭증 폭등 폭락 급감 강타 들썩 훈풍 냉기 낙폭 상승폭 하락폭 오름세 내림세
    부각 주목 기대감 실망 경계 탈환 안착 회복세 발표된 드러나 들먹
    """.split()
)

# v1.0.4) 너무 뭉뚱그린 증시 일반어 — 5선 칩에서는 실제 테마·종목·이슈 뒤로 밀린다
HOT_GENERIC_TERMS = set(
    """
    특징주 코스피 코스닥 증시 주식 주가 종목 종목별 테마 테마주 관련주 대장주 수혜주
    상한가 급등주 급등 급락 반등 투자 투자자 시장 시황 마감 장중 장초 장마감 증권 증권가
    뉴욕증시 미증시 미국증시 국내증시 주간 시초가 종가 추천 매매 매수 매도 전망 진단
    """.split()
)
HOT_VERB_ENDINGS = (
    "하자", "되자", "오자", "어서", "해서", "하며", "지만", "면서", "려고", "다면", "라면",
    "합니다", "했습니다", "됩니다", "입니다", "이다", "였다", "한다", "됐다", "된다", "된다",
    "보자", "같다", "싶다", "나서", "나선", "이어", "이어서", "으로", "에서", "까지", "부터",
)
# v1.0.6) 뉴스 지면 머리글·기사 틀에서 반복되는 말 — 핫이슈 칩으로 쓸 수 없다
#  (실제 사례: '특징주와 테마주'(기사 10건) · '시장분석 특징주와'(기사 9건) 가 5선에 올라와
#   눌렀을 때 검색광고가 400 을 돌려주고 반도체·바이오 같은 진짜 주제가 밀렸다)
HOT_SECTION_NOISE = set(
    """
    시장분석 증시분석 시황분석 증시요약 시황요약 마감시황 장마감시황 장중시황 장중특징주
    특징주와 특징주와테마주 테마주와 오늘의특징주 오늘의시황 증시포인트 마감포인트
    시장포인트 종목분석 종목진단 종목별시황 시장전망 증시전망 마감전망 특징주분석
    국내증시 해외증시 마감집계 증시캘린더 오늘장마감 장전시황 마감리포트 시장리포트
    특징주모음 특징주정리 시황정리 마감정리 증시정리
    """.split()
)
# 조사 — '특징주와'·'르네상스은' 처럼 붙은 말을 떼어 보고 일반어인지 판단한다
HOT_PARTICLES = (
    "이라고", "에서는", "에게서", "으로서", "으로써", "에서", "으로", "까지", "부터", "보다",
    "처럼", "마다", "에게", "에는", "에도", "로는", "이나", "인데", "라면", "다면",
    "은", "는", "이", "가", "을", "를", "의", "에", "와", "과", "도", "로", "만", "랑",
)


def _hot_core_word(word):
    """'특징주와' → '특징주' — 붙은 조사를 떼어 본다(2글자 이상 남을 때만)."""
    word = str(word or "").strip()
    for particle in HOT_PARTICLES:
        if word.endswith(particle) and len(word) - len(particle) >= 2:
            return word[: -len(particle)]
    return word


def hot_keyword_noise_reason(keyword):
    """핫이슈 칩·분석 시드로 못 쓸 말이면 이유를 돌려준다 (v1.0.6).

    '' 이면 그대로 쓸 수 있다.
      - 'section' : '특징주와 테마주'·'시장분석 특징주와' 처럼 지면 머리글·일반어만 모인 말
      - 'generic' : '특징주'·'코스피' 처럼 단어 하나가 증시 일반어인 말 (진짜 주제가 없을 때만 뒤에서 채움)
    """
    text = re.sub(r"\s+", " ", str(keyword or "")).strip()
    if not text:
        return "section"
    joined = re.sub(r"\s+", "", text)
    if joined in HOT_SECTION_NOISE:
        return "section"
    parts = [p for p in text.split(" ") if p]
    if len(parts) > 1:
        # 한 낱말이라도 내용어(반도체·로봇·국무회의)가 있으면 쓸 수 있다
        return "section" if all(_hot_word_noise(p) for p in parts) else ""
    word = parts[0] if parts else ""
    if word in HOT_SECTION_NOISE or _hot_core_word(word) in HOT_SECTION_NOISE:
        return "section"
    return "generic" if _hot_word_noise(word) else ""


def hot_keyword_is_noise(keyword):
    """핫이슈 칩·분석 시드로 보낼 수 없는 말인지."""
    return bool(hot_keyword_noise_reason(keyword))


def _hot_word_noise(word):
    """낱말 하나가 지면 머리글·일반어인지 ('특징주와'·'시장분석'·'마감시황').

    단어 하나짜리 판단에는 쓰지 않는다 — '특징주' 같은 일반어는 진짜 주제가 모자랄 때 쓴다.
    """
    word = str(word or "").strip()
    if not word or len(word) < 2:
        return True
    if word in HOT_STOPWORDS or word in HOT_GENERIC_TERMS or word in HOT_SECTION_NOISE:
        return True
    if word.endswith(HOT_VERB_ENDINGS):
        return True
    core = _hot_core_word(word)
    return core != word and (
        core in HOT_STOPWORDS or core in HOT_GENERIC_TERMS or core in HOT_SECTION_NOISE
    )
HOT_THEMES = [
    ("반도체", ["반도체"]), ("메모리", ["메모리", "D램", "DRAM", "낸드"]), ("HBM", ["HBM"]),
    ("파운드리", ["파운드리"]), ("엔비디아", ["엔비디아", "NVIDIA"]), ("삼성전자", ["삼성전자", "삼전"]),
    ("SK하이닉스", ["SK하이닉스", "하이닉스", "하닉"]), ("2차전지", ["2차전지", "이차전지", "배터리"]),
    ("로봇", ["로봇", "휴머노이드"]), ("바이오", ["바이오", "제약", "신약"]), ("방산", ["방산", "방위산업"]),
    ("원전", ["원전", "SMR"]), ("조선", ["조선"]), ("건설", ["건설"]), ("철강", ["철강"]),
    ("자동차", ["자동차", "현대차", "기아"]), ("화장품", ["화장품", "뷰티"]), ("엔터", ["엔터", "K팝", "하이브"]),
    ("게임", ["게임"]), ("AI", ["AI", "인공지능", "챗GPT", "LLM"]), ("전력", ["전력", "전선", "변압기"]),
    ("구리", ["구리"]), ("리튬", ["리튬"]), ("우주항공", ["우주", "항공우주"]), ("수소", ["수소"]),
    ("태양광", ["태양광"]), ("풍력", ["풍력"]), ("비트코인", ["비트코인", "가상자산", "코인"]),
    ("코스피", ["코스피"]), ("코스닥", ["코스닥"]), ("나스닥", ["나스닥"]),
    ("뉴욕증시", ["뉴욕증시", "美증시", "미국증시"]), ("환율", ["환율", "원달러", "달러"]),
    ("금리", ["금리", "한국은행", "연준"]), ("유가", ["원유", "WTI"]),
    ("부동산", ["부동산", "집값", "전세", "아파트"]), ("IPO", ["IPO", "공모주"]),
    ("공매도", ["공매도"]), ("증안펀드", ["증안펀드"]), ("사이드카", ["사이드카", "서킷브레이커"]),
    ("배당", ["배당"]), ("자사주", ["자사주"]), ("M&A", ["M&A", "인수합병"]), ("ETF", ["ETF"]),
    ("관세", ["관세", "트럼프"]), ("중국", ["중국"]), ("데이터센터", ["데이터센터"]),
]
HOT_TOKEN_KO = re.compile(r"[가-힣]{2,8}")
HOT_TOKEN_EN = re.compile(r"[A-Za-z][A-Za-z0-9&.\-]{1,10}")
HOT_WORD = re.compile(r"[가-힣]{1,8}")


def clean_hot_title(value):
    text = re.sub(r"<[^>]+>", "", str(value or ""))
    text = html_lib.unescape(text)
    text = re.sub(r"[\[\]<>“”\"'‘’]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _generic_token(token):
    return token in HOT_STOPWORDS or len(token) < 2 or token.endswith(HOT_VERB_ENDINGS)


def _alias_hit(alias, title):
    """영문 약어(AI·HBM)는 단어 경계로, 한글은 그대로 포함 여부로 본다. (AIDC ≠ AI)"""
    alias = str(alias or "")
    if not alias:
        return False
    if re.fullmatch(r"[A-Za-z0-9&.\-]+", alias):
        return bool(re.search(r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9])", title, re.I))
    return alias in title


def _hot_bigrams(title):
    words = HOT_WORD.findall(title)
    out = set()
    for a, b in zip(words, words[1:]):
        if 3 <= len(a) + len(b) <= 10:
            out.add(a + " " + b)
    return out


def _bad_bigram_part(token):
    """'경제계 인사'·'시장분석 특징주와'처럼 라벨·일반어가 섞인 bigram 을 걸러낸다. (이름 '황' 같은 1글자는 통과)"""
    token = str(token or "")
    if token in HOT_STOPWORDS or token in HOT_GENERIC_TERMS or token in HOT_SECTION_NOISE:
        return True
    if token.endswith(HOT_VERB_ENDINGS):
        return True
    # '특징주와'·'마감시황은' 처럼 조사가 붙어 일반어가 된 말도 걸러낸다 (v1.0.6)
    core = _hot_core_word(token)
    return core != token and (
        core in HOT_STOPWORDS or core in HOT_GENERIC_TERMS or core in HOT_SECTION_NOISE
    )


def extract_hot_keywords(titles, limit=HOT_ISSUE_LIMIT):
    """오늘 뉴스 제목들 → 핵심 이슈/테마 키워드 (외부 라이브러리 없이).

    - 테마 사전에 걸리는 말은 가산점(2.5)을 준다. (반도체·로봇·원전 …)
    - 사전에 없어도 여러 제목에 반복되는 고유명사(기업·인물)를 1.0 씩 모은다.
    - '젠슨 황'처럼 붙어 다니는 두 단어는 bigram 으로 묶어 3회 이상이면 1.2 씩.
    - 일반 명사·동사 어미는 걸러내고, 한 키워드가 다른 키워드에 포함되면 하나만 남긴다.
    반환: [{keyword, score, hits, titles}] (점수 높은 순)
    """
    clean = [clean_hot_title(t) for t in (titles or [])]
    clean = [t for t in clean if t]
    if not clean:
        return []
    scores = {}
    samples = {}
    token_hits = {}
    part_hits = {}
    bigram_hits = {}
    for title in clean:
        for word in set(HOT_WORD.findall(title)):
            part_hits[word] = part_hits.get(word, 0) + 1
        for canon, aliases in HOT_THEMES:
            if any(_alias_hit(a, title) for a in aliases):
                scores[canon] = scores.get(canon, 0) + 2.5
                samples.setdefault(canon, []).append(title)
        for token in set(HOT_TOKEN_KO.findall(title)) | set(HOT_TOKEN_EN.findall(title)):
            if _generic_token(token):
                continue
            token_hits[token] = token_hits.get(token, 0) + 1
            scores[token] = scores.get(token, 0) + 1.0
            samples.setdefault(token, []).append(title)
        for bigram in _hot_bigrams(title):
            bigram_hits[bigram] = bigram_hits.get(bigram, 0) + 1
            samples.setdefault(bigram, []).append(title)
    for bigram, count in bigram_hits.items():
        if count < 3:
            continue
        left, _, right = bigram.partition(" ")
        # '경제계 인사'처럼 라벨·일반명사가 섞인 조합은 버리고, 반복되는 이름만 살린다
        if _bad_bigram_part(left) or _bad_bigram_part(right):
            continue
        if min(part_hits.get(left, 0), part_hits.get(right, 0)) < 2:
            continue
        scores[bigram] = max(scores.get(bigram, 0), count * 1.2)
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    # 종목·테마·이슈가 있으면 그쪽을 먼저 채우고, 뭉뚱그린 증시 일반어는 뒤로 민다.
    # v1.0.6) '특징주와 테마주'·'시장분석 특징주와' 같은 지면 머리글 조합은 아예 버린다.
    concrete, generic = [], []
    for keyword, score in ranked:
        reason = hot_keyword_noise_reason(keyword)
        if reason == "section":
            continue
        if reason == "generic" or keyword in HOT_GENERIC_TERMS:
            generic.append((keyword, score))
        else:
            concrete.append((keyword, score))
    picked = []
    for keyword, score in concrete + generic:
        if any(keyword in p["keyword"] or p["keyword"] in keyword for p in picked):
            continue
        titles_hit = []
        for sample in samples.get(keyword, []):
            if sample not in titles_hit:
                titles_hit.append(sample)
        picked.append(
            {
                "keyword": keyword,
                "score": round(float(score), 1),
                "hits": len(titles_hit),
                "titles": titles_hit[:2],
            }
        )
        if len(picked) >= max(1, int(limit or HOT_ISSUE_LIMIT)):
            break
    return picked


# --- 오늘 핫이슈 조립 · 캐시 --------------------------------------------------


def _is_today(ts):
    if not ts:
        return False
    try:
        return datetime.fromtimestamp(float(ts), KST).date() == now_kst().date()
    except (OverflowError, OSError, ValueError):
        return False


def hot_issue_cache():
    """data/hot_issues.json 에 마지막으로 저장한 핫이슈 (없으면 None)."""
    raw = load_json(HOT_ISSUE_PATH, {})
    if not isinstance(raw, dict) or not raw.get("as_of"):
        return None
    saved_ts = float(raw.get("saved_ts") or 0)
    payload = dict(raw)
    payload["fresh"] = bool(saved_ts and (time.time() - saved_ts) < HOT_ISSUE_TTL_SEC)
    payload["cached"] = True
    payload.setdefault("issues", [])
    payload.setdefault("headlines", [])
    payload.setdefault("warnings", [])
    return payload


def _save_hot_issue_cache(payload):
    try:
        data = dict(payload)
        data.pop("fresh", None)
        data.pop("cached", None)
        data["saved_ts"] = time.time()
        save_json(HOT_ISSUE_PATH, data)
    except OSError:
        pass


def hot_issues_cached_only():
    """화면을 처음 열 때 네트워크 없이 보여줄 마지막 결과."""
    cached = hot_issue_cache()
    if cached:
        return cached
    return {
        "ok": False,
        "as_of": "",
        "source": "",
        "source_label": "",
        "issues": [],
        "headlines": [],
        "warnings": [],
        "cached": True,
        "empty": True,
    }


def fetch_hot_issues(cfg=None, force=False):
    """오늘 핫이슈 5선. 버튼을 연달아 눌러도 뉴스 API 를 중복으로 때리지 않게 한 번에 하나만 돈다."""
    with _HOT_LOCK:
        return _fetch_hot_issues_locked(cfg, force)


def _fetch_hot_issues_locked(cfg=None, force=False):
    """오늘 핫이슈 5선. 뉴스 API → (실패·부족 시) 경제지 RSS → 그래도 없으면 ApiError."""
    cfg = cfg if isinstance(cfg, dict) else get_config()
    cached = hot_issue_cache()
    if cached and cached.get("fresh") and not force:
        return cached

    warnings = []
    items = []
    sources = []
    if has_naver_open(cfg):
        try:
            items = parse_news_items(fetch_news_search(cfg, NEWS_DEFAULT_QUERY, display=30, sort="date"))
            sources.append("naver_news")
        except ApiError as e:
            warnings.append("네이버 뉴스 검색을 쓰지 못했습니다: %s" % e.message)
    else:
        warnings.append(
            "%s 키가 없어 경제지 RSS 로 핫이슈를 만듭니다. [API 설정]에서 키를 넣으면 네이버 뉴스 기준이 됩니다."
            % NAVER_API_MODE_LABELS.get(naver_api_mode(cfg), "네이버 검색 API")
        )

    if len(items) < 8:
        try:
            rss_items = fetch_news_rss()
            known = {re.sub(r"\s+", "", i["title"]) for i in items}
            for row in rss_items:
                key = re.sub(r"\s+", "", row["title"])
                if key not in known:
                    known.add(key)
                    items.append(row)
            sources.append("rss")
        except ApiError as e:
            warnings.append("경제지 RSS 도 읽지 못했습니다: %s" % e.message)

    if not items:
        raise ApiError(
            "오늘 뉴스를 가져오지 못했습니다. 인터넷 연결을 확인하고 다시 눌러 주세요.",
            502,
            hint="뉴스 API 키·권한이 없으면 경제지 RSS 로 자동 전환됩니다.",
        )

    todays = [i for i in items if _is_today(i.get("ts"))]
    pool = todays if len(todays) >= 8 else items
    issues = extract_hot_keywords([i["title"] for i in pool], HOT_ISSUE_LIMIT)
    for issue in issues:
        links = []
        for title in issue.get("titles", []):
            row = next((i for i in pool if i["title"] == title), None)
            if row:
                links.append({"title": row["title"], "link": row["link"], "press": row.get("press", "")})
        issue["links"] = links

    if not sources:
        source_label = ""
    elif "naver_news" in sources and "rss" in sources:
        source_label = "네이버 뉴스 + 경제지 RSS"
    elif "naver_news" in sources:
        source_label = "네이버 뉴스 검색 API"
    else:
        source_label = "경제지 RSS (네이버 뉴스 키 없음/실패)"

    headlines = [
        {"title": i["title"], "link": i["link"], "press": i.get("press", ""), "pub_text": i.get("pub_text", "")}
        for i in pool[:8]
    ]
    payload = {
        "ok": bool(issues),
        "as_of": now_kst().strftime("%Y-%m-%d %H:%M"),
        "source": "+".join(sources),
        "source_label": source_label,
        "issues": issues,
        "headlines": headlines,
        "checked": len(pool),
        "today_count": len(todays),
        "warnings": warnings,
        "cached": False,
    }
    if issues:
        _save_hot_issue_cache(payload)
    return payload


# ---------------------------------------------------------------------------
# 2-C-2) 정책·거시 빅이슈 속보 — 4갈래 쿼리 · 24시간 · 클러스터링 (v1.0.5)
#  - 국무회의·주가부양·공매도·배당세제·연준·관세처럼 "증시를 통째로 흔드는" 뉴스를
#    4갈래 쿼리로 모아, 최근 24시간(밤사이 포함) 기사만 남긴다.
#  - 제목 핵심어 겹침(Jaccard)으로 같은 사건을 다룬 기사를 한 장의 카드로 묶고,
#    여러 언론사가 동시에 다룬 순서로 Top 5~7개만 보여준다.
#  - 뉴스 API 키가 없거나 실패하면 경제지 RSS 로 폴백한다. (서버는 절대 죽지 않는다)
# ---------------------------------------------------------------------------

MACRO_QUERIES = (
    "국무회의 주식 코스피",
    "주가부양 금융위 간담회",
    "공매도 배당 세제 코스피",
    "미국 증시 연준 관세",
)
MACRO_DISPLAY = 20          # 쿼리당 가져올 기사 수
MACRO_WINDOW_HOURS = 24     # 밤사이를 포함한 기본 창
MACRO_WINDOW_EXTENDED = 48  # 24시간 안에 기사가 너무 적을 때만 넓힌다
MACRO_POOL_MIN = 6          # 이보다 적으면 48시간 → 전체로 창을 넓힌다
MACRO_TOP_MIN = 5
MACRO_TOP_MAX = 7
MACRO_CLUSTER_MIN_SIM = 0.30  # Jaccard 임계값 — 같은 사건으로 묶을 최소 겹침
MACRO_ARTICLES_PER_CARD = 10
MACRO_NEWS_TTL_SEC = 15 * 60      # GET 캐시 유효시간 (자동 감지는 15분마다 강제 재수집)
MACRO_NEWS_INTERVAL_SEC = 15 * 60  # 백그라운드 자동 감지 주기 (900초)

# 네이버 뉴스 키가 없을 때 쓰는 경제지 RSS (정책·정치·증시면을 함께 본다)
MACRO_FALLBACK_FEEDS = [
    ("한국경제 경제", "https://www.hankyung.com/feed/economy"),
    ("한국경제 증권", "https://www.hankyung.com/feed/finance"),
    ("연합뉴스 경제", "https://www.yna.co.kr/rss/economy.xml"),
    ("연합뉴스 정치", "https://www.yna.co.kr/rss/politics.xml"),
    ("매일경제 증권", "https://www.mk.co.kr/rss/50200011/"),
]

# RSS 폴백은 "증시를 흔드는 정책" 기사만 남긴다 (일반 경제·정치 기사로 카드가 묻히지 않게)
MACRO_STRONG_TERMS = (
    "국무회의", "주가부양", "주가 부양", "부양책", "금융위", "금융당국", "금감원", "공매도",
    "배당", "세제", "세금", "법인세", "상속세", "양도세", "증권거래세", "거래세", "밸류업",
    "상법", "자사주", "증안펀드", "연준", "FOMC", "금리", "국채", "환율", "관세", "외국인",
    "규제", "자본시장법", "공시", "상장", "IPO", "배당소득", "ISA", "트럼프", "백악관",
    "재무부", "한국은행", "금투협", "선물위원회", "증선위",
)
MACRO_WEAK_TERMS = (
    "정부", "국회", "정책", "펀드", "무역", "주식", "주가", "증시", "코스피", "코스닥", "증권",
)
MACRO_MARKET_TERMS = (
    "코스피", "코스닥", "증시", "주가", "주식", "증권", "외국인", "기관", "환율", "금리",
    "국채", "공매도", "배당",
)

MACRO_MAJOR_PRESS = (
    "연합뉴스", "한국경제", "매일경제", "서울경제", "이데일리", "머니투데이", "뉴스1", "뉴시스",
    "조선일보", "중앙일보", "동아일보", "파이낸셜뉴스", "헤럴드경제", "아시아경제", "SBS", "KBS",
    "MBC", "YTN",
)

MACRO_TOKEN_KO = re.compile(r"[가-힣]{2,10}")
MACRO_TOKEN_EN = re.compile(r"[A-Za-z][A-Za-z0-9&.\-]{1,12}")
# 제목에 붙은 조사(…과·…은·…에)를 떼어낸다 — 단, 테마·일반어 사전에 있는 말은 그대로 둔다
MACRO_PARTICLES = tuple(
    sorted(
        (
            "으로서", "으로써", "에서는", "에게서", "이라고", "에서", "으로", "까지", "부터", "보다",
            "처럼", "마다", "에게", "에는", "에도", "과의", "와의", "로는", "이나", "인데", "라면",
            "다면", "면서", "지만", "은", "는", "이", "가", "을", "를", "의", "에", "와", "과",
            "도", "로", "만", "나", "랑",
        ),
        key=len,
        reverse=True,
    )
)
MACRO_PROTECTED = set(HOT_GENERIC_TERMS) | {canon for canon, _al in HOT_THEMES}
MACRO_PROTECTED |= {alias for _c, aliases in HOT_THEMES for alias in aliases}
# 키워드 칩·분석 주제로 쓰기에는 너무 약한 동작어 (상승폭·탈환·가동 …)
MACRO_WEAK_KEYWORDS = set(
    """
    상승폭 하락폭 탈환 안착 안착시 안착시도 사자 매수세 확대 축소 가동 지정 발표 결정 논의 추진 검토 시행 도입
    전망 우려 기대 반등 급등 급락 상승 하락 강세 약세 기록 돌파 붕괴 논란 가능 영향 마감 부진 회복
    급반등 반등세 상승세 하락세 복귀 귀환 기준 안착시
    """.split()
)
# 고유명사가 하나도 없을 때 분석 주제로 쓸 말의 우선순위
MACRO_FALLBACK_ORDER = (
    "코스피", "코스닥", "증시", "공매도", "배당", "금리", "환율", "관세", "연준", "금융위",
    "국무회의", "외국인", "주가", "주식", "증권",
)
# 클러스터링에서는 '증시·코스피·특징주' 같은 시장 일반어를 빼고 고유한 말만 겹침으로 본다
MACRO_CLUSTER_DROP = set(HOT_GENERIC_TERMS) | set(
    """
    속보 단독 종합 기자 뉴스 오늘 밤사이 장중 마감 발표 확인 관련 대한 위해 이번 지난 예정 가능
    우려 기대 전망 분석 진단 종합뉴스 포토 영상 인터뷰 특집 사설 칼럼 오전 오후 새벽 아침 저녁
    """.split()
)

_MACRO_LOCK = threading.Lock()
_MACRO_WATCH_LOCK = threading.Lock()
_MACRO_WATCH = {
    "started": False,
    "thread": None,
    "stop": None,
    "last_run": "",
    "last_ok": None,
    "last_error": "",
    "runs": 0,
    "started_at": "",
}


def macro_watch_enabled():
    """자동 감지 사용 여부 (테스트/오프라인용 차단 스위치 BLOG_STUDIO_NO_MACRO_WATCH=1)."""
    flag = str(os.environ.get("BLOG_STUDIO_NO_MACRO_WATCH") or "").strip().lower()
    return flag not in ("1", "true", "yes", "on")


def macro_watch_interval():
    """자동 감지 주기(초). 테스트에서는 BLOG_STUDIO_MACRO_INTERVAL 로 줄인다."""
    raw = str(os.environ.get("BLOG_STUDIO_MACRO_INTERVAL") or "").strip()
    if raw:
        try:
            return max(1, int(float(raw)))
        except (TypeError, ValueError):
            pass
    return MACRO_NEWS_INTERVAL_SEC


def _macro_interval_label(seconds):
    seconds = max(1, int(seconds or MACRO_NEWS_INTERVAL_SEC))
    if seconds >= 60 and seconds % 60 == 0:
        return "%d분마다" % (seconds // 60)
    return "%d초마다" % seconds


def _macro_mark_run(ok, error=""):
    with _MACRO_WATCH_LOCK:
        _MACRO_WATCH["runs"] = int(_MACRO_WATCH.get("runs") or 0) + 1
        _MACRO_WATCH["last_ok"] = bool(ok)
        _MACRO_WATCH["last_error"] = str(error or "")[:300]
        _MACRO_WATCH["last_run"] = now_kst().strftime("%Y-%m-%d %H:%M:%S")


def macro_watch_state():
    """자동 감지 상태 (UI 의 '자동 감지 ON (15분마다)' 표시용)."""
    with _MACRO_WATCH_LOCK:
        snap = dict(_MACRO_WATCH)
    thread = snap.get("thread")
    interval = macro_watch_interval()
    return {
        "enabled": macro_watch_enabled(),
        "started": bool(snap.get("started")),
        "running": bool(thread is not None and thread.is_alive()),
        "interval_sec": interval,
        "interval_label": _macro_interval_label(interval),
        "last_run": str(snap.get("last_run") or ""),
        "last_ok": snap.get("last_ok"),
        "last_error": str(snap.get("last_error") or ""),
        "runs": int(snap.get("runs") or 0),
        "started_at": str(snap.get("started_at") or ""),
    }


def start_macro_watch(interval=None):
    """서버가 켜져 있는 동안 15분마다 정책·거시 속보를 다시 모으는 데몬 스레드."""
    if not macro_watch_enabled():
        return False
    wait_sec = float(interval) if interval is not None else float(macro_watch_interval())
    wait_sec = max(1.0, wait_sec)
    with _MACRO_WATCH_LOCK:
        thread = _MACRO_WATCH.get("thread")
        if thread is not None and thread.is_alive():
            return False
        stop = threading.Event()
        _MACRO_WATCH["stop"] = stop
        _MACRO_WATCH["started"] = True
        _MACRO_WATCH["started_at"] = now_kst().strftime("%Y-%m-%d %H:%M:%S")

    def worker():
        # 시작하자마자 1회 (밤사이 뉴스 확보) → 그 다음부터 15분마다
        while not stop.is_set():
            try:
                fetch_macro_breaking_news(force=True)
                _macro_mark_run(ok=True)
            except Exception as e:  # noqa: BLE001 — 어떤 경우에도 스레드는 살아 있어야 한다
                _macro_mark_run(ok=False, error=str(e) or e.__class__.__name__)
            if stop.wait(wait_sec):
                break

    thread = threading.Thread(target=worker, name="macro-news-watch", daemon=True)
    with _MACRO_WATCH_LOCK:
        _MACRO_WATCH["thread"] = thread
    thread.start()
    return True


def stop_macro_watch(timeout=5.0):
    """자동 감지 중지 (테스트·종료용)."""
    with _MACRO_WATCH_LOCK:
        stop = _MACRO_WATCH.get("stop")
        thread = _MACRO_WATCH.get("thread")
        if stop is not None:
            stop.set()
    if thread is not None and thread.is_alive():
        thread.join(timeout=timeout)
    with _MACRO_WATCH_LOCK:
        _MACRO_WATCH["started"] = False
        _MACRO_WATCH["stop"] = None
    return True


def reset_macro_watch_state():
    """테스트용: 자동 감지 상태를 처음으로 되돌린다 (스레드도 멈춘다)."""
    stop_macro_watch()
    with _MACRO_WATCH_LOCK:
        _MACRO_WATCH.update(
            {"started": False, "thread": None, "stop": None, "last_run": "",
             "last_ok": None, "last_error": "", "runs": 0, "started_at": ""}
        )


# --- 클러스터링 ------------------------------------------------------------


def _macro_clean_token(token):
    """'롯데쇼핑과' → '롯데쇼핑', '원화값은' → '원화값' 처럼 붙은 조사를 떼어낸다.

    테마·일반어 사전에 있는 말(공매도·코스피)과 영문은 그대로 둔다.
    """
    token = str(token or "")
    if len(token) < 3 or token in MACRO_PROTECTED or re.fullmatch(r"[a-z0-9&.\-]+", token):
        return token
    for suffix in MACRO_PARTICLES:
        if not token.endswith(suffix):
            continue
        keep = len(token) - len(suffix)
        if keep >= 2:
            return token[:keep]
    return token


def macro_tokens(title):
    """제목 → 클러스터링용 핵심 토큰 (시장 일반어·조사·동사 어미 제외)."""
    text = clean_hot_title(title)
    out = set()
    for token in MACRO_TOKEN_KO.findall(text):
        if _generic_token(token) or token in MACRO_CLUSTER_DROP:
            continue
        out.add(_macro_clean_token(token))
    for token in MACRO_TOKEN_EN.findall(text):
        low = token.lower()
        if len(low) < 2 or low in MACRO_CLUSTER_DROP or low in HOT_STOPWORDS:
            continue
        out.add(low)
    out.discard("")
    if not out:
        # '삼성'처럼 한 단어뿐인 제목은 원형 그대로 겹침을 본다
        out = set(MACRO_TOKEN_KO.findall(text))
    return out


def macro_similarity(tokens_a, tokens_b):
    """제목 토큰 겹침(Jaccard). 0.0 ~ 1.0"""
    a = set(tokens_a or ())
    b = set(tokens_b or ())
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if not inter:
        return 0.0
    return inter / float(len(a | b))


def cluster_macro_items(items, min_sim=MACRO_CLUSTER_MIN_SIM):
    """기사 목록 → 같은 사건끼리 묶은 클러스터.

    반환: [{members, tokens, queries}] — members[0] 이 가장 최신 기사.
    """
    clusters = []
    for raw in items or []:
        if not isinstance(raw, dict):
            continue
        row = dict(raw)
        toks = macro_tokens(row.get("title") or "")
        row["_mtok"] = toks
        best = None
        best_sim = 0.0
        for cluster in clusters:
            sim = 0.0
            for member in cluster["members"]:
                s = macro_similarity(toks, member.get("_mtok") or ())
                if s > sim:
                    sim = s
            if sim >= min_sim and sim > best_sim:
                best, best_sim = cluster, sim
        if best is None:
            clusters.append(
                {
                    "members": [row],
                    "tokens": set(toks),
                    "queries": {row.get("query") or ""},
                }
            )
        else:
            best["members"].append(row)
            best["tokens"] |= toks
            best["queries"].add(row.get("query") or "")
    for cluster in clusters:
        cluster["members"].sort(key=lambda m: -float(m.get("ts") or 0))
    return clusters


def _macro_presses(members):
    """언론사별 기사 수 → [(언론사, 건수)] (많은 순)."""
    counts = {}
    for member in members:
        press = str(member.get("press") or "").strip() or "기타"
        counts[press] = counts.get(press, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def _macro_rep_article(members):
    """대표 기사 — 주요 언론사 + 설명이 있는 + 제목 길이가 적당한 기사를 우선."""

    def key(member):
        press = str(member.get("press") or "")
        score = 0
        if press in MACRO_MAJOR_PRESS:
            score += 3
        if str(member.get("description") or "").strip():
            score += 1
        title = str(member.get("title") or "")
        if 12 <= len(title) <= 70:
            score += 1
        return (score, float(member.get("ts") or 0))

    return sorted(members, key=key, reverse=True)[0]


def _macro_keywords(members, limit=5):
    """카드의 핵심 키워드 — 테마(금리·공매도·관세…) → 여러 기사에 반복된 고유명사 순."""
    titles = [str(m.get("title") or "") for m in members]
    themes = []
    for canon, aliases in HOT_THEMES:
        if canon in HOT_GENERIC_TERMS:
            continue
        hits = len([t for t in titles if any(_alias_hit(a, t) for a in aliases)])
        if hits and hits * 2 >= len(titles):  # 카드 기사 절반 이상이 다룬 테마만
            themes.append((hits, canon))
    themes.sort(key=lambda x: (-x[0], x[1]))
    picked = [canon for _hits, canon in themes][:limit]

    df = {}
    for member in members:
        for token in member.get("_mtok") or ():
            if token in HOT_GENERIC_TERMS or token in HOT_STOPWORDS or token in HOT_SECTION_NOISE:
                continue
            if token in MACRO_WEAK_KEYWORDS or re.match(r"^[0-9]", token) or re.search(r"(까|죠|냐)$", token):
                continue
            df[token] = df.get(token, 0) + 1
    for token, _count in sorted(df.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0])):
        if len(picked) >= limit:
            break
        if token in picked:
            continue
        if any(token in p or p in token for p in picked):
            continue
        picked.append(token)
    if not picked:
        # 단신뿐이라 고유명사가 없으면 '코스피·증시' 같은 큰 말이라도 써서 분석 버튼이 일하게 둔다
        for member in members:
            flat = MACRO_TOKEN_KO.findall(clean_hot_title(member.get("title") or ""))
            for token in sorted(flat, key=lambda t: (MACRO_FALLBACK_ORDER.index(t) if t in MACRO_FALLBACK_ORDER else 99, -len(t), t)):
                if token in MACRO_PROTECTED and len(token) >= 2 and token not in picked:
                    picked.append(token)
                    if len(picked) >= 2:
                        break
            if len(picked) >= 2:
                break
    return picked[:limit]


def _macro_summary(members, rep, presses, latest_ts):
    """한줄 요약 — 기사 설명문을 우선 쓰고, 없으면 보도 규모로 만든다."""
    for member in sorted(members, key=lambda m: -float(m.get("ts") or 0)):
        desc = clean_news_text(member.get("description") or "")
        desc = re.sub(r"\s+", " ", desc).strip(" .")
        if len(desc) >= 12:
            return desc[:160]
    title = str(rep.get("title") or "")
    when = _macro_ts_short(latest_ts)
    return "‘%s’ 관련 보도 %d건 · 언론사 %d곳 · 최신 %s" % (
        title[:40], len(members), max(1, len(presses)), when
    )


def _macro_ts_short(ts):
    if not ts:
        return ""
    try:
        return datetime.fromtimestamp(float(ts), KST).strftime("%m-%d %H:%M")
    except (OverflowError, OSError, ValueError):
        return ""


def _macro_relevant(title):
    """RSS 폴백에서 '증시를 흔드는 정책' 기사만 남기는 필터.

    강한 정책·거시 용어는 바로 통과, 약한 말(정부·국회·증권…)은 증시 맥락이 있을 때만 통과.
    """
    text = clean_hot_title(title)
    if any(term in text for term in MACRO_STRONG_TERMS):
        return True
    weak = any(term in text for term in MACRO_WEAK_TERMS)
    market = any(term in text for term in MACRO_MARKET_TERMS)
    return bool(weak and market)


def _macro_score(cluster, now_ts):
    members = cluster["members"]
    presses = _macro_presses(members)
    latest = max([float(m.get("ts") or 0) for m in members] or [0])
    gap = max(0.0, now_ts - latest) if latest else 10 ** 9
    recency = 2.0 if gap <= 6 * 3600 else (1.0 if gap <= 12 * 3600 else 0.0)
    queries = len([q for q in cluster.get("queries") or set() if q])
    return round(len(presses) * 3.0 + min(len(members), 10) * 1.2 + recency + queries * 0.8, 2)


def _macro_analyze_keyword(keywords, rep):
    """[이 주제로 키워드 분석] 에 넣을 주제 — 공백·구두점 없는 토큰 하나 (v1.0.6).

    v1.0.5 까지는 키워드가 없을 때 기사 제목 앞 20자를 그대로 넣어, 제목에 든 공백·구두점이
    검색광고 hintKeywords 로 나가 400 을 받았다.
    """
    for value in keywords or []:
        token = sanitize_hint_keywords([value], limit=1)
        if token:
            return token[0]
    for token in MACRO_TOKEN_KO.findall(clean_hot_title(rep.get("title") or "")):
        if token in HOT_SECTION_NOISE or _hot_word_noise(token):
            continue
        token = searchad_hint_token(token)
        if token:
            return token
    return "코스피"


def macro_issue_card(cluster, now_ts=None):
    """클러스터 1개 → 화면·API 가 쓰는 빅이슈 카드."""
    now_ts = now_ts or time.time()
    members = list(cluster.get("members") or [])
    if not members:
        return None
    presses = _macro_presses(members)
    rep = _macro_rep_article(members)
    keywords = _macro_keywords(members)
    latest_ts = max([float(m.get("ts") or 0) for m in members] or [0])
    articles = []
    for member in members[:MACRO_ARTICLES_PER_CARD]:
        articles.append(
            {
                "title": str(member.get("title") or ""),
                "link": str(member.get("link") or member.get("original") or ""),
                "press": str(member.get("press") or ""),
                "pub_text": str(member.get("pub_text") or _ts_text(member.get("ts"))),
                "ts": float(member.get("ts") or 0),
                "query": str(member.get("query") or ""),
            }
        )
    press_count = len(presses)
    analyze_keyword = _macro_analyze_keyword(keywords, rep)
    return {
        "title": str(rep.get("title") or "").strip(),
        "keyword": analyze_keyword,
        "keywords": keywords,
        "press_count": press_count,
        "press_label": ("언론사 %d곳" % press_count) if press_count > 1 else ("기사 %d건" % len(members)),
        "presses": [name for name, _n in presses[:6]],
        "article_count": len(members),
        "latest_at": _ts_text(latest_ts),
        "latest_short": _macro_ts_short(latest_ts),
        "latest_ts": latest_ts,
        "summary": _macro_summary(members, rep, presses, latest_ts),
        "link": str(rep.get("link") or rep.get("original") or ""),
        "articles": articles,
        "queries": sorted([q for q in (cluster.get("queries") or set()) if q]),
        "score": _macro_score(cluster, now_ts),
    }


# --- 수집 · 캐시 -----------------------------------------------------------


def macro_news_cache():
    """data/macro_news.json 에 마지막으로 저장한 속보 (없으면 None)."""
    raw = load_json(MACRO_NEWS_PATH, {})
    if not isinstance(raw, dict) or not raw.get("as_of"):
        return None
    saved_ts = float(raw.get("saved_ts") or 0)
    payload = dict(raw)
    payload["fresh"] = bool(saved_ts and (time.time() - saved_ts) < MACRO_NEWS_TTL_SEC)
    payload["cached"] = True
    payload.setdefault("issues", [])
    payload.setdefault("warnings", [])
    payload["auto"] = macro_watch_state()
    return payload


def _save_macro_news_cache(payload):
    try:
        data = dict(payload)
        data.pop("fresh", None)
        data.pop("cached", None)
        data.pop("auto", None)
        data.pop("usage", None)
        data["saved_ts"] = time.time()
        save_json(MACRO_NEWS_PATH, data)
    except OSError:
        pass


def macro_news_cached_only():
    """화면을 처음 열 때 네트워크 없이 보여줄 마지막 결과."""
    cached = macro_news_cache()
    if cached:
        return cached
    return {
        "ok": False,
        "as_of": "",
        "source": "",
        "source_label": "",
        "issues": [],
        "warnings": [],
        "checked": 0,
        "recent_count": 0,
        "window_hours": MACRO_WINDOW_HOURS,
        "queries": list(MACRO_QUERIES),
        "cached": True,
        "empty": True,
        "auto": macro_watch_state(),
    }


def fetch_macro_breaking_news(cfg=None, force=False, queries=None, display=MACRO_DISPLAY):
    """정책·거시 빅이슈 속보. 여러 곳에서 동시에 불러도 뉴스 API 는 한 번에 하나만 때린다."""
    with _MACRO_LOCK:
        return _fetch_macro_breaking_news_locked(cfg, force, queries, display)


def _macro_dedupe(items):
    """제목·링크 기준 중복 제거 (여러 쿼리에서 같은 기사가 여러 번 잡힌다)."""
    out = []
    seen_title = set()
    seen_link = set()
    for item in items:
        title_key = _norm_title(item.get("title") or "")
        link = str(item.get("link") or item.get("original") or "").strip()
        if not title_key:
            continue
        if title_key in seen_title or (link and link in seen_link):
            continue
        seen_title.add(title_key)
        if link:
            seen_link.add(link)
        out.append(item)
    return out


def _norm_title(title):
    text = clean_news_text(title).lower()
    return re.sub(r"[^0-9a-z가-힣]+", "", text)


def _fetch_macro_breaking_news_locked(cfg=None, force=False, queries=None, display=MACRO_DISPLAY):
    """4갈래 쿼리 → 24시간 필터 → 클러스터링 → Top 5~7 카드. 실패 시 RSS 폴백."""
    cfg = cfg if isinstance(cfg, dict) else get_config()
    cached = macro_news_cache()
    if cached and cached.get("fresh") and not force:
        return cached

    queries = [str(q).strip() for q in (queries or MACRO_QUERIES) if str(q).strip()]
    display = max(1, min(100, int(display or MACRO_DISPLAY)))
    warnings = []
    items = []
    sources = []

    if has_naver_open(cfg):
        for query in queries:
            try:
                payload = fetch_news_search(cfg, query, display=display, sort="date")
            except ApiError as e:
                warnings.append("‘%s’ 검색을 건너뛰었습니다: %s" % (query, e.message))
                continue
            rows = parse_news_items(payload)
            for row in rows:
                row["query"] = query
            items.extend(rows)
        if items or not warnings:
            sources.append("naver_news")
        else:
            warnings.append("네이버 뉴스 검색이 모두 실패해 경제지 RSS 로 넘어갑니다.")
    else:
        warnings.append(
            "%s 키가 없어 경제지 RSS 로 정책·거시 속보를 만듭니다. "
            "[API 설정]에서 키를 넣으면 4갈래 쿼리(국무회의·금융위·공매도·연준) 기준이 됩니다."
            % NAVER_API_MODE_LABELS.get(naver_api_mode(cfg), "네이버 검색 API")
        )

    items = _macro_dedupe(items)

    # 기사가 너무 적으면(새벽·휴장) 경제지 RSS 를 보태고, 정책·증시 기사만 남긴다
    if len(items) < MACRO_POOL_MIN:
        try:
            rss_rows = fetch_news_rss(MACRO_FALLBACK_FEEDS)
            relevant = [r for r in rss_rows if _macro_relevant(r.get("title") or "")]
            pool = relevant if len(relevant) >= MACRO_POOL_MIN else rss_rows
            for row in pool:
                row["query"] = "rss"
            before = len(items)
            items = _macro_dedupe(items + pool)
            if len(items) > before:
                sources.append("rss")
            if relevant and len(relevant) < len(rss_rows):
                warnings.append(
                    "RSS %d건 중 증시·정책 관련 %d건만 사용했습니다." % (len(rss_rows), len(relevant))
                )
        except ApiError as e:
            warnings.append("경제지 RSS 도 읽지 못했습니다: %s" % e.message)

    if not items:
        raise ApiError(
            "정책·거시 속보를 가져오지 못했습니다. 인터넷 연결을 확인하고 [지금 새로고침]을 다시 눌러 주세요.",
            502,
            hint=(warnings[-1] if warnings else "뉴스 API 키·권한이 없으면 경제지 RSS 로 자동 전환됩니다."),
        )

    # 최근 24시간 우선 → 부족하면 48시간 → 그래도 부족하면 전체
    now_ts = time.time()
    with_ts = [i for i in items if float(i.get("ts") or 0) > 0]
    recent = [i for i in with_ts if now_ts - float(i.get("ts") or 0) <= MACRO_WINDOW_HOURS * 3600]
    extended = [i for i in with_ts if now_ts - float(i.get("ts") or 0) <= MACRO_WINDOW_EXTENDED * 3600]
    if len(recent) >= MACRO_POOL_MIN:
        pool, window_hours = recent, MACRO_WINDOW_HOURS
    elif len(extended) >= MACRO_POOL_MIN:
        pool, window_hours = extended, MACRO_WINDOW_EXTENDED
    else:
        pool, window_hours = items, 0
    pool = sorted(pool, key=lambda x: -float(x.get("ts") or 0))

    clusters = cluster_macro_items(pool)
    clusters = [c for c in clusters if c.get("members")]
    cards = [macro_issue_card(c, now_ts) for c in clusters]
    cards = [c for c in cards if c]
    # 여러 언론사가 동시에 다룬 순서 → 기사 수 → 최신
    cards.sort(key=lambda c: (-c["press_count"], -c["article_count"], -float(c.get("latest_ts") or 0)))
    # 5~7개: 언론사가 많이 붙은 순서로 최대 7장 (모자라면 있는 만큼)
    cards = cards[:MACRO_TOP_MAX]
    # 여러 곳이 동시에 다룬 카드가 이미 5장 이상이면, 맨 아래 단신은 잘라 낸다
    multi = [c for c in cards if c["press_count"] >= 2]
    if len(multi) >= MACRO_TOP_MIN:
        cards = multi

    if not sources:
        source_label = ""
    elif "naver_news" in sources and "rss" in sources:
        source_label = "네이버 뉴스 4갈래 + 경제지 RSS"
    elif "naver_news" in sources:
        source_label = "네이버 뉴스 검색 4갈래"
    else:
        source_label = "경제지 RSS (네이버 뉴스 키 없음/실패)"

    payload = {
        "ok": bool(cards),
        "as_of": now_kst().strftime("%Y-%m-%d %H:%M"),
        "source": "+".join(sources),
        "source_label": source_label,
        "queries": queries,
        "window_hours": window_hours,
        "checked": len(items),
        "recent_count": len(recent),
        "issues": cards,
        "warnings": warnings,
        "cached": False,
        "empty": not bool(cards),
        "auto": macro_watch_state(),
    }
    if cards:
        _save_macro_news_cache(payload)
    return payload


# ---------------------------------------------------------------------------
# 2-D) 내 블로그 글 원클릭 스타일 학습 — 스마트에디터 ONE 구조 보존 (v1.0.3)
#  - m.blog.naver.com/PostView.naver?blogId=..&logNo=.. HTML 을 그대로 받아
#    인용구 → `> 소제목`, 사진 → `[사진 위치]`, 링크 → `[참고 링크: URL]` 로 바꾼다.
#  - 볼드/일반 문단/빈 줄 구분을 살린 .md 를 data/styles/ 에 저장한다.
# ---------------------------------------------------------------------------

NAVER_MOBILE_POST_VIEW = "https://m.blog.naver.com/PostView.naver?blogId=%s&logNo=%s"
SE_CONTAINER_RE = re.compile(r'<div[^>]+class="[^"]*\bse-main-container\b[^"]*"', re.I)
SE_COMPONENT_RE = re.compile(r'<div[^>]+class="(se-component[^"]*)"', re.I)
SE_TEXT_P_RE = re.compile(
    r'(?is)<p[^>]*class="[^"]*se-text-paragraph[^"]*"[^>]*>(.*?)</p>'
)
SE_LIST_RE = re.compile(r'(?is)<(ul|ol)[^>]*class="[^"]*se-text-list[^"]*"[^>]*>(.*?)</\1>')
SE_LI_RE = re.compile(r'(?is)<li[^>]*class="[^"]*se-text-list-item[^"]*"[^>]*>(.*?)</li>')
SE_TITLE_RE = re.compile(
    r'(?is)<div[^>]*class="[^"]*se-title-text[^"]*"[^>]*>(.*?)</div>'
)
SE_CAPTION_RE = re.compile(r'(?is)<div[^>]*class="[^"]*se-caption[^"]*"[^>]*>(.*?)</div>')
BLOG_END_MARKERS = (
    'id="post_footer_contents"',
    'class="post_footer_contents"',
    'class="post-btn',
    'class="post_btn',
)
STYLE_LEARN_MAX_CHARS = 120000


def blog_post_parts(url, blog_id=""):
    """네이버 블로그 글 주소 → (blog_id, logNo). 네이버 블로그가 아니면 빈 값."""
    raw = str(url or "").strip()
    if not raw:
        return "", ""
    if not re.match(r"^https?://", raw, re.I):
        raw = "https://" + raw.lstrip("/")
    try:
        parsed = urllib.parse.urlparse(raw)
    except ValueError:
        return "", ""
    host = (parsed.hostname or "").lower()
    if not (host == "blog.naver.com" or host.endswith(".blog.naver.com") or host.endswith(".blog.me")):
        return "", ""
    m = re.search(r"/([A-Za-z0-9_.-]+)/(\d{4,})(?:/|$)", parsed.path or "")
    if m:
        return normalize_blog_id(m.group(1)), m.group(2)
    qs = urllib.parse.parse_qs(parsed.query)
    bid = normalize_blog_id((qs.get("blogId") or [""])[0]) or normalize_blog_id(blog_id)
    log_no = str((qs.get("logNo") or [""])[0]).strip()
    if bid and log_no.isdigit():
        return bid, log_no
    return "", ""


def fetch_blog_post_html(url, blog_id="", timeout=18):
    """내 블로그 글 HTML. 모바일 PostView 주소로 바꿔 받는다 (구조가 가장 깔끔하다)."""
    bid, log_no = blog_post_parts(url, blog_id)
    if not bid or not log_no:
        raise ApiError(
            "네이버 블로그 글 주소가 아닙니다. https://blog.naver.com/trader315/224488798480 처럼 넣어 주세요.",
            400,
        )
    target = NAVER_MOBILE_POST_VIEW % (urllib.parse.quote(bid, safe=""), urllib.parse.quote(log_no, safe=""))
    try:
        _status, body, _headers = http_request(
            target,
            headers={
                "Accept": "text/html,application/xhtml+xml,*/*",
                "Referer": "https://blog.naver.com/%s" % bid,
            },
            timeout=timeout,
            max_bytes=4_000_000,
        )
    except ApiError as e:
        if getattr(e, "status", 0) == 404:
            raise ApiError(
                "글을 찾지 못했습니다. 비공개·삭제된 글이거나 글 번호가 다릅니다. (%s/%s)" % (bid, log_no),
                404,
                hint="주소를 브라우저에서 열어 본문이 보이는지 먼저 확인해 주세요.",
            )
        raise
    if "se-main-container" not in body and "postViewArea" not in body:
        raise ApiError(
            "글 본문을 찾지 못했습니다. 비공개 글이거나 주소가 바뀌었을 수 있습니다. (%s/%s)" % (bid, log_no),
            404,
        )
    return body, {"blog_id": bid, "log_no": log_no, "url": "https://blog.naver.com/%s/%s" % (bid, log_no)}


def _se_unescape(value):
    text = html_lib.unescape(html_lib.unescape(str(value or "")))
    return text.replace("\u200b", "").replace("\xa0", " ")


def _se_strip_chrome(html_text):
    text = re.sub(r"(?is)<script\b[^>]*>.*?</script>", " ", str(html_text or ""))
    text = re.sub(r"(?is)<style\b[^>]*>.*?</style>", " ", text)
    text = re.sub(r"(?s)<!--.*?-->", " ", text)
    return text


def _se_text(fragment):
    """태그를 걷어낸 순수 텍스트 (줄바꿈은 살린다)."""
    text = re.sub(r"(?is)<br\s*/?>", "\n", str(fragment or ""))
    text = re.sub(r"(?is)</p>\s*<p[^>]*>", "\n", text)
    text = re.sub(r"(?is)<[^>]+>", "", text)
    text = _se_unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def _se_inline(fragment):
    """문단 하나를 마크다운 한 줄로: 볼드 → **, 인라인 링크 → [참고 링크: URL]."""
    text = re.sub(r"(?is)<(script|style)\b[^>]*>.*?</\1>", " ", str(fragment or ""))
    text = re.sub(r"(?is)<img\b[^>]*>", "[사진 위치]", text)
    text = re.sub(r"(?is)<(b|strong)\b[^>]*>(.*?)</\1>", r"**\2**", text)

    def link_repl(match):
        href = _se_unescape(match.group(1)).strip()
        label = re.sub(r"\*\*", "", _se_text(match.group(2))).strip()
        if not href.startswith("http"):
            return label
        if not label or label.startswith("http"):
            # 글쓴이가 URL 을 그대로 붙이고 링크까지 걸어 둔 경우 한 번만 남긴다
            return "[참고 링크: %s]" % href
        return "%s [참고 링크: %s]" % (label, href)

    text = re.sub(r'(?is)<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', link_repl, text)
    text = re.sub(r"(?is)<br\s*/?>", " ", text)
    text = re.sub(r"(?is)<[^>]+>", "", text)
    text = _se_unescape(text)
    text = re.sub(r"[ \t]+", " ", text).strip()
    text = re.sub(r"\*\*\s*\*\*", "", text)
    if text.count("**") % 2 == 1:  # 짝이 안 맞는 볼드는 그냥 글자로 둔다
        text = text.replace("**", "")
    return text


def _se_component_blocks(class_text, fragment):
    """컴포넌트 하나 → (종류, [마크다운 줄])."""
    kinds = class_text.split()
    if "se-documentTitle" in kinds:
        return "title", [_se_text(fragment)]
    if "se-quotation" in kinds:
        lines = []
        for match in SE_TEXT_P_RE.finditer(fragment):
            line = re.sub(r"\*\*", "", _se_inline(match.group(1))).strip()
            if line:
                lines.append("> " + line)
        if not lines:
            plain = _se_text(fragment)
            if plain:
                lines.append("> " + plain)
        return "quote", ["\n".join(lines)] if lines else []
    if any(k in kinds for k in ("se-image", "se-imageStrip", "se-imageGroup")):
        captions = []
        for match in SE_CAPTION_RE.finditer(fragment):
            caption = _se_text(match.group(1))
            if caption:
                captions.append(caption)
        count = len(re.findall(r"(?is)<img\b", fragment)) or 1
        out = []
        for index in range(count):
            if index < len(captions):
                caption = captions[index]
            elif len(captions) == 1:
                caption = captions[0]
            else:
                caption = ""
            out.append("[사진 위치: %s]" % caption if caption else "[사진 위치]")
        return "image", out
    if "se-oglink" in kinds or "se-link" in kinds:
        match = re.search(r'(?is)<a\b[^>]*href=["\']([^"\']+)["\']', fragment)
        href = _se_unescape(match.group(1)).strip() if match else ""
        if href.startswith("http"):
            return "link", ["[참고 링크: %s]" % href]
        return "link", []
    if "se-video" in kinds:
        return "video", ["[영상 위치]"]
    if "se-file" in kinds:
        return "file", ["[첨부 파일]"]
    if "se-table" in kinds:
        return "table", ["[표]"]
    if "se-horizontalLine" in kinds:
        return "hr", []
    if "se-text" in kinds:
        lines = []
        for list_match in SE_LIST_RE.finditer(fragment):
            ordered = list_match.group(1).lower() == "ol"
            for index, item in enumerate(SE_LI_RE.finditer(list_match.group(2)), 1):
                line = _se_inline(item.group(1))
                if line:
                    lines.append(("%d. " % index if ordered else "- ") + line)
        rest = SE_LIST_RE.sub(" ", fragment)
        for para in SE_TEXT_P_RE.finditer(rest):
            lines.append(_se_inline(para.group(1)))
        if not lines:
            plain = _se_text(rest)
            if plain:
                lines.append(plain)
        return "text", lines
    return "other", []


def _split_se_components(html_text):
    """본문 영역과 se-component 목록. (스마트에디터 ONE 이 아니면 (None, []))"""
    cleaned = _se_strip_chrome(html_text)
    match = SE_CONTAINER_RE.search(cleaned)
    if not match:
        return None, []
    start = match.start()
    end = len(cleaned)
    for marker in BLOG_END_MARKERS:
        index = cleaned.find(marker, start + 10)
        if index > 0:
            end = min(end, index)
    region = cleaned[start:end]
    starts = [
        item.start()
        for item in SE_COMPONENT_RE.finditer(region)
        if "se-component" in item.group(1).split()
    ]
    components = []
    for index, pos in enumerate(starts):
        stop = starts[index + 1] if index + 1 < len(starts) else len(region)
        class_text = SE_COMPONENT_RE.match(region, pos).group(1)
        components.append((class_text, region[pos:stop]))
    return region, components


def _post_title_from_html(html_text):
    match = SE_TITLE_RE.search(html_text)
    if match:
        title = _se_text(match.group(1))
        if title:
            return title
    for pattern in (
        r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"',
        r'<meta[^>]+content="([^"]+)"[^>]+property="og:title"',
        r"<title[^>]*>(.*?)</title>",
    ):
        found = re.search(pattern, html_text, re.I | re.S)
        if found:
            title = _se_text(found.group(1))
            title = re.sub(r"\s*[:|]\s*네이버\s*블로그\s*$", "", title).strip()
            if title:
                return title
    return ""


def parse_blog_post_html(html_text, url=""):
    """내 블로그 글 HTML → 구조화 마크다운.

    반환: {title, url, markdown, blocks, counts{text,quote,image,link,other}, chars, preview}
    본문 구조를 못 찾으면 None.
    """
    raw = str(html_text or "")
    region, components = _split_se_components(raw)
    if region is None:
        return None
    title = _post_title_from_html(raw)
    blocks = []
    counts = {"text": 0, "quote": 0, "image": 0, "link": 0, "other": 0}
    for class_text, fragment in components:
        kind, lines = _se_component_blocks(class_text, fragment)
        if kind == "title":
            if lines and lines[0] and not title:
                title = lines[0]
            continue
        if kind == "other":
            counts["other"] += 1
            continue
        usable = [line for line in lines if str(line).strip()]
        if kind in counts:
            counts[kind] += len(usable)
        for line in usable:
            blocks.append(line)
    if not blocks:
        return None
    header = [("# %s" % title) if title else "# 내 블로그 글"]
    meta = "(원본) %s" % (url or "내 블로그 글")
    meta += " · 자동 학습 %s" % now_kst().strftime("%Y-%m-%d %H:%M")
    markdown = "\n\n".join(header + [meta] + blocks).strip() + "\n"
    plain = re.sub(r"\s", "", "\n".join(blocks))
    return {
        "title": title or "내 블로그 글",
        "url": url,
        "markdown": markdown,
        "blocks": len(blocks),
        "counts": counts,
        "chars": len(plain),
        "preview": re.sub(r"\s+", " ", "\n".join(blocks)).strip()[:180],
    }


def style_name_for_post(title, log_no=""):
    """학습한 글의 스타일 파일 이름 (같은 글이면 같은 이름 → 덮어쓰기)."""
    slug = re.sub(r"[^0-9A-Za-z가-힣]+", "-", str(title or "")).strip("-")
    slug = slug[:40].strip("-") or "post"
    tag = str(log_no or "").strip()
    return sanitize_style_name("학습_%s_%s.md" % (tag or now_kst().strftime("%Y%m%d"), slug))


def learn_style_from_url(url, cfg=None, blog_id=""):
    """블로그 글 하나를 학습해 data/styles/ 에 .md 로 저장한다.

    반환: {name, title, url, chars, counts, preview, created, styles}
    """
    cfg = cfg if isinstance(cfg, dict) else get_config()
    default_id = ((cfg.get("blog") or {}).get("blog_id")) or ""
    html_text, info = fetch_blog_post_html(url, blog_id or default_id)
    parsed = parse_blog_post_html(html_text, info["url"])
    if not parsed:
        raise ApiError(
            "글에서 본문 구조를 찾지 못했습니다. 스마트에디터 ONE 으로 쓴 글이 맞는지 확인해 주세요.",
            422,
        )
    if len(parsed["markdown"]) > STYLE_LEARN_MAX_CHARS:
        raise ApiError("글이 너무 깁니다. (12만 자 이하)", 400)
    name = style_name_for_post(parsed["title"], info["log_no"])
    existed = (Path(STYLES_DIR) / name).exists()
    saved = save_style(name, text=parsed["markdown"])
    out = dict(parsed)
    out.pop("markdown", None)  # 화면에는 미리보기만 보낸다 (파일은 data/styles 에 있음)
    out.update(
        {
            "name": saved,
            "log_no": info["log_no"],
            "blog_id": info["blog_id"],
            "created": not existed,
        }
    )
    return out


# ---------------------------------------------------------------------------
# 2-E) 내부 링크 지도 & 역연결 도우미 (v1.0.8)
#  - 내 블로그 발행 글 전체를 돌며 본문 문단·소제목과 본문에 이미 박힌 내부 링크를 모은다.
#  - 새 글(또는 만들 글)의 제목·키워드로 과거 글에서 '어디에 넣으면 좋은지' 찾고,
#    맨 아래 붙일 '📌 함께 보면 좋은 글' 블록까지 만든다.
#  - Gemini 키가 있으면 문맥·삽입 위치·멘트를 다듬고, 없으면 문단 키워드 매칭으로 폴백한다.
#  - 결과는 data/link_map.json 에만 저장한다 (외부 전송 없음).
# ---------------------------------------------------------------------------

LINKMAP_FILE = "link_map.json"
LINKMAP_SCAN_LIMIT = 30      # 기본 스캔 글 수 (전체 글 본문)
LINKMAP_SCAN_MAX = 50        # 한 번에 스캔할 수 있는 상한
LINKMAP_CACHE_HOURS = 6      # 같은 글은 6시간 안에 다시 받지 않는다 (수동 새로고침은 예외)
LINKMAP_RANK_MAX = 12        # 추천 후보로 남길 최대 글 수
LINKMAP_REVERSE_MAX = 8      # 역연결 추천 최대 8개
LINKMAP_BOX_MAX = 4          # 모음 박스 최대 4개

_LINKMAP_SCAN_LOCK = threading.Lock()
_LINKMAP_RUN_LOCK = threading.Lock()
_LINKMAP_RUN = {
    "running": False,
    "phase": "",
    "done": 0,
    "total": 0,
    "started_at": "",
    "finished_at": "",
    "error": "",
    "ok": False,
    "blog_id": "",
}

# 문단·제목에서 의미 없는 문법 단어 (키워드 매칭 점수에서 뺀다)
_LM_STOPWORDS = frozenset(
    """
    그리고 그러나 하지만 그래서 때문에 대해서 위해서 통해 이렇게 저렇게 그렇게 있습니다
    없습니다 합니다 했습니다 됩니다 하면서 이라고 라고서 우리 저는 제가 이것 저것 그것
    모든 어떤 다른 같은 이런 저런 그런 정말 너무 아주 매우 조금 많이 가장 다시 아직
    이미 거의 지금 오늘 내일 어제 여기 저기 그때 이번 그냥 또한 및 으로 에서 에게 보다
    처럼 만큼 부터 까지 라면 한다 된다 하는 있는 없는 같다 이다 아니다 것이다 수 있다
    보는 보면 하면 하려 라는 위한 통해 대한 대해 따라 만든 많은 좋은 나온 이런저런
    찾는 고르는 오르는 내리는 만드는 보이는 알려주는 정리한
    """.split()
)

_LM_HREF_RE = re.compile(r'(?is)href\s*=\s*["\']([^"\']+)["\']')
_LM_RAW_URL_RE = re.compile(r'https?://[^\s"\'<>()\[\]]+')


# --- 글 본문에서 내부 링크 뽑기 ------------------------------------------------

def extract_post_links(html_text, blog_id="", self_url="", region_only=True):
    """글 HTML 본문에서 '내 블로그 글' 링크만 순서대로 뽑는다.

    blog.naver.com/{id}/{logNo} 와 m.blog.naver.com/PostView.naver?blogId=..&logNo=..
    두 형태를 모두 https://blog.naver.com/{id}/{logNo} 로 정규화한다.
    본문 영역(se-main-container)만 본다 — 상단 메뉴·사이드바 링크는 세지 않는다.
    """
    raw = str(html_text or "")
    bid = normalize_blog_id(blog_id)
    region = raw
    if region_only:
        found_region, _components = _split_se_components(raw)
        if found_region:
            region = found_region
        else:
            region = _se_strip_chrome(raw)
    candidates = [_se_unescape(m.group(1)) for m in _LM_HREF_RE.finditer(region)]
    plain = _se_text(region)
    candidates.extend(m.group(0).rstrip(".,)]}") for m in _LM_RAW_URL_RE.finditer(plain))
    own_url = canonical_blog_url(self_url, bid) if self_url else ""
    out = []
    seen = set()
    for url in candidates:
        link_bid, log_no = blog_post_parts(url, bid)
        if not link_bid or not log_no:
            continue
        if bid and link_bid.lower() != bid.lower():
            continue
        canon = "https://blog.naver.com/%s/%s" % (link_bid, log_no)
        if canon == own_url or canon in seen:
            continue
        seen.add(canon)
        out.append(canon)
    return out


# --- 글 본문 → 소제목/문단 구조 -----------------------------------------------

def _lm_clean_para(value):
    text = re.sub(r"\*\*", "", str(value or ""))
    # 문단 안에 섞인 [참고 링크: …] · [사진 위치: …] 표시는 인용에서 걷어낸다
    text = re.sub(
        r"\[(?:참고 링크|사진 위치|사진|차트 위치|차트|재무제표[^\]]*|영상 위치|영상|첨부 파일|표)[^\]]*\]",
        " ",
        text,
    )
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _lm_is_heading_line(raw_line, plain):
    """'**1. 에이피알(278470)**' 처럼 짧은 굵은 줄은 소제목으로 본다."""
    if not plain or len(plain) > 40:
        return False
    if re.fullmatch(r"\*\*[^*]{2,40}\*\*", raw_line.strip()):
        return True
    if re.match(r"^\d{1,2}[.)]\s*\S", plain) and len(plain.split()) <= 8:
        return True
    if re.match(r"^[■◆▶●▪]\s*\S", plain):
        return True
    return False


def post_structure(markdown):
    """글 마크다운 → {'sections':[{'heading','paragraphs'}], 'paragraph_count'}.

    - `> 소제목` 은 인용구 소제목으로, 새 소제목이 나올 때까지의 문단을 그 아래로 묶는다.
    - 사진·참고 링크·영상 자리 표시 줄은 추천 위치 계산에서 뺀다.
    """
    sections = [{"heading": "", "paragraphs": []}]
    for raw_line in normalize_newlines(markdown).split("\n"):
        line = str(raw_line or "").strip()
        if not line:
            continue
        if line.startswith("# ") or line.startswith("(원본)"):
            continue
        if (
            line.startswith("[사진")
            or line.startswith("[참고 링크")
            or line.startswith("[영상")
            or line.startswith("[차트")
            or line in ("[표]", "[첨부 파일]")
        ):
            continue
        if line.startswith(">"):
            heading = _lm_clean_para(line.lstrip(">").strip())
            if heading:
                sections.append({"heading": heading, "paragraphs": []})
            continue
        plain = _lm_clean_para(line)
        if not plain:
            continue
        if _lm_is_heading_line(line, plain):
            sections.append({"heading": plain, "paragraphs": []})
            continue
        sections[-1]["paragraphs"].append(plain)
    sections = [s for s in sections if s["heading"] or s["paragraphs"]]
    count = sum(len(s["paragraphs"]) for s in sections)
    return {"sections": sections, "paragraph_count": count}


def post_structure_from_text(text):
    """구 에디터 글처럼 마크다운 구조가 없을 때: 줄바꿈 덩어리를 문단으로 묶는다."""
    blocks = []
    for chunk in re.split(r"\n\s*\n", normalize_newlines(text)):
        line = _lm_clean_para(chunk)
        if line:
            blocks.append(line)
    if not blocks:
        return {"sections": [], "paragraph_count": 0}
    return {"sections": [{"heading": "", "paragraphs": blocks}], "paragraph_count": len(blocks)}


# --- 키워드 매칭 점수 ---------------------------------------------------------

def _lm_tokens(text):
    cleaned = re.sub(r"[^0-9A-Za-z가-힣]+", " ", str(text or "").lower())
    out = []
    for word in cleaned.split():
        if len(word) < 2 or word in _LM_STOPWORDS:
            continue
        stem = strip_korean_particle(word)
        if len(stem) < 2 or stem in _LM_STOPWORDS:
            continue
        out.append(stem)
    return out


def link_keywords(title, keywords=None, body="", limit=18):
    """새 글의 제목·키워드·본문에서 추천용 핵심어를 뽑는다 (순서 유지, 중복 제거)."""
    if isinstance(keywords, str):
        keywords = re.split(r"[,，\n/|]+", keywords)
    out = []
    lowered = set()

    def add(value):
        text = re.sub(r"\s+", " ", str(value or "")).strip(" .·,[]()\"'‘’")
        if len(text) < 2 or text.lower() in _LM_STOPWORDS:
            return
        if text.lower() in lowered:
            return
        lowered.add(text.lower())
        out.append(text)

    for kw in keywords or []:
        add(kw)
    for token in _lm_tokens(title)[:8]:
        add(token)
    if body:
        freq = {}
        for token in _lm_tokens(body[:8000]):
            freq[token] = freq.get(token, 0) + 1
        ranked = sorted(freq.items(), key=lambda kv: (-kv[1], -len(kv[0])))
        for token, count in ranked:
            if count >= 3 and len(out) < limit:
                add(token)
    return out[:limit]


def link_keyword_weights(title, keywords=None, body=""):
    """핵심어마다 무게 — 제목·직접 넣은 키워드는 3, 제목 낱말 2.5, 본문 빈도어는 1 안팠.

    본문에서 자주 나오는 ‘종목·지수’ 같은 일반어가 제목의 핵심어를 덮지 않게 한다.
    """
    if isinstance(keywords, str):
        keywords = re.split(r"[,，\n/|]+", keywords)
    weights = {}
    for kw in keywords or []:
        text = re.sub(r"\s+", " ", str(kw or "")).strip()
        if len(text) >= 2:
            weights[text.lower()] = 3.0
    for token in _lm_tokens(title):
        weights.setdefault(token, 2.5)
    if body:
        freq = {}
        for token in _lm_tokens(str(body)[:8000]):
            freq[token] = freq.get(token, 0) + 1
        for token, count in freq.items():
            if count >= 3 and token not in weights:
                weights[token] = 0.6 + min(count, 4) * 0.1
    return weights


def _lm_score(keywords, text, weights=None):
    """핵심어가 글/문단에 얼마나 진하게 나오는지 (문구 일치 + 낱말 일치 + 여러 핵심어 커버)."""
    low = str(text or "").lower()
    if not low.strip() or not keywords:
        return 0.0
    tokens = set(_lm_tokens(low))
    score = 0.0
    covered = 0
    for kw in keywords:
        key = str(kw or "").lower().strip()
        if len(key) < 2:
            continue
        weight = float((weights or {}).get(key, 1.0))
        hit = low.count(key)
        matched = bool(hit)
        if hit:
            score += weight * (2.0 + min(hit - 1, 3) * 0.4)
        token_hits = len([token for token in _lm_tokens(key) if token in tokens])
        if token_hits:
            score += weight * min(token_hits, 3) * 0.5
            matched = True
        if matched:
            covered += 1
    score += min(covered, 6) * 0.6
    return score


def _lm_best_keyword(keywords, *texts, weights=None):
    best = ""
    best_score = 0.0
    joined = " ".join(str(t or "") for t in texts).lower()
    joined_tokens = _lm_tokens(joined)
    for kw in keywords:
        key = str(kw or "").strip()
        if len(key) < 2:
            continue
        weight = float((weights or {}).get(key.lower(), 1.0))
        score = weight * (
            joined.count(key.lower()) * 2.0
            + (1.0 if key.lower() in joined_tokens else 0)
            + (0.5 if len(key) >= 4 else 0)
        )
        if score > best_score:
            best_score = score
            best = key
    return best


def _lm_excerpt(text, limit=80):
    plain = _lm_clean_para(text)
    if len(plain) <= limit:
        return plain
    cut = plain[:limit]
    # 문장이 끊기는 자리면 마지막 마침표까지 살린다 (인용이 자연스럽게 보이도록)
    bound = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    if bound >= limit // 2:
        cut = cut[: bound + 1]
    return cut.rstrip() + "…"


def _lm_location(heading, quote, paragraph_no):
    excerpt = _lm_excerpt(quote, 36)
    if heading:
        return "‘%s’ 소제목 아래 ‘%s’ 문단 뒤" % (_lm_excerpt(heading, 28), excerpt)
    return "본문 %d번째 문단 ‘%s’ 바로 뒤" % (paragraph_no, excerpt)


# --- 과거 글 후보 순위 --------------------------------------------------------

def _lm_target_url(target, blog_id=""):
    raw = str((target or {}).get("url") or "").strip()
    if not raw:
        return ""
    return canonical_blog_url(raw, blog_id) or raw


def rank_link_candidates(map_data, target, limit=LINKMAP_RANK_MAX, min_score=3.0):
    """과거 글마다 '가장 잘 맞는 문단'을 찾아 점수순으로 돌려준다."""
    keywords = (target or {}).get("keywords") or []
    if not keywords:
        return []
    weights = (target or {}).get("keyword_weights") or {}
    target_url = _lm_target_url(target)
    ranked = []
    for post in (map_data or {}).get("posts") or []:
        if not isinstance(post, dict) or post.get("error"):
            continue
        if target_url and post.get("url") == target_url:
            continue
        best = None
        paragraph_no = 0
        for section in post.get("sections") or []:
            heading = str(section.get("heading") or "")
            heading_score = _lm_score(keywords, heading, weights)
            for para in section.get("paragraphs") or []:
                paragraph_no += 1
                score = _lm_score(keywords, para, weights) + heading_score * 0.4
                if best is None or score > best["score"]:
                    best = {
                        "score": score,
                        "heading": heading,
                        "quote": para,
                        "paragraph_no": paragraph_no,
                    }
        if not best:
            continue
        score = best["score"] + _lm_score(keywords, post.get("title"), weights) * 0.5
        if score < min_score:
            continue
        keyword = _lm_best_keyword(
            keywords, best["quote"], best["heading"], post.get("title"), weights=weights
        )
        ranked.append(
            {
                "title": str(post.get("title") or post.get("url") or ""),
                "url": str(post.get("url") or ""),
                "log_no": str(post.get("log_no") or ""),
                "published": str(post.get("published") or ""),
                "score": round(score, 1),
                "section": best["heading"],
                "quote": _lm_excerpt(best["quote"], 120),
                "paragraph_no": best["paragraph_no"],
                "location": _lm_location(best["heading"], best["quote"], best["paragraph_no"]),
                "keyword": keyword,
                "outgoing": list(post.get("outgoing") or []),
            }
        )
    ranked.sort(key=lambda item: (-item["score"], item["paragraph_no"]))
    return ranked[: max(1, int(limit or LINKMAP_RANK_MAX))]


# --- 넣을 멘트 · 모음 박스 -----------------------------------------------------

def _lm_mention_parts(lead, target):
    """멘트 한 줄 + 대상 글 링크 → (텍스트, HTML, 마크다운)."""
    title = str((target or {}).get("title") or "관련 글").strip()
    url = _lm_target_url(target)
    text = "\n".join([lead, title] + ([url] if url else []))
    if url:
        html = '<p>%s</p><p><a href="%s" target="_blank" rel="noopener">%s</a></p>' % (
            esc_html(lead),
            esc_html(url),
            esc_html(title),
        )
        markdown = "%s\n[%s](%s)" % (lead, title, url)
    else:
        html = '<p>%s</p><p><b>%s</b></p>' % (esc_html(lead), esc_html(title))
        markdown = "%s\n**%s**" % (lead, title)
    return text, html, markdown


def build_link_mention(target, keyword=""):
    """과거 글 문단 뒤에 붙일 '연결 멘트 + 링크' (텍스트/HTML/마크다운)."""
    title = str((target or {}).get("title") or "관련 글").strip()
    url = _lm_target_url(target)
    kw = str(keyword or "").strip()
    if kw:
        lead = "‘%s’ 이야기를 더 자세히 정리한 글입니다." % kw
    elif title:
        lead = "이야기가 나온 김에, ‘%s’도 함께 보면 좋습니다." % _lm_excerpt(title, 40)
    else:
        lead = "이야기가 나온 김에, 함께 보면 좋은 글을 남깁니다."
    text, html, markdown = _lm_mention_parts(lead, target)
    return {"text": text, "html": html, "markdown": markdown, "url": url, "keyword": kw}


def build_link_box(items, intro="함께 보면 좋은 글"):
    """글 맨 아래에 붙일 '📌 함께 보면 좋은 글' 블록 (네이버 에디터 붙여넣기용)."""
    usable = [item for item in (items or []) if str(item.get("url") or "").startswith("http")]
    intro = str(intro or "함께 보면 좋은 글").strip() or "함께 보면 좋은 글"
    text_lines = ["📌 " + intro]
    html_parts = ['<p>📌 <b>%s</b></p><ul>' % esc_html(intro)]
    md_lines = ["📌 " + intro]
    for item in usable:
        title = str(item.get("title") or item.get("url")).strip()
        url = str(item.get("url")).strip()
        text_lines.append("• %s" % title)
        text_lines.append("  %s" % url)
        html_parts.append(
            '<li><a href="%s" target="_blank" rel="noopener">%s</a></li>'
            % (esc_html(url), esc_html(title))
        )
        md_lines.append("- [%s](%s)" % (title, url))
    html_parts.append("</ul>")
    return {
        "intro": intro,
        "items": [{"title": str(i.get("title") or ""), "url": str(i.get("url") or "")} for i in usable],
        "text": "\n".join(text_lines) if usable else "",
        "html": "".join(html_parts) if usable else "",
        "markdown": "\n".join(md_lines) if usable else "",
    }


def _lm_insert_hint(target_structure, candidate):
    """새 글 본문 안에서 이 과거 글을 언급하면 좋은 자리."""
    if not target_structure or not target_structure.get("sections"):
        return "본문 맨 아래 ‘📌 함께 보면 좋은 글’ 자리"
    cues = [candidate.get("keyword") or ""] + _lm_tokens(candidate.get("title"))[:6]
    best = None
    number = 0
    for section in target_structure.get("sections") or []:
        for para in section.get("paragraphs") or []:
            number += 1
            score = _lm_score(cues, para)
            if best is None or score > best["score"]:
                best = {"score": score, "no": number, "para": para, "heading": section.get("heading")}
    if best and best["score"] >= 2:
        where = (
            "‘%s’ 소제목 아래" % _lm_excerpt(best["heading"], 24)
            if best.get("heading")
            else "본문 %d번째 문단" % best["no"]
        )
        return "%s ‘%s’ 문단 근처" % (where, _lm_excerpt(best["para"], 32))
    return "본문 맨 아래 ‘📌 함께 보면 좋은 글’ 자리"


# --- Gemini 로 위치·멘트 다듬기 (없으면 폴백) ---------------------------------

def refine_link_plan_with_gemini(cfg, target, reverse_items):
    """추천 위치·멘트를 Gemini 로 다듬는다. 실패하면 None (호출부가 폴백 유지)."""
    if not reverse_items or not has_ai(cfg):
        return None
    lines = []
    for index, item in enumerate(reverse_items, 1):
        lines.append(
            "[%d] %s\n- 현재 추천 위치: %s\n- 인용: %s"
            % (index, item.get("title"), item.get("location"), item.get("quote"))
        )
    prompt = (
        "너는 네이버 블로그 내부 링크 편집자다. 새 글을 과거 글 어디에 넣으면 독자가 자연스럽게 "
        "이어 읽을지 정한다. 과거 글 본문을 고쳐 쓰지 말고, 이미 있는 문단 뒤에 한 줄 멘트와 링크를 "
        "넣을 자리만 고른다.\n\n"
        "[새 글]\n제목: %s\n핵심 키워드: %s\n본문 앞부분: %s\n\n"
        "[과거 글 후보]\n%s\n\n"
        "규칙: location 은 ‘…’ 소제목 아래 / … 문단 뒤 처럼 한국어로 구체적으로. "
        "message 는 그 과거 글 말투로 1~2문장, 새 글 제목을 자연스럽게 언급하고 링크는 넣지 않는다. "
        "JSON 만 출력: {\"reverse\":[{\"index\":1,\"location\":\"...\",\"message\":\"...\"}],"
        "\"box_intro\":\"함께 보면 좋은 글\"}"
    ) % (
        str(target.get("title") or ""),
        ", ".join((target.get("keywords") or [])[:8]),
        _lm_excerpt(target.get("body") or "", 1200),
        "\n\n".join(lines),
    )
    try:
        text = call_ai(cfg, prompt, timeout=120)
    except Exception:  # noqa: BLE001 — AI 실패는 폴백으로 조용히 넘어간다
        return None
    # v1.0.9) 본문 따옴표 이스케이프 누락·끝 잘림에도 멘트를 살린다 (_loads_json_object)
    obj = _loads_json_object(text)
    if not isinstance(obj, dict):
        return None
    refined = {}
    for row in obj.get("reverse") or []:
        if not isinstance(row, dict):
            continue
        try:
            index = int(row.get("index"))
        except (TypeError, ValueError):
            continue
        location = str(row.get("location") or "").strip()
        message = str(row.get("message") or "").strip()
        if 0 < index <= len(reverse_items) and (location or message):
            refined[index] = {"location": location[:160], "message": message[:300]}
    if not refined:
        return None
    return {"items": refined, "box_intro": str(obj.get("box_intro") or "").strip()[:40]}


# --- 전체 계획 조립 -----------------------------------------------------------

def _lm_post_text(post):
    parts = []
    for section in (post or {}).get("sections") or []:
        if section.get("heading"):
            parts.append("> " + str(section["heading"]))
        parts.extend(str(p) for p in section.get("paragraphs") or [])
    return "\n\n".join(parts)


def build_link_plan(cfg, target, map_data, use_gemini=False, max_reverse=6, box_size=3):
    """역연결 추천 + 정방향 추천 + 📌 모음 박스를 한 번에 만든다."""
    target = target if isinstance(target, dict) else {}
    map_data = map_data if isinstance(map_data, dict) else {}
    try:
        max_reverse = max(1, min(LINKMAP_REVERSE_MAX, int(max_reverse or 6)))
    except (TypeError, ValueError):
        max_reverse = 6
    try:
        box_size = max(2, min(LINKMAP_BOX_MAX, int(box_size or 3)))
    except (TypeError, ValueError):
        box_size = 3

    target_url = _lm_target_url(target)
    target_post = None
    for post in map_data.get("posts") or []:
        if target_url and post.get("url") == target_url:
            target_post = post
            break
    already_linked_urls = list((target_post or {}).get("outgoing") or [])
    target_structure = post_structure(target.get("body") or "") if target.get("body") else None

    ranked = rank_link_candidates(
        map_data, target, limit=max(LINKMAP_RANK_MAX, max_reverse + box_size + 2)
    )
    reverse = []
    for candidate in ranked:
        # 이 과거 글이 이미 새 글을 링크하고 있으면 역연결은 필요 없다
        if target_url and target_url in (candidate.get("outgoing") or []):
            continue
        mention = build_link_mention(target, candidate.get("keyword"))
        reverse.append(
            {
                "title": candidate["title"],
                "url": candidate["url"],
                "log_no": candidate["log_no"],
                "published": candidate["published"],
                "score": candidate["score"],
                "keyword": candidate["keyword"],
                "section": candidate["section"],
                "quote": candidate["quote"],
                "paragraph_no": candidate["paragraph_no"],
                "location": candidate["location"],
                "message": mention["text"],
                "message_html": mention["html"],
                "message_markdown": mention["markdown"],
                "already_linked": False,
            }
        )
        if len(reverse) >= max_reverse:
            break

    forward = []
    for candidate in ranked:
        if candidate["url"] in already_linked_urls:
            continue
        mention = build_link_mention(target, candidate.get("keyword"))
        forward.append(
            {
                "title": candidate["title"],
                "url": candidate["url"],
                "published": candidate["published"],
                "score": candidate["score"],
                "keyword": candidate["keyword"],
                "quote": candidate["quote"],
                "insert_hint": _lm_insert_hint(target_structure, candidate),
                "message": mention["text"],
                "message_html": mention["html"],
                "message_markdown": mention["markdown"],
            }
        )
        if len(forward) >= LINKMAP_BOX_MAX:
            break

    box = build_link_box(forward[:box_size])
    ai = {"used": False, "error": "", "requested": bool(use_gemini)}
    if use_gemini and reverse:
        refined = refine_link_plan_with_gemini(cfg or {}, target, reverse)
        if refined:
            ai["used"] = True
            for index, row in (refined.get("items") or {}).items():
                item = reverse[index - 1]
                if row.get("location"):
                    item["location"] = row["location"]
                if row.get("message"):
                    # 멘트만 AI 가 다듬고, 대상 글 링크는 그대로 붙여 준다
                    text, html, markdown = _lm_mention_parts(row["message"], target)
                    item["message"] = text
                    item["message_html"] = html
                    item["message_markdown"] = markdown
                    item["ai_message"] = True
            if refined.get("box_intro") and box["items"]:
                box = build_link_box(forward[:box_size], refined["box_intro"])
        else:
            ai["error"] = (
                "Gemini 로 다듬지 못해 키워드 매칭 결과를 그대로 씁니다. "
                "(키·한도·응답 형식 확인)"
            )

    warnings = []
    if not (map_data.get("posts") or []):
        warnings.append("스캔한 글이 없습니다. 먼저 [블로그 글 전체 스캔]을 눌러 주세요.")
    if not target_url:
        warnings.append(
            "새 글 주소가 비어 있어 넣을 멘트에 링크가 붙지 않습니다. "
            "발행 후 주소를 넣거나 ④번 에디터 글을 그대로 쓰면 됩니다."
        )
    if not reverse:
        warnings.append(
            "과거 글에서 이 글과 이어질 문단을 찾지 못했습니다. "
            "핵심 키워드를 2~4개 더 넣고 다시 눌러 보세요."
        )
    if len(forward) < 2:
        warnings.append("모음 박스에 넣을 과거 글이 2개 미만입니다. 글이 쌓이면 자동으로 채워집니다.")
    if ai.get("error"):
        warnings.append(ai["error"])

    return {
        "ok": True,
        "target": {
            "title": str(target.get("title") or ""),
            "url": target_url,
            "keywords": list(target.get("keywords") or []),
            "source": str(target.get("source") or ""),
            "body_chars": len(str(target.get("body") or "")),
        },
        "scanned_at": str(map_data.get("scanned_at") or ""),
        "map_count": len(map_data.get("posts") or []),
        "orphan_count": len([p for p in map_data.get("posts") or [] if p.get("orphan")]),
        "reverse": reverse,
        "forward": forward,
        "box": box,
        "already_linked": [
            {"title": str(p.get("title") or ""), "url": str(p.get("url") or "")}
            for p in map_data.get("posts") or []
            if p.get("url") in already_linked_urls
        ][:8],
        "ai": ai,
        "warnings": warnings,
    }


# --- 스캔 · 캐시 --------------------------------------------------------------

def linkmap_path():
    """스캔 캐시 경로 — DATA_DIR 를 실행 중에 바꿔도 같이 따라간다 (테스트 격리)."""
    return Path(DATA_DIR) / LINKMAP_FILE


def linkmap_load():
    data = load_json(linkmap_path(), {})
    if not isinstance(data, dict):
        data = {}
    posts = data.get("posts")
    data["posts"] = [p for p in posts if isinstance(p, dict)] if isinstance(posts, list) else []
    return data


def _linkmap_save(data):
    try:
        save_json(linkmap_path(), data)
    except OSError:
        pass


def linkmap_run_state():
    with _LINKMAP_RUN_LOCK:
        return dict(_LINKMAP_RUN)


def _linkmap_set_run(**kwargs):
    with _LINKMAP_RUN_LOCK:
        _LINKMAP_RUN.update(kwargs)


def linkmap_view():
    """화면용 링크 지도 — 문단 본문은 빼고 표에 필요한 값만 준다."""
    data = linkmap_load()
    posts = []
    for post in data.get("posts") or []:
        posts.append(
            {
                "title": str(post.get("title") or post.get("url") or ""),
                "url": str(post.get("url") or ""),
                "log_no": str(post.get("log_no") or ""),
                "published": str(post.get("published") or ""),
                "outgoing_count": _safe_int(post.get("outgoing_count")),
                "incoming_count": _safe_int(post.get("incoming_count")),
                "incoming_from": [
                    {"title": str(src.get("title") or ""), "url": str(src.get("url") or "")}
                    for src in (post.get("incoming_from") or [])[:6]
                    if isinstance(src, dict)
                ],
                "orphan": bool(post.get("orphan")),
                "chars": _safe_int(post.get("chars")),
                "paragraph_count": _safe_int(post.get("paragraph_count")),
                "error": str(post.get("error") or ""),
                "legacy": bool(post.get("legacy")),
            }
        )
    unknown = data.get("unknown_links") or []
    return {
        "ok": bool(data.get("ok")),
        "blog_id": str(data.get("blog_id") or ""),
        "scanned_at": str(data.get("scanned_at") or ""),
        "source": str(data.get("source") or ""),
        "count": len(posts),
        "link_total": _safe_int(data.get("link_total")),
        "orphan_count": len([p for p in posts if p["orphan"]]),
        "error_post_count": len([p for p in posts if p["error"]]),
        "unknown_count": len(unknown) if isinstance(unknown, list) else 0,
        "unknown_links": [str(u) for u in (unknown or [])[:10]] if isinstance(unknown, list) else [],
        "posts": posts,
        "error": str(data.get("error") or ""),
        "run": linkmap_run_state(),
    }


def scan_blog_link_map(
    blog_id=None,
    limit=LINKMAP_SCAN_LIMIT,
    force=False,
    progress=None,
    fetch_list=None,
    fetch_html=None,
    delay=0.0,
    save=True,
):
    """내 블로그 글 전체(최대 limit)를 돌며 본문 구조·내부 링크를 모아 지도를 만든다.

    fetch_list / fetch_html 을 넘기면 테스트에서 네트워크 없이 돌릴 수 있다.
    같은 글은 6시간 캐시를 써서 두 번째 스캔을 빠르게 한다 (force=True 면 다시 받는다).
    """
    cfg = get_config()
    bid = normalize_blog_id(blog_id) or normalize_blog_id((cfg.get("blog") or {}).get("blog_id"))
    if not bid:
        raise ApiError(
            "블로그 ID 가 없습니다. [API 설정] → 블로그 정보에서 trader315 처럼 넣어 주세요.",
            400,
        )
    try:
        limit = max(1, min(LINKMAP_SCAN_MAX, int(limit or LINKMAP_SCAN_LIMIT)))
    except (TypeError, ValueError):
        limit = LINKMAP_SCAN_LIMIT
    if not _LINKMAP_SCAN_LOCK.acquire(blocking=False):
        raise ApiError("이미 내부 링크 지도를 스캔하고 있습니다. 끝날 때까지 기다려 주세요.", 409)
    try:
        listing = fetch_list or fetch_blog_posts
        html_fetcher = fetch_html or (lambda url: fetch_blog_post_html(url, bid)[0])
        posts, source = listing(bid, limit=limit)
        cached = {str(p.get("url")): p for p in linkmap_load().get("posts") or [] if p.get("url")}
        now_ts = time.time()
        total = len(posts)
        entries = []
        for index, meta in enumerate(posts, 1):
            if not isinstance(meta, dict):
                continue
            url = canonical_blog_url(meta.get("url") or "", bid)
            if not url:
                continue
            title = _clean_feed_text(meta.get("title") or "")
            old = cached.get(url)
            reuse = bool(
                old
                and not force
                and now_ts - float(old.get("fetched_ts") or 0) < LINKMAP_CACHE_HOURS * 3600
            )
            if reuse:
                entry = dict(old)
                entry["title"] = title or entry.get("title") or url
                entry["published"] = meta.get("published") or entry.get("published") or ""
            else:
                entry = {
                    "title": title or url,
                    "url": url,
                    "log_no": blog_post_parts(url, bid)[1],
                    "published": str(meta.get("published") or ""),
                    "fetched_ts": now_ts,
                    "sections": [],
                    "paragraph_count": 0,
                    "outgoing": [],
                    "outgoing_count": 0,
                    "chars": 0,
                    "error": "",
                }
                try:
                    html_text = html_fetcher(url)
                    parsed = parse_blog_post_html(html_text, url)
                    if parsed:
                        structure = post_structure(parsed.get("markdown") or "")
                        entry["title"] = title or parsed.get("title") or url
                        entry["chars"] = parsed.get("chars") or 0
                    else:
                        region, _components = _split_se_components(html_text)
                        plain = _se_text(region) if region else ""
                        structure = post_structure_from_text(plain)
                        entry["title"] = title or _post_title_from_html(html_text) or url
                        entry["chars"] = len(re.sub(r"\s", "", plain))
                        entry["legacy"] = True
                    entry["sections"] = structure["sections"]
                    entry["paragraph_count"] = structure["paragraph_count"]
                    entry["outgoing"] = extract_post_links(html_text, bid, self_url=url)
                    entry["outgoing_count"] = len(entry["outgoing"])
                    entry["error"] = ""
                except ApiError as e:
                    entry["error"] = e.message[:200]
                except Exception as e:  # noqa: BLE001 — 글 하나 실패해도 지도는 계속 만든다
                    entry["error"] = "본문을 읽지 못했습니다: %s" % str(e)[:180]
            entries.append(entry)
            if progress:
                try:
                    progress(index, total, entry.get("title") or url)
                except Exception:  # noqa: BLE001
                    pass
            if delay:
                time.sleep(delay)

        by_url = {p["url"]: p for p in entries}
        incoming = {}
        unknown = set()
        for post in entries:
            for link in post.get("outgoing") or []:
                if link == post.get("url"):
                    continue
                if link in by_url:
                    bucket = incoming.setdefault(link, [])
                    if not any(src.get("url") == post["url"] for src in bucket):
                        bucket.append({"title": post.get("title"), "url": post["url"]})
                else:
                    unknown.add(link)
        link_total = 0
        for post in entries:
            got = incoming.get(post["url"], [])
            post["incoming_from"] = got
            post["incoming_count"] = len(got)
            post["orphan"] = bool(not got and not post.get("error"))
            link_total += _safe_int(post.get("outgoing_count"))

        result = {
            "ok": True,
            "app_version": VERSION,
            "blog_id": bid,
            "scanned_at": now_kst().strftime("%Y-%m-%d %H:%M"),
            "source": str(source or ""),
            "limit": limit,
            "count": len(entries),
            "link_total": link_total,
            "orphan_count": len([p for p in entries if p.get("orphan")]),
            "unknown_links": sorted(unknown)[:50],
            "posts": entries,
            "error": "",
        }
        if save:
            _linkmap_save(result)
        return result
    finally:
        _LINKMAP_SCAN_LOCK.release()


def _linkmap_worker(blog_id, limit, force):
    def report(done, total, title):
        _linkmap_set_run(
            phase="본문 읽는 중: %s" % _lm_excerpt(title, 42),
            done=done,
            total=total,
        )

    try:
        data = scan_blog_link_map(blog_id, limit=limit, force=force, progress=report)
        _linkmap_set_run(
            running=False,
            ok=True,
            phase="완료",
            done=len(data.get("posts") or []),
            total=len(data.get("posts") or []),
            finished_at=now_kst().strftime("%Y-%m-%d %H:%M"),
            error="",
        )
    except ApiError as e:
        _linkmap_set_run(
            running=False,
            ok=False,
            phase="실패",
            error=e.message,
            finished_at=now_kst().strftime("%Y-%m-%d %H:%M"),
        )
    except Exception as e:  # noqa: BLE001 — 백그라운드 스레드는 조용히 실패를 기록한다
        _linkmap_set_run(
            running=False,
            ok=False,
            phase="실패",
            error="스캔 중 문제가 생겼습니다: %s" % e,
            finished_at=now_kst().strftime("%Y-%m-%d %H:%M"),
        )


def start_linkmap_scan(limit=LINKMAP_SCAN_LIMIT, force=False):
    """[블로그 글 전체 스캔] — 백그라운드로 돌리고 진행 상태를 돌려준다."""
    if linkmap_run_state().get("running"):
        return {"started": False, "already": True, "run": linkmap_run_state()}
    cfg = get_config()
    bid = normalize_blog_id((cfg.get("blog") or {}).get("blog_id"))
    if not bid:
        _linkmap_set_run(
            running=False,
            ok=False,
            phase="실패",
            error="블로그 ID 가 없습니다. [API 설정] → 블로그 정보에서 trader315 처럼 넣어 주세요.",
            finished_at=now_kst().strftime("%Y-%m-%d %H:%M"),
        )
        return {"started": False, "already": False, "run": linkmap_run_state()}
    try:
        limit = max(1, min(LINKMAP_SCAN_MAX, int(limit or LINKMAP_SCAN_LIMIT)))
    except (TypeError, ValueError):
        limit = LINKMAP_SCAN_LIMIT
    _linkmap_set_run(
        running=True,
        ok=False,
        phase="글 목록 불러오는 중…",
        done=0,
        total=0,
        started_at=now_kst().strftime("%Y-%m-%d %H:%M"),
        finished_at="",
        error="",
        blog_id=bid,
    )
    threading.Thread(
        target=_linkmap_worker,
        args=(bid, limit, bool(force)),
        name="linkmap-scan",
        daemon=True,
    ).start()
    return {"started": True, "already": False, "run": linkmap_run_state()}


def api_linkmap_analyze(body):
    """[내부 링크 연결 점검] — 새 글 기준 역연결·정방향·모음 박스."""
    body = body if isinstance(body, dict) else {}
    cfg = get_config()
    blog_id = normalize_blog_id((cfg.get("blog") or {}).get("blog_id"))
    raw_url = str(body.get("url") or "").strip()
    url = canonical_blog_url(raw_url, blog_id) if raw_url else ""
    body_text = normalize_newlines(str(body.get("body") or ""))[:20000]
    map_data = linkmap_load()

    target_post = None
    if url:
        for post in map_data.get("posts") or []:
            if post.get("url") == url:
                target_post = post
                break
    title = str(body.get("title") or "").strip() or str((target_post or {}).get("title") or "")
    if not body_text and target_post:
        body_text = _lm_post_text(target_post)
    keywords = link_keywords(title, body.get("keywords"), body_text)
    if not title and not keywords:
        raise ApiError(
            "글 제목이나 핵심 키워드를 넣어 주세요. (예: 재무제표 보는 법)",
            400,
        )
    if not title:
        title = keywords[0]
    target = {
        "title": title,
        "url": url,
        "keywords": keywords,
        "keyword_weights": link_keyword_weights(title, body.get("keywords"), body_text),
        "body": body_text,
        "source": str(body.get("source") or ""),
    }

    scanned = False
    if not (map_data.get("posts") or []):
        if not blog_id:
            raise ApiError(
                "블로그 ID 가 없습니다. [API 설정] → 블로그 정보에서 trader315 처럼 넣어 주세요.",
                400,
            )
        map_data = scan_blog_link_map(blog_id, limit=min(12, LINKMAP_SCAN_LIMIT))
        scanned = True

    use_gemini = bool(body.get("use_gemini")) and has_ai(cfg)
    try:
        max_reverse = int(body.get("max_reverse") or 6)
    except (TypeError, ValueError):
        max_reverse = 6
    try:
        box_size = int(body.get("box_size") or 3)
    except (TypeError, ValueError):
        box_size = 3
    plan = build_link_plan(
        cfg,
        target,
        map_data,
        use_gemini=use_gemini,
        max_reverse=max_reverse,
        box_size=box_size,
    )
    plan["scanned"] = scanned
    plan["blog_id"] = blog_id
    if scanned:
        plan.setdefault("warnings", []).insert(
            0,
            "처음이라 최근 %d개 글만 먼저 읽고 추천했습니다. [블로그 글 전체 스캔]을 누르면 더 오래된 글까지 봅니다."
            % len(map_data.get("posts") or []),
        )
    return plan


# ---------------------------------------------------------------------------
# 3) 종목 수치 — 네이버 금융 (글 쓰는 시점 기준)
# ---------------------------------------------------------------------------

STOCK_AC_URL = "https://ac.stock.naver.com/ac?q=%s&target=stock"
STOCK_POLL_URL = "https://polling.finance.naver.com/api/realtime/domestic/stock/%s"
STOCK_BASIC_URL = "https://m.stock.naver.com/api/stock/%s/basic"
STOCK_INTEG_URL = "https://m.stock.naver.com/api/stock/%s/integration"


def format_money_kr(value):
    """3660421486000 -> '3조 6,604억' / 97937000000 -> '979억'"""
    try:
        v = int(round(float(value)))
    except (TypeError, ValueError):
        return "-"
    if v < 0:
        return "-" + format_money_kr(-v)
    jo, rest = divmod(v, 10 ** 12)
    eok = rest // 10 ** 8
    if jo:
        return "{:,}조{}".format(jo, " {:,}억".format(eok) if eok else "")
    if eok:
        return "{:,}억".format(eok)
    man = v // 10000
    if man:
        return "{:,}만".format(man)
    return "{:,}원".format(v)


def parse_int(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    s = str(value).strip().replace(",", "").replace("+", "")
    if not s or s == "-":
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def parse_float(value, default=0.0):
    if value is None:
        return default
    try:
        return float(str(value).replace(",", "").replace("+", ""))
    except (TypeError, ValueError):
        return default


def market_label(status):
    st = str(status or "").upper()
    if st in ("OPEN", "TRADING"):
        return "장중 기준"
    if st in ("PREOPEN", "PRE_OPEN"):
        return "장 시작 전 기준"
    if st:
        return "종가 기준"
    return "기준 시각"


def _as_of_text(traded_at):
    s = str(traded_at or "")
    m = re.match(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})", s)
    if m:
        return "%s %s" % (m.group(1), m.group(2))
    return s[:16]


def trading_value_text(value, status=""):
    """거래대금 표기 — 장 시작 전 0원과 실제 0원을 구분한다 (v1.0.10)."""
    if isinstance(value, int) and value > 0:
        return format_money_kr(value)
    if str(status or "").upper() in ("PREOPEN", "PRE_OPEN"):
        return "장 시작 전"
    if value == 0:
        return "0원"
    return "-"


def build_quote(code, query, name, price, ratio, market_value, trading_value, status, traded_at, market=""):
    ratio = round(float(ratio or 0), 2)
    sign = "+" if ratio > 0 else ""
    if isinstance(trading_value, int) and trading_value > 0:
        tv_state = "ok"
    elif str(status or "").upper() in ("PREOPEN", "PRE_OPEN"):
        tv_state = "preopen"
    elif trading_value == 0:
        tv_state = "zero"
    else:
        tv_state = "none"
    return {
        "query": query,
        "code": str(code or ""),
        "name": name or query,
        "market": market or "",
        "price": price,
        "price_text": "{:,}원".format(price) if isinstance(price, int) else "-",
        "ratio": ratio,
        "ratio_text": "%s%.2f%%" % (sign, ratio),
        "market_value": market_value,
        "market_value_text": format_money_kr(market_value) if market_value else "-",
        "trading_value": trading_value,
        "trading_value_text": trading_value_text(trading_value, status),
        "trading_value_state": tv_state,
        # v1.0.10) 최근 1개월 일별 최대 거래대금 — attach_max_trading_value 가 채운다
        "max_trading_value_1m": None,
        "max_trading_value_1m_text": "",
        "max_trading_value_1m_date": "",
        "max_trading_value_1m_date_text": "",
        "max_trading_value_1m_label": "",
        "status": str(status or ""),
        "status_label": market_label(status),
        "as_of": _as_of_text(traded_at),
    }


def parse_stock_polling(payload, query="", code=""):
    datas = (payload or {}).get("datas")
    if not datas:
        for area in ((payload or {}).get("result") or {}).get("areas") or []:
            if area.get("datas"):
                datas = area["datas"]
                break
    if not datas:
        raise ApiError("종목 시세를 찾지 못했습니다: %s" % query)
    d = datas[0]
    if not isinstance(d, dict):
        raise ApiError("종목 시세 응답을 읽지 못했습니다: %s" % query)

    # 형태 A: /api/realtime/domestic/stock/{code}
    if "closePrice" in d or "stockName" in d:
        price = parse_int(d.get("closePriceRaw"))
        if price is None:
            price = parse_int(d.get("closePrice"))
        ratio = d.get("fluctuationsRatioRaw")
        if ratio is None:
            ratio = parse_float(d.get("fluctuationsRatio"))
        mv = parse_int(d.get("marketValueFullRaw")) or parse_int(d.get("marketValueFull"))
        tv = parse_int(d.get("accumulatedTradingValueRaw")) or parse_int(
            d.get("accumulatedTradingValue")
        )
        market = ((d.get("stockExchangeType") or {}).get("nameKor")) or ""
        return build_quote(
            code or d.get("itemCode") or d.get("symbolCode") or "",
            query,
            d.get("stockName") or query,
            price,
            ratio,
            mv,
            tv,
            d.get("marketStatus"),
            d.get("localTradedAt"),
            market,
        )

    # 형태 B: polling ?query=SERVICE_ITEM:code
    price = parse_int(d.get("nv"))
    ratio = parse_float(d.get("cr"))
    count = parse_int(d.get("countOfListedStock")) or 0
    mv = price * count if (price and count) else None
    tv = parse_int(d.get("aa"))
    return build_quote(
        code or d.get("cd") or "",
        query,
        d.get("nm") or query,
        price,
        ratio,
        mv,
        tv,
        d.get("ms"),
        d.get("localTradedAt") or "",
    )


def resolve_stock_code(query):
    q = str(query or "").strip()
    if not q:
        raise ApiError("종목명을 입력해 주세요.")
    if re.fullmatch(r"\d{6}", q):
        return {"code": q, "name": "", "market": ""}
    data, _ = http_json(STOCK_AC_URL % urllib.parse.quote(q), timeout=12)
    items = [i for i in (data.get("items") or []) if isinstance(i, dict)]
    for item in items:
        code = str(item.get("code") or "")
        if item.get("category") == "stock" and re.fullmatch(r"\d{6}", code):
            return {"code": code, "name": item.get("name") or "", "market": item.get("typeName") or ""}
    if items:
        return {
            "code": str(items[0].get("code") or ""),
            "name": items[0].get("name") or "",
            "market": items[0].get("typeName") or "",
        }
    raise ApiError(
        "‘%s’ 종목을 찾지 못했습니다. 종목명이나 6자리 코드로 다시 입력해 주세요." % q
    )


def fetch_stock_quote(query):
    q = str(query or "").strip()
    if not q:
        raise ApiError("종목명을 입력해 주세요.")
    info = resolve_stock_code(q)
    code = info.get("code") or ""
    if not code:
        raise ApiError("‘%s’ 의 종목코드를 찾지 못했습니다." % q)
    first_error = None
    try:
        data, _ = http_json(
            STOCK_POLL_URL % urllib.parse.quote(code),
            headers={"Referer": "https://m.stock.naver.com/"},
            timeout=12,
        )
        quote = parse_stock_polling(data, query=q, code=code)
        if not quote.get("market"):
            quote["market"] = info.get("market") or ""
        if quote.get("price") is not None:
            # v1.0.10) 최근 1개월 최대 거래대금까지 붙여서 돌려준다
            return attach_max_trading_value(quote)
    except ApiError as e:
        first_error = e

    # 대체 경로 1: m.stock basic
    try:
        basic, _ = http_json(
            STOCK_BASIC_URL % urllib.parse.quote(code),
            headers={"Referer": "https://m.stock.naver.com/"},
            timeout=12,
        )
        mv = tv = None
        market = ((basic.get("stockExchangeType") or {}).get("nameKor")) or info.get("market") or ""
        try:
            integ, _ = http_json(
                STOCK_INTEG_URL % urllib.parse.quote(code),
                headers={"Referer": "https://m.stock.naver.com/"},
                timeout=12,
            )
            for row in integ.get("totalInfos") or []:
                key = str(row.get("key") or "")
                if key == "시총":
                    mv = _korean_money_to_int(row.get("value"))
                elif key == "대금":
                    tv = _korean_money_to_int(row.get("value"))
        except ApiError:
            pass
        price = parse_int(basic.get("closePrice"))
        ratio = parse_float(basic.get("fluctuationsRatio"))
        if price is None:
            raise first_error or ApiError("종목 시세를 읽지 못했습니다: %s" % q)
        return attach_max_trading_value(
            build_quote(
                code,
                q,
                basic.get("stockName") or info.get("name") or q,
                price,
                ratio,
                mv,
                tv,
                basic.get("marketStatus"),
                basic.get("localTradedAt"),
                market,
            )
        )
    except ApiError as e:
        raise first_error or e


def _korean_money_to_int(text):
    """'3조 6,604억' / '979억' / '-' -> int"""
    s = str(text or "").replace(",", "").replace(" ", "")
    if not s or s == "-":
        return None
    total = 0
    jo = re.search(r"(\d+)조", s)
    eok = re.search(r"(\d+)억", s)
    man = re.search(r"(\d+)만", s)
    if jo:
        total += int(jo.group(1)) * 10 ** 12
    if eok:
        total += int(eok.group(1)) * 10 ** 8
    if man:
        total += int(man.group(1)) * 10 ** 4
    if total:
        return total
    return parse_int(s)


# ---------------------------------------------------------------------------
# 3-A-2) 전 종목 누락 방지 (v1.0.14)
#
# 20종목을 넣어도 Gemini 가 표와 본문에 5~6개만 추리던 문제를 세 겹으로 막는다.
#   1) 종목 수에 맞춰 목표 글자 수와 출력 토큰을 늘린다
#   2) 프롬프트에 "전달된 종목은 총 N개, N개 전부" 를 명시한다
#   3) 원고가 나온 뒤 표·본문의 반영 여부를 검사하고, 빠진 종목만 1회 더 생성해 합친다
# ---------------------------------------------------------------------------


def quote_dicts(quotes):
    """종목 자료 목록에서 dict 만 추린다."""
    return [q for q in (quotes or []) if isinstance(q, dict)]


def stock_name_list(quotes):
    """전달된 종목 이름을 중복 없이 순서대로. (표·본문 누락 검사의 기준)"""
    names = []
    for quote in quote_dicts(quotes):
        name = str(quote.get("name") or quote.get("query") or "").strip()
        if name and name not in names:
            names.append(name)
    return names


def stock_length_guide(count):
    """종목 수에 따른 목표 글자 수 (공백 포함, 표·Q&A 포함)."""
    count = int(count or 0)
    if count >= 15:
        return "4,500~9,500자"
    if count >= 10:
        return "4,500~7,500자"
    if count >= 2:
        return "3,200~4,800자"
    return "2,500~3,400자"


def stock_breakdown_lines(count):
    """종목 하나당 개별 풀이 줄 수. 종목이 많으면 짧고 밀도 있게."""
    return "2~3줄" if int(count or 0) >= 12 else "2~4줄"


def gemini_max_output_tokens(quote_count=0):
    """종목이 많으면 출력 토큰을 올려 JSON 이 잘리지 않게 한다. (v1.0.14)"""
    return GEMINI_MAX_OUTPUT_TOKENS_LARGE if int(quote_count or 0) >= 10 else GEMINI_MAX_OUTPUT_TOKENS


def stock_count_directive(quotes, table=True):
    """[전 종목 필수] 블록 — 원고 프롬프트·종목 블록·설계도 프롬프트가 같이 쓴다.

    v1.0.19) table=False 면 비교표를 빼고 본문 번호 소제목만 강조한다(테마 3단 양식).
    """
    names = stock_name_list(quotes)
    count = len(names)
    if count < 2:
        return ""
    if table:
        where = (
            "- 이 중 %s만 골라 쓰면 실패다. 반드시 **%d개 전부**를 상단 비교표에 행으로 넣고, "
            "표 아래 본문에서도 **%d개 전부**를 하나씩 소제목(`> 종목명` 또는 `1. 종목명`)으로 개별 풀이한다.\n"
            % (("5~6개" if count >= 8 else "일부"), count, count)
        )
    else:
        where = (
            "- 이 중 일부만 골라 쓰면 실패다. **비교표 없이** 본문에서 **%d개 전부**를 "
            "`1. 종목명(코드)`, `2.`, `3.` … 번호 소제목으로 하나씩 개별 풀이한다.\n" % count
        )
    message = (
        "[전 종목 필수 — 이 글에 넘긴 종목은 총 {count}개다]\n"
        "- 넘긴 종목({count}개): {names}\n"
        "{where}"
        "- 번호 소제목을 쓸 때는 종목마다 `1.` 을 반복하지 말고 `1.`, `2.`, `3.` … 차례로 올려 쓴다(22번).\n"
        "- \"대표 3개만\"·\"나머지는 표 참고\"·\"주요 종목 위주로\"로 넘기지 않는다. 빠진 종목이 한 개라도 있으면 실패다.\n"
        "- 이 글의 목표 분량은 {guide}다(종목 {count}개 전부를 담기 위한 값). 종목 하나는 {lines}로 핵심만 밀도 있게 쓰고, "
        "분량이 남으면 인사말·군더더기를 줄이되 종목 풀이는 빼지 않는다."
    )
    return message.format(
        count=count,
        names=", ".join(names),
        where=where,
        guide=stock_length_guide(count),
        lines=stock_breakdown_lines(count),
    )


def stock_prompt_block(quotes, table=True, compact=False):
    if not quotes:
        return ""
    count = len(stock_name_list(quotes))
    header = "[종목 수치 — 글 쓰는 시점 기준]"
    if count >= 2:
        header = "[종목 수치 — 글 쓰는 시점 기준 · 전달된 종목 %d개]" % count
    quote_lines, uses_month = stock_quote_lines(quotes)
    lines = [header] + quote_lines
    if compact:
        # v1.0.31) Groq 압축본 — 긴 표 설명 대신 한 줄로 줄인다(종목 수치는 그대로 전부 넣는다)
        if table:
            tail = (
                "※ 전달된 종목을 빠짐없이 표와 본문에 쓴다. 종목마다 시총·거래대금만 쓰고 현재가·등락률은 본문에 쓰지 않는다. "
                "없는 값은 지어내지 않는다."
            )
        else:
            tail = (
                "※ 전달된 종목을 빠짐없이 하나씩 쓴다. 비교표 없이 `1. 종목명(코드)` 번호 소제목으로 종목마다 2~3줄씩 쓰고, "
                "종목마다 시총·거래대금만 쓴다. 없는 값은 지어내지 않는다."
            )
        if uses_month:
            tail += " 거래대금은 위 '최근 1개월 최대 거래대금'을 금액만 적는다."
        lines.append(tail)
        directive = stock_count_directive(quotes, table=table)
        if directive:
            lines.append(directive)
            # 긴 분량 지시와 압축본의 짧은 분량 지시가 부딪히지 않게 한 줄 더 붙인다
            lines.append(
                "- 단, 이번 호출은 출력 한도가 짧아 위 목표 분량 대신 본문 2,000~2,800자로 쓰고 종목당 2~3줄로 줄인다."
            )
        return "\n".join(lines)
    if table:
        tail = (
            "※ 제공된 종목이 8개 이상이면 3~4개만 골라 쓰지 말고, 전달된 종목을 빠짐없이 성격/역할별(대장주·소부장·후발주 등)로 묶어 정리한다. "
            "종목마다 시총·거래대금만 쓰고 현재가·등락률은 참고만 한다. 없는 값은 지어내지 않는다. "
            # v1.0.12) 테마·종목 글은 등락률 나열 대신 밸류체인/포지션 표로 3초에 보여준다
            "종목이 2개 이상이면 본문 상단 비교표를 `| 종목 | 포지션/사업 위치 | 최근 실적·수치 | 확인할 핵심 변수 |` 4칸으로 만들고, "
            "등락률만 나열하는 표는 쓰지 않는다(포지션은 대장주·소부장·후발주·수주/유통 같은 역할). "
            # v1.0.13) 표는 지도일 뿐 — 표 아래에서 종목을 하나씩 떼어 개별 풀이를 강제한다
            "[중요] 그 표는 3초 요약 지도일 뿐이고, 표로 종목 설명을 대체하면 안 된다. "
            "표 바로 뒤 본문에서 위 종목을 하나씩 떼어내어(`> 종목명` 인용구 소제목 또는 `1. 종목명` 번호 소제목) "
            "사업 위치·시총/거래대금·차트 흐름·핵심 모멘텀을 %s씩 개별로 빠짐없이 전부 개별 풀이한다. "
            "번호 소제목을 쓸 때는 종목마다 번호를 1씩 올린다(1., 2., 3. …). "
            "'나머지는 표 참고'로 넘기지 않는다. "
            # v1.0.14) 종목 수에 맞춰 분량·줄 수를 동적으로 안내한다
            "종목이 여러 개인 글은 개별 풀이를 다 담을 수 있게 본문을 %s까지 늘려도 된다."
            % (stock_breakdown_lines(count), stock_length_guide(count))
        )
    else:
        tail = (
            "※ 제공된 종목이 8개 이상이면 3~4개만 골라 쓰지 말고, 전달된 종목을 빠짐없이 정리한다. "
            "종목마다 시총·거래대금만 쓰고 현재가·등락률은 참고만 한다. 없는 값은 지어내지 않는다. "
            # v1.0.20) 테마 양식 — 비교표 없이 도입 직후 바로 전 종목, 종목마다 차트→수치→사업·코멘트→재무 순서
            "**이 글은 비교표를 쓰지 않는다.** 도입 직후 바로 본문에서 위 종목을 `1. 종목명(코드) — 한 줄 설명`, `2.`, `3.` … 번호 소제목으로 "
            "하나씩 떼어내어 `[차트 위치: ...]` → `시가총액 OOO억, 거래대금 OOO억.` → 사업 2~3줄+실전 코멘트 → `[재무제표 위치: ...]` → 재무 한 줄 평 "
            "순서로 %s씩 빠짐없이 개별 풀이한다. 차트 자리와 재무제표 자리는 종목마다 한 곳씩 넣는다. "
            "번호는 1씩 올리고, '나머지는 표 참고'로 넘기지 않는다. "
            "종목이 여러 개인 글은 개별 풀이를 다 담을 수 있게 본문을 %s까지 늘려도 된다."
            % (stock_breakdown_lines(count), stock_length_guide(count))
        )
    if uses_month:
        tail += (
            " 거래대금은 위에 적힌 ‘최근 1개월 최대 거래대금’을 쓰고, 본문에는 ‘거래대금 3,420억’처럼 금액만 적는다. "
            "시총·거래대금은 위 숫자와 다르게 쓰지 않는다(다르면 발행 직전에 실측값으로 자동 교정된다)."
        )
    lines.append(tail)
    directive = stock_count_directive(quotes, table=table)
    if directive:
        lines.append(directive)
    return "\n".join(lines)


def stock_quote_lines(quotes):
    """종목 수치 원본 줄만 (프롬프트 보완 호출도 같은 숫자를 쓴다)."""
    lines, uses_month = [], False
    for q in quote_dicts(quotes):
        month_value = q.get("max_trading_value_1m")
        if isinstance(month_value, int) and month_value > 0:
            uses_month = True
            tv_text = "최근 1개월 최대 거래대금 %s (%s)" % (
                q.get("max_trading_value_1m_text") or format_money_kr(month_value),
                q.get("max_trading_value_1m_date_text") or "",
            )
            tv_text = tv_text.replace(" ()", "")
        else:
            tv_text = "거래대금 %s" % q.get("trading_value_text")
            if q.get("trading_value_state") == "preopen":
                tv_text = "거래대금 오늘 집계 전"
        line = "- %s(%s): 현재가 %s (%s), 시총 %s, %s · %s" % (
            q.get("name") or q.get("query"),
            q.get("code") or "-",
            q.get("price_text"),
            q.get("ratio_text"),
            q.get("market_value_text"),
            tv_text,
            q.get("status_label"),
        )
        if q.get("as_of"):
            line += " " + q["as_of"]
        lines.append(line)
    return lines, uses_month


# --- 종목 반영 검사 · 누락 자동 보완 (v1.0.14) -------------------------------

STOCK_TABLE_HEADER = "| 종목 | 포지션/사업 위치 | 최근 실적·수치 | 확인할 핵심 변수 |"
STOCK_TABLE_SEP = "|---|---|---|---|"
STOCK_SECTION_ANCHORS = (
    "> 이런 경우엔 얘기가 달라집니다",
    "> 주의할 변수",
    "> 마무리하며",
    "> 자주 묻는 질문",
)


def _stock_prose_and_table(body):
    """본문을 ‘표 줄’과 ‘표 밖 본문’으로 나눈다."""
    table_lines, prose_lines = [], []
    for line in normalize_newlines(body).split("\n"):
        if str(line).strip().startswith("|"):
            table_lines.append(line)
        else:
            prose_lines.append(line)
    return "\n".join(prose_lines), "\n".join(table_lines)


def stock_coverage(body, quotes, table_required=True):
    """전달된 종목이 표와 본문에 각각 들어갔는지 검사한다.

    표에만 있고 본문 풀이가 없는 종목, 본문에만 있고 표 행이 없는 종목을 모두 빠짐으로 본다.
    v1.0.19) table_required=False — 테마 3단 양식처럼 비교표가 없는 글은 본문만 검사한다.
    """
    names = stock_name_list(quotes)
    prose, table = _stock_prose_and_table(body)
    rows, missing, missing_table, missing_body = [], [], [], []
    for name in names:
        in_table = (name in table) if table_required else True
        in_body = name in prose
        rows.append({"name": name, "table": in_table, "body": in_body, "ok": in_table and in_body})
        if not in_table:
            missing_table.append(name)
        if not in_body:
            missing_body.append(name)
        if not (in_table and in_body):
            missing.append(name)
    reflected = len(names) - len(missing)
    return {
        "total": len(names),
        "reflected": reflected,
        "missing": missing,
        "missing_table": missing_table,
        "missing_body": missing_body,
        "rows": rows,
        "label": "종목 반영: %d / %d개%s" % (reflected, len(names), "" if table_required else " (본문)"),
        "table_required": bool(table_required),
        "ok": not missing,
    }


def stock_check_item(coverage):
    """체크리스트 한 줄(‘종목 반영: 20 / 20개’)."""
    if not coverage or coverage.get("total", 0) < 2:
        return None
    missing = coverage.get("missing") or []
    detail = coverage.get("label") or ""
    if missing:
        head = ", ".join(missing[:5])
        if len(missing) > 5:
            head += " 외 %d개" % (len(missing) - 5)
        detail += " — 빠짐: " + head
    else:
        detail += " — 본문 전 종목 반영" if not coverage.get("table_required", True) else " — 표·본문 전 종목 반영"
    return {
        "key": "stocks",
        "label": "종목 반영",
        "ok": bool(coverage.get("ok")),
        "count": coverage.get("reflected", 0),
        "need": "%d / %d개" % (coverage.get("total", 0), coverage.get("total", 0)),
        "detail": detail,
    }


def _clean_table_rows(value):
    """보완 응답의 표 행을 `| ... |` 줄 목록으로 다듬다."""
    items = []
    if isinstance(value, str):
        items = value.split("\n")
    elif isinstance(value, (list, tuple)):
        for item in value:
            if isinstance(item, str):
                items.extend(item.split("\n"))
            elif isinstance(item, dict):
                cells = [str(v).strip() for v in item.values() if str(v).strip()]
                if cells:
                    items.append("| " + " | ".join(cells) + " |")
    out = []
    for line in items:
        text = str(line or "").strip()
        if not text or "|" not in text:
            continue
        out.append(text if text.startswith("|") else "| " + text.strip("|").strip() + " |")
    return out


def _clean_sections(value):
    """보완 응답의 개별 풀이를 `> 종목명` + 본문 모양의 글자로 다듬다."""
    if isinstance(value, str):
        return normalize_newlines(value).strip()
    if isinstance(value, (list, tuple)):
        blocks = []
        for item in value:
            if isinstance(item, str):
                blocks.append(item.strip())
            elif isinstance(item, dict):
                name = str(item.get("name") or item.get("stock") or item.get("종목") or "").strip()
                text = str(
                    item.get("text") or item.get("body") or item.get("content") or item.get("description") or ""
                ).strip()
                if name and text:
                    blocks.append("> %s\n%s" % (name, text))
                elif text:
                    blocks.append(text)
        return normalize_newlines("\n\n".join(b for b in blocks if b)).strip()
    return ""


def _intro_end_index(lines):
    """첫 문단 바로 뒤(첫 빈 줄) 위치. 표가 없을 때 새 표를 넣을 자리."""
    seen = False
    for index, line in enumerate(lines or []):
        if str(line).strip():
            seen = True
        elif seen:
            return index
    return len(lines or [])


def merge_stock_table_rows(body, row_lines):
    """빠진 종목의 표 행을 기존 표 맨 끝에 붙인다. 표가 없으면 표를 새로 만든다."""
    rows = [str(r).strip() for r in (row_lines or []) if str(r).strip()]
    if not rows:
        return normalize_newlines(body)
    lines = normalize_newlines(body).split("\n")
    tables = find_markdown_tables(lines)
    if not tables:
        block = [STOCK_TABLE_HEADER, STOCK_TABLE_SEP] + rows
        at = _intro_end_index(lines)
        lines[at:at] = [""] + block + [""]
        return "\n".join(lines)
    # 종목 표를 우선 고른다(정책 표가 앞에 있어도 종목 행이 엉뚱한 표에 붙지 않게)
    table = next(
        (t for t in tables if "종목" in " ".join(str(c) for c in (t.get("header") or []))),
        tables[0],
    )
    header_cells = [str(c).strip() for c in (table.get("header") or [])]
    fresh = []
    for row in rows:
        if TABLE_SEP_RE.match(row):
            continue
        if [c.strip() for c in table_cells(row)] == header_cells:
            continue
        fresh.append(row)
    if not fresh:
        return normalize_newlines(body)
    at = int(table["end"]) + 1
    lines[at:at] = fresh
    return "\n".join(lines)


def merge_stock_sections(body, section_text):
    """빠진 종목의 개별 풀이를 리스크·마무리 블록 바로 앞에 붙인다."""
    text = normalize_newlines(section_text or "").strip()
    if not text:
        return normalize_newlines(body)
    lines = normalize_newlines(body).split("\n")
    anchor = None
    for marker in STOCK_SECTION_ANCHORS:
        for index, line in enumerate(lines):
            if str(line).strip().startswith(marker):
                anchor = index
                break
        if anchor is not None:
            break
    block = [""] + text.split("\n") + [""]
    if anchor is None:
        merged = normalize_newlines(body).rstrip("\n") + "\n" + "\n".join(block).rstrip("\n") + "\n"
    else:
        lines[anchor:anchor] = block
        merged = "\n".join(lines)
    # 이어 붙인 자리의 빈 줄이 세 줄 넘게 벌어지지 않게 정리한다
    return re.sub(r"\n{3,}", "\n\n", merged)


def loads_json_object(raw):
    """깨진 JSON 도 살릴 수 있는 만큼 살려 dict 로. (보완 응답용)"""
    text = _strip_json_fence(str(raw or ""))
    no_trailing = re.sub(r",(\s*[}\]])", r"\1", text)
    for candidate in (text, no_trailing, _repair_json_text(text), _repair_json_text(no_trailing)):
        if not candidate:
            continue
        try:
            loaded = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(loaded, dict):
            return loaded
    return {}


SUPPLEMENT_SPEC = """[출력 형식]
아래 키를 가진 JSON 객체 하나만 출력한다. 코드블록 없이 순수 JSON 만.
{
  "table_rows": "| 종목 | 포지션/사업 위치 | 최근 실적·수치 | 확인할 핵심 변수 | 형식의 데이터 행만 줄바꿈으로",
  "sections": "> 종목명\\n본문 2~3줄\\n\\n> 다음 종목명\\n본문 2~3줄"
}
- table_rows: 머리줄·구분선(`|---|`)은 넣지 않는다. 빠진 종목의 데이터 행만 넣는다.
- sections: 빠진 종목 전부를 `> 종목명` 소제목 + 2~3줄 개별 풀이로. 이미 쓴 종목은 넣지 않는다.
- 이미 완성된 글에 그대로 이어 붙일 수 있게, 인사말·도입·마무리·면책 문구는 쓰지 않는다."""


def build_stock_supplement_prompt(keyword, quotes, missing_names, body, table_required=True, next_number=None):
    missing = [q for q in quote_dicts(quotes) if str(q.get("name") or q.get("query") or "").strip() in missing_names]
    quote_lines, _uses_month = stock_quote_lines(missing)
    if table_required:
        how = (
            "1) table_rows: 빠진 종목 전부를 기존 표와 같은 4칸(`| 종목 | 포지션·사업 위치 | 최근 실적·수치 | 확인할 핵심 변수 |`) 행으로 쓴다. "
            "포지션은 대장주·소부장·후발주·수주/유통 같은 역할, 실적·수치는 위에 적힌 시총·거래대금만, 핵심 변수는 확인할 한 가지로 적는다.\n"
            "2) sections: 빠진 종목 전부를 `> 종목명` 인용구 소제목 + 2~3줄 개별 풀이로 쓴다. 시총·거래대금·차트 흐름·핵심 모멘텀만 짧게.\n"
        )
        target = "표 행과 본문 개별 풀이"
    else:
        start = int(next_number or 1)
        how = (
            "1) table_rows: 빈 문자열(\"\"). 이 글에는 비교표를 넣지 않는다.\n"
            "2) sections: 빠진 종목 전부를 `%d. 종목명(종목코드)` 번호 소제목 + 2~3줄 개별 풀이로 쓴다. "
            "번호는 %d부터 하나씩 올린다. 각 종목마다 `[차트 위치: ...]`를 1곳 넣는다. 시총·거래대금·차트 흐름·핵심 모멘텀만 짧게.\n"
            % (start, start)
        )
        target = "본문 번호 소제목 개별 풀이"
    parts = [
        "너는 전업투자자 '송근형'의 네이버 블로그 대필 작가다. 아래 글은 이미 거의 완성됐는데, "
        "전달된 종목 중 몇 개가 빠졌다. 빠진 종목만 원래 글의 말투·형식으로 채워 넣는다.",
        "[주제]\n- 메인 키워드: %s" % (str(keyword or "").strip() or "(없음)"),
        "[이미 쓴 글 — 말투·문단 길이·형식을 그대로 이어받는다]\n---\n%s\n---" % _short(body, 4500),
        "[빠진 종목 수치 — 글 쓰는 시점 기준]\n" + "\n".join(quote_lines),
        "[빠진 종목 — 이번에 채울 종목은 정확히 %d개다]\n- %s\n"
        "- 이 %d개를 ***한 개도 빼지 말고 전부*** %s에 넣는다."
        % (len(missing_names), ", ".join(missing_names), len(missing_names), target),
        "[지시]\n" + how + "3) 이미 쓴 종목·문장을 반복하지 않고, 위 숫자에 없는 값을 지어내지 않는다.",
        SUPPLEMENT_SPEC,
    ]
    return "\n\n".join(parts)


def parse_stock_supplement(raw):
    """보완 응답 → (표 행 목록, 개별 풀이 글자)."""
    data = loads_json_object(raw)
    if not data:
        text = normalize_newlines(_strip_json_fence(str(raw or "")))
        return [], text.strip()
    rows = None
    for key in ("table_rows", "tableRows", "rows", "table"):
        if key in data:
            rows = data.get(key)
            break
    sections = None
    for key in ("sections", "writeups", "breakdown", "body"):
        if key in data:
            sections = data.get(key)
            break
    return _clean_table_rows(rows), _clean_sections(sections)


def supplement_missing_stocks(cfg, body, quotes, keyword="", max_calls=1, table_required=True):
    """빠진 종목을 감지해 1회만 추가 생성하고 기존 원고에 합친다.

    돌려주는 값: (새 본문, 정보 dict). 정보에는 호출 여부·합친 종목·남은 누락·표시 문구가 들어간다.
    v1.0.19) table_required=False — 비교표 없는 테마 3단 양식은 본문 번호 소제목만 채운다.
    """
    body = normalize_newlines(body)
    coverage = stock_coverage(body, quotes, table_required=table_required)
    info = {
        "total": coverage["total"],
        "reflected": coverage["reflected"],
        "label": coverage["label"],
        "called": False,
        "added": [],
        "missing": list(coverage["missing"]),
        "coverage": coverage,
        "warning": "",
    }
    if coverage["total"] < 2 or coverage["ok"] or not has_ai(cfg):
        return body, info
    missing_names = list(coverage["missing"])
    calls = 0
    while missing_names and calls < max(1, int(max_calls or 1)):
        calls += 1
        info["called"] = True
        try:
            used_numbers = [int(n) for n in re.findall(r"(?m)^\s*(\d+)[.)]\s+\S", body)]
            raw = call_ai(
                cfg,
                build_stock_supplement_prompt(
                    keyword,
                    quotes,
                    missing_names,
                    body,
                    table_required=table_required,
                    next_number=(max(used_numbers) + 1) if used_numbers else 1,
                ),
                timeout=120,
                max_tokens=gemini_max_output_tokens(len(missing_names)),
            )
        except Exception as exc:  # noqa: BLE001 — 보완 실패해도 원고는 그대로 돌려준다
            info["warning"] = "빠진 종목 보완 호출이 실패했습니다: %s" % str(exc)[:120]
            break
        rows, sections = parse_stock_supplement(raw)
        before = body
        if rows and table_required:
            body = merge_stock_table_rows(body, rows)
        if sections:
            body = merge_stock_sections(body, sections)
        after = stock_coverage(body, quotes, table_required=table_required)
        added = [name for name in missing_names if name not in after["missing"]]
        info["added"] = list(dict.fromkeys(info["added"] + added))
        body = normalize_newlines(body)
        if body == before:
            info["warning"] = "빠진 종목 보완 내용을 합치지 못했습니다(응답이 비었습니다)."
            break
        missing_names = list(after["missing"])
    final = stock_coverage(body, quotes, table_required=table_required)
    info["coverage"] = final
    info["total"] = final["total"]
    info["reflected"] = final["reflected"]
    info["label"] = final["label"]
    info["missing"] = list(final["missing"])
    if info["missing"] and not info["warning"]:
        info["warning"] = "%d개 종목이 아직 본문에 없습니다: %s" % (
            len(info["missing"]),
            ", ".join(info["missing"][:6]),
        )
    return body, info


def stock_check_report(body, quotes, table_required=True):
    """생성 직후 빠진 종목을 세기만 한다 — Gemini 추가 호출 없음 (v1.0.21).

    supplement_missing_stocks 와 같은 모양의 dict 를 돌려줘 화면의 '종목 반영: N / M개'
    표시와 체크리스트가 그대로 동작하게 한다. 보완은 사용자가 본문을 직접 고치는 몫이다.
    """
    coverage = stock_coverage(normalize_newlines(body), quotes, table_required=table_required)
    info = {
        "total": coverage["total"],
        "reflected": coverage["reflected"],
        "label": coverage["label"],
        "called": False,
        "added": [],
        "missing": list(coverage["missing"]),
        "coverage": coverage,
        "warning": "",
        "names": stock_name_list(quotes),
    }
    if coverage["missing"]:
        info["warning"] = "빠진 종목 %d개는 자동 보완하지 않았습니다(1회 호출 유지): %s — 필요하면 본문에 직접 넣으세요." % (
            len(coverage["missing"]),
            ", ".join(coverage["missing"][:6]),
        )
    return info


# ---------------------------------------------------------------------------
# 3-B) 관련주 자동 찾기 (v1.0.7) — 네이버 금융 테마 + 뉴스·자동완성·Gemini
# ---------------------------------------------------------------------------

NAVER_THEME_LIST_URL = "https://m.stock.naver.com/api/stocks/theme?page=%d&pageSize=%d"
NAVER_THEME_DETAIL_URL = "https://m.stock.naver.com/api/stocks/theme/%s?page=1&pageSize=%d"
NAVER_THEME_LEGACY_URL = "https://finance.naver.com/sise/theme.naver"
NAVER_THEME_LEGACY_DETAIL_URL = "https://finance.naver.com/sise/sise_group_detail.naver?type=theme&no=%s"
THEME_PAGE_HEADERS = {"Referer": "https://m.stock.naver.com/"}
_THEME_GROUPS_CACHE = {"ts": 0.0, "groups": []}
_THEME_GROUP_TTL = 600
THEME_SUFFIXES = ("테마주", "관련주", "대장주", "수혜주", "대표주", "종목", "주식", "테마")
STOCK_NAME_PARTICLES = (
    "으로부터", "에서", "에게", "부터", "까지", "보다", "처럼", "이라", "라고",
    "으로", "은", "는", "이", "가", "을", "를", "의", "에", "와", "과", "도", "만",
)
NEWS_NAME_STOPWORDS = set(
    "관련주 관련 테마주 테마 대장주 수혜주 종목 주가 상승 급등 하락 급락 마감 장중 오늘 내일 "
    "시장 증시 코스피 코스닥 투자자 외국인 기관 개인 거래량 거래대금 시가총액 공시 실적 매출 "
    "영업이익 전망 분석 리포트 특징주 상한가 하한가 보합 강세 약세 최대 최고 기록 돌파".split()
)


def normalize_theme_keyword(text):
    """‘로봇 테마주’ → ‘로봇’, ‘2차전지(전고체)’ → ‘2차전지전고체’ 처럼 비교용으로 다듬는다."""
    s = str(text or "").strip().lower()
    s = re.sub(r"[\s'\"“”‘’\[\](){}<>·,.;:/!?~`^*+=#%$@_-]+", "", s)
    changed = True
    while changed:
        changed = False
        for suffix in THEME_SUFFIXES:
            if s.endswith(suffix) and len(s) > len(suffix) + 1:
                s = s[: -len(suffix)]
                changed = True
    return s


def theme_match_score(name, keyword):
    """테마명과 입력 키워드의 일치도. 0이면 무관, 높을수록 먼저 쓴다."""
    key = normalize_theme_keyword(keyword)
    if not key:
        return 0
    raw = str(name or "")
    flat = normalize_theme_keyword(raw)
    core = normalize_theme_keyword(re.split(r"[\(/]", raw)[0])
    if not flat:
        return 0
    if flat == key:
        return 100
    if core == key:
        return 95
    if flat.startswith(key) or core.startswith(key):
        return 85
    if key in flat:
        return 75
    if len(flat) >= 2 and flat in key:
        return 65
    return 0


def parse_naver_theme_groups(payload):
    groups = []
    seen = set()
    for g in (payload or {}).get("groups") or []:
        if not isinstance(g, dict):
            continue
        no = str(g.get("no") or "").strip()
        name = str(g.get("name") or "").strip()
        if not no or not name or no in seen:
            continue
        seen.add(no)
        groups.append(
            {
                "no": no,
                "name": name,
                "total_count": parse_int(g.get("totalCount")) or 0,
                "change_rate": parse_float(g.get("changeRate")),
            }
        )
    return groups


def fetch_naver_theme_groups(use_cache=True):
    """네이버 금융 테마 목록 (265개) — 100개씩 3쪽. 10분 캐시."""
    now = time.time()
    if use_cache and _THEME_GROUPS_CACHE["groups"] and now - _THEME_GROUPS_CACHE["ts"] < _THEME_GROUP_TTL:
        return _THEME_GROUPS_CACHE["groups"]
    groups = []
    seen = set()
    total = None
    try:
        for page in range(1, 5):
            data, _ = http_json(NAVER_THEME_LIST_URL % (page, 100), headers=THEME_PAGE_HEADERS, timeout=15)
            total = parse_int(data.get("totalCount")) or total
            rows = parse_naver_theme_groups(data)
            if not rows:
                break
            for row in rows:
                if row["no"] in seen:
                    continue
                seen.add(row["no"])
                groups.append(row)
            if total and len(groups) >= total:
                break
    except ApiError:
        # JSON 목록이 막히면 구 테마 페이지(EUC-KR)에서 테마 이름·번호만이라도 얻는다
        if not groups:
            try:
                legacy = parse_legacy_theme_groups(fetch_theme_html(NAVER_THEME_LEGACY_URL))
            except ApiError:
                legacy = []
            if not legacy:
                raise
            for row in legacy:
                if row["no"] in seen:
                    continue
                seen.add(row["no"])
                groups.append(row)
    if not groups:
        raise ApiError("네이버 금융 테마 목록을 읽지 못했습니다. 잠시 뒤 다시 시도해 주세요.", 502)
    _THEME_GROUPS_CACHE["ts"] = now
    _THEME_GROUPS_CACHE["groups"] = groups
    return groups


def match_theme_groups(groups, keyword, max_themes=3):
    scored = []
    for g in groups or []:
        score = theme_match_score(g.get("name"), keyword)
        if score <= 0:
            continue
        scored.append((score, int(g.get("total_count") or 0), g))
    scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
    out = []
    for score, _count, g in scored[: max(1, int(max_themes or 3))]:
        item = dict(g)
        item["score"] = score
        out.append(item)
    return out


def parse_theme_stock_row(row):
    """theme 상세 API 의 종목 1건 → 화면·프롬프트용 quote."""
    if not isinstance(row, dict):
        raise ApiError("테마 종목 응답을 읽지 못했습니다.")
    code = str(row.get("itemCode") or row.get("reutersCode") or "").strip()
    name = str(row.get("stockName") or "").strip()
    price = parse_int(row.get("closePriceRaw"))
    if price is None:
        price = parse_int(row.get("closePrice"))
    ratio = parse_float(row.get("fluctuationsRatioRaw"), None)
    if ratio is None:
        ratio = parse_float(row.get("fluctuationsRatio"))
    mv = (
        parse_int(row.get("marketValueRaw"))
        or parse_int(row.get("marketValueFullRaw"))
        or _korean_money_to_int(row.get("marketValue"))
    )
    tv = parse_int(row.get("accumulatedTradingValueRaw")) or _korean_money_to_int(
        row.get("accumulatedTradingValue")
    )
    market = ((row.get("stockExchangeType") or {}).get("nameKor")) or ""
    return build_quote(
        code,
        name,
        name,
        price,
        ratio,
        mv,
        tv,
        row.get("marketStatus"),
        row.get("localTradedAt"),
        market,
    )


def fetch_theme_html(url, timeout=15):
    """네이버 금융 구 페이지는 EUC-KR — 헤더·meta 를 보고 알맞게 디코딩한다."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
        "Referer": "https://finance.naver.com/",
    }
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(1_500_000)
            ctype = resp.headers.get("Content-Type") or ""
    except urllib.error.HTTPError as e:
        raise ApiError("네이버 금융 테마 페이지를 읽지 못했습니다. (HTTP %d)" % e.code, status=502)
    except urllib.error.URLError as e:
        raise ApiError("인터넷 연결을 확인해 주세요. (%s)" % getattr(e, "reason", e), status=0)
    except TimeoutError:
        raise ApiError("네이버 금융 응답이 늦어 시간 초과됐습니다.", status=0)
    charset = ""
    m = re.search(r"charset=([\w-]+)", ctype, re.I)
    if m:
        charset = m.group(1)
    if not charset:
        head = raw[:4000].decode("ascii", "ignore")
        m = re.search(r"charset=[\"']?([\w-]+)", head, re.I)
        if m:
            charset = m.group(1)
    for enc in (charset, "euc-kr", "cp949", "utf-8"):
        if not enc:
            continue
        try:
            return raw.decode(enc)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", "replace")


def parse_legacy_theme_groups(html):
    """구 테마 목록 페이지(EUC-KR) 폴백 — sise_group_detail 링크만 뽑는다."""
    out = []
    seen = set()
    for m in re.finditer(
        r'href="[^"]*sise_group_detail\.naver\?type=theme(?:&amp;|&)no=(\d+)"[^>]*>\s*([^<]{1,40})\s*<',
        str(html or ""),
    ):
        no, name = m.group(1), html_lib.unescape(m.group(2)).strip()
        if not no or not name or no in seen:
            continue
        seen.add(no)
        out.append({"no": no, "name": name, "total_count": 0, "change_rate": None})
    return out


def parse_legacy_theme_stocks(html):
    """구 테마 상세 페이지 폴백 — item/main.naver?code= 종목 링크를 뽑는다."""
    out = []
    seen = set()
    for m in re.finditer(
        r'item/main\.naver\?code=(\d{6})"[^>]*>\s*([^<]{1,30})\s*<', str(html or "")
    ):
        code, name = m.group(1), html_lib.unescape(m.group(2)).strip()
        if not code or not name or code in seen:
            continue
        seen.add(code)
        out.append({"itemCode": code, "stockName": name})
    return out


def fetch_naver_theme_stocks(no, limit=40):
    """테마 번호 → 종목 행 목록 (최대 100). 실패하면 구 상세 페이지로 폴백."""
    no = str(no or "").strip()
    if not no:
        raise ApiError("테마 번호가 없습니다.")
    size = max(1, min(100, int(limit or 40)))
    try:
        data, _ = http_json(
            NAVER_THEME_DETAIL_URL % (urllib.parse.quote(no), size),
            headers=THEME_PAGE_HEADERS,
            timeout=15,
        )
        rows = [r for r in (data.get("stocks") or []) if isinstance(r, dict)]
        if rows:
            return rows
    except ApiError:
        pass
    html = fetch_theme_html(NAVER_THEME_LEGACY_DETAIL_URL % urllib.parse.quote(no))
    return parse_legacy_theme_stocks(html)[:size]


def stock_autocomplete_items(query, limit=12):
    """주식 자동완성에서 ‘국내 상장(6자리 코드)’ 종목만 골라낸다."""
    q = str(query or "").strip()
    if not q:
        return []
    data, _ = http_json(
        STOCK_AC_URL % urllib.parse.quote(q), headers=THEME_PAGE_HEADERS, timeout=10
    )
    out = []
    for item in data.get("items") or []:
        if not isinstance(item, dict):
            continue
        code = str(item.get("code") or "").strip()
        name = str(item.get("name") or "").strip()
        if not name or not re.fullmatch(r"\d{6}", code):
            continue
        if name in [x["name"] for x in out]:
            continue
        out.append({"code": code, "name": name, "market": item.get("typeName") or ""})
        if len(out) >= limit:
            break
    return out


def strip_korean_particle(token):
    for particle in STOCK_NAME_PARTICLES:
        if token.endswith(particle) and len(token) > len(particle) + 1:
            return token[: -len(particle)]
    return token


def news_name_candidates(items, limit=12):
    """기사 제목·요약에서 종목명 후보 토큰만 뽑는다 (실제 종목인지는 따로 확인)."""
    out = []
    for item in items or []:
        text = str(item.get("title") or "") + " " + str(item.get("description") or "")
        for tok in re.findall(r"[가-힣A-Za-z][가-힣A-Za-z0-9]{1,9}", text):
            if len(tok) < 2 or tok in NEWS_NAME_STOPWORDS:
                continue
            if tok not in out:
                out.append(tok)
            stripped = strip_korean_particle(tok)
            if stripped != tok and stripped not in out:
                out.append(stripped)
            if len(out) >= limit:
                return out[:limit]
    return out[:limit]


def names_from_news_tokens(items, limit=12):
    """뉴스 토큰 → 주식 자동완성으로 ‘이름이 정확히 같은’ 상장사만 남긴다."""
    found = []
    for tok in news_name_candidates(items, limit=limit):
        try:
            info = resolve_stock_code(tok)
        except ApiError:
            continue
        name = str(info.get("name") or "").strip()
        if name and normalize_theme_keyword(name) == normalize_theme_keyword(tok):
            if name not in found:
                found.append(name)
        if len(found) >= limit:
            break
    return found


def parse_name_list(raw):
    """Gemini 가 준 종목명 목록(JSON 배열 또는 줄바꺼) → 이름 리스트."""
    text = _strip_json_fence(raw)
    obj = None
    try:
        obj = json.loads(text)
    except ValueError:
        m = re.search(r"\[[\s\S]*\]", text)
        if m:
            try:
                obj = json.loads(m.group(0))
            except ValueError:
                obj = None
    if obj is None and text.startswith("["):
        # v1.0.9) 따옴표가 깨졌거나 끝이 잘린 배열이면 이름만 건진다
        salvaged = [_json_unescape_value(m.group(1)) for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', text)]
        tail = re.search(r'"((?:[^"\\]|\\.)*)\s*$', text)
        if tail:
            last = _json_unescape_value(tail.group(1)).strip()
            if last and last not in salvaged:
                salvaged.append(last)
        if salvaged:
            obj = salvaged
    names = []

    def add(value):
        name = str(value or "").strip().strip('"').strip("'")
        name = re.sub(r"^[\s\-*\d.)]+", "", name)
        if 1 < len(name) <= 20 and name not in names:
            names.append(name)

    if isinstance(obj, dict):
        obj = obj.get("names") or obj.get("stocks") or obj.get("companies") or []
    if isinstance(obj, list):
        for it in obj:
            add(it if isinstance(it, str) else (it.get("name") if isinstance(it, dict) else ""))
    else:
        for line in text.split("\n"):
            add(line)
    return names


def names_from_gemini(cfg, theme, news, limit=15):
    """키가 있을 때만 — 뉴스 제목에서 테마 관련 상장사 이름을 1회 추출."""
    if not has_ai(cfg):
        return []
    heads = ["- " + str(item.get("title") or "") for item in (news or [])[:10]]
    prompt = (
        "너는 국내 주식 테마 정리 도우미다. 테마 '%s' 와 아래 기사 제목들을 보고, "
        "이 테마와 실제로 묶여 거래되는 **국내 상장사 종목명**을 최대 %d개 골라라.\n"
        "- 반드시 실제 상장사 이름만 쓴다. 종목명에 ‘관련주’·‘테마’·설명을 붙이지 않는다.\n"
        "- 확실하지 않은 이름은 뺐다. 중복은 하나만.\n"
        "- 출력은 [\"종목명1\", \"종목명2\", ...] 형태의 JSON 배열 하나만.\n\n"
        "[기사 제목]\n%s" % (theme, limit, "\n".join(heads) or "(없음)")
    )
    try:
        return parse_name_list(call_ai(cfg, prompt, timeout=60))[:limit]
    except ApiError:
        return []


def suggest_related_names(theme, cfg, limit=20, exclude_names=None):
    """테마에서 못 찾았을 때 — 자동완성 → 뉴스+Gemini → 뉴스 토큰 검증 순서."""
    limit = max(3, min(25, int(limit or 20)))
    seen = {normalize_theme_keyword(n) for n in (exclude_names or []) if n}
    names = []

    def add(name):
        key = normalize_theme_keyword(name)
        if not key or key in seen or len(names) >= limit:
            return
        seen.add(key)
        names.append(str(name).strip())

    # 1) 종목 자동완성 — 이름에 테마가 들어간 상장사 (예: ‘로봇’ → 휴림로봇)
    for query in (theme, theme + " 관련주"):
        try:
            for item in stock_autocomplete_items(query, limit=12):
                add(item["name"])
        except ApiError:
            pass
        if len(names) >= limit:
            return names

    # 2) 네이버 뉴스 검색 — Gemini 가 있으면 제목에서 종목명을 뽑고, 없으면 토큰 검증
    news = []
    if has_naver_open(cfg):
        try:
            news = parse_news_items(
                fetch_news_search(cfg, theme + " 관련주", display=8, sort="date"), limit=8
            )
        except ApiError:
            news = []
    if news:
        for name in names_from_gemini(cfg, theme, news, limit=limit):
            add(name)
        if len(names) < min(8, limit):
            for name in names_from_news_tokens(news, limit=12):
                add(name)
    return names


def discover_related_stocks(theme, limit=20, cfg=None):
    """테마명 → 관련 상장사 최대 limit개 + 실측 시세. 테마 페이지 우선, 뉴스·자동완성·Gemini 폴백."""
    cfg = cfg or get_config()
    theme = str(theme or "").strip()
    if not theme:
        raise ApiError("테마명이나 ①번 키워드를 먼저 넣어 주세요. (예: 2차전지, 로봇, 반도체)")
    limit = max(3, min(25, int(limit or 20)))
    quotes, errors, warnings = [], [], []
    seen = set()
    matched = []

    try:
        matched = match_theme_groups(fetch_naver_theme_groups(), theme, max_themes=3)
    except ApiError as exc:
        warnings.append("네이버 금융 테마 목록을 못 읽었습니다: %s" % exc.message)

    for group in matched:
        try:
            rows = fetch_naver_theme_stocks(group["no"], limit=40)
        except ApiError as exc:
            warnings.append("테마 ‘%s’ 종목을 못 읽었습니다: %s" % (group["name"], exc.message))
            rows = []
        added = 0
        for row in rows:
            label = str(row.get("stockName") or row.get("itemCode") or "")
            try:
                if row.get("closePriceRaw") or row.get("closePrice"):
                    quote = parse_theme_stock_row(row)
                else:
                    # 구 페이지 폴백 — 이름·코드만 있으니 실측 시세를 따로 붙인다
                    quote = fetch_stock_quote(row.get("itemCode") or label)
            except ApiError as exc:
                errors.append({"query": label, "message": exc.message})
                continue
            key = quote.get("code") or quote.get("name")
            if not key or key in seen:
                continue
            seen.add(key)
            quotes.append(quote)
            added += 1
        group["added"] = added

    source_labels = []
    if matched:
        source_labels.append("네이버 금융 테마")

    # 테마에서 종목이 적거나 없으면 뉴스·자동완성·Gemini 로 이름을 더 찾는다
    if len(quotes) < min(5, limit):
        names = suggest_related_names(
            theme, cfg, limit=limit, exclude_names=[q.get("name") for q in quotes]
        )
        for name in names:
            if len(quotes) >= limit:
                break
            try:
                quote = fetch_stock_quote(name)
            except ApiError as exc:
                errors.append({"query": name, "message": exc.message})
                continue
            key = quote.get("code") or quote.get("name")
            if not key or key in seen:
                continue
            seen.add(key)
            quotes.append(quote)
        if names:
            source_labels.append("뉴스·자동완성")

    if not quotes:
        raise ApiError(
            "‘%s’ 관련주를 찾지 못했습니다. ③번 입력창에 테마명을 직접 넣어 보세요. "
            "(예: 2차전지, 로봇, 반도체, 화장품)" % theme,
            404,
        )

    quotes.sort(
        key=lambda q: (q.get("trading_value") or 0, q.get("market_value") or 0), reverse=True
    )
    quotes = quotes[:limit]
    # v1.0.10) 테마 행에는 없는 최근 1개월 최대 거래대금을 병렬로 채운다
    missing = [q for q in quotes if not isinstance(q.get("max_trading_value_1m"), int)]
    if missing:
        with ThreadPoolExecutor(max_workers=min(6, len(missing))) as pool:
            list(pool.map(attach_max_trading_value, missing))
    return {
        "ok": True,
        "theme": theme,
        "themes": matched,
        "quotes": quotes,
        "count": len(quotes),
        "errors": errors[:8],
        "warnings": warnings,
        "source": "+".join(source_labels) or "auto",
        "source_label": " + ".join(source_labels) or "자동",
        "block": stock_prompt_block(quotes),
        "usage": usage_summary(cfg),
        "market": market_state(),
    }


# ---------------------------------------------------------------------------
# 3-C) 원고 팩트·시세 자동 검증 (v1.0.10)
#
#   생성 직후 본문을 스캔해서
#     ① 본문에 새로 나온 종목까지 네이버 금융 실측 시세를 붙이고
#     ② 본문의 시총 · 최근 1개월 최대 거래대금이 실측값과 다르면 실측값으로 고치고
#     ③ 실측 등락률과 반대 방향으로 서술한 문장을 잡아낸다.
#   숫자 교정은 네트워크만 있으면 즉시 되고, 문장 모순은 경고만 띄운 뒤
#   Gemini 1회 호출([✨ 모순 문장 AI 보정])로 고친다 — 원고 생성이 느려지지 않게.
# ---------------------------------------------------------------------------

STOCK_PRICE_URL = "https://m.stock.naver.com/api/stock/%s/price?pageSize=%d&page=1"

FACT_WINDOW_DAYS = 31        # 최근 1개월(달력 기준) — 보통 20~22거래일
FACT_HISTORY_ROWS = 30       # 일별 시세를 최대 몇 개까지 받을지
FACT_MAX_EXTRA_STOCKS = 8    # 본문에서 새로 찾을 종목 상한
FACT_MV_TOLERANCE = 0.05     # 시총이 5% 넘게 다르면 자동 교정
FACT_TV_TOLERANCE = 0.10     # 거래대금이 10% 넘게 다르면 자동 교정
FACT_UP_RATIO = 5.0          # +5% 이상이면 '올랐다'로 본다
FACT_DOWN_RATIO = -4.0       # -4% 이하이면 '내렸다'로 본다
FACT_HISTORY_TTL = 180       # 일별 시세 캐시(초) — 카드 조회·검증이 같은 값을 쓰게

_FACT_HISTORY_CACHE = {}

# 상승 쪽 서술 — 실제로는 급등인데 '소강·잔잔·보합'으로 쓰면 모순
FACT_UP_WORDS = (
    "급등", "폭등", "상한가", "불기둥", "강세", "상승", "올랐", "올라", "오름", "질주",
    "치솟", "날았", "신고가", "반등", "수직", "강했", "강한", "강합니다", "고공행진",
)
# 하락·횡보 쪽 서술 — 실제로는 급락인데 '급등·강세'로 쓰면 모순
FACT_DOWN_WORDS = (
    "급락", "폭락", "하한가", "약세", "하락", "밀렸", "밀리", "내렸", "내림", "빠졌",
    "조정", "주춤", "소강", "잔잔", "잠잠", "보합", "숨고르", "숨 고르", "쉬어",
    "곤두박질", "약했", "힘들",
)
# '상승하지 않았다'·'기미가 없었습니다' 처럼 부정된 서술은 방향 단어로 세지 않는다
FACT_NEGATIONS = ("않", "아니", "없")

# 자주 쓰는 상장사 이름 꼬리 — 본문에 코드 없이 이름만 나와도 찾아보기 위한 힌트
FACT_STOCK_SUFFIXES = (
    "전자", "화학", "케미칼", "제약", "바이오", "로보틱스", "중공업", "건설", "증권",
    "은행", "지주", "홀딩스", "소프트", "테크", "시스템", "엔터", "미디어", "통신",
    "텔레콤", "에너지", "식품", "제강", "철강", "항공", "해운", "물산", "리츠", "생명",
    "화재", "전기", "전선", "유리", "정밀", "기계", "모비스",
)

# 종목명처럼 보이지만 어디에나 나오는 말 — 자동완성 호출을 아끼려고 걸러낸다
FACT_GENERIC_TAILS = (
    "입니다", "합니다", "했습니다", "었다", "있다", "된다", "경우", "때문", "생각",
    "종목", "테마", "관련", "시장", "지수", "투자", "매매", "기준", "방법", "이유",
)

# 스튜디오가 본문에 남기는 안내 문구 — 발행 전에 지워야 하는 줄
FACT_LEFTOVER_MARKERS = (
    "여기에 사진을 넣고 이 줄 지우기",
    "여기에 차트 캡처를 넣고 이 줄 지우기",
    "여기에 재무제표 이미지를 넣고 이 줄 지우기",
    "📷 [사진 자리]",
    "📉 [차트 자리]",
    "📊 [재무제표 자리]",
)

FACT_MONEY_UNIT = r"(?:\d[\d,]*\s*조)?\s*(?:\d[\d,]*\s*억)?\s*(?:\d[\d,]*\s*만)?"
FACT_MV_RE = re.compile(r"(?:시가총액|시총)\s*(?:은|는|이|가|도|께|,|:|~)?\s*(" + FACT_MONEY_UNIT + r")")
FACT_TV_RE = re.compile(r"거래\s*대금\s*(?:은|는|이|가|도|,|:|~)?\s*(" + FACT_MONEY_UNIT + r")")
FACT_SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]?")


def reset_stock_history_cache():
    """일별 시세 캐시 비우기 (테스트·수동 새로고침용)."""
    _FACT_HISTORY_CACHE.clear()


def _month_day_text(value):
    """'2026-11-24' -> '11/24'"""
    s = str(value or "").strip()
    m = re.match(r"^\d{4}-(\d{2})-(\d{2})", s)
    if m:
        return "%d/%d" % (int(m.group(1)), int(m.group(2)))
    m = re.match(r"^\d{4}(\d{2})(\d{2})$", s)
    if m:
        return "%d/%d" % (int(m.group(1)), int(m.group(2)))
    return s


def parse_daily_price_rows(payload):
    """네이버 금융 일별 시세 응답 → [{date, close, volume, value, ratio}] (최신순).

    일별 시세에는 거래대금 필드가 없어서 `거래량 × 종가`로 계산한다.
    """
    rows = payload if isinstance(payload, list) else []
    if not rows and isinstance(payload, dict):
        rows = payload.get("price") or payload.get("datas") or []
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        day = str(row.get("localTradedAt") or row.get("dt") or "")[:10].replace(".", "-")
        price = parse_int(row.get("closePrice"))
        volume = parse_int(row.get("accumulatedTradingVolume"))
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) or not price or volume is None:
            continue
        out.append(
            {
                "date": day,
                "close": price,
                "volume": volume,
                "value": price * volume,
                "ratio": parse_float(row.get("fluctuationsRatio")),
            }
        )
    out.sort(key=lambda r: r["date"], reverse=True)
    return out


def fetch_daily_price_history(code, rows=FACT_HISTORY_ROWS, timeout=12, use_cache=True):
    """종목코드 → 최근 일별 시세. 같은 종목을 카드와 검증에서 두 번 부르지 않게 캐시한다."""
    code = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        raise ApiError("종목코드가 6자리가 아닙니다: %s" % code)
    key = (code, int(rows))
    now = time.time()
    if use_cache:
        hit = _FACT_HISTORY_CACHE.get(key)
        if hit and now - hit[0] < FACT_HISTORY_TTL:
            return [dict(r) for r in hit[1]]
    data, _ = http_json(
        STOCK_PRICE_URL % (urllib.parse.quote(code), int(rows)),
        headers={"Referer": "https://m.stock.naver.com/"},
        timeout=timeout,
    )
    parsed = parse_daily_price_rows(data)
    _FACT_HISTORY_CACHE[key] = (now, parsed)
    return [dict(r) for r in parsed]


def max_trading_value_1m(rows, today_value=None, today_date="", window_days=FACT_WINDOW_DAYS):
    """최근 1개월(달력 기준) 일별 거래대금 중 최댓값과 그 날짜.

    오늘(장중·장 마감 후) 실시간 거래대금이 그보다 크면 오늘 값이 최댓값이 된다.
    장 시작 전이라 오늘 값이 0이면 이력 값만 쓴다 (0원으로 덮어쓰지 않는다).
    """
    rows = [r for r in (rows or []) if isinstance(r, dict) and r.get("value")]
    today_text = str(today_date or "")[:10]
    today_value = today_value if isinstance(today_value, int) and today_value > 0 else None
    if not rows:
        if today_value:
            return {"value": today_value, "date": today_text, "days": 0, "today": True, "fallback": True}
        return None
    latest = rows[0]["date"]
    try:
        cutoff = (
            datetime.strptime(latest, "%Y-%m-%d") - timedelta(days=max(1, int(window_days)))
        ).strftime("%Y-%m-%d")
    except ValueError:
        cutoff = ""
    window = [r for r in rows if r["date"] >= cutoff] if cutoff else list(rows)
    if not window:
        window = rows[:1]
    best = max(window, key=lambda r: r["value"])
    out = {
        "value": best["value"],
        "date": best["date"],
        "days": len(window),
        "today": False,
        "fallback": False,
    }
    if today_value and today_value > out["value"] and (not today_text or today_text >= best["date"]):
        out.update({"value": today_value, "date": today_text or latest, "today": True})
    return out


def attach_max_trading_value(quote, window_days=FACT_WINDOW_DAYS):
    """quote 에 `max_trading_value_1m*` 필드를 붙인다. 실패하면 오늘 실시간 값으로 대신한다."""
    if not isinstance(quote, dict):
        return quote
    quote.setdefault("max_trading_value_1m", None)
    code = str(quote.get("code") or "").strip()
    today_value = quote.get("trading_value")
    today_value = today_value if isinstance(today_value, int) and today_value > 0 else None
    today_date = str(quote.get("as_of") or "")[:10]
    best = None
    if code:
        try:
            best = max_trading_value_1m(
                fetch_daily_price_history(code),
                today_value=today_value,
                today_date=today_date,
                window_days=window_days,
            )
        except Exception:  # noqa: BLE001 — 일별 시세는 있으면 좋고, 없으면 오늘 값으로 간다
            best = None
    if best is None:
        best = max_trading_value_1m([], today_value=today_value, today_date=today_date, window_days=window_days)
    if best:
        text = format_money_kr(best["value"])
        date_text = _month_day_text(best["date"])
        quote["max_trading_value_1m"] = best["value"]
        quote["max_trading_value_1m_text"] = text
        quote["max_trading_value_1m_date"] = best["date"]
        quote["max_trading_value_1m_date_text"] = date_text
        quote["max_trading_value_1m_days"] = best["days"]
        quote["max_trading_value_1m_today"] = bool(best["today"])
        quote["max_trading_value_1m_fallback"] = bool(best["fallback"])
        quote["max_trading_value_1m_label"] = "최근 1개월 최대 거래대금 %s (%s)" % (text, date_text)
    else:
        quote["max_trading_value_1m_text"] = ""
        quote["max_trading_value_1m_date"] = ""
        quote["max_trading_value_1m_date_text"] = ""
        quote["max_trading_value_1m_label"] = (
            "장 시작 전 · 최근 1개월 최대 거래대금 집계 전"
            if quote.get("trading_value_state") == "preopen"
            else ""
        )
    return quote


def fact_trading_value(quote):
    """검증·교정에 쓸 거래대금 (최근 1개월 최대 우선) → (값, 표기, 근거)."""
    quote = quote or {}
    value = quote.get("max_trading_value_1m")
    if isinstance(value, int) and value > 0:
        return value, quote.get("max_trading_value_1m_text") or format_money_kr(value), "1m"
    value = quote.get("trading_value")
    if isinstance(value, int) and value > 0:
        return value, format_money_kr(value), "today"
    return None, "", ""


# --- 본문에서 종목 찾기 -------------------------------------------------------

def _fact_quote_key(quote):
    return str((quote or {}).get("code") or (quote or {}).get("name") or "")


def _fact_generic_name(token):
    """종목명처럼 보이지만 기사·설명에 반복되는 일반어 — 자동완성을 부를 가치가 없다."""
    base = str(token or "").strip()
    if not base:
        return True
    if base in NEWS_NAME_STOPWORDS:
        return True
    return any(base.endswith(s) for s in FACT_GENERIC_TAILS)


def extract_body_stock_candidates(body, known_names=None, known_codes=None):
    """본문에서 종목 후보를 뽑는다 — `이름(000000)` 우선, 없으면 상장사 이름 꼬리로 힌트."""
    text = str(body or "")
    known_names = set(known_names or ())
    known_codes = set(known_codes or ())
    out, seen = [], set()

    def add(name, code=""):
        key = code or normalize_theme_keyword(name)
        if not key or key in seen:
            return
        seen.add(key)
        out.append({"name": name, "code": code})

    for m in re.finditer(r"([가-힣A-Za-z0-9&\.]{2,20})\s*\(\s*(\d{6})\s*\)", text):
        code = m.group(2)
        if code in known_codes:
            continue
        add(strip_korean_particle(m.group(1).strip()) or m.group(1).strip(), code)
        if len(out) >= FACT_MAX_EXTRA_STOCKS:
            return out[:FACT_MAX_EXTRA_STOCKS]

    # 2) 줄머리에 혼자 놓인 이름 — '- 로보티즈', '> 알테오젠' 처럼 제목·불릿으로 쓴 종목
    for line in text.split("\n"):
        m = re.match(r"^\s*(?:[-*·>#]+\s*)?([가-힣A-Za-z0-9&\.]{2,12})\s*(?:[,·]|$|은|는|이|가|의|도)", line)
        if not m:
            continue
        base = strip_korean_particle(m.group(1).strip())
        if len(base) < 3 or base in NEWS_NAME_STOPWORDS or _fact_generic_name(base):
            continue
        if normalize_theme_keyword(base) in known_names:
            continue
        add(base, "")
        if len(out) >= FACT_MAX_EXTRA_STOCKS:
            return out[:FACT_MAX_EXTRA_STOCKS]

    for tok in re.findall(r"[가-힣A-Za-z0-9&\.]{2,20}", text):
        base = strip_korean_particle(tok.strip())
        if len(base) < 3 or not any(base.endswith(s) for s in FACT_STOCK_SUFFIXES):
            continue
        if normalize_theme_keyword(base) in known_names:
            continue
        add(base, "")
        if len(out) >= FACT_MAX_EXTRA_STOCKS:
            break
    return out[:FACT_MAX_EXTRA_STOCKS]


def quotes_from_body(body, known=None):
    """본문에만 나온 종목 → 실측 quote. 이름만 있으면 자동완성으로 확인한 뒤 조회한다."""
    known = [q for q in (known or []) if isinstance(q, dict)]
    known_names = {normalize_theme_keyword(q.get("name") or "") for q in known}
    known_codes = {str(q.get("code") or "") for q in known if q.get("code")}
    candidates = extract_body_stock_candidates(body, known_names, known_codes)
    warnings, quotes = [], []
    if not candidates:
        return quotes, warnings

    def one(cand):
        name = cand.get("name") or ""
        code = cand.get("code") or ""
        if not code:
            try:
                info = resolve_stock_code(name)
            except ApiError:
                return None, "본문 종목 ‘%s’ 를 상장사로 찾지 못했습니다." % name
            resolved = str(info.get("name") or "")
            if normalize_theme_keyword(resolved) != normalize_theme_keyword(name):
                return None, ""
            code = str(info.get("code") or "")
        if not code or code in known_codes:
            return None, ""
        try:
            quote = fetch_stock_quote(code)
        except ApiError as exc:
            return None, "본문 종목 ‘%s’ 시세를 못 읽었습니다: %s" % (name or code, exc.message)
        attach_max_trading_value(quote)
        return quote, ""

    with ThreadPoolExecutor(max_workers=min(4, len(candidates))) as pool:
        for quote, note in pool.map(one, candidates):
            if note:
                warnings.append(note)
            if not quote:
                continue
            key = _fact_quote_key(quote)
            if not key or key in known_codes or key in [_fact_quote_key(q) for q in quotes]:
                continue
            known_codes.add(key)
            quotes.append(quote)
    return quotes, warnings


def _fact_stock_hits(text, quotes):
    """한 줄에서 종목 이름·코드가 나온 위치 [(start, end, quote)] — 앞에서부터."""
    hits = []
    for quote in quotes:
        name = str((quote or {}).get("name") or "").strip()
        code = str((quote or {}).get("code") or "").strip()
        if len(name) >= 2:
            for m in re.finditer(re.escape(name), text):
                hits.append((m.start(), m.end(), quote))
        if re.fullmatch(r"\d{6}", code):
            for m in re.finditer(r"\(\s*" + code + r"\s*\)", text):
                hits.append((m.start(), m.end(), quote))
    hits.sort(key=lambda x: (x[0], -x[1]))
    # 같은 자리에서 이름과 코드가 겹치면 먼저 시작하는 것만 남긴다
    out = []
    for hit in hits:
        if out and hit[0] < out[-1][1]:
            continue
        out.append(hit)
    return out


# --- 숫자 교정 ---------------------------------------------------------------

def _fact_find_money(pattern, text, start=0, end=None):
    """패턴 첫 금액 → (값, 숫자시작, 숫자끝, 원문). 단위(조/억/만) 없는 숫자는 건너뛴다."""
    stop = len(text) if end is None else end
    for m in pattern.finditer(text, start, stop):
        raw = (m.group(1) or "").strip()
        if not re.search(r"조|억|만", raw):
            continue
        value = _korean_money_to_int(raw)
        if value and value > 0:
            return value, m.start(1), m.end(1), raw
    return None, 0, 0, ""


def _fact_correct_chunk(chunk, quote, corrections, stats=None):
    """한 종목 몫으로 잘린 조각에서 시총·거래대금 숫자를 실측값으로 바꾼다."""
    name = quote.get("name") or quote.get("code") or ""
    out = chunk
    plans = (
        ("시총", FACT_MV_RE, quote.get("market_value"), quote.get("market_value_text"), FACT_MV_TOLERANCE),
        ("거래대금", FACT_TV_RE, None, None, FACT_TV_TOLERANCE),
    )
    for label, pattern, actual, actual_text, tol in plans:
        if label == "거래대금":
            actual, actual_text, _basis = fact_trading_value(quote)
        if not isinstance(actual, int) or actual <= 0 or not actual_text:
            continue
        value, start, end, raw = _fact_find_money(pattern, out)
        if not value:
            continue
        bucket = None
        if stats is not None:
            key = _fact_quote_key(quote)
            bucket = stats.get(key)
            if bucket is None:
                bucket = {"hits": 0, "ok": 0}
                stats[key] = bucket
            bucket["hits"] += 1
        if abs(value - actual) <= actual * tol:
            if bucket is not None:
                bucket["ok"] += 1
            continue
        out = out[:start] + actual_text + out[end:]
        corrections.append(
            {
                "name": name,
                "code": quote.get("code") or "",
                "field": label,
                "before": raw.strip(),
                "after": actual_text,
                "note": "%s %s %s → %s 자동 보정" % (name, label, raw.strip(), actual_text),
            }
        )
    return out


def correct_body_numbers(body, quotes, stats=None):
    """본문의 시총·거래대금을 실측값으로 교정 → (새 본문, 교정 내역).

    종목 이름·코드 구간은 그대로 두고 그 뒤 조각만 본다. 그래서 ‘알테오젠(196170)’ 같은
    표기가 교정 과정에서 사라지지 않고, 불릿 다음 줄처럼 이름 없이 이어지는 줄은
    바로 위 종목 몫으로 계산한다.
    """
    text = normalize_newlines(body)
    corrections = []
    out, current = [], None
    for line in text.split("\n"):
        if not line.strip():
            out.append(line)
            current = None
            continue
        hits = _fact_stock_hits(line, quotes)
        if not hits:
            out.append(_fact_correct_chunk(line, current, corrections, stats) if current else line)
            continue
        current = hits[-1][2]
        pieces, pos = [], 0
        for index, (_start, end, quote) in enumerate(hits):
            stop = hits[index + 1][0] if index + 1 < len(hits) else len(line)
            if end < pos:
                continue
            pieces.append(line[pos:end])
            if end < stop:
                pieces.append(_fact_correct_chunk(line[end:stop], quote, corrections, stats))
            pos = max(pos, stop)
        pieces.append(line[pos:])
        out.append("".join(pieces))
    return "\n".join(out), corrections


def count_matched_numbers(stats):
    """시총·거래대금이 실측값과 (허용 오차 안에서) 맞은 종목 수."""
    return len([key for key, bucket in (stats or {}).items() if bucket.get("ok")])


# --- 등락률 vs 서술 방향 ------------------------------------------------------

def _fact_negated(text, pos):
    tail = str(text or "")[pos : pos + 12].replace(" ", "")
    return any(n in tail for n in FACT_NEGATIONS)


def _fact_mood_words(sentence, words):
    found = []
    for word in words:
        hit = False
        for m in re.finditer(re.escape(word), sentence):
            if _fact_negated(sentence, m.end()):
                continue
            hit = True
            break
        if hit:
            found.append(word)
    return found


def fact_direction_issue(ratio, sentence):
    """실측 등락률과 문장의 방향이 어긋나면 이유를 돌려준다."""
    try:
        ratio = float(ratio or 0)
    except (TypeError, ValueError):
        return None
    up = _fact_mood_words(sentence, FACT_UP_WORDS)
    down = _fact_mood_words(sentence, FACT_DOWN_WORDS)
    if ratio >= FACT_UP_RATIO and down and not up:
        return {"kind": "up_but_quiet", "expected": "상승", "found": down}
    if ratio <= FACT_DOWN_RATIO and up and not down:
        return {"kind": "down_but_strong", "expected": "하락", "found": up}
    return None


def scan_direction_conflicts(body, quotes):
    """문단·문장 단위로 종목을 붙여 등락률과 서술 방향이 어긋난 문장을 모은다."""
    text = normalize_newlines(body)
    found, seen = [], set()
    for para in re.split(r"\n\s*\n", text):
        if not para.strip():
            continue
        para_keys = []
        para_quotes = []
        for _s, _e, quote in _fact_stock_hits(para, quotes):
            key = _fact_quote_key(quote)
            if key and key not in para_keys:
                para_keys.append(key)
                para_quotes.append(quote)
        for raw in FACT_SENTENCE_RE.finditer(para):
            sentence = raw.group(0).strip()
            if not sentence:
                continue
            targets = []
            for _s, _e, quote in _fact_stock_hits(sentence, quotes):
                if _fact_quote_key(quote) not in [_fact_quote_key(q) for q in targets]:
                    targets.append(quote)
            if not targets and len(para_quotes) == 1:
                targets = para_quotes
            for quote in targets:
                issue = fact_direction_issue(quote.get("ratio"), sentence)
                if not issue:
                    continue
                key = (_fact_quote_key(quote), sentence)
                if key in seen:
                    continue
                seen.add(key)
                found.append(
                    {
                        "name": quote.get("name") or quote.get("code"),
                        "code": quote.get("code") or "",
                        "ratio": quote.get("ratio"),
                        "ratio_text": quote.get("ratio_text") or "",
                        "price_text": quote.get("price_text") or "",
                        "status_label": quote.get("status_label") or "",
                        "sentence": sentence,
                        "expected": issue["expected"],
                        "found": ", ".join(issue["found"]),
                        "kind": issue["kind"],
                        "hint": "실제 %s인데 ‘%s’로 쓰였습니다"
                        % (quote.get("ratio_text") or ("%+.2f%%" % float(quote.get("ratio") or 0)), issue["found"][0]),
                    }
                )
    return found


def find_studio_leftovers(body):
    """본문에 남은 스튜디오 내부 안내 문구(📷 [사진 자리] 등)를 찾는다."""
    out = []
    for no, line in enumerate(normalize_newlines(body).split("\n"), 1):
        text = line.strip()
        if not text:
            continue
        for marker in FACT_LEFTOVER_MARKERS:
            if marker in text:
                out.append({"line_no": no, "text": text[:140], "marker": marker})
                break
    return out


# --- 한 번에 검증 -------------------------------------------------------------

def build_fact_summary(matched, checked, corrections=None, contradictions=None, placeholders=None):
    """검증 배지에 그대로 쓰는 한 줄 요약."""
    bits = []
    if checked:
        bits.append(
            "시총·거래대금 %d종목 실측 일치" % matched
            if matched
            else "시총·거래대금 %d종목 확인" % checked
        )
    if corrections:
        bits.append("%d건 자동 보정" % len(corrections))
    if contradictions:
        bits.append("주가 방향 모순 %d건" % len(contradictions))
    elif checked:
        bits.append("주가 방향 모순 없음")
    if placeholders:
        bits.append("내부 안내 문구 %d곳" % len(placeholders))
    if not checked and not placeholders:
        bits.append("본문에 종목이 없어 시세 검증은 건너뜀")
    return " · ".join(bits)


def fact_status(matched, checked, corrections=None, contradictions=None, placeholders=None):
    if contradictions:
        return "direction"
    if corrections:
        return "corrected"
    if placeholders:
        return "check"
    return "pass" if checked else "empty"


def verify_article_facts(cfg, body, quotes=None, find_new_stocks=True):
    """원고 본문 팩트·시세 검증 — 숫자 교정은 즉시, 문장 모순은 경고만."""
    text = normalize_newlines(body)
    if not text.strip():
        return {
            "ok": True,
            "status": "empty",
            "checked": 0,
            "matched": 0,
            "body": text,
            "body_changed": False,
            "quotes": [q for q in (quotes or []) if isinstance(q, dict)],
            "new_stocks": [],
            "corrections": [],
            "contradictions": [],
            "placeholders": [],
            "warnings": [],
            "summary": "본문이 비어 있어 검증하지 않았습니다",
            "checked_at": now_kst().strftime("%Y-%m-%d %H:%M"),
        }

    warnings = []
    all_quotes = [q for q in (quotes or []) if isinstance(q, dict)]
    new_quotes = []
    if find_new_stocks:
        try:
            new_quotes, warnings = quotes_from_body(text, all_quotes)
        except Exception as exc:  # noqa: BLE001 — 본문 종목 찾기는 실패해도 검증은 계속
            warnings.append("본문 종목을 찾지 못했습니다: %s" % exc)
            new_quotes = []
    all_quotes.extend(new_quotes)

    # 본문에 실제로 나온 종목만 최근 1개월 거래대금을 채운다 (25종목을 다 조회하지 않게)
    mentioned = [q for q in all_quotes if _fact_stock_hits(text, [q])]
    missing = [q for q in mentioned if not isinstance(q.get("max_trading_value_1m"), int)]
    if missing:
        with ThreadPoolExecutor(max_workers=min(6, len(missing))) as pool:
            list(pool.map(attach_max_trading_value, missing))

    stats = {}

    new_body, corrections = correct_body_numbers(text, mentioned, stats)
    contradictions = scan_direction_conflicts(new_body, mentioned)
    placeholders = find_studio_leftovers(new_body)
    matched = count_matched_numbers(stats)
    return {
        "ok": True,
        "status": fact_status(matched, len(mentioned), corrections, contradictions, placeholders),
        "checked": len(mentioned),
        "matched": matched,
        "body": new_body,
        "body_changed": new_body != text,
        "quotes": all_quotes,
        "new_stocks": [q.get("name") for q in new_quotes],
        "corrections": corrections,
        "contradictions": contradictions,
        "placeholders": placeholders,
        "warnings": warnings,
        "summary": build_fact_summary(matched, len(mentioned), corrections, contradictions, placeholders),
        "checked_at": now_kst().strftime("%Y-%m-%d %H:%M"),
    }


# --- Gemini 로 모순 문장만 고치기 ---------------------------------------------

def build_fact_fix_prompt(cfg, body, contradictions, quotes):
    """모순 문장만 실측 등락률에 맞게 고치도록 요청하는 프롬프트."""
    lines = [
        "너는 전업투자자 블로그 원고의 교정 담당이다.",
        "아래 [종목 수치]는 네이버 금융에서 방금 읽은 실측값이다. 원고의 숫자가 아니라 이 값이 사실이다.",
        "원고에서 실제 등락률과 반대로 서술된 문장만 고친다. 나머지는 손대지 않는다.",
        "",
        stock_prompt_block(quotes) if quotes else "[종목 수치]\n- (없음)",
        "",
        "[고칠 문장]",
    ]
    for index, item in enumerate(contradictions, 1):
        lines.append(
            "%d) %s(%s) 실제 등락률 %s — 문장: %s"
            % (
                index,
                item.get("name") or "",
                item.get("code") or "-",
                item.get("ratio_text") or "",
                item.get("sentence") or "",
            )
        )
    lines.extend(
        [
            "",
            "[규칙]",
            "1. 방향이 어긋난 표현(소강·잔잔·보합 ↔ 급등·강세 등)만 실제 등락률에 맞게 바꾼다.",
            "2. 문장 안의 다른 숫자·종목·사실은 그대로 둔다. 새로운 수치를 만들지 않는다.",
            "3. 문장 길이와 근형님 말투(~합니다/~죠)는 유지한다. 사진 위치나 링크 줄은 건드리지 않는다.",
            "4. 등락률 숫자를 새로 넣지 않는다. 필요하면 '강했습니다', '밀렸습니다'처럼 말로만 쓴다.",
            "",
            "[출력 형식] — 코드블록 없이 JSON 하나만",
            '{"replacements": [{"before": "원고의 문장 그대로", "after": "고친 문장"}]}',
            "- before 는 원고에 있는 문장을 글자 그대로 복사한다 (앞뒤 공백 제외).",
            "- 고칠 문장이 없으면 {\"replacements\": []} 만 출력한다.",
        ]
    )
    return "\n".join(lines)


def apply_fact_replacements(body, replacements):
    """Gemini 가 준 {before, after} 를 본문에 그대로 적용 → (본문, 적용, 못 찾음)."""
    text = normalize_newlines(body)
    applied, missing = [], []
    for item in replacements or []:
        if not isinstance(item, dict):
            continue
        before = str(item.get("before") or "").strip()
        after = str(item.get("after") or "").strip()
        if not before or not after or before == after:
            continue
        if before in text:
            text = text.replace(before, after, 1)
            applied.append({"before": before, "after": after})
        else:
            missing.append(before)
    return text, applied, missing


def fix_fact_contradictions(cfg, body, quotes=None):
    """모순 문장을 Gemini 1회로 고친다. 모순이 없으면 호출하지 않는다."""
    facts = verify_article_facts(cfg, body, quotes)
    contradictions = facts.get("contradictions") or []
    if not contradictions:
        return {
            "ok": True,
            "body": facts.get("body") or "",
            "applied": [],
            "missing": [],
            "remaining": [],
            "facts": facts,
            "message": "방향이 어긋난 문장이 없습니다.",
        }
    if not has_ai(cfg):
        raise ApiError(
            "AI API 키가 없어 모순 문장 보정을 못 합니다. [API 설정]에서 Gemini 또는 Groq(무료) 키를 넣어 주세요.",
            400,
        )
    prompt = build_fact_fix_prompt(cfg, facts.get("body") or "", contradictions, facts.get("quotes") or [])
    raw = call_ai(cfg, prompt, timeout=120)
    data = _loads_json_object(raw) or {}
    replacements = data.get("replacements")
    if not isinstance(replacements, list):
        replacements = []
    new_body, applied, missing = apply_fact_replacements(facts.get("body") or "", replacements)
    remaining = scan_direction_conflicts(new_body, facts.get("quotes") or [])
    facts = dict(facts)
    facts.update(
        {
            "body": new_body,
            "body_changed": new_body != (facts.get("body") or ""),
            "contradictions": remaining,
            "status": fact_status(
                facts.get("matched") or 0,
                facts.get("checked") or 0,
                facts.get("corrections") or [],
                remaining,
                facts.get("placeholders") or [],
            ),
            "summary": build_fact_summary(
                facts.get("matched") or 0,
                facts.get("checked") or 0,
                facts.get("corrections") or [],
                remaining,
                facts.get("placeholders") or [],
            ),
        }
    )
    return {
        "ok": True,
        "body": new_body,
        "applied": applied,
        "missing": missing[:5],
        "remaining": remaining,
        "facts": facts,
        "message": "%d문장 보정%s" % (len(applied), "" if not remaining else " · 남은 모순 %d건" % len(remaining)),
    }


def api_verify_facts(body):
    cfg = get_config()
    body = body if isinstance(body, dict) else {}
    text = str(body.get("body") or body.get("markdown") or "")
    if not text.strip():
        raise ApiError("검증할 본문이 비어 있습니다.")
    result = verify_article_facts(
        cfg,
        text,
        body.get("quotes") or [],
        find_new_stocks=body.get("findStocks") is not False,
    )
    result["usage"] = usage_summary(cfg)
    return result


def api_fact_fix(body):
    cfg = get_config()
    body = body if isinstance(body, dict) else {}
    text = str(body.get("body") or "")
    if not text.strip():
        raise ApiError("보정할 본문이 비어 있습니다.")
    result = fix_fact_contradictions(cfg, text, body.get("quotes") or [])
    result["usage"] = usage_summary(cfg)
    return result


# ---------------------------------------------------------------------------
# 4) Gemini — 원고 생성
# ---------------------------------------------------------------------------

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s"

# v1.0.9) 긴 원고가 8192 토큰에서 잘려 JSON 이 깨지던 문제 → 16384 로 올리고,
# 모델이 거부하면 8192 로 낮춰 재시도한다.
GEMINI_MAX_OUTPUT_TOKENS = 16384
# v1.0.14) 10종목 이상이면 표+개별 풀이로 원고가 길어져 16384 로도 JSON 끝이 잘린다 → 32768 로 올린다.
GEMINI_MAX_OUTPUT_TOKENS_LARGE = 32768
GEMINI_OUTPUT_TOKENS_FALLBACK = 8192

# v1.0.15) Google Search Grounding(tools: google_search)을 거부한 모델은 기억해 두고
#           다음부터는 바로 일반 호출로 간다(매번 400 응답을 기다리지 않게).
GROUNDING_UNSUPPORTED_MODELS = set()

# v1.0.17) Gemini 는 붐빌 때 HTTP 503("This model is currently experiencing high demand") 를 돌려준다.
#           그건 모델·프롬프트 문제가 아니라 잠깐의 과부하이므로 짧게 쉬었다 다시 보낸다.
# v1.0.21) 429(할당량 초과)는 잠깐 쉬어서 풀리는 과부하가 아니다 — 재시도·예비 모델 호출로 무료
#           쿼터만 더 태우므로 목록에서 뺩니다. (429 전용 안내 문구는 GEMINI_QUOTA_MESSAGE)
GEMINI_TRANSIENT_STATUSES = (500, 502, 503, 504)
GEMINI_RETRY_DELAYS = (1.5, 3.0)
# 주 모델이 계속 503 이면 예비 모델로 1회만 갈아타 본다. 설정 gemini.fallback_models(쉼표 구분)로 바꿀 수 있다.
# v1.0.20) gemini-2.5-flash-lite 는 새 키에서 HTTP 404 — models/gemini-3.5-flash-lite 로 바꾸라고 응답했다.
# v1.0.21) 2026-12-01부터 gemini-2.5-flash 가 3.5-flash-lite 로 라우팅되는 흐름에 맞춰 최신 목록으로 정리.
GEMINI_FALLBACK_MODELS = (
    "gemini-3.6-flash",
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
)

# v1.0.24) 429 는 같은 모델을 다시 부르면 무료 쿼터만 더 태운다. 그렇지만 다른 모델은 아직 남아
#           있는 경우가 많아서, 같은 모델 재시도(1.5초/3초)는 절대 하지 않고 아직 안 쓴 예비 모델로
#           "1회씩만" 즉시 넘어간다. (gemini-2.5-flash 429 → 3.6-flash → 3.8-flash → 3.5-flash-lite → 3.1-flash-lite)
GEMINI_QUOTA_STATUS = 429

# v1.0.21) 429 는 503(서버 붐빔)과 다른 문제다 — 새 키 발급·할당량 확인으로 안내한다.
GEMINI_QUOTA_MESSAGE = (
    "구글 API 호출 한도(또는 무료 할당량)를 초과했습니다(HTTP 429). "
    "새 프로젝트 API 키를 발급하거나 AI Studio 할당량을 확인해 주세요."
)

# ---------------------------------------------------------------------------
# v1.0.26) Groq 무료 API — OpenAI 호환 엔드포인트 (표준 라이브러리만 사용)
#   - 키: https://console.groq.com/keys (구글 로그인, 카드 등록 없음)
#   - 무료 플랜 한도(2026-12 기준): 분당 30회 · 하루 1,000회 · 분당 8,000토큰 · 하루 200,000토큰
#   - 2026-08-16 부로 llama-3.3-70b-versatile · llama-3.1-8b-instant 가 무료 티어에서 종료돼
#     지금 무료로 도는 채팅 모델은 openai/gpt-oss-120b · openai/gpt-oss-20b · qwen/qwen3.8-27b 입니다.
#     (예전 이름을 설정에 저장해 둔 사용자는 아래 GROQ_RETIRED_MODELS 로 자동 변환해 부른다)
# ---------------------------------------------------------------------------
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_DEFAULT_MODEL = "openai/gpt-oss-120b"
GROQ_FALLBACK_MODELS = ("openai/gpt-oss-20b", "qwen/qwen3.8-27b")
GROQ_RETIRED_MODELS = {
    "llama-3.3-70b-versatile": "openai/gpt-oss-120b",
    "llama-3.1-8b-instant": "openai/gpt-oss-20b",
    "qwen/qwen3-32b": "openai/gpt-oss-120b",
    "qwen/qwen3.6-27b": "qwen/qwen3.8-27b",
    "meta-llama/llama-4-scout-17b-16e-instruct": "openai/gpt-oss-120b",
}
# 모델별 1회 최대 출력 토큰 (Groq 문서 기준). 모르는 모델은 32,768 로 본다.
GROQ_MODEL_OUTPUT_LIMITS = {
    "openai/gpt-oss-120b": 65536,
    "openai/gpt-oss-20b": 65536,
    "qwen/qwen3.8-27b": 16384,
    "qwen/qwen3.6-27b": 16384,
    "llama-3.3-70b-versatile": 32768,
    "llama-3.1-8b-instant": 131072,
}
# 무료 플랜은 분당 8,000토큰이라 큰 max_tokens 를 보내면 413(요청이 큼)이 난다.
# 기본 8,192 로 두고 413 이 오면 4,096 → 2,048 → 1,024 로 낮춰 다시 보낸다.
GROQ_MAX_OUTPUT_TOKENS = 8192
GROQ_OUTPUT_FALLBACKS = (4096, 2048, 1024)
GROQ_TRANSIENT_STATUSES = (500, 502, 503, 504)
GROQ_TOO_LARGE_STATUSES = (413,)
GROQ_RATE_STATUSES = (429,)

# AI 엔진 선택 값 — [API 설정] 드롭다운과 .env 의 AI_PROVIDER
AI_PROVIDER_AUTO = "auto"
AI_PROVIDER_GEMINI = "gemini"
AI_PROVIDER_GROQ = "groq"
AI_PROVIDERS = (AI_PROVIDER_AUTO, AI_PROVIDER_GEMINI, AI_PROVIDER_GROQ)
AI_PROVIDER_LABELS = {
    AI_PROVIDER_AUTO: "자동 (Gemini → 429 시 Groq 전환)",
    AI_PROVIDER_GEMINI: "Gemini",
    AI_PROVIDER_GROQ: "Groq (무료 · 카드 불필요)",
}
AI_PROVIDER_ALIASES = {
    "": AI_PROVIDER_AUTO,
    "auto": AI_PROVIDER_AUTO,
    "자동": AI_PROVIDER_AUTO,
    "both": AI_PROVIDER_AUTO,
    "gemini": AI_PROVIDER_GEMINI,
    "google": AI_PROVIDER_GEMINI,
    "제미나이": AI_PROVIDER_GEMINI,
    "groq": AI_PROVIDER_GROQ,
    "그록": AI_PROVIDER_GROQ,
}

# Groq 이 모두 막혔을 때 — 한도 종류를 우리말로 알려 준다
GROQ_RATE_MESSAGE = (
    "Groq 무료 한도에 걸렸습니다(HTTP %d). 분당 한도(30회·8,000토큰)면 1분 뒤, "
    "하루 한도(1,000회·200,000토큰)면 내일 다시 시도해 주세요. "
    "[API 설정]에서 AI 엔진을 '자동'으로 두면 Gemini 로 먼저 시도합니다."
)

# ---------------------------------------------------------------------------
# v1.0.31) Groq 8,000 TPM 안전 압축
#
#   Groq 무료 티어는 '분당 8,000토큰'을 **프롬프트 + max_tokens 예약분**으로 차감하고,
#   한 요청이 8,000토큰을 넘으면 429/413 으로 **즉시** 거절합니다.
#   (실측: prompt 20토큰 + max_tokens 8192 → 413 Requested 8271)
#   그래서 원고 프롬프트를 예산 안으로 줄이고, 남은 예산만큼만 출력 토큰을 예약합니다.
#
#   · 한국어는 실측(o200k 기준) 1자 ≈ 0.645토큰 → 1토큰 ≈ 1.55자로 잡는다(보수적).
#   · 예산: 8,000 − 안전 여유 300 − 프롬프트 = 출력 예약분.
#   · 프롬프트는 8,600자(≈5,550토큰)를 목표로 줄이고, 출력에 2,000토큰 안팎을 남긴다.
#     (Gemini API·[📋 Gemini용 프롬프트 복사]는 압축하지 않고 전체 프롬프트를 그대로 쓴다)
# ---------------------------------------------------------------------------
GROQ_TPM_LIMIT = 8000
GROQ_TPM_SAFETY_TOKENS = 300
GROQ_CHARS_PER_TOKEN = 1.55
GROQ_PROMPT_CHAR_BUDGET = 8600
GROQ_MIN_OUTPUT_TOKENS = 512
GROQ_GENERATION_OUTPUT_CEILING = 4096

# 압축 단계 — 위에서부터 시도해 예산 안에 들어오는 첫 단계를 쓴다.
GROQ_COMPACT_ROUNDS = (
    {"styles": 2, "style_chars": 900, "news_desc": 90, "news_count": 5, "competitor_chars": 700, "plan_detail": False},
    {"styles": 2, "style_chars": 650, "news_desc": 70, "news_count": 5, "competitor_chars": 500, "plan_detail": False},
    {"styles": 1, "style_chars": 700, "news_desc": 70, "news_count": 4, "competitor_chars": 450, "plan_detail": False},
    {"styles": 1, "style_chars": 450, "news_desc": 50, "news_count": 3, "competitor_chars": 300, "plan_detail": False},
    {"styles": 0, "style_chars": 0, "news_desc": 40, "news_count": 3, "competitor_chars": 0, "plan_detail": False},
)
GROQ_COMPACT_DEFAULTS = dict(GROQ_COMPACT_ROUNDS[0])


# v1.0.12) 제목 후보를 3~5안까지 그대로 보여준다
TITLE_MAX = 5

# v1.0.15) 반복 클리셰 — 프롬프트에서 금지하고, 원고가 나오면 체크리스트가 잡아낸다.
BANNED_CLICHE_LINES = (
    "실측해서 공개하겠습니다",
    "모두 공개하겠습니다",
    "전부 공개하겠습니다",
    "끝까지 읽어보시면",
    "끝까지 읽어 주세요",
    "단순 뉴스만 보고",
    # v1.0.16) 실제 화면에 나온 표현 그대로 — '단순'이 빠진 '뉴스만 보고'도 잡는다
    "뉴스만 보고",
    "하지만 많은 투자자가",
)
CLICHE_RE = re.compile(
    r"(?:공개(?:하|해)\s*보?겠습니다)"
    r"|(?:실측해서|실측해|직접\s*재서)\s*(?:공개|보여|알려)"
    r"|(?:끝까지\s*(?:읽어|보시면|읽으시면|보세요|읽으면))"
    r"|(?:(?:단순(?:히)?\s*)?뉴스만\s*보고)"
    r"|(?:하지만\s*많은\s*투자자)"
    r"|(?:손실을\s*보는\s*경우가\s*많)"
    r"|(?:오늘은\s*.{0,20}에\s*대해\s*알아보겠)"
    r"|(?:지금부터\s*.{0,20}(?:알려|말씀))"
    r"|(?:(?:알아보|살펴보|정리해|소개해)\s*보겠습니다)"
)


def find_cliche_phrases(text):
    """원고에서 반복 클리셰 문형을 찾아낸다. ['실측해서 공개하겠습니다', ...]"""
    body = str(text or "")
    found = []
    for line in BANNED_CLICHE_LINES:
        if line in body and line not in found and not any(line in item for item in found):
            found.append(line)
    for match in CLICHE_RE.finditer(body):
        phrase = re.sub(r"\s+", " ", match.group(0)).strip()
        if phrase and not any(phrase in item for item in found):
            found.append(phrase)
    return found


# v1.0.15) AI 번역투·교과서 종결어미 — 원고가 나오면 체크리스트가 잡는다
AI_ENDING_RE = re.compile(
    r"(?:것이|게|거가)\s*중요(?:합니다|해요|합니다만)"
    r"|(?:관심이|기대가)\s*(?:뜨겁|뜨거|쏠림|높아지고\s*있)"
    r"|(?:핵심입니다|핵심이\s*됩니다|필수적입니다|필수입니다)"
    r"|(?:할\s*수\s*있습니다)"
    r"|(?:살펴보겠습니다|알아보도록\s*하겠습니다)"
    r"|(?:것입니다|것이었습니다)"
)


def find_ai_endings(text):
    """원고에서 AI 교과서 어미를 찾아낸다. 최대 5개."""
    found = []
    for match in AI_ENDING_RE.finditer(str(text or "")):
        phrase = re.sub(r"\s+", " ", match.group(0)).strip()
        if phrase and phrase not in found:
            found.append(phrase)
        if len(found) >= 5:
            break
    return found


STUDIO_RULES = """[근형님 글쓰기 철칙 — 반드시 지킬 것]
1. 도입 첫 3줄 훅 (v1.0.15 — 깔끔한 도입): "안녕하세요"·인사말·날씨/기분 잡담으로 시작하지 않는다.
   - 첫 문장은 오늘 이슈의 **확인된 사실**로 바로 시작한다. [실제 뉴스 팩트] 블록이 있으면 그 기사의 날짜·기업명·수치가 첫 문장의 근거다.
   - 3줄 안에 이 글을 읽고 얻는 결론·이득을 제시한다. 날짜·지수/업종 수치는 그 결론을 받치는 근거로 쓴다.
   - 3줄 뒤에는 예고 없이 곧바로 비교표나 본론으로 들어간다. "그런데 같은 시간 ~은 색이 달랐습니다" 같은 반전 연출, "오늘은 ~를 전부 실측해서 ~만 남겼습니다" 같은 예고로 잇지 않는다.
   - [금지 문형 — 한 번이라도 쓰면 실패] "실측해서 공개하겠습니다" · "모두 공개하겠습니다" · "오늘 전부 공개하겠습니다" · "끝까지 읽어보시면" · "끝까지 읽어 주세요" · "하지만 많은 투자자가 ~ 손실을 보는 경우가 많습니다" · "단순 뉴스만 보고 놓치는 ~" · "오늘은 ~에 대해 알아보겠습니다" · "지금부터 ~ 알려드리겠습니다". 예고·반전·개론 문단을 쓰지 않고 사실과 기준만 쓴다.
   - 훅은 문장 기교가 아니라 기사 속 사실의 대비로 만든다. (예: "발표만 됐지 아직 법은 그대로입니다", "제목만 보고 사면 순서를 놓칩니다")
2. 구조 순서 (v1.0.14): 도입 첫 3줄 → 비교표(설계도가 지정한 위치) → `> 인용구 소제목` → 항목별 설명 → 중간에 기준 공개 → `> 이런 경우엔 얘기가 달라집니다`(리스크) → `> 마무리하며` → 고정 엔딩 → (하단 Q&A는 프롬프트의 `[하단 Q&A]` 지시가 있을 때만) `> 자주 묻는 질문`. 글 설계도가 주어지면 그 순서·배치를 따른다.
   - 종목이 2개 이상 주어진 테마·종목 글은 비교표 바로 뒤에 `종목별 개별 풀이`(종목마다 소제목)를 둔다. 표만 놓고 본문으로 넘어가지 않는다(19번).
3. 소제목은 반드시 `> 한 줄` 인용구로 쓴다. ■ 기호 소제목은 쓰지 않는다. (사용자가 종목을 번호 소제목으로 달라고 하면 22번대로 `1. 종목명`을 쓴다)
4. 숫자 다이어트: 종목마다 '시총 OOO, 거래대금 OOO' 두 개만 쓴다. 현재가·등락률·52주·PER·목표가는 본문에 쓰지 않는다. (상단 비교표 안의 수치는 예외)
5. 차트는 숫자 대신 사람 말로: "7월 말 저점을 안 깨고 버티는 평화로운 차트", "지수보다 아주 강한 모습" 처럼.
6. 문체 (v1.0.15): 사람이 말하듯 담백하게 쓴다. ~합니다체를 바탕으로 ~죠/~네요/~거든요/~더라고요/~봅니다/~어요를 섞고, 한 문단 2~4줄·짧은 문장. "그 전에 잠깐!", "자 이제" 같은 말 걸기를 2~3번 넣는다. 이모지와 감탄부호 남발 금지.
   - [AI 교과서 어미 금지 — 한 번이라도 쓰면 실패] "~하는 것이 중요합니다" · "~이라는 것이 중요합니다" · "~에 대한 관심이 뜨겁습니다" · "~핵심입니다" · "~필수적입니다" · "~할 수 있습니다" · "~살펴보겠습니다" · "~것입니다". 번역투·교과서 종결어미를 쓰지 않는다.
   - 정보는 사실과 숫자로 전하고, 문장 끝은 "~거든요" · "~더라고요" · (당연한 말을 확인할 때) "~죠" · "~봅니다" · "~네요"로 맺는다. 같은 어미를 연속 두 문장에 쓰지 않는다.
7. 중간 연결: 제공된 [내부 링크 후보]만 사용해 글 중간에 2~3회 자연스럽게 넣는다. 링크는 URL 한 줄로 그대로 노출한다.
8. 사진/차트 자리: 문단 사이에 `[사진 위치: 무엇을 찍으면 되는지]` 또는 `[차트 위치: 어떤 차트인지]`를 3~10곳 넣는다. 위치 표시만 남기고 설명 문장을 덧붙이지 않는다.
9. 길이 (v1.0.14): 일반 글은 공백 포함 2,500~3,400자 (상단 비교표·하단 Q&A 포함. 표와 Q&A를 빼면 본문 2,200~3,000자).
   - 단, 종목이 여러 개인 테마·종목 글(예: 5종목 이상)은 표와 종목별 개별 풀이를 다 담을 수 있게 3,200~4,800자까지 써도 된다.
   - 종목이 10개를 넘으면 위 숫자에 매이지 말고, 프롬프트의 `[전 종목 필수]` 블록이 알려주는 글자 수(10~14종목 4,500~7,500자, 15종목 이상 4,500~9,500자)를 따른다. 종목이 많을수록 종목 하나는 2~3줄로 짧게 쓴다.
   - 글자 수를 맞추려고 종목 설명을 줄이거나 빼지 않는다. 분량이 넘치면 인사말·군더더기·반복을 먼저 줄이고, 종목별 풀이는 남긴다.
10. 마무리: 리스크 한 줄 → "반드시 아래 글을 읽고 또 읽고 외우세요" → 내부 링크 → `> 시장은 흔들려도, 기준은 흔들리지 맙시다` → 마지막 줄 "※ 본 글은 전업투자자 관점의 기준 정리 및 데이터 분석이며, 특정 종목 매수·매도 추천이 아닙니다. (데이터 기준: YYYY년 M월 D일)". Q&A는 넣는 경우에만 이 면책 문구 뒤에 붙인다.
11. 제공되지 않은 수치·사실을 지어내지 않는다. 확인되지 않으면 빼는 쪽을 택한다.
12. 썸네일 문구: 대표 이미지에 얹을 아주 짧은 2줄 문구를 2안 만든다. 한 줄 14자 이내, 숫자·반전·호기심 중 하나를 넣고, 제목을 그대로 복사하지 않는다.
13. 뉴스 팩트 (v1.0.15): [실제 뉴스 팩트] 블록이 있으면 그 안의 기사 사실만 근거로 쓴다. 기사에 없는 수치·기업명·날짜는 지어내지 않는다.
   - 사용자가 '?'·'~인가'·'~쯤'으로 적은 불확실한 숫자는 기사에서 확인되지 않으면 본문에 쓰지 않는다. (예: '800억인가' → 기사에 없으면 '800억'을 쓰지 않는다)
   - 뉴스가 없거나 검색 결과가 비면 아는 척하지 않고, 확인된 사실만 쓰거나 확인 불가로 적는다.
14. 종목 수치가 여러 개(예: 10개 이상) 주어지면 임의로 3~4개만 추리지 않는다. 성격/역할별(대장주·소부장·후발주 등)로 묶어 최소 8~10개 이상, 가능하면 전달받은 전체 종목을 빠짐없이 정리한다.
   - 전달된 종목 수가 N개면 표에도 본문에도 N개 전부다. 20종목을 받았는데 5~6개만 골라 쓰고 나머지를 빼면 실패다(프롬프트의 `[전 종목 필수]` 블록을 따른다).
   - 표에 올린 종목은 표 아래 본문에서도 하나씩 개별로 풀어 쓴다. 3~4개로 추리는 것도, 표 한 칸으로 대신하는 것도 안 된다(19번).
15. 제목 3~5안 (v1.0.28): 전부 `[메인 이슈/검색 키워드], [1년 내내 검색되는 세부키워드·질문]` 조합으로 **25자 안팎**(공백 포함, 최대 30자). 메인 키워드를 제목 첫 20자 안에 둔다.
   - 예: "[주제] 테마주, 지금 사도 될까 … 대장주와 부품주 가르는 3가지 기준" (예시의 '[주제]'는 이 글의 실제 메인 키워드로 바꿔 쓴다)
   - 모드에 따라 훅을 다르게 쓴다. 📝 일반 글은 담백한 사실형, 🔥 테마주 글은 메인 키워드 뒤에 구체적 숫자·통념 반전·손실 회피 훅을 붙인다.
   - 단발 뉴스 제목("○○ 발표", "○○ 급등")만 있는 안은 만들지 않는다. 뒤쪽은 기준·계산법·비교·전망처럼 시간이 지나도 검색되는 말로 채운다.
   - 3안은 훅을 다르게(수치형·반전형·질문형) 쓰되, 본문이 뒷받침하지 않는 과장은 쓰지 않는다. 첫 번째 안이 가장 추천하는 제목이다.
16. 비교표 (v1.0.12): 마크다운 표 1개를 반드시 넣는다. 모바일에서 3초 안에 스캔되게 2~5행, 2~4칸.
   - 위치는 글 설계도(placements.table)가 지정한 자리를 따른다. 설계도가 없으면 도입 첫 3줄 바로 뒤에 둔다.
   - 정책·제도·세금 이슈면 `| 구분 | 현행 | 변경안(추진) |`, 기준 정리 글이면 `| 항목 | 기준 | 주의점 |` 처럼 만든다.
   - 표 앞뒤에 빈 줄을 하나씩 두고 `|---|` 구분선 줄을 빠뜨리지 않는다. 표 안에는 핵심 단어와 숫자만 넣는다.
17. 구체적 숫자 예시 (v1.0.12): 추상적 설명으로 끝내지 말고 실제 금액으로 계산한 예시를 본문에 1개 넣는다.
   - 예: "3,000만 원에 사서 5,000만 원이 됐다면 세금은 얼마일까요", "1,000만 원을 넣으면 배당이 한 달에 얼마" 처럼 계산 과정이 보이게 쓴다.
   - 주어진 종목 수치·뉴스에 있는 숫자만 쓴다. 없는 세율·수수료를 지어내지 않는다.
18. 이슈 30% + 롱테일 70% (v1.0.12): 앞부분 30%만 오늘 이슈(발표·급등·정책)를 짚고, 뒤 70%는 시간이 지나도 검색되는 기준·계산법·주의점·HTS 활용법·체크리스트로 채운다. 뉴스 요약으로 글을 끝내지 않는다.
19. 테마·종목 글의 상단 표 (v1.0.13): 같은 테마로 묶인 종목을 등락률만 나열하지 않는다. 상단 표를 `| 종목 | 포지션/사업 위치 | 최근 실적·수치 | 확인할 핵심 변수 |` 4칸으로 만들어 "같은 테마여도 돈 버는 길이 다르다"가 3초에 보이게 한다.
   - 포지션은 대장주·소부장·후발주·수주/유통 같은 역할로, 실적·수치는 주어진 시총·거래대금·매출·영업이익만, 핵심 변수는 수주·가동률·정책·원가처럼 확인할 한 가지로 적는다.
   - **표는 3초 요약 지도일 뿐이다. 표로 종목 설명을 대체하지 않는다.** 표를 쓰고 글을 끝내면 실패다.
   - 표 아래 본문에서 **전달받은 종목을 하나씩 떼어내어** `> 종목명` 인용구 소제목(또는 `1) 종목명` 번호별 소제목) 아래에 사업 위치·시총/거래대금·차트 흐름·핵심 모멘텀을 2~4줄씩 개별 문단으로 풀어 쓴다.
   - 종목이 2개든 8개든 12개든 **빠짐없이 전부** 개별 풀이한다. "대표 3개만"·"나머지는 표 참고"로 넘어가지 않는다. 종목마다 사진 자리를 넣지 않아도 되고, 소제목+2~4줄이면 충분하다.
20. 리스크/반전 변수 블록 (v1.0.12): `> 이런 경우엔 얘기가 달라집니다` (또는 `> 주의할 변수`) 소제목 아래에 이 테마·판단의 전제가 깨지는 조건 2~3가지를 짧게 적는다.
   - 예: "수주 공시가 다음 분기로 밀리면", "환율이 1,300원 아래로 내려가면", "정책 시행령에서 적용 시점이 바뀌면"
   - 겁주기·훈계조가 아니라 확인할 조건만 담담하게 적는다. 여기에도 없는 수치를 만들지 않는다.
21. 하단 Q&A (v1.0.14 — 조건부, 기본은 넣지 않는다): 모든 글 끝에 Q&A를 붙이지 않는다. 프롬프트 맨 끝의 `[하단 Q&A]` 지시를 먼저 읽고 그대로 따른다.
   - "넣지 않음(기본)"이면 `> 자주 묻는 질문` 블록도 `Q. ...` / `A. ...` 도 쓰지 않는다. 글은 고정 엔딩·면책 문구로 끝난다.
   - "필요시 AI 판단"이면 독자가 실제로 물어볼 만한 질문이 있을 때만 2~3개 쓰고, 억지면 넣지 않는다.
   - "꼭 넣기"이면 맨 마지막(면책 문구 뒤)에 `> 자주 묻는 질문` 인용구 소제목 + `Q. ...` / `A. ...` 2~3개를 쓴다.
   - 넣을 때 질문은 독자가 실제로 검색창에 칠 법한 말로 만든다. ("Q. 과세 유예되면 올해 매도분은 신고 안 해도 되나요?")
   - 답은 2~3문장, 본문에서 이미 쓴 기준·숫자를 다시 확인해 주는 말로 끝낸다. Q&A에는 사진 자리·내부 링크를 넣지 않는다.
22. 번호 소제목 (v1.0.17): 사용자가 `>` 소제목 대신 번호 소제목(`1. 종목명`)을 달라고 요청하면, 종목마다 `1.` 을 반복하지 말고 `1.`, `2.`, `3.` … 차례로 하나씩 올려 쓴다.
   - 번호는 글 전체에서 끊기지 않게 이어서 매긴다. (비교표 뒤 첫 종목이 `1.`, 열다섯 번째 종목이 `15.`)
   - 한 줄은 `1. HD건설기계(267270)` 처럼 번호·종목명·종목코드만 쓰고, 그 아래에 풀이 문단과 사진 자리를 둔다.
   - 번호 소제목을 쓴 글에서도 표·리스크·마무리·Q&A 소제목은 `>` 인용구를 그대로 쓴다(그 칸에는 번호를 붙이지 않는다).
   - 마크다운에서는 `1.` `2.` 처럼 마침표를 쓴다. 세 줄 이상 붙여 쓸 때도 번호가 1씩 올라가는지 마지막으로 확인한다."""

# v1.0.20) 🔥 테마·관련주 글 — 2026-12-02 밤에 올린 전력기기·핵융합 두 편 양식 그대로.
#           비교표·손익 계산 같은 중간 장식 섹션은 없다.
THEME_MODE_PROMPT = """[글 모드 — 🔥 테마·관련주 글 : 오늘 밤 두 편 양식]
- 말투는 처음부터 끝까지 자연스러운 존댓말이다. `~했다`·`~이다`·`~본다`·`~된다`·`~있다`·`~한다` 같은 반말·평서체로 문장을 끝내지 않는다.
이 글은 아래 흐름만 따른다. **비교표·밸류체인 표·손익 계산 예시 같은 중간 장식 섹션을 넣지 않는다.**
위 철칙 2번(구조 순서의 비교표)·16번(비교표 1개)·19번(테마 표)은 이 모드에 적용하지 않는다. 표를 넣으면 실패다.
(맨 하단 📌 칼럼 박스는 표가 아니라 앱이 넣는 1칸 링크 표다. 손대지 않는다.)
1) 도입 — 인사말·예고·반전 연출 없이 **[실제 뉴스 팩트]의 오늘 소식 3~4줄**로 바로 쓴다.
   - 1문장: 무슨 일이 있었는지. (예: '미국에서 에너지 인프라 사업 인허가 절차를 간소화하는 법안이 하원을 통과하였습니다.')
   - 2~3문장: 그게 왜 이 테마로 이어지는지. (예: 'AI발 전력난이 이미 시작되면서 전력주들이 각광받을 수밖에 없는데요.')
   - 마지막 줄: '빠르게 어떤 종목들이 있는지 보고, 차트상 위치가 괜찮은지, 재무제표는 좋은지, 지금 대장주는 무엇인지 빠르게 훑어보겠습니다.'처럼 이 글에서 볼 것을 한 줄.
   - '그런데 같은 시간 ~은 색이 달랐습니다'(반전), '오늘은 ~를 전부 공개하겠습니다'(예고), '이 테마는 2023년에도 돌았죠'(회고) 같은 도입 문장은 쓰지 않는다. 과거 흐름은 뉴스 설명에 꼭 필요할 때만 짧게 붙인다.
2) 뉴스 배경 소제목 — `> 오늘 재료를 한 줄로` 인용구 소제목 아래에 그 뉴스가 무엇이고 왜 이 테마에 호재인지 2~3문단(각 2~3줄)으로만 풀고, `> 테마 관련주` 인용구 소제목을 하나 더 둔 뒤 종목으로 넘어간다.
   - 종목 목록 바로 위에 '전업투자자가 꼭 보는 핵심 지표만 모아 직접 만든 프로그램(BARAKA VALUE)으로 정리한 차트, 재무제표입니다 (데이터 기준 : 네이버 금융)' 취지의 한 줄 안내를 넣어도 좋다.
3) 종목 하나씩 — **비교표 없이** 번호 소제목으로 전달된 종목 **전부**를 아래 순서 그대로 쓴다. 순서·줄을 바꾸거나 합치지 않는다.
   a. `1. 종목명(종목코드) — 한 줄 설명`  (예: `1. 비츠로테크(042370) — 전력기기 및 우주·핵융합 특수 부품`)
      - 번호는 1부터 하나씩 올린다. 종목코드를 모르면 이름만 쓴다.
   b. 바로 아랫줄에 `[차트 위치: 무엇을 캡처할 화면인지]` 1곳. 설명 문장을 덧붙이지 않는다.
   c. 그 아래 `시가총액 OOO억, 거래대금 OOO억.` 한 줄. 전달받은 수치만 쓰고, 없으면 이 줄을 쓰지 않는다.
   d. 사업 설명 2~3줄 + 실전 코멘트 1~2줄. 사업은 '무엇을 만들어 어디에 파는 회사인지'를 사실로, 코멘트는 차트 위치·거래대금·테마 안에서의 자리를 근형님 말투로 담백하게.
      (예: '오늘 큰 폭으로 급등했고 거래대금도 아주 좋아보입니다. 전 고점을 어떻게 돌파하는지 지켜봐야 합니다.', '재무는 엉망진창입니다. 절대 단기적으로만 접근하세요.')
   e. 바로 아랫줄에 `[재무제표 위치: 어떤 표를 캡처할지]` 1곳. **종목마다 한 곳씩** 넣는다(대표 종목만 넣지 않는다).
   f. 그 아래 재무 한 줄 평. (예: '재무는 상당히 우수합니다.', '매출은 나오는데 영업이익이 아쉽습니다.', '재무는 이미 완성되었습니다.')
      - 재무 수치를 전달받지 않았으면 숫자를 지어내지 말고 '재무는 표에서 직접 확인하세요' 같은 한 줄로 둔다.
   - 종목을 빼거나 '나머지는 표 참고'로 넘기지 않는다. 2개든 12개든 빠짐없이 이 순서로 쓴다.
4) 마무리 & 하단 3대 링크 박스 — 대장주·강한 종목을 고르는 기준을 2~3줄로 짚고(내부 링크 후보가 있으면 URL 한 줄로 넣는다) → 오늘 테마 한 줄 정리 → `> 시장은 흔들려도, 기준은 흔들리지 맙시다` → 면책 문구 → **맨 하단에** 아래 박스를 **글자 그대로** 넣는다.
   제목·문구·URL·순서를 바꾸지 않는다. 다른 링크를 섞지 않는다.
--- 3대 칼럼 박스 시작 ---
%s
--- 3대 칼럼 박스 끝 ---"""
# v1.0.19) 📝 일반 경제·투자 글 — 표·종목 강제 없이 서술형 칼럼
GENERAL_MODE_PROMPT = """[글 모드 — 📝 일반 경제·투자 글 : 서술형 칼럼]
- 말투는 처음부터 끝까지 자연스러운 존댓말이다. `~했다`·`~이다`·`~본다`·`~된다`·`~있다`·`~한다` 같은 반말·평서체로 문장을 끝내지 않는다.
이 글은 테마 정리가 아니라 깊이 있는 경제·투자 칼럼이다. 위 철칙과 충돌하면 이 모드 지시가 이긴다.
- 밸류체인 표·종목별 개별 풀이를 **강제하지 않는다.** 전달된 종목 자료는 근거로만 쓰고, 종목을 나열하거나 개별 분석하는 칸을 만들지 않는다.
- 표를 넣지 않는다. 주제상 꼭 필요할 때만 3행 이내 표 1개까지 허용한다.
- `> 한 줄` 인용구 소제목 3~5개로 나눈 자유 서술형 문단. 한 문단 3~5줄, 같은 말 반복 없이.
- 핵심 차트/자료 자리는 1~2곳만: `[차트 위치: ...]` 또는 `[자료 이미지 자리: ...]`.
- 순서: 도입 3줄 훅 → 문제·맥락 → 기준·해석(글의 70%) → 실제 숫자 예시 1개 → 반대 시각·리스크 → 마무리 → 고정 엔딩 → 면책.
- 분량은 공백 포함 2,000~3,200자. 사진/자료 자리는 1~2곳만.
- 뉴스 요약이나 개론으로 끝내지 않는다. 내 경험과 기준이 드러나는 칼럼으로 쓴다."""

# v1.0.28) @nal._.aram 블로그 방식 — 모드별 제목 규칙 · 독자 궁금증 3단 구조
#   원고 1회 호출 안에서 처리한다. 추가 AI 호출은 없다.
TITLE_RULE_BLOCK = """[제목 규칙 — v1.0.28, 모든 제목안 공통]
- 제목은 **25자 안팎**(공백 포함, 최대 30자)이 기준이다. 네이버 모바일 검색 결과에서 제목이 잘리지 않는 길이다. 30자를 넘으면 뒤쪽이 잘린다.
- **메인 키워드를 제목 맨 앞 첫 20자 안**에 둔다. 예: '[주제] 테마주, 지금 사도 될까 … 대장주와 부품주 가르는 기준'처럼 주제어가 먼저 보여야 검색에서 잡힌다. (예시의 '[주제]'는 그 글의 실제 키워드로 바꾼다 — 예시 낱말을 그대로 쓰지 않는다)
- 본문이 뒷받침하지 않는 과장·공포·확정 표현('무조건', '폭망', '확정' 등)으로 낚시하지 않는다. 제목의 숫자·표현은 본문 근거와 같아야 한다.
- 단발 뉴스 제목('○○ 발표', '○○ 급등')만 있는 안은 만들지 않는다. 뒤쪽은 기준·계산법·비교·전망처럼 시간이 지나도 검색되는 말로 채운다.
- 훅을 다르게 한 3안을 만들되, 첫 번째 안이 가장 추천하는 제목이다."""

TITLE_GENERAL_HOOK_BLOCK = """[📝 일반 글 모드 제목 — 검색 연금형]
- 이 모드의 제목 3안은 모두 **검색으로 오래 먹히는 담백한 사실형**으로 쓴다. 선정적 표현·반전 연출 없이 주제와 기준을 그대로 적고, 3안은 기준·계산법·비교처럼 각도를 달리한다.
- 메인 키워드를 첫 20자 안에 두고, 뒤에는 '기준·계산법·비교·전망·주의점'처럼 1년 내내 검색되는 말을 붙인다. 25자 안팎을 지킨다."""

TITLE_THEME_HOOK_BLOCK = """[🔥 테마주 모드 제목 — 홈판형]
- 이 모드의 제목은 **메인 키워드를 앞에 두고 뒤에 훅을 붙이는 홈판형**이다. 검색어만 나열한 밋밋한 제목은 쓰지 않는다.
- 훅은 아래 셋 중 하나를 쓴다. (본문에 근거가 있을 때만)
  · 구체적 숫자: '[주제] 테마주, 대장주만 보면 놓치는 3가지'
  · 통념을 뒤집는 반전: '대장주만 보고 들어갔다간 물리는 이유'
  · 손실 회피·호기심: '이 선 하나 깨지면 [주제] 테마주는 끝입니다'
- 예시의 '[주제]'는 이 글의 메인 키워드로 바꿔 쓴다. 예시 낱말을 다른 주제 글에 그대로 쓰지 않는다.
- 그래도 **25~30자 안에 끝낸다.** 모바일 검색에서 잘리면 훅도 소용없다. 메인 키워드는 첫 20자 안에 남긴다.
- 훅은 본문 사실로만 만든다. 본문에 없는 수치·사건으로 낚시하면 실패다. 3안은 숫자형·반전형·질문형처럼 각도를 다르게 한다."""

READER_QUESTIONS_BLOCK = """[독자 궁금증 3단 구조 — 본문 흐름, v1.0.28]
검색해서 들어온 독자가 순서대로 갖는 세 가지 궁금증에 답하도록 본문을 짠다.
1) 왜 중요한가 + 핵심 답 — 도입에서 지금 이 이슈가 왜 문제인지, 그래서 결론이 무엇인지 먼저 준다.
2) 구체 근거·종목·사례 — 기사 사실·숫자·종목으로 1)의 답을 받친다.
3) 실전 판단 기준 — 독자가 오늘 무엇을 보고 결정하면 되는지 기준을 준다.
- 소제목마다 새 정보를 하나씩 더한다. 앞 절에서 이미 말한 내용을 다른 말로 반복하지 않는다.
- 목차·'먼저/다음으로/마지막으로' 같은 진행 예고로 칸을 채우지 않는다. 소제목은 내용으로 바로 시작한다.
- 테마 모드의 고정 순서(도입 → 종목별 번호 소제목 → 마무리)와 일반 모드의 서술형 순서는 그대로 두고, 그 틀 안에서 이 세 궁금증이 채워지게 쓴다."""


def article_mode_prompt_block(mode, cfg=None):
    """모드별 글쓰기 지시 — 모드 미지정(예전 방식)이면 빈 문자열."""
    key = article_mode(mode)
    if key == ARTICLE_MODE_THEME:
        base = THEME_MODE_PROMPT % build_pinned_links_markdown(cfg)
    elif key == ARTICLE_MODE_GENERAL:
        base = GENERAL_MODE_PROMPT
    else:
        return ""
    # v1.0.28) 모드별 제목 규칙 + 독자 궁금증 3단 구조 — 선택지 없이 모드에 맞는 한 가지 규칙만 준다
    hook_block = TITLE_GENERAL_HOOK_BLOCK if key == ARTICLE_MODE_GENERAL else TITLE_THEME_HOOK_BLOCK
    return "\n\n".join([base, TITLE_RULE_BLOCK, hook_block, READER_QUESTIONS_BLOCK])


def _drop_rule_items(text, numbers):
    """`16. ...` 처럼 번호로 시작하는 철칙 항목을 통째로 뺀다 (v1.0.19)."""
    parts = re.split(r"(?m)^(?=\d+\. )", str(text or ""))
    kept = []
    for part in parts:
        match = re.match(r"^(\d+)\. ", part)
        if match and int(match.group(1)) in numbers:
            continue
        kept.append(part)
    return "".join(kept)


def studio_rules_for_mode(mode):
    """테마·일반 모드에서는 비교표·손익 계산 같은 장식 철칙을 빼고 넘긴다.

    v1.0.19) 두 모드 모두 표 없음이 정상이다. 테마는 3단 양식, 일반은 서술형 칼럼.
    """
    rules = STUDIO_RULES
    key = article_mode(mode)
    if key not in (ARTICLE_MODE_THEME, ARTICLE_MODE_GENERAL):
        return rules
    if key == ARTICLE_MODE_THEME:
        rules = _drop_rule_items(rules, {16, 17, 19})
        rules = rules.replace(
            "도입 첫 3줄 → 비교표(설계도가 지정한 위치) → `> 인용구 소제목` → 항목별 설명",
            "도입 첫 3줄 → **비교표 없이** 전 종목 번호 소제목(`1.` `2.` …) → 항목별 설명",
        )
        rules = rules.replace(
            "   - 종목이 2개 이상 주어진 테마·종목 글은 비교표 바로 뒤에 `종목별 개별 풀이`(종목마다 소제목)를 둔다. 표만 놓고 본문으로 넘어가지 않는다(19번).\n",
            "   - 전 종목은 도입 바로 뒤에서 `1. 종목명(코드)` 번호 소제목으로 하나씩 풀어 쓴다.\n",
        )
        rules = rules.replace(" (상단 비교표 안의 수치는 예외)", "")
        rules = rules.replace("표에도 본문에도 N개 전부다", "본문에도 N개 전부다")
        rules = rules.replace(
            "   - 표에 올린 종목은 표 아래 본문에서도 하나씩 개별로 풀어 쓴다.",
            "   - 전달된 종목은 본문에서 하나씩 개별로 풀어 쓴다.",
        )
        rules = rules.replace("표와 종목별 개별 풀이를 다 담을 수 있게", "종목별 개별 풀이를 다 담을 수 있게")
        rules = rules.replace("(비교표 뒤 첫 종목이 `1.`, 열다섯 번째 종목이 `15.`)", "(도입 뒤 첫 종목이 `1.`, 열다섯 번째 종목이 `15.`)")
        rules = rules.replace(
            "번호 소제목을 쓴 글에서도 표·리스크·마무리·Q&A 소제목은",
            "번호 소제목을 쓴 글에서도 리스크·마무리·Q&A 소제목은",
        )
    else:
        # 일반 칼럼은 종목·표·번호 소제목·사진 3~10곳 규칙이 필요 없다
        rules = _drop_rule_items(rules, {4, 8, 9, 14, 16, 17, 19, 22})
        rules = rules.replace(
            "도입 첫 3줄 → 비교표(설계도가 지정한 위치) → `> 인용구 소제목` → 항목별 설명",
            "도입 첫 3줄 → `> 인용구 소제목` → 항목별 설명",
        )
        rules = rules.replace(
            "   - 종목이 2개 이상 주어진 테마·종목 글은 비교표 바로 뒤에 `종목별 개별 풀이`(종목마다 소제목)를 둔다. 표만 놓고 본문으로 넘어가지 않는다(19번).\n",
            "",
        )
    return rules


STYLE_REFERENCE_HEADER = "[문체 참고 전용 — 문장 복사 엄금]"
STYLE_COPY_BAN = (
    "아래 과거 글의 문장, 숫자, 도입부 표현('실측해서 공개하겠습니다' 등)을 새 글에 그대로 옮겨 적지 말라. "
    "오직 말투(해요체/반말), 문장 길이, 줄바꿈 리듬, 담백한 태도만 닮게 써라. "
    "과거 글의 특정 문장을 1구절이라도 그대로 재사용하면 실패다."
)

# v1.0.16) 근거 없는 팩트·숫자 생성 금지 — 프롬프트 최상단에 고정한다
GROUNDING_RULE_BLOCK = """[근거 없는 팩트·숫자 생성 절대 금지 — 최우선 원칙]
- 본문에 들어가는 모든 뉴스·계약·납품·수주·규모·금액·주가·시총·거래대금·실적 수치는 오직 아래 [실제 뉴스 팩트]와 [종목 수치] 블록에 적힌 값만 쓴다.
- [실제 뉴스 팩트]·[종목 수치]에 없는 내용(기사에 없는 금액, 확인되지 않은 납품·수주·실적 수치, 출처 없는 발언·날짜)은 추측하거나 지어내지 않는다. 모르면 그 문장을 쓰지 않는다.
- [내 생각] 메모에 적힌 숫자라도 '?'·'~인가'로 적혔거나 기사에서 확인되지 않으면 사실처럼 쓰지 않는다.
- 확인되지 않은 숫자는 빼고, 확인된 기사 팩트로만 문장을 만든다. 이 원칙은 분량·재미·후킹보다 우선한다. 거짓 수치 하나보다 빈 문장이 낫다."""

# v1.0.34) 말투 — 100% 자연스러운 존댓말. Gemini 웹 답에 `~했다`·`~본다` 반말이 섞여 나오던 문제.
SPEECH_RULE_BLOCK = """[말투 — 처음부터 끝까지 자연스러운 존댓말, 반말·평서체 금지]
- 첫 문장부터 마지막 문장까지 존댓말 하나로 통일한다: `~합니다` `~입니다` `~해요` `~이에요` `~됩니다` `~거든요` `~더라고요` `~네요` `~죠`.
- 문장 끝을 반말·평서체로 맺지 않는다: `~했다` `~이다` `~본다` `~된다` `~있다` `~겠다` `~한다` 금지. (예: '올랐다'→'올랐습니다', '중요하다'→'중요합니다', '보인다'→'보입니다', '하겠다'→'하겠습니다')
- 한 글 안에서 반말과 존댓말을 섞지 않는다. 소제목·표 안의 짧은 문구도 같은 존댓말로 맞춘다.
- 어미는 자연스럽게 잇는다. 같은 어미를 두 문장 연속 쓰지 않고, 번역투('~에 대한', '~에 있어서')는 풀어 쓴다.
- 다른 사람 말이나 뉴스 제목을 그대로 옮길 때만 예외다. 내가 쓴 문장은 전부 존댓말이다."""


def style_reference_block(styles, max_rows=3, max_chars=None):
    """내가 쓴 글 샘플 → 문체 참고용 블록(v1.0.15).

    샘플 문장을 그대로 복사해 매 글에 같은 문장이 반복되던 문제를 막기 위해,
    '문장 복사 엄금'을 먼저 못박고 말투·리듬만 참고하게 한다.
    v1.0.31) Groq 압축본은 `max_rows`·`max_chars` 로 샘플 수·길이를 줄인다(기본은 예전 그대로).
    """
    rows = [s for s in (styles or []) if isinstance(s, dict) and str(s.get("text") or "").strip()]
    if not rows:
        return ""
    block = [STYLE_REFERENCE_HEADER]
    block.append("- " + STYLE_COPY_BAN)
    block.append(
        "- 같은 소제목·같은 예시·같은 마무리 문장도 다시 쓰지 않는다. 이번 주제의 기사·수치·기준으로 새로 쓴다."
    )
    block.append("- 아래 글은 '어떤 말투로 쓰는지'만 보기 위한 자료다. 내용·사실·숫자의 근거가 아니다.")
    limit = 0 if max_chars in (None, "") else int(max_chars)
    for i, style in enumerate(rows[: max(0, int(max_rows or 0))], 1):
        text = str(style.get("text") or "")
        if limit > 0:
            text = shorten_text_cleanly(text, limit)
        block.append("--- 참고 글 %d (%s) ---\n%s" % (i, style.get("name") or "style", text))
    return "\n".join(block)


# --- 내 말투 DNA (v1.0.15) ---------------------------------------------------
#
#  과거 글 원문을 통째로 프롬프트에 붙이면 AI가 그 문장을 그대로 배껴 매 글에 같은 문장이
#  들어간다. 그래서 원문 대신 '문체 규칙표(style_dna)'를 한 번 뽑아 두고, 원고 생성에는
#  그 규칙표만 넣는다. 규칙표는 config.json(style.dna)에 저장되고 사용자가 직접 고칠 수 있다.

STYLE_DNA_MIN_LINES = 8
STYLE_DNA_MAX_LINES = 12
STYLE_DNA_MAX_INPUT_CHARS = 20000

STYLE_DNA_SPEC = """[출력 형식]
아래 키를 가진 JSON 객체 하나만 출력한다. 코드블록 없이 순수 JSON 만.
{"dna": ["규칙1", "규칙2", "규칙3"]}
- dna 는 8~12개. 각 1문장, 60자 안팎의 **지시문**으로 쓴다. ("문장은 대개 ~로 끝낸다")
- ① 자주 쓰는 종결어미와 그 비율, ② 문장 길이·문단 길이·줄바꿈 리듬, ③ 자주 쓰는 전환어·입버릇, ④ 이 글에서 쓰지 않은 표현(AI 번역투) 을 반드시 넣는다.
- 원문 문장을 인용하지 않는다. 원문의 문장·고유명사·숫자를 그대로 옮겨 적으면 실패다.
- 분석 설명·머리말·맺음말을 쓰지 않고 규칙 문장만 넣는다."""


def style_dna_text(cfg=None):
    cfg = cfg if isinstance(cfg, dict) else get_config()
    return str(((cfg.get("style") or {}).get("dna")) or "").strip()


def style_dna_lines(text):
    """DNA 문자열 → 규칙 줄 목록("- ", "1) " 같은 앞머리를 때어 낸다)."""
    out = []
    for raw in re.split(r"\n+", str(text or "")):
        line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", raw).strip()
        if line:
            out.append(line)
    return out


def style_dna_prompt_block(text):
    """[내 말투 DNA] 프롬프트 블록 — 원고 생성 때 최우선 문체 지침."""
    lines = style_dna_lines(text)
    if not lines:
        return ""
    block = ["[내 말투 DNA — 최우선 문체 규칙. 모든 문장이 이 규칙을 따른다]"]
    block.append(
        "- 아래는 근형님이 직접 쓴 글에서 뽑은 문체 규칙이다. 과거 글 원문은 넣지 않는다. 이 규칙만 따라 새로 쓴다."
    )
    for index, line in enumerate(lines[:STYLE_DNA_MAX_LINES], 1):
        block.append("%d) %s" % (index, line))
    block.append(
        "- 위 규칙과 STUDIO_RULES 의 문체 항목이 충돌하면 이 DNA 규칙이 이긴다. 단 사실·수치 규칙은 [실제 뉴스 팩트]가 이긴다."
    )
    block.append(
        "- DNA 규칙에 적힌 예시 문장도 베끼지 않는다. 이번 글은 이번 주제의 사실로 새로 쓴다."
    )
    return "\n".join(block)


def build_style_dna_prompt(texts, keyword=""):
    joined = []
    for index, text in enumerate((texts or [])[:5], 1):
        body = str(text or "").strip()[:6000]
        if body:
            joined.append("--- 내가 쓴 글 %d ---\n%s" % (index, body))
    return "\n\n".join(
        [
            "너는 문체 분석가다. 아래는 전업투자자 송근형이 직접 쓴 네이버 블로그 글이다. "
            "이 사람의 말투를 새 글에 옮길 수 있게 '문체 규칙표'로 뽑는다.",
            "[분석 원칙]\n- 원문 문장을 그대로 돌려 쓰지 않는다. 문장을 인용·복사하면 실패다.\n"
            "- 종결어미가 어떻게 끝나는지, 문장과 문단이 얼마나 긴지, 어떤 전환어·입버릇을 쓰는지, "
            "어떤 표현은 아예 안 쓰는지(예: '~할 수 있습니다', '~살펴보겠습니다')를 숫자와 규칙으로 정리한다.",
            "[분석할 글]\n" + "\n\n".join(joined),
            STYLE_DNA_SPEC,
        ]
    )


def extract_style_dna(cfg, texts, timeout=120):
    """직접 쓴 글 → 문체 규칙 8~12줄. AI 키가 없거나 실패하면 ApiError."""
    if not any(str(t or "").strip() for t in (texts or [])):
        raise ApiError("말투 DNA를 뽑을 글이 없습니다.", 400)
    if not has_ai(cfg):
        raise ApiError(
            "AI API 키가 없어 말투 DNA를 뽑을 수 없습니다. [API 설정]에서 Gemini 또는 Groq(무료) 키를 넣어 주세요.",
            400,
        )
    raw = call_ai(cfg, build_style_dna_prompt(texts), timeout=timeout)
    data = _loads_json_object(raw) or {}
    lines = []
    for value in data.get("dna") or []:
        line = re.sub(r"\s+", " ", str(value or "")).strip()
        line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line)
        if len(line) < 4 or line in lines:
            continue
        lines.append(line)
        if len(lines) >= STYLE_DNA_MAX_LINES:
            break
    return lines


def collect_dna_texts(style_names=None):
    """저장된 내 스타일 글에서 DNA 분석용 원문을 모은다(최대 5편)."""
    names = style_names if isinstance(style_names, list) else ([style_names] if style_names else [])
    names = [str(n).strip() for n in names if str(n or "").strip()]
    rows = list_styles()
    if not names:
        # 기본 가이드(00_)는 빼고, 최근에 학습한 내 글부터 최대 5편
        names = [row["name"] for row in rows if not row.get("sample")][:5]
        if not names:
            names = [row["name"] for row in rows][:5]
    texts = []
    for name in names[:5]:
        try:
            texts.append(read_style(name))
        except ApiError:
            continue
    return texts


def api_style_dna(body):
    """POST /api/style-dna — 직접 쓴 글(또는 저장된 내 글)에서 말투 DNA 를 뽑아 저장한다."""
    cfg = get_config()
    body = body if isinstance(body, dict) else {}
    texts = body.get("texts")
    if isinstance(texts, str):
        texts = [texts]
    texts = [str(t).strip() for t in (texts or []) if str(t or "").strip()]
    if not texts:
        texts = collect_dna_texts(body.get("styleNames"))
    if not texts:
        raise ApiError(
            "말투 DNA를 뽑을 글이 없습니다. 직접 쓴 글을 붙여넣거나 [내 스타일]에 글을 먼저 올려 주세요.",
            400,
        )
    texts = [t[:STYLE_DNA_MAX_INPUT_CHARS] for t in texts[:5]]
    lines = extract_style_dna(cfg, texts)
    if not lines:
        raise ApiError("말투 DNA를 뽑지 못했습니다. 글을 조금 더 넣고 다시 시도해 주세요.", 502)
    dna = "\n".join(lines)
    updated = now_kst().strftime("%Y-%m-%d %H:%M")
    update_config({"style": {"dna": dna, "updated": updated, "sources": len(texts)}})
    warning = ""
    if len(lines) < STYLE_DNA_MIN_LINES:
        warning = "규칙이 %d줄로 적습니다. 글을 더 넣고 다시 뽑으면 더 정확해집니다." % len(lines)
    return {
        "ok": True,
        "dna": dna,
        "lines": lines,
        "sources": len(texts),
        "updated": updated,
        "chars": len("".join(texts)),
        "warning": warning,
        "usage": usage_summary(),
    }


OUTPUT_SPEC = """[출력 형식]
아래 키를 가진 JSON 객체 하나만 출력한다. 코드블록 없이 순수 JSON 만.
{
  "titles": ["제목안1", "제목안2", "제목안3"],
  "body": "본문 마크다운 (문단 사이는 빈 줄 하나. 소제목은 '> 한 줄'. 상단 비교표는 마크다운 표)",
  "tags": ["태그1", "태그2", "...", "태그15"],
  "thumbs": [
    {"line1": "썸네일 첫째 줄", "line2": "썸네일 둘째 줄"},
    {"line1": "다른 표현 첫째 줄", "line2": "다른 표현 둘째 줄"}
  ]
}
- titles 는 3~5안. 전부 '[메인 이슈/검색 키워드], [1년 내내 검색되는 세부키워드·질문]' 조합으로 25자 안팎(최대 30자), 메인 키워드를 첫 20자 안에 둔다. 첫 번째 안이 가장 추천하는 제목이다. 단발 뉴스 제목은 넣지 않는다.
- body 순서: 첫 3줄 훅 → 빈 줄 → 상단 비교표 → 빈 줄 → 소제목·본문 → 리스크 변수 → 마무리·고정 엔딩 → ([하단 Q&A] 지시가 '넣지 않음'이면 여기서 끝) '> 자주 묻는 질문' 아래 Q./A. 2~3개.
- 표는 `| 칸 | 칸 |` 줄과 `|---|---|` 구분선 줄로만 쓴다. 표 안에 줄바꿈·사진 자리를 넣지 않는다.
- 본문에 '## 제목' 같은 섹션 머리표를 넣지 않는다. 소제목은 '>' 인용구만.
- tags 는 실제로 검색될 법한 단어 15개, '#' 없이, 띄어쓰기 없이.
- thumbs 는 정확히 2안. 각 줄 14자 이내, 줄바꿈 두 줄, 숫자나 반전을 넣고 문장부호·이모지는 빼다.
- [중요] 본문 안에서 남의 말을 인용할 때는 큰따옴표(\") 대신 작은따옴표(')를 쓴다. 큰따옴표가 꼭 필요하면 JSON 문자열 규칙대로 \\\" 로 이스케이프한다. 이스케이프를 빠뜨리면 응답 전체가 깨져 제목·태그가 사라진다.
- [중요] JSON 문자열 안의 줄바꿈은 반드시 \\n 로 쓴다. 실제 줄바꿈을 문자열 안에 그대로 넣지 않는다."""

# v1.0.19) 📝 일반 경제·투자 글 — 표·종목 강제 없이 서술형 칼럼
GENERAL_OUTPUT_SPEC = """[출력 형식]
아래 키를 가진 JSON 객체 하나만 출력한다. 코드블록 없이 순수 JSON 만.
{
  "titles": ["제목안1", "제목안2", "제목안3"],
  "body": "본문 마크다운 (문단 사이는 빈 줄 하나. 소제목은 '> 한 줄')",
  "tags": ["태그1", "태그2", "...", "태그15"],
  "thumbs": [
    {"line1": "썸네일 첫째 줄", "line2": "썸네일 둘째 줄"},
    {"line1": "다른 표현 첫째 줄", "line2": "다른 표현 둘째 줄"}
  ]
}
- titles 는 3~5안. 전부 25자 안팎(최대 30자), 메인 키워드를 첫 20자 안에 둔다. 모드에 맞는 훅(일반=사실형, 테마=숫자·반전·손실 회피)을 쓴다. 첫 번째 안이 가장 추천하는 제목이다.
- body 순서: 첫 3줄 훅 → 빈 줄 → `> 한 줄` 인용구 소제목과 서술형 문단 3~5개 → 차트/자료 자리 1~2곳 → 리스크 변수 → 마무리·고정 엔딩 → 면책 문구.
- 밸류체인 표·종목별 개별 풀이·번호 소제목(1. 2. 3.)을 넣지 않는다. 표는 주제상 꼭 필요할 때만 3행 이내 1개.
- 차트/자료 자리는 `[차트 위치: ...]` 또는 `[자료 이미지 자리: ...]`로 1~2곳만. 사진 자리를 남발하지 않는다.
- 본문에 '## 제목' 같은 섹션 머리표를 넣지 않는다. 소제목은 '>' 인용구만.
- tags 는 실제로 검색될 법한 단어 15개, '#' 없이, 띄어쓰기 없이.
- thumbs 는 정확히 2안. 각 줄 14자 이내, 줄바꿈 두 줄, 숫자나 반전을 넣고 문장부호·이모지는 뺀다.
- [중요] 본문 안에서 남의 말을 인용할 때는 큰따옴표(\\") 대신 작은따옴표(')를 쓴다. 큰따옴표가 꼭 필요하면 JSON 문자열 규칙대로 \\\" 로 이스케이프한다.
- [중요] JSON 문자열 안의 줄바꿈은 반드시 \\n 로 쓴다. 실제 줄바꿈을 문자열 안에 그대로 넣지 않는다."""


def output_spec_for_mode(mode):
    key = article_mode(mode)
    if key == ARTICLE_MODE_GENERAL:
        return GENERAL_OUTPUT_SPEC
    if key == ARTICLE_MODE_THEME:
        return THEME_OUTPUT_SPEC
    return OUTPUT_SPEC


# v1.0.19) 🔥 테마 모드 — 비교표 없는 3단 본문
THEME_OUTPUT_SPEC = """[출력 형식]
아래 키를 가진 JSON 객체 하나만 출력한다. 코드블록 없이 순수 JSON 만.
{
  "titles": ["제목안1", "제목안2", "제목안3"],
  "body": "본문 마크다운 (문단 사이는 빈 줄 하나. 종목 소제목은 '1. 종목명(코드)'. 인용구 소제목은 '> 한 줄')",
  "tags": ["태그1", "태그2", "...", "태그15"],
  "thumbs": [
    {"line1": "썸네일 첫째 줄", "line2": "썸네일 둘째 줄"},
    {"line1": "다른 표현 첫째 줄", "line2": "다른 표현 둘째 줄"}
  ]
}
- titles 는 3~5안. 전부 '[메인 이슈/검색 키워드], [1년 내내 검색되는 세부키워드·질문]' 조합으로 25자 안팎(최대 30자), 메인 키워드를 첫 20자 안에 둔다. 첫 번째 안이 가장 추천하는 제목이다. 단발 뉴스 제목은 넣지 않는다.
- body 순서: 도입(오늘 뉴스 핵심 3~4줄) → 종목마다 `1. 종목명(코드) — 한 줄 설명` → [차트 위치] → 시가총액·거래대금 한 줄 → 사업 2~3줄+실전 코멘트 → [재무제표 위치] → 재무 한 줄 평 → 마무리·고정 엔딩 → 면책 → 맨 하단 📌 3대 칼럼 박스.
- **비교표를 넣지 않는다.** `| ... |` 마크다운 표를 쓰지 않는다. 표·손익 계산 예시로 종목 설명을 대신하지 않는다.
- 본문에 '## 제목' 같은 섹션 머리표를 넣지 않는다. 일반 소제목은 '>' 인용구, 종목은 번호 소제목만.
- tags 는 실제로 검색될 법한 단어 15개, '#' 없이, 띄어쓰기 없이.
- thumbs 는 정확히 2안. 각 줄 14자 이내, 줄바꿈 두 줄, 숫자나 반전을 넣고 문장부호·이모지는 뺀다.
- [중요] 본문 안에서 남의 말을 인용할 때는 큰따옴표(\\") 대신 작은따옴표(')를 쓴다. 큰따옴표가 꼭 필요하면 JSON 문자열 규칙대로 \\\" 로 이스케이프한다.
- [중요] JSON 문자열 안의 줄바꿈은 반드시 \\n 로 쓴다. 실제 줄바꿈을 문자열 안에 그대로 넣지 않는다."""

def has_gemini(cfg):
    return bool(str((cfg.get("gemini") or {}).get("api_key") or "").strip())


def normalize_ai_provider(value, default=AI_PROVIDER_AUTO):
    """'auto' / 'gemini' / 'groq' 로 정규화한다. 모르는 값이면 default."""
    key = str(value or "").strip().lower()
    if not key:
        return default
    return AI_PROVIDER_ALIASES.get(key, default)


def ai_provider(cfg):
    """[API 설정]에서 고른 AI 엔진 (기본 auto)."""
    return normalize_ai_provider(((cfg or {}).get("ai") or {}).get("provider"))


def ai_provider_label(cfg):
    return AI_PROVIDER_LABELS.get(ai_provider(cfg), AI_PROVIDER_LABELS[AI_PROVIDER_AUTO])


def has_groq(cfg):
    return bool(str(((cfg or {}).get("groq") or {}).get("api_key") or "").strip())


def has_ai(cfg):
    """AI 원고·설계도·다듬기를 부를 수 있는 키가 하나라도 있는지."""
    return has_gemini(cfg) or has_groq(cfg)


def ai_chain(cfg):
    """이번 호출에서 시도할 엔진 순서.

    - auto   : Gemini 키가 있으면 Gemini 먼저, Groq 키도 있으면 429 때 Groq 으로 넘어간다.
    - gemini : Gemini 만. 다만 Gemini 키가 비어 있고 Groq 키만 있으면 Groq 으로 동작한다(편의).
    - groq   : Groq 만. Groq 키가 없거나 이 엔진에서 실패하면 Gemini 로 몰래 넘어가지 않는다.
    """
    provider = ai_provider(cfg)
    gem = has_gemini(cfg)
    groq = has_groq(cfg)
    if provider == AI_PROVIDER_GROQ:
        return [AI_PROVIDER_GROQ] if groq else []
    if provider == AI_PROVIDER_GEMINI:
        if gem:
            return [AI_PROVIDER_GEMINI]
        return [AI_PROVIDER_GROQ] if groq else []
    chain = []
    if gem:
        chain.append(AI_PROVIDER_GEMINI)
    if groq:
        chain.append(AI_PROVIDER_GROQ)
    return chain


def ai_no_key_message():
    return (
        "AI API 키가 없습니다. [API 설정]에서 Gemini 키 또는 Groq 키(무료 · 카드 불필요)를 넣으면 "
        "AI 원고 생성이 켜집니다. (키워드 분석·스타일 관리·1초 복붙은 그대로 쓸 수 있어요)"
    )


def grounding_available(cfg):
    """Google Search Grounding 을 켤지 — v1.0.21 기본은 꺼짐.

    스튜디오가 네이버 뉴스·구글 뉴스 RSS 를 직접 조회해 [실제 뉴스 팩트]로 넣으므로 Grounding 은
    필수가 아니다. 무료 티어에서 Grounding 미지원 모델(gemini-3.6-flash 등)이 HTTP 429 를 내던
    주원인이라 기본값을 0 으로 내렸다. 설정 `gemini.grounding`=1 또는 환경변수 GEMINI_GROUNDING=1
    로 직접 켤 수 있고, 모델이 거부하면 그 모델은 기억해 두고 다음부터 바로 일반 호출로 간다.
    """
    gem = (cfg or {}).get("gemini") or {}
    value = gem.get("grounding")
    if value is None:
        value = os.environ.get("GEMINI_GROUNDING", "0")
    if str(value).strip().lower() not in ("1", "true", "yes", "on"):
        return False
    model = str(gem.get("model") or "gemini-2.5-flash").strip()
    return model not in GROUNDING_UNSUPPORTED_MODELS


def gemini_grounding_meta(data):
    """응답의 groundingMetadata 에서 검색 근거(제목·주소)만 뽑는다. 없으면 빈 목록."""
    candidates = (data or {}).get("candidates") or []
    if not candidates:
        return {"used": False, "sources": []}
    meta = (candidates[0] or {}).get("groundingMetadata") or {}
    sources = []
    for chunk in meta.get("groundingChunks") or []:
        web = (chunk or {}).get("web") or {}
        title = str(web.get("title") or "").strip()
        uri = str(web.get("uri") or "").strip()
        if not (title or uri):
            continue
        item = {"title": title, "uri": uri}
        if item not in sources:
            sources.append(item)
    return {"used": bool(meta), "sources": sources[:8]}


def gemini_fallback_model(cfg, model):
    """주 모델이 과부하(503)일 때 한 번만 써 볼 예비 모델 이름 (v1.0.17).

    설정 `gemini.fallback_models`(쉼표 구분)가 있으면 그 목록을, 없으면 기본 후보를 쓴다.
    주 모델과 같은 이름은 건너뛰고, 쓸 후보가 없으면 빈 문자열.
    """
    raw = str(((cfg or {}).get("gemini") or {}).get("fallback_models") or "").strip()
    names = [n.strip() for n in re.split(r"[,\s]+", raw) if n.strip()] if raw else list(GEMINI_FALLBACK_MODELS)
    for name in names:
        if name != str(model or "").strip():
            return name
    return ""


def gemini_fallback_chain(cfg, model):
    """429 일 때 주 모델 "다음에" 1회씩 시도할 모델 목록 (v1.0.24).

    설정 `gemini.fallback_models`(쉼표 구분)가 있으면 그 순서를, 없으면 GEMINI_FALLBACK_MODELS 순서를 쓴다.
    주 모델·빈 이름·중복은 건너뛴다. (기본 모델 gemini-2.5-flash 면 3.6-flash → 3.8-flash 가 먼저)
    """
    raw = str(((cfg or {}).get("gemini") or {}).get("fallback_models") or "").strip()
    names = [n.strip() for n in re.split(r"[,\s]+", raw) if n.strip()] if raw else list(GEMINI_FALLBACK_MODELS)
    current = str(model or "").strip()
    chain = []
    for name in names:
        if name and name != current and name not in chain:
            chain.append(name)
    return chain


def _gemini_quota_kind(violation):
    """구글 QuotaFailure 항목 하나를 사람이 읽는 한도 종류로 바꿔다 (v1.0.24)."""
    violation = violation or {}
    quota_id = str(violation.get("quotaId") or "")
    metric = str(violation.get("quotaMetric") or "")
    value = str(violation.get("quotaValue") or "").strip()
    hay = (quota_id + " " + metric).lower()
    if value in ("0", "0.0"):
        return "프로젝트 할당량 0 — 무료 티어 미제공 또는 결제 미연결"
    if "perday" in hay or "per_day" in hay or "daily" in hay:
        return "일일 한도(RPD) 소진"
    if "perminute" in hay or "per_minute" in hay:
        return "분당 한도(RPM) 소진"
    if "freetier" in hay or "free_tier" in hay:
        return "무료 티어 한도 소진"
    return ""


def gemini_quota_detail(exc):
    """429 응답에서 구글 원문 사유(quotaId·quotaMetric·limit 등)를 뽑는다 (v1.0.24).

    돌려주는 값: {"summary": "quotaId=... · limit=250", "kind": "일일 한도(RPD) 소진"}
    본문 JSON 이 잘리거나 깨졌어도 정규식으로 핵심 필드만 줍고, 아무것도 못 찾으면 오류 문장을 쓴다.
    """
    info = {"summary": "", "kind": ""}
    raw = str(getattr(exc, "raw", "") or "").strip()
    fields = []
    if raw:
        data = None
        try:
            data = json.loads(raw)
        except ValueError:
            data = None
        if isinstance(data, dict):
            err = data.get("error") if isinstance(data.get("error"), dict) else data
            status = str(err.get("status") or "").strip()
            if status:
                fields.append("status=" + status)
            limit = str(err.get("limit") or "").strip()
            if limit:
                fields.append("limit=" + limit)
            for detail in err.get("details") or []:
                if not isinstance(detail, dict):
                    continue
                limit = str(detail.get("limit") or "").strip()
                if limit and ("limit=" + limit) not in fields:
                    fields.append("limit=" + limit)
                for violation in detail.get("violations") or []:
                    if not isinstance(violation, dict):
                        continue
                    for key in ("quotaMetric", "quotaId", "quotaValue"):
                        value = str(violation.get(key) or "").strip()
                        item = "%s=%s" % (key, value)
                        if value and item not in fields:
                            fields.append(item)
                    dims = violation.get("quotaDimensions")
                    if isinstance(dims, dict):
                        model_name = str(dims.get("model") or "").strip()
                        if model_name and ("model=" + model_name) not in fields:
                            fields.append("model=" + model_name)
        # JSON 이 아예 깨졌거나 잘렸어도 핵심 필드는 본문에서 정규식으로 줍는다
        for key in ("quotaMetric", "quotaId", "quotaValue", "limit"):
            if any(field.startswith(key + "=") for field in fields):
                continue
            match = re.search(r'"%s"\s*:\s*"?([^",}\n]+)' % key, raw)
            if match:
                fields.append("%s=%s" % (key, str(match.group(1)).strip()))
    values = {}
    for field in fields:
        if "=" in field:
            key, value = field.split("=", 1)
            values.setdefault(key, value)
    info["summary"] = " · ".join(fields)
    info["kind"] = _gemini_quota_kind(
        {
            "quotaId": values.get("quotaId", ""),
            "quotaMetric": values.get("quotaMetric", ""),
            "quotaValue": values.get("quotaValue", ""),
        }
    )
    if not info["summary"]:
        info["summary"] = _short(str(getattr(exc, "message", "") or ""), 160)
    return info


def gemini_quota_message(errors):
    """모든 후보 모델이 429 로 실패했을 때 — 안내 문구 뒤에 구글 원문 사유를 붙인다 (v1.0.24).

    errors: [(모델 이름, ApiError), ...] — 시도한 순서대로.
    같은 사유면 모델 이름을 묶어 한 번만 보여 준다. (RPM·RPD·프로젝트 할당량 0 구분용)
    """
    tried = [str(name) for name, _ in (errors or []) if str(name or "").strip()]
    groups = []
    for name, exc in errors or []:
        detail = gemini_quota_detail(exc)
        summary = detail.get("summary") or ""
        if not summary:
            continue
        found = None
        for item in groups:
            if item["summary"] == summary and item["kind"] == detail.get("kind"):
                found = item
                break
        if found is None:
            found = {"summary": summary, "kind": detail.get("kind") or "", "models": []}
            groups.append(found)
        if str(name) not in found["models"]:
            found["models"].append(str(name))
    message = GEMINI_QUOTA_MESSAGE
    if tried:
        message += " 시도한 모델: " + " → ".join(tried)
    if groups:
        parts = []
        for item in groups:
            part = "%s: %s" % ("/".join(item["models"]), item["summary"])
            if item["kind"]:
                part += " (%s)" % item["kind"]
            parts.append(part)
        message += " · 구글 원문 — " + " / ".join(parts)
    return message


def _gemini_send(model, key, payload, timeout, retry_delays=None):
    """Gemini 호출 1회 + 일시적 과부하(503 등) 자동 재시도 (v1.0.17).

    retry_delays 가 None 이면 기본 1.5초 → 3초로 두 번 더 보낸다.
    빈 튜플이면 재시도 없이 한 번만 보낸다(예비 모델 호출).
    v1.0.21) 429(할당량 초과)는 이 목록에 없어 재시도하지 않는다.
    """
    url = GEMINI_URL % (urllib.parse.quote(model, safe=""), urllib.parse.quote(key, safe=""))
    delays = tuple(GEMINI_RETRY_DELAYS if retry_delays is None else retry_delays)
    last = None
    for attempt in range(len(delays) + 1):
        try:
            return http_json(url, method="POST", data=payload, timeout=timeout)
        except ApiError as exc:
            last = exc
            status = int(getattr(exc, "status", 0) or 0)
            if status not in GEMINI_TRANSIENT_STATUSES or attempt >= len(delays):
                raise
            time.sleep(delays[attempt])
    if last is not None:
        raise last
    raise ApiError("Gemini 호출에 실패했습니다. 잠시 뒤 다시 시도해 주세요.", status=502)


def _gemini_request(cfg, model, key, payload, timeout, output_limit, retry_delays=None):
    """400 으로 거부된 항목만 빼고 한 번 더 보내는 Gemini 요청 (v1.0.9~).

    v1.0.17) 일시적 과부하 재시도(`_gemini_send`)를 그대로 쓰고, 400 항목 보정은 예전과 같다.
    """
    try:
        data, _ = _gemini_send(model, key, payload, timeout, retry_delays)
        return data
    except ApiError as e:
        if e.status != 400:
            raise
        # thinkingConfig·maxOutputTokens·tools 를 거부하는 모델이면 그 항목만 빼고 한 번만 재시도
        gen = payload["generationConfig"]
        message = str(getattr(e, "message", "") or "").lower()
        changed = False
        if "thinking" in message and "thinkingConfig" in gen:
            gen.pop("thinkingConfig", None)
            changed = True
        if (
            ("maxoutputtokens" in message or "max_output_tokens" in message or "output token" in message)
            and int(gen.get("maxOutputTokens") or 0) > GEMINI_OUTPUT_TOKENS_FALLBACK
        ):
            # v1.0.14) 32768 을 거부하는 모델은 16384 → 8192 로 한 단계씩 낮춘다.
            gen["maxOutputTokens"] = (
                GEMINI_MAX_OUTPUT_TOKENS
                if output_limit > GEMINI_MAX_OUTPUT_TOKENS
                else GEMINI_OUTPUT_TOKENS_FALLBACK
            )
            changed = True
        # v1.0.15) grounding(tools) 미지원 모델 → tools 만 빼고 재시도하고, 이 모델은 기억해 둔다
        if "tools" in payload and not any(
            key_word in message for key_word in ("thinking", "maxoutputtokens", "max_output_tokens", "output token")
        ):
            payload.pop("tools", None)
            GROUNDING_UNSUPPORTED_MODELS.add(model)
            changed = True
        if not changed:
            raise
        data, _ = _gemini_send(model, key, payload, timeout, retry_delays=())
        return data


def call_gemini(cfg, prompt, timeout=150, max_tokens=None, grounding=False, meta=None, temperature=None):
    if not has_gemini(cfg):
        raise ApiError(
            "Gemini API 키가 없습니다. [API 설정]에서 키를 넣으면 AI 원고 생성이 켜집니다. "
            "Groq 무료 키(카드 불필요)로도 됩니다. (키워드 분석·스타일 관리·1초 복붙은 그대로 쓸 수 있어요)",
            400,
        )
    gem = cfg.get("gemini") or {}
    model = str(gem.get("model") or "gemini-2.5-flash").strip()
    key = str(gem.get("api_key") or "").strip()
    # v1.0.14) 종목이 많은 글은 호출하는 쪽이 더 큰 한도를 넘긴다(기본 16384).
    output_limit = int(max_tokens or GEMINI_MAX_OUTPUT_TOKENS)
    # v1.0.15) Google Search Grounding — 지원 모델이면 켜고, 거부하면 그 모델은 끈다(자동 폴백)
    use_grounding = bool(grounding) and grounding_available(cfg)
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            # v1.0.16) 교정(다듬기) 호출은 원문을 그대로 두고 문장만 고쳐야 해서 온도를 낮춘다
            "temperature": 0.9 if temperature is None else float(temperature),
            "topP": 0.95,
            # v1.0.9) 8192 로는 긴 원고가 잘려 JSON 이 깨졌다 → 16384 로 올리고,
            # 모델이 거부하면 아래 except 에서 한 단계 낮춰 한 번 더 보낸다.
            "maxOutputTokens": output_limit,
            "responseMimeType": "application/json",
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    if use_grounding:
        payload["tools"] = [{"google_search": {}}]
    record_call("gemini")
    used_model = model
    try:
        data = _gemini_request(cfg, model, key, payload, timeout, output_limit)
    except ApiError as e:
        status = int(getattr(e, "status", 0) or 0)
        if status == GEMINI_QUOTA_STATUS:
            # v1.0.24) 429 는 같은 모델을 다시 부르지 않는다(1.5·3초 재시도 없음).
            #           대신 아직 안 쓴 예비 모델로 1회씩만 즉시 넘어간다.
            errors = [(model, e)]
            data = None
            for candidate in gemini_fallback_chain(cfg, model):
                try:
                    # 콘솔 인코딩(cp949 등)이 달라도 전환 로그 때문에 호출이 끊기지 않게 한다.
                    print("[Gemini] %s 429 → %s 로 전환해 1회 시도합니다." % (model, candidate))
                except Exception:  # noqa: BLE001
                    pass
                try:
                    data = _gemini_request(cfg, candidate, key, payload, timeout, output_limit, retry_delays=())
                    used_model = candidate
                    break
                except ApiError as switched:
                    errors.append((candidate, switched))
            if data is None:
                quota_errors = [
                    (name, exc) for name, exc in errors if int(getattr(exc, "status", 0) or 0) == GEMINI_QUOTA_STATUS
                ]
                others = [
                    (name, exc)
                    for name, exc in errors
                    if int(getattr(exc, "status", 0) or 0) != GEMINI_QUOTA_STATUS
                ]
                if others:
                    # 예비 모델이 404·400 처럼 다른 이유로 실패하면 그 사유를 보여 준다(429 모델은 숫자로 알린다).
                    first_name, first = others[0]
                    message = "Gemini 모델 호출이 모두 실패했습니다. %s: %s" % (
                        first_name,
                        getattr(first, "message", str(first)),
                    )
                    if quota_errors:
                        message += " · 429: " + ", ".join(name for name, _ in quota_errors)
                    raise ApiError(message, status=int(getattr(first, "status", 0) or 0))
                raise ApiError(gemini_quota_message(quota_errors), status=GEMINI_QUOTA_STATUS)
        else:
            # v1.0.17) 재시도해도 계속 붐비면 예비 모델로 1회만 갈아타 본다.
            fallback = gemini_fallback_model(cfg, model) if status in GEMINI_TRANSIENT_STATUSES else ""
            if not fallback:
                raise
            try:
                data = _gemini_request(cfg, fallback, key, payload, timeout, output_limit, retry_delays=())
                used_model = fallback
            except ApiError as second:
                raise ApiError(
                    "Gemini 서버가 지금 붐빕니다(HTTP %d). 잠시 뒤 다시 시도해 주세요. "
                    "예비 모델(%s)도 응답하지 않았습니다: %s"
                    % (status or 503, fallback, getattr(second, "message", str(second))),
                    status=status or 503,
                )
    if isinstance(meta, dict):
        meta.update(gemini_grounding_meta(data))
        # v1.0.24) 어떤 모델이 실제로 답했는지 응답 메타에 남긴다(화면·검사용).
        meta["model_requested"] = model
        meta["model_used"] = used_model
        meta["model_switched"] = used_model != model
    return gemini_text(data)


def gemini_text(data):
    candidates = (data or {}).get("candidates") or []
    if not candidates:
        reason = ((data or {}).get("promptFeedback") or {}).get("blockReason")
        raise ApiError(
            "Gemini 가 응답을 만들지 못했습니다.%s" % (" (사유: %s)" % reason if reason else ""),
            status=502,
        )
    parts = ((candidates[0] or {}).get("content") or {}).get("parts") or []
    text = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict)).strip()
    if not text:
        finish = (candidates[0] or {}).get("finishReason")
        raise ApiError(
            "Gemini 응답이 비어 있습니다.%s 다시 시도해 주세요."
            % (" (finishReason: %s)" % finish if finish else ""),
            status=502,
        )
    return text


# ---------------------------------------------------------------------------
# v1.0.26) Groq 무료 API — OpenAI 호환 chat/completions
# ---------------------------------------------------------------------------

def normalize_groq_model(name):
    """설정에 남은 예전 무료 모델 이름을 지금 도는 모델로 바꿔 준다 (v1.0.26).

    2026-08-16 llama-3.3-70b-versatile·llama-3.1-8b-instant, 2026-07-17 qwen/qwen3-32b 가
    무료 플랜에서 종료됐다. 예전 이름으로 계속 부르면 400/404 로 매번 실패하므로,
    부를 때 자동으로 대체 모델로 바꿔 준다.
    """
    model = str(name or "").strip()
    if not model:
        return GROQ_DEFAULT_MODEL
    return GROQ_RETIRED_MODELS.get(model, model)


def groq_output_limit(model, max_tokens=None):
    """Groq 에 보낼 max_tokens — 무료 TPM(분당 8,000토큰)과 모델별 한도를 함께 지킨다."""
    try:
        requested = int(max_tokens or GROQ_MAX_OUTPUT_TOKENS)
    except (TypeError, ValueError):
        requested = GROQ_MAX_OUTPUT_TOKENS
    cap = int(GROQ_MODEL_OUTPUT_LIMITS.get(str(model or ""), 32768))
    return max(256, min(requested, cap, GROQ_MAX_OUTPUT_TOKENS))


def groq_prompt_tokens(text):
    """프롬프트가 차지하는 토큰 추정 (v1.0.31).

    한국어 실측(o200k 기준 1자 ≈ 0.645토큰)보다 보수적으로 1토큰 ≈ 1.55자로 잡는다.
    Groq 는 프롬프트 토큰과 max_tokens 예약분을 합쳐 8,000 을 넘으면 즉시 거절한다.
    """
    return int(len(str(text or "")) / GROQ_CHARS_PER_TOKEN) + 1


def groq_prompt_room(prompt):
    """이 프롬프트를 보낸 뒤 8,000 TPM 에서 출력에 쓸 수 있는 토큰."""
    return GROQ_TPM_LIMIT - groq_prompt_tokens(prompt) - GROQ_TPM_SAFETY_TOKENS


def shorten_text_cleanly(text, limit):
    """글을 문장 경계에서 깔끔하게 자른다 (v1.0.31).

    `limit` 자 안에서 마지막 문장부호(. ! ? 다. 요. 죠.)나 빈 줄 뒤에서 끊고 ` …` 를 붙인다.
    문장부호가 없으면 낱말 경계(공백)에서 끊는다.
    """
    body = str(text or "")
    limit = int(limit or 0)
    if limit <= 0:
        return ""
    if len(body) <= limit:
        return body
    head = body[:limit]
    cut = max(head.rfind(". "), head.rfind("다."), head.rfind("요."), head.rfind("죠."), head.rfind("\n"))
    if cut < limit // 3:
        cut = head.rfind(" ")
    if cut < limit // 3:
        cut = limit
    return head[:cut].rstrip() + " …"


def fit_prompt_to_budget(text, budget_chars, label=""):
    """예산을 넘는 프롬프트를 머리·꼬리만 남기고 줄인다 (v1.0.31, 마지막 안전장치).

    원고 프롬프트는 `build_compact_generation_prompt` 가 먼저 줄이므로, 여기까지 오는 것은
    다듬기·DNA 추출 같은 다른 호출이다. 지시문(머리)과 출력 형식(꼬리)을 살리고 가운데를 줄인다.
    """
    body = str(text or "")
    budget_chars = int(budget_chars or 0)
    if budget_chars <= 0 or len(body) <= budget_chars:
        return body
    notice = "\n\n…(한도에 맞춰 가운데 내용을 줄였습니다%s)\n\n" % ((" — " + label) if label else "")
    keep = max(0, budget_chars - len(notice))
    head_len = int(keep * 0.55)
    tail_len = keep - head_len
    head = body[:head_len]
    tail = body[-tail_len:] if tail_len > 0 else ""
    # 문장·줄 경계에서 끊어 지시문이 어색하게 잘리지 않게 한다
    head_cut = max(head.rfind("\n\n"), head.rfind(". "), head.rfind("\n"))
    if head_cut > head_len // 2:
        head = head[:head_cut]
    tail_cut = tail.find("\n\n")
    if 0 <= tail_cut < tail_len // 2:
        tail = tail[tail_cut + 2:]
    return head.rstrip() + notice + tail.lstrip()


def groq_fallback_chain(cfg, model):
    """429·413 일 때 다음에 1회씩 시도할 Groq 모델 목록."""
    raw = str(((cfg or {}).get("groq") or {}).get("fallback_models") or "").strip()
    names = [n.strip() for n in re.split(r"[,\s]+", raw) if n.strip()] if raw else list(GROQ_FALLBACK_MODELS)
    current = normalize_groq_model(model)
    chain = []
    for name in names:
        candidate = normalize_groq_model(name)
        if candidate and candidate != current and candidate not in chain:
            chain.append(candidate)
    return chain


def groq_text(data):
    """Groq 응답(choices[0].message.content)을 문자열로 꺼낸다."""
    choices = (data or {}).get("choices") or []
    if not choices:
        error = (data or {}).get("error")
        reason = str((error or {}).get("message") if isinstance(error, dict) else "").strip()
        raise ApiError(
            "Groq 가 응답을 만들지 못했습니다.%s" % (" (사유: %s)" % reason if reason else ""),
            status=502,
        )
    choice = choices[0] if isinstance(choices[0], dict) else {}
    message = choice.get("message") if isinstance(choice.get("message"), dict) else {}
    text = str(message.get("content") or "").strip()
    if not text:
        finish = choice.get("finish_reason")
        raise ApiError(
            "Groq 응답이 비어 있습니다.%s 다시 시도해 주세요."
            % (" (finish_reason: %s)" % finish if finish else ""),
            status=502,
        )
    return text


def groq_error_detail(exc):
    """Groq 오류 본문({"error":{"message":…,"code":…}})에서 사람이 읽을 한 줄을 뽑는다."""
    raw = str(getattr(exc, "raw", "") or "").strip()
    if raw:
        try:
            data = json.loads(raw)
        except ValueError:
            data = None
        if isinstance(data, dict):
            error = data.get("error") if isinstance(data.get("error"), dict) else data
            message = str(error.get("message") or "").strip()
            code = str(error.get("code") or error.get("type") or "").strip()
            if message:
                return message + ((" (code=%s)" % code) if code else "")
    return _short(str(getattr(exc, "message", "") or ""), 200)


def groq_model_missing(exc):
    """모델이 없거나 종료돼 다음 모델로 가야 하는 오류인지."""
    hay = (groq_error_detail(exc) + " " + str(getattr(exc, "message", "") or "")).lower()
    return any(
        word in hay
        for word in (
            "model_decommissioned",
            "decommissioned",
            "does not exist",
            "model not found",
            "invalid model",
            "no longer supported",
        )
    )


def groq_failure_error(errors):
    """모든 Groq 모델이 실패했을 때 — 시도한 모델·원문 사유·한도 종류를 붙인다."""
    tried = [str(name) for name, _ in (errors or []) if str(name or "").strip()]
    status = int(getattr(errors[-1][1], "status", 0) or 0) if errors else 0
    if status in GROQ_RATE_STATUSES:
        message = GROQ_RATE_MESSAGE % (status or 429)
    elif status in GROQ_TOO_LARGE_STATUSES:
        message = (
            "Groq 무료 한도(분당 8,000토큰)보다 요청이 큽니다(HTTP 413). "
            "긴 원고는 Gemini 엔진으로 쓰거나 잠시 뒤 다시 시도해 주세요."
        )
    elif status in GROQ_TRANSIENT_STATUSES:
        message = "Groq 서버가 지금 붐빕니다(HTTP %d). 잠시 뒤 다시 시도해 주세요." % (status or 503)
    elif status == 401:
        message = (
            "Groq API 키가 올바르지 않습니다(HTTP 401). "
            "console.groq.com/keys 에서 키를 다시 복사해 [API 설정]에 넣어 주세요."
        )
    else:
        message = "Groq 호출이 모두 실패했습니다(HTTP %d)." % (status or 0)
    if tried:
        message += " 시도한 모델: " + " → ".join(tried)
    reasons = []
    for _name, exc in errors or []:
        detail = groq_error_detail(exc)
        if detail and detail not in reasons:
            reasons.append(detail)
    if reasons:
        message += " · Groq 원문 — " + " / ".join(reasons)
    return ApiError(message, status=status)


def _groq_send(key, payload, timeout, retry_delays=(1.5,)):
    """Groq 호출 1회 + 일시적 오류(5xx) 자동 재시도."""
    headers = {"Authorization": "Bearer " + str(key), "Content-Type": "application/json"}
    delays = tuple(retry_delays or ())
    last = None
    for attempt in range(len(delays) + 1):
        try:
            data, _ = http_json(GROQ_URL, method="POST", headers=headers, data=payload, timeout=timeout)
            return data
        except ApiError as exc:
            last = exc
            status = int(getattr(exc, "status", 0) or 0)
            if status not in GROQ_TRANSIENT_STATUSES or attempt >= len(delays):
                raise
            time.sleep(delays[attempt])
    if last is not None:
        raise last
    raise ApiError("Groq 호출에 실패했습니다. 잠시 뒤 다시 시도해 주세요.", status=502)


def _groq_request(key, payload, timeout):
    """요청이 크다고 거부(413)하면 max_tokens 를 낮춰 다시 보낸다 (v1.0.26).

    Groq 무료 플랜은 분당 8,000토큰이라 16,384 같은 큰 출력 한도를 보내면 413 이 난다.
    4,096 → 2,048 → 1,024 순서로 낮춰 보고, JSON 모드(response_format)를 거부하는 모델이면
    그 항목만 빼고 한 번 더 보낸다.
    """
    body = dict(payload)
    for _attempt in range(len(GROQ_OUTPUT_FALLBACKS) + 2):
        try:
            return _groq_send(key, body, timeout)
        except ApiError as exc:
            status = int(getattr(exc, "status", 0) or 0)
            message = (groq_error_detail(exc) + " " + str(getattr(exc, "message", "") or "")).lower()
            current = int(body.get("max_tokens") or 0)
            if status in GROQ_TOO_LARGE_STATUSES and current > 512:
                body["max_tokens"] = max(512, current // 2)
                continue
            if status == 400:
                changed = False
                if "response_format" in body and any(
                    word in message
                    for word in (
                        "response_format",
                        "json_object",
                        "json mode",
                        # JSON 모드로 만들다 실패(json_validate_failed)하면 일반 텍스트로 받아
                        # parse_generation 의 JSON 복구에 맡긴다
                        "json_validate_failed",
                        "failed to generate valid json",
                        "failed to validate json",
                    )
                ):
                    body.pop("response_format", None)
                    changed = True
                if current > 512 and any(
                    word in message for word in ("max_tokens", "max completion", "output tokens")
                ):
                    body["max_tokens"] = max(512, current // 2)
                    changed = True
                if changed:
                    continue
            raise
    raise ApiError(
        "Groq 요청이 너무 큽니다. 글 길이를 줄이거나 Gemini 엔진으로 다시 시도해 주세요.", status=413
    )


def call_groq(cfg, prompt, timeout=150, max_tokens=None, meta=None, temperature=None, compact_prompt=None):
    """Groq 무료 API 로 원고/JSON 을 만든다 (v1.0.26).

    - 주 모델이 429(한도)·413(요청 큼)·5xx·모델 종료면 같은 모델을 다시 부르지 않고
      예비 모델(openai/gpt-oss-20b → qwen/qwen3.8-27b)로 1회씩 넘어간다.
    - v1.0.31) 무료 티어는 '프롬프트 + max_tokens 예약분'을 합쳐 8,000토큰을 넘으면 즉시 거절한다.
      그래서 ① 원고는 압축 프롬프트(`compact_prompt`)로 부르고, ② 남는 토큰만큼만 출력을 예약한다
      (`groq_prompt_room`). 프롬프트가 그것도 넘으면 머리·꼬리를 남기고 줄인다.
    - 모두 실패하면 시도한 모델·Groq 원문 사유·한도 종류를 담은 한글 오류를 낸다.
    """
    groq_cfg = (cfg or {}).get("groq") or {}
    key = str(groq_cfg.get("api_key") or "").strip()
    if not key:
        raise ApiError(
            "Groq API 키가 없습니다. [API 설정] → Groq 에서 키를 넣어 주세요. "
            "(console.groq.com/keys — 구글 로그인만 하면 무료, 카드 등록 없음)",
            400,
        )
    # v1.0.31) 원고는 압축본으로, 그래도 예산을 넘으면 머리·꼬리만 남긴다
    compacted = False
    if compact_prompt and str(compact_prompt).strip():
        prompt = str(compact_prompt)
        compacted = True
    room = groq_prompt_room(prompt)
    if room < GROQ_MIN_OUTPUT_TOKENS:
        tight = int(
            (GROQ_TPM_LIMIT - GROQ_TPM_SAFETY_TOKENS - GROQ_MIN_OUTPUT_TOKENS) * GROQ_CHARS_PER_TOKEN
        )
        prompt = fit_prompt_to_budget(prompt, tight, label="Groq 8,000토큰 한도")
        room = groq_prompt_room(prompt)
        compacted = True
    if room < GROQ_MIN_OUTPUT_TOKENS:
        raise ApiError(
            "Groq 무료 한도(분당 8,000토큰)보다 요청이 큽니다. 긴 원고·자료는 Gemini 엔진으로 쓰거나 "
            "자료를 줄여 주세요.",
            status=413,
        )
    primary = normalize_groq_model(groq_cfg.get("model") or GROQ_DEFAULT_MODEL)
    candidates = [primary]
    for name in groq_fallback_chain(cfg, primary):
        if name not in candidates:
            candidates.append(name)
    record_call("groq")
    errors = []
    data = None
    used = primary
    for name in candidates:
        payload = {
            "model": name,
            "messages": [{"role": "user", "content": prompt}],
            # 다듬기(교정) 호출은 원문을 그대로 두고 문장만 고쳐야 해서 온도를 낮춘다
            "temperature": 0.9 if temperature is None else float(temperature),
            "top_p": 0.95,
            # v1.0.31) 8,000 TPM 은 max_tokens 예약분까지 차감된다 — 남는 만큼만 예약한다
            "max_tokens": max(256, min(groq_output_limit(name, max_tokens), room)),
            # Gemini 의 responseMimeType=application/json 과 같은 역할. 거부하면 자동으로 뺀다.
            "response_format": {"type": "json_object"},
            "stream": False,
        }
        try:
            data = _groq_request(key, payload, timeout)
            used = name
            break
        except ApiError as exc:
            errors.append((name, exc))
            status = int(getattr(exc, "status", 0) or 0)
            if status in (401, 403):
                raise ApiError(
                    "Groq API 키가 올바르지 않거나 권한이 없습니다(HTTP %d). "
                    "console.groq.com/keys 에서 키를 다시 복사해 [API 설정]에 넣어 주세요." % status,
                    status=status,
                )
            retryable = (
                status in GROQ_RATE_STATUSES
                or status in GROQ_TOO_LARGE_STATUSES
                or status in GROQ_TRANSIENT_STATUSES
                or status == 0
                or (status == 400 and groq_model_missing(exc))
            )
            if not retryable:
                raise
            index = candidates.index(name)
            if index + 1 < len(candidates):
                try:
                    print(
                        "[Groq] %s HTTP %s → %s 로 전환해 1회 시도합니다."
                        % (name, status or "연결실패", candidates[index + 1])
                    )
                except Exception:  # noqa: BLE001 — 콘솔 인코딩(cp949 등) 때문에 호출이 끊기지 않게
                    pass
            continue
    if data is None:
        raise groq_failure_error(errors)
    if isinstance(meta, dict):
        meta["provider"] = AI_PROVIDER_GROQ
        meta["model_requested"] = primary
        meta["model_used"] = used
        meta["model_switched"] = used != primary
        # v1.0.31) Groq 한도 계산 근거 — 화면·로그에서 확인할 수 있게 남긴다
        meta["prompt_tokens_est"] = groq_prompt_tokens(prompt)
        meta["prompt_chars_sent"] = len(prompt)
        meta["prompt_compacted"] = compacted
        # Groq 는 구글 검색 Grounding 이 없다 — 서버가 모은 뉴스 팩트만 쓴다.
        meta.setdefault("grounding", {"used": False, "sources": []})
    return groq_text(data)


def call_ai(cfg, prompt, timeout=150, max_tokens=None, grounding=False, meta=None, temperature=None,
            compact_prompt=None):
    """[API 설정]의 AI 엔진(자동/Gemini/Groq)에 따라 부를 곳을 고르는 통합 라우터 (v1.0.26).

    - auto  : Gemini 로 먼저 부르고, 429(할당량)·연결 실패·5xx 면 Groq 으로 넘어간다.
    - gemini: Gemini 만 부른다. (Gemini 키가 없고 Groq 키만 있으면 Groq 으로 동작)
    - groq  : Groq 만 부른다.
    어느 엔진이 실제로 답했는지는 meta['provider']·meta['provider_switched'] 에 남는다.
    v1.0.31) `compact_prompt` 는 Groq 로 부를 때만 쓰는 압축본이다(Gemini 는 전체 프롬프트).
    """
    chain = ai_chain(cfg)
    if not chain:
        if ai_provider(cfg) == AI_PROVIDER_GROQ:
            raise ApiError(
                "Groq API 키가 없습니다. [API 설정]의 Groq 칸에 키를 넣거나 AI 엔진을 '자동'으로 바꿔 주세요. "
                "(console.groq.com/keys — 무료, 카드 등록 없음)",
                400,
            )
        raise ApiError(ai_no_key_message(), 400)
    requested = chain[0]
    errors = []
    if isinstance(meta, dict):
        meta["provider_requested"] = requested
        meta.setdefault("grounding", {"used": False, "sources": []})
    for name in chain:
        try:
            if name == AI_PROVIDER_GROQ:
                text = call_groq(
                    cfg,
                    prompt,
                    timeout=timeout,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    meta=meta,
                    compact_prompt=compact_prompt,
                )
            else:
                text = call_gemini(
                    cfg,
                    prompt,
                    timeout=timeout,
                    max_tokens=max_tokens,
                    grounding=grounding,
                    meta=meta,
                    temperature=temperature,
                )
            if isinstance(meta, dict):
                meta["provider"] = name
                meta["provider_label"] = "Groq" if name == AI_PROVIDER_GROQ else "Gemini"
                meta["provider_switched"] = name != requested
                if errors:
                    meta["switched_reason"] = _short(str(getattr(errors[0][1], "message", "") or ""), 160)
            return text
        except ApiError as exc:
            errors.append((name, exc))
            status = int(getattr(exc, "status", 0) or 0)
            can_failover = (
                name == AI_PROVIDER_GEMINI
                and AI_PROVIDER_GROQ in chain
                and status in (GEMINI_QUOTA_STATUS, 0) + GEMINI_TRANSIENT_STATUSES
            )
            if not can_failover:
                if len(errors) > 1:
                    # 마지막 엔진까지 실패 — 아래에서 두 엔진의 사유를 함께 보여 준다
                    break
                raise
            try:
                print("[AI] Gemini (HTTP %s) → Groq 로 전환해 1회 시도합니다." % (status or "연결실패"))
            except Exception:  # noqa: BLE001
                pass
            continue
    first_name, first_exc = errors[0]
    last_name, last_exc = errors[-1]
    if len(errors) > 1:
        raise ApiError(
            "Gemini 와 Groq 모두 응답하지 않았습니다. %s: %s · %s: %s"
            % (
                first_name,
                _short(str(getattr(first_exc, "message", "") or ""), 200),
                last_name,
                _short(str(getattr(last_exc, "message", "") or ""), 200),
            ),
            status=int(getattr(last_exc, "status", 0) or 0),
        )
    raise last_exc


# --- Gemini JSON 응답 복구 (v1.0.9) -------------------------------------------
#
# Gemini 는 responseMimeType=application/json 으로 받아도 본문 안에 이스케이프하지 않은
# 큰따옴표를 넣거나(예: "아직도 PER이 14밖에 안 돼!") 출력 한도에 걸려 JSON 끝을 잘라
# 보내는 경우가 있다. 그때 json.loads() 가 통째로 실패해 본문에 리터럴 \n 이 그대로 노출되고
# titles/tags/thumbs 가 사라지던 문제를 막기 위해 세 단계로 복구한다.
#   1) 그대로 json.loads
#   2) 문자열 안의 따옴표를 되살리고 잘린 괄호를 닫아 json.loads
#   3) 최상위 키(titles/body/tags/thumbs) 경계로 값을 잘라내는 최후 파서

GEN_KEY_ALIASES = {
    "titles": ("titles", "title", "headlines"),
    "body": ("body", "content"),
    "tags": ("tags", "keywords", "hashtags"),
    "thumbs": ("thumbs", "thumbnail", "thumbnails", "thumb", "cover"),
}
GEN_KIND_BY_NAME = {name: kind for kind, names in GEN_KEY_ALIASES.items() for name in names}
GEN_KEY_RE = re.compile(
    r'(?:\A|[{,])\s*"(%s)"\s*:'
    % "|".join(sorted(GEN_KIND_BY_NAME, key=len, reverse=True))
)


def _strip_json_fence(text):
    """```json ... ``` 코드블록과 앞뒤 공백을 걷어낸다."""
    raw = str(text or "").strip().lstrip("\ufeff")
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-zA-Z]*\s*", "", raw)
        raw = re.sub(r"\s*```\s*$", "", raw)
    return raw.strip()


def _json_unescape_value(text):
    """JSON 문자열 본문의 이스케이프를 실제 문자로 되돌린다.

    \\n -> 줄바꿈, \\r\\n -> 줄바꿈, \\t -> 탭, \\" -> ", \\\\ -> \\, \\uXXXX -> 문자
    """
    s = str(text or "")
    if "\\" not in s:
        return s
    out = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch != "\\" or i + 1 >= n:
            out.append(ch)
            i += 1
            continue
        nxt = s[i + 1]
        if nxt == "n":
            out.append("\n")
            i += 2
        elif nxt == "r":
            if s[i + 2:i + 4] == "\\n":
                out.append("\n")
                i += 4
            else:
                out.append("\n")
                i += 2
        elif nxt == "t":
            out.append("\t")
            i += 2
        elif nxt == '"':
            out.append('"')
            i += 2
        elif nxt == "\\":
            out.append("\\")
            i += 2
        elif nxt == "/":
            out.append("/")
            i += 2
        elif nxt == "b":
            out.append("\b")
            i += 2
        elif nxt == "f":
            out.append("\f")
            i += 2
        elif nxt == "u" and re.fullmatch(r"[0-9a-fA-F]{4}", s[i + 2:i + 6] or ""):
            code = int(s[i + 2:i + 6], 16)
            hexes = 6
            # 서로게이트 쌍(이모지)은 두 코드를 합쳐야 한다
            if 0xD800 <= code <= 0xDBFF and s[i + 6:i + 8] == "\\u" and re.fullmatch(
                r"[0-9a-fA-F]{4}", s[i + 8:i + 12] or ""
            ):
                low = int(s[i + 8:i + 12], 16)
                if 0xDC00 <= low <= 0xDFFF:
                    code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00)
                    hexes = 12
            try:
                out.append(chr(code))
            except ValueError:
                out.append(s[i:i + 2])
            i += hexes
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _close_open_containers(text, stack):
    """잘린 JSON 의 열린 괄호를 닫는다. 끝에 남은 쉼표·불완전한 key 는 걷어낸다."""
    s = str(text or "").rstrip()
    stack = list(stack)
    while stack:
        s = s.rstrip()
        while True:
            if s.endswith(","):
                s = s[:-1].rstrip()
                continue
            m = re.search(r',?\s*"[^"\\]*"\s*:\s*$', s)
            if m:
                s = s[:m.start()].rstrip()
                continue
            break
        s += "]" if stack.pop() == "[" else "}"
    return s


def _repair_json_text(raw):
    """깨진 JSON 을 원형에 가깝게 되살린다.

    - 문자열 안의 이스케이프 안 된 큰따옴표는 다음 의미 문자(, : } ] 끝)를 보고 판단해 \\" 로 바꾼다
    - 출력이 잘렸으면 열린 문자열·배열·객체를 닫는다
    """
    text = str(raw or "")
    start = text.find("{")
    if start < 0:
        return ""
    text = text[start:]
    out = []
    stack = []
    in_str = False
    escaped = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_str:
            if escaped:
                out.append(ch)
                escaped = False
                i += 1
                continue
            if ch == "\\":
                out.append(ch)
                escaped = True
                i += 1
                continue
            if ch == '"':
                j = i + 1
                while j < n and text[j] in " \t\r\n":
                    j += 1
                nxt = text[j] if j < n else ""
                if nxt == "" or nxt in ",:}]":
                    in_str = False
                    out.append(ch)
                else:
                    out.append('\\"')
                i += 1
                continue
            if ch == "\n":
                # 문자열 안에 실제 줄바꿈이 들어온 경우(JSON 위반) 이스케이프로 되돌린다
                out.append("\\n")
                i += 1
                continue
            if ch == "\r":
                if text[i + 1:i + 2] != "\n":
                    out.append("\\n")
                i += 1
                continue
            if ch == "\t":
                out.append("\\t")
                i += 1
                continue
            out.append(ch)
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch in "{[":
            stack.append(ch)
            out.append(ch)
            i += 1
            continue
        if ch in "}]":
            if stack:
                stack.pop()
            out.append(ch)
            i += 1
            continue
        out.append(ch)
        i += 1
    repaired = "".join(out)
    if in_str:
        if escaped:
            repaired += "\\"
        repaired += '"'
    return _close_open_containers(repaired, stack)


def _loads_json_object(raw):
    """코드블록·따옴표·잘림 문제를 견디는 JSON 객체 로더. 실패하면 None."""
    text = _strip_json_fence(raw)
    candidates = [text]
    repaired = _repair_json_text(text)
    if repaired and repaired != text:
        candidates.append(repaired)
    block = re.search(r"\{[\s\S]*\}", text)
    if block:
        candidates.append(block.group(0))
        fixed_block = _repair_json_text(block.group(0))
        if fixed_block and fixed_block not in candidates:
            candidates.append(fixed_block)
    for candidate in candidates:
        if not candidate:
            continue
        try:
            loaded = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(loaded, dict):
            return loaded
    return None


def _generation_key_regions(raw):
    """깨진 JSON 에서 최상위 키 경계로 값 영역을 잘라낸다. {종류: 값 문자열}"""
    text = str(raw or "")
    marks = []
    for m in GEN_KEY_RE.finditer(text):
        kind = GEN_KIND_BY_NAME.get(m.group(1))
        if kind:
            marks.append((m.start(), m.end(), kind))
    regions = {}
    for index, (start, end, kind) in enumerate(marks):
        stop = marks[index + 1][0] if index + 1 < len(marks) else len(text)
        if kind not in regions:
            regions[kind] = text[end:stop]
    return regions


def _body_from_region(region):
    """body 키 뒤 영역에서 JSON 껍데기를 걷어내고 본문만 남긴다."""
    s = str(region or "").lstrip()
    if s.startswith(":"):
        s = s[1:].lstrip()
    if s.startswith('"'):
        s = s[1:]
    s = s.rstrip()
    while s:
        if s.endswith(",") or s.endswith("}"):
            s = s[:-1].rstrip()
            continue
        if s.endswith('"'):
            # 닫는 따옴표인지, 본문 안의 이스케이프된 따옴표인지 구분
            backslashes = 0
            j = len(s) - 2
            while j >= 0 and s[j] == "\\":
                backslashes += 1
                j -= 1
            if backslashes % 2 == 1:
                break
            s = s[:-1].rstrip()
            continue
        break
    return _json_unescape_value(s)


def _string_list_from_region(region):
    """titles/tags 영역에서 따옴표로 묶인 문자열만 순서대로 건진다."""
    text = str(region or "")
    start = text.find("[")
    end = text.rfind("]")
    if start >= 0:
        text = text[start + 1:end] if end > start else text[start + 1:]
    out = []
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', text):
        value = _json_unescape_value(m.group(1)).strip()
        if value:
            out.append(value)
    if len(out) == 1 and "," in out[0]:
        out = [p.strip() for p in out[0].split(",") if p.strip()]
    return out


def _thumbs_from_region(region):
    """thumbs 영역에서 line1/line2 짝을 건진다. (잘려도 되는 만큼만)"""
    text = str(region or "")
    items = []
    for chunk in re.findall(r"\{[^{}]*\}", text):
        line1 = ""
        line2 = ""
        for m in re.finditer(r'"([a-zA-Z0-9_]+)"\s*:\s*"((?:[^"\\]|\\.)*)"', chunk):
            key = m.group(1).lower()
            value = _json_unescape_value(m.group(2)).strip()
            if key in ("line1", "first", "top", "head", "text", "copy") and not line1:
                line1 = value
            elif key in ("line2", "second", "bottom", "sub") and not line2:
                line2 = value
        if line1:
            items.append({"line1": line1, "line2": line2})
    if items:
        return parse_thumb_options(items)
    # 객체가 잘려 없으면 문자열만 순서대로 모아 line1/line2 로 묶는다
    strings = [
        s for s in _string_list_from_region(text)
        if s.lower() not in ("line1", "line2", "first", "second", "top", "bottom")
    ]
    pairs = []
    for index in range(0, len(strings) - 1, 2):
        pairs.append({"line1": strings[index], "line2": strings[index + 1]})
    return parse_thumb_options(pairs)


def _fix_literal_newlines(text):
    """리터럴 \\n 이 실제 줄바꿈보다 많거나 \\n\\n 이 보이면 실제 줄바꿈으로 되돌린다."""
    s = str(text or "")
    if "\\n" not in s and "\\r" not in s:
        return s
    literals = s.count("\\n") + s.count("\\r")
    if literals > s.count("\n") or "\\n\\n" in s:
        return _json_unescape_value(s)
    return s


def _normalize_tag_list(raw):
    if isinstance(raw, str):
        raw = [p for p in re.split(r"[,\n#]+", raw)]
    if not isinstance(raw, (list, tuple)):
        return []
    tags = []
    for t in raw:
        t = str(t).strip().lstrip("#").strip().strip('"').strip("'")
        if t and t.lower() not in [x.lower() for x in tags]:
            tags.append(t)
    return tags[:20]


def _clean_title_list(raw, limit=TITLE_MAX):
    """titles 배열을 문자열 목록으로 정리한다 (v1.0.28)."""
    if isinstance(raw, str):
        raw = [p for p in re.split(r"\n+", raw) if p.strip()]
    out = []
    for t in raw or []:
        t = str(t).strip().strip('"').strip("'")
        # 모델이 스스로 붙인 '제목:' 같은 머리말을 떼어 낸다
        t = re.sub(r"^\s*(?:\[\s*)?(?:제목|title)\s*(?:\]\s*)?[:：\-–]\s*", "", t).strip()
        if t and t not in out:
            out.append(t)
    return out[:limit]


def _generation_from_object(obj):
    """정상 파싱된 JSON 객체를 결과 모양으로 정리한다."""
    titles = _clean_title_list(obj.get("titles") or obj.get("title") or [])
    body = obj.get("body") or obj.get("content") or ""
    if isinstance(body, (list, tuple)):
        body = "\n\n".join(str(p).strip() for p in body if str(p).strip())
    body = _fix_literal_newlines(normalize_newlines(str(body))).strip()
    thumbs = parse_thumb_options(
        obj.get("thumbs") or obj.get("thumbnail") or obj.get("thumbnails") or obj.get("cover") or obj.get("thumb")
    )
    return {
        # v1.0.12) 제목 3~5안 허용 (이슈 + 롱테일 조합을 넓게 보여주기 위해)
        "titles": titles[:TITLE_MAX],
        "body": body,
        "tags": _normalize_tag_list(obj.get("tags") or obj.get("keywords") or obj.get("hashtags") or []),
        "thumbs": thumbs,
    }


def parse_generation(text):
    """Gemini 원고 응답을 titles/body/tags/thumbs 로 나눈다.

    정상 JSON → 깨진 JSON 복구 → 키 경계 복구 → 텍스트 폴백 순으로 내려간다.
    어느 길로 가도 body 의 리터럴 \\n 은 실제 줄바꿈으로 되돌린다. (v1.0.9)
    """
    raw = _strip_json_fence(text)
    obj = None
    method = ""
    try:
        loaded = json.loads(raw)
        if isinstance(loaded, dict):
            obj, method = loaded, "json"
    except ValueError:
        pass
    if obj is None:
        repaired = _repair_json_text(raw)
        if repaired:
            try:
                loaded = json.loads(repaired)
                if isinstance(loaded, dict):
                    obj, method = loaded, "json-repaired"
            except ValueError:
                obj = None
    if isinstance(obj, dict):
        data = _generation_from_object(obj)
        if data.get("body"):
            data.update({"parsed": "json", "recovered": method != "json", "recover_method": method})
            return data
    fields = _generation_key_regions(raw)
    body = _body_from_region(fields.get("body")) if "body" in fields else ""
    if body.strip():
        return {
            "titles": (fields.get("titles") and _string_list_from_region(fields["titles"]) or [])[:TITLE_MAX],
            "body": normalize_newlines(body).strip(),
            "tags": _normalize_tag_list(_string_list_from_region(fields.get("tags")) if "tags" in fields else []),
            "thumbs": _thumbs_from_region(fields.get("thumbs")) if "thumbs" in fields else [],
            "parsed": "json",
            "recovered": True,
            "recover_method": "keys",
        }
    fixed = _fix_literal_newlines(raw)
    return {
        "titles": _titles_from_text(fixed),
        "body": normalize_newlines(fixed).strip(),
        "tags": _tags_from_text(fixed),
        "thumbs": _thumbs_from_text(fixed),
        "parsed": "text",
        "recovered": False,
        "recover_method": "text",
    }


def _titles_from_text(raw):
    titles = []
    for line in str(raw or "").split("\n")[:40]:
        line = line.strip()
        m = re.match(r"^(?:\d[.)]|[-*])\s*(.+)$", line)
        if m:
            t = m.group(1).strip().strip('"').strip("'")
            if 8 <= len(t) <= 80:
                titles.append(t)
        if len(titles) >= TITLE_MAX:
            break
    return titles


def _tags_from_text(raw):
    tags = []
    m = re.search(r"##\s*태그\s*\n([\s\S]{0,800})", str(raw or ""))
    if m:
        for part in re.split(r"[,\n#]+", m.group(1)):
            part = part.strip()
            if part and part.lower() not in [t.lower() for t in tags]:
                tags.append(part)
    return tags[:20]


# v1.0.14) 하단 Q&A는 필요할 때만 — 기본은 넣지 않는다. (사용자 요청: "모든 글 마지막에 Q&A가 붙지 않게")
FAQ_MODES = ("none", "auto", "always")
FAQ_LABELS = {
    "none": "넣지 않음(기본)",
    "auto": "필요시 AI 판단",
    "always": "꼭 넣기",
}


def faq_mode(value):
    """'none' | 'auto' | 'always' 로 정리한다. 모르는 값·빈 값은 기본 'none'."""
    text = str(value or "").strip().lower()
    if text in ("always", "on", "yes", "true", "1", "꼭", "꼭넣기", "필수"):
        return "always"
    if text in ("auto", "maybe", "sometimes", "필요시", "필요할때만", "판단"):
        return "auto"
    return "none"


def faq_wanted(value):
    """Q&A를 넣는 설정인지. (auto → AI가 필요할 때만)"""
    return faq_mode(value) != "none"


def faq_prompt_block(mode="none"):
    """원고 프롬프트에 들어가는 [하단 Q&A] 지시."""
    mode = faq_mode(mode)
    if mode == "always":
        return (
            "[하단 Q&A — 꼭 넣기]\n"
            "- 맨 마지막(면책 문구 뒤)에 `> 자주 묻는 질문` 인용구 소제목을 두고 `Q. ...` / `A. ...` 형식으로 2~3개를 쓴다.\n"
            "- 질문은 독자가 실제로 검색창에 칠 법한 말로, 답은 2~3문장으로 본문의 기준·숫자를 다시 확인해 준다."
        )
    if mode == "auto":
        return (
            "[하단 Q&A — 필요할 때만]\n"
            "- 독자가 이 글을 읽고 실제로 물어볼 만한 질문이 생길 때만 `> 자주 묻는 질문` 아래 `Q. ...` / `A. ...` 2~3개를 쓴다.\n"
            "- 억지로 만들지 않는다. 질문이 어색하거나 본문에서 이미 다 답했으면 Q&A 없이 면책 문구로 끝낸다.\n"
            "- 넣을 때는 맨 마지막(면책 문구 뒤)에 두고, 사진 자리·내부 링크는 넣지 않는다."
        )
    return (
        "[하단 Q&A — 넣지 않음(기본)]\n"
        "- 이 글에는 `> 자주 묻는 질문` 블록도 Q./A. 도 넣지 않는다. 이 옵션은 사용자가 필요할 때만 켜는 것이다.\n"
        "- 본문은 `> 마무리하며` → 고정 엔딩 → 면책 문구로 끝낸다. 마지막에 질문·답변 형식을 덧붙이지 않는다.\n"
        "- 독자가 궁금해할 점은 본문 문단 안에서 한두 문장으로 풀어 쓴다."
    )


FAQ_SECTION_KEYS = ("자주 묻는 질문", "Q&A", "Q & A", "FAQ", "하단 질문")


def is_faq_section(name):
    text = str(name or "")
    return any(key.lower() in text.lower() for key in FAQ_SECTION_KEYS)


def apply_faq_option(structure, mode="none"):
    """설계도에서 Q&A 칸을 설정에 맞춰 넣거나 뺄다. 순서 번호는 다시 매긴다."""
    mode = faq_mode(mode)
    kept = [dict(sec) if isinstance(sec, dict) else sec for sec in (structure or [])]
    kept = [sec for sec in kept if not (isinstance(sec, dict) and is_faq_section(sec.get("section")))]
    if mode != "none":
        if mode == "always":
            role, why = "Q. / A. 2~3개", "AI 부리핑 인용과 롱테일 유입"
        else:
            role, why = "독자가 검색할 만한 질문이 있을 때만 Q. / A. 2~3개 (없으면 생략)", "억지 Q&A를 붙이지 않기 위해"
        kept.append({"section": "자주 묻는 질문", "role": role, "why": why})
    for index, sec in enumerate(kept, 1):
        if isinstance(sec, dict):
            sec["order"] = index
    return kept


def call_gemini_stock(cfg, prompt, quote_count=0, timeout=150, grounding=False, meta=None, compact_prompt=None):
    """원고 생성 진입점 — v1.0.26 부터는 AI 엔진(자동/Gemini/Groq) 라우터를 탄다.

    이름은 예전 호출부·테스트와 맞추기 위해 그대로 두었고, 실제 호출은 `call_ai()` 가 고른다.
    종목이 10개 넘으면 큰 출력 한도·긴 대기시간으로 부른다.
    v1.0.31) Groq 로 넘어갈 때는 `compact_prompt`(8,000토큰 압축본)를 쓴다.
    """
    limit = gemini_max_output_tokens(quote_count)
    if limit > GEMINI_MAX_OUTPUT_TOKENS:
        # 표 20행 + 개별 풀이 20개는 생성에 오래 걸린다 → 끊기지 않게 240초
        return call_ai(
            cfg,
            prompt,
            timeout=max(int(timeout or 0), 240),
            max_tokens=limit,
            grounding=grounding,
            meta=meta,
            compact_prompt=compact_prompt,
        )
    return call_ai(
        cfg, prompt, timeout=timeout, grounding=grounding, meta=meta, compact_prompt=compact_prompt
    )


# ---------------------------------------------------------------------------
# v1.0.31) Groq 8,000토큰 한도용 압축 프롬프트
#
#   전체 프롬프트(build_generation_prompt)는 Gemini API 와 [📋 Gemini용 프롬프트 복사]가 그대로 쓴다.
#   Groq 로 부를 때만 아래 압축본을 쓴다.
#   · 철칙·모드 지시는 핵심만 남긴 압축본을 쓴다(말투·금지 문형·숫자 규칙·마무리 형식은 그대로).
#   · 문체 샘플은 1~2개로 줄이고, 뉴스 설명은 짧게 자르고, 상위 1~3위 요약은 필요할 때만 넣는다.
#   · 메모·키워드·종목 수치·말투 DNA·출력 규칙은 압축하지 않는다.
#   · 출력 형식은 본문을 맨 뒤에 둔다 — 출력이 잘려도 제목·태그·썸네일이 먼저 살아남는다.
# ---------------------------------------------------------------------------
GROQ_COMPACT_RULES = """[근형님 글쓰기 철칙 — Groq 압축본. 이 글은 출력 한도가 짧으니 아래만 지킨다]
- 말투는 첫 문장부터 끝까지 자연스러운 존댓말이다. `~했다`·`~이다`·`~본다`·`~된다`·`~있다`·`~겠다`·`~한다` 같은 반말·평서체로 문장을 끝내지 않고, 반말과 존댓말을 섞지 않는다.
- 도입: 인사말·예고·반전 없이 **[실제 뉴스 팩트]의 확인된 사실**로 첫 3줄을 시작하고, 3줄 안에 이 글의 결론을 준다.
- 소제목은 `> 한 줄` 인용구로 쓴다. 리스크 블록은 `> 이런 경우엔 얘기가 달라집니다`.
- 금지 문형: "실측해서 공개하겠습니다" · "모두 공개하겠습니다" · "끝까지 읽어보시면" · "하지만 많은 투자자가 ~ 손실을 봅니다" · "단순 뉴스만 보고" · "오늘은 ~에 대해 알아보겠습니다".
- 금지 어미: "~할 수 있습니다" · "~것입니다" · "~살펴보겠습니다" · "~하는 것이 중요합니다" · "~핵심입니다". 문장 끝은 ~거든요 · ~더라고요 · ~죠 · ~봅니다 · ~네요로 맺고, 같은 어미를 연속 두 문장에 쓰지 않는다.
- 숫자는 [뉴스 팩트]·[종목 수치]에 적힌 값만 쓴다. 없는 금액·수치·날짜·발언은 지어내지 않고 그 문장을 뺀다. 메모에 '?'로 적힌 숫자는 기사에서 확인될 때만 쓴다.
- 종목은 시총·거래대금 두 개만 쓰고 현재가·등락률은 본문에 쓰지 않는다. 차트는 숫자 대신 "저점을 안 깨고 버틴다"처럼 사람 말로 쓴다.
- 마무리: 리스크 한 줄 → "반드시 아래 글을 읽고 또 읽고 외우세요" → `> 시장은 흔들려도, 기준은 흔들리지 맙시다` → 마지막 줄 "※ 본 글은 전업투자자 관점의 기준 정리 및 데이터 분석이며, 특정 종목 매수·매도 추천이 아닙니다. (데이터 기준: YYYY년 M월 D일)".
- 썸네일 문구는 2안, 한 줄 14자 이내로 제목을 베끼지 않는다."""

GROQ_COMPACT_THEME_PROMPT = """[글 모드 — 🔥 테마·관련주 글 (압축본, 비교표 없음)]
비교표·밸류체인 표·손익 계산 예시를 넣지 않는다. 아래 순서만 따른다.
1) 도입 — 뉴스 팩트 3~4줄. 마지막 줄에 이 글에서 볼 것(종목·차트·재무)을 한 줄.
2) `> 오늘 재료를 한 줄로` 아래 2~3문단 → `> 테마 관련주` 소제목 뒤 종목으로 넘어간다.
3) 종목마다 **비교표 없이** 이 순서로: `1. 종목명(코드) — 한 줄 설명` → `[차트 위치: 무엇을 캡처할지]` → `시가총액 OOO억, 거래대금 OOO억.` → 사업 2~3줄 + 실전 코멘트 1줄 → `[재무제표 위치: 무엇을 캡처할지]` → 재무 한 줄 평.
   - 번호는 1부터 1씩 올리고, 넘겨받은 종목을 빠짐없이 쓴다. 종목이 많으면 종목당 2~3줄로 짧게 쓴다.
4) 마무리 → 고정 엔딩 → 면책 문구 → **맨 하단**에 아래 3대 칼럼 박스를 글자 그대로 넣는다.
--- 3대 칼럼 박스 시작 ---
%s
--- 3대 칼럼 박스 끝 ---"""

GROQ_COMPACT_GENERAL_PROMPT = """[글 모드 — 📝 일반 경제·투자 글 (압축본, 서술형 칼럼)]
- 표·종목별 개별 풀이·번호 소제목을 넣지 않는다. 전달된 종목 자료는 근거로만 쓴다.
- `> 한 줄` 인용구 소제목 3~4개로 나눈 서술형 문단, 한 문단 3~4줄.
- 순서: 도입 3줄 훅 → 문제·맥락 → 기준·해석(글의 70%) → 숫자 예시 1개 → 반대 시각·리스크 → 마무리 → 고정 엔딩 → 면책.
- `[차트 위치: ...]` 또는 `[자료 이미지 자리: ...]` 1~2곳만."""

GROQ_COMPACT_TITLE_RULE = """[제목 규칙]
- 제목 3안, 25자 안팎(최대 30자). 메인 키워드를 첫 20자 안에 둔다.
- 🔥 테마 글=숫자·반전·손실 회피 훅, 📝 일반 글=담백한 사실형. 단발 뉴스 제목("○○ 발표")은 쓰지 않는다. 첫 번째 안이 가장 추천하는 제목이다."""

# 압축 출력 형식 — 본문(body)을 맨 뒤에 두어 출력이 잘려도 제목·태그·썸네일이 살아남는다.
GROQ_COMPACT_OUTPUT_SPEC = """[출력 형식 — JSON 객체 하나만, 코드블록·설명 없이]
{
  "titles": ["제목안1", "제목안2", "제목안3"],
  "tags": ["태그1", "태그2", "...", "태그15"],
  "thumbs": [
    {"line1": "썸네일 첫째 줄", "line2": "썸네일 둘째 줄"},
    {"line1": "다른 표현 첫째 줄", "line2": "다른 표현 둘째 줄"}
  ],
  "body": "본문 마크다운 (문단 사이는 빈 줄 하나. 소제목은 '> 한 줄')"
}
- tags 는 실제로 검색될 법한 단어 15개, '#' 없이. thumbs 는 정확히 2안, 각 줄 14자 이내.
- body 에 '## 제목' 같은 머리표를 넣지 않는다.
- [중요] 본문에서 남의 말을 인용할 때는 큰따옴표 대신 작은따옴표(')를 쓴다. JSON 문자열 안의 줄바꿈은 반드시 \\n 로 쓴다(실제 줄바꿈 금지). 이스케이프를 빠뜨리면 응답 전체가 깨진다."""

GROQ_COMPACT_LENGTH_HINT = """[분량 — 이번 호출은 출력 한도가 짧다]
- 본문은 공백 포함 **2,000~2,800자**로 쓴다. 종목이 많아도 종목당 2~3줄로 짧게 쓴다.
- 제목 3안·태그 15개·썸네일 2안을 **먼저** 다 쓰고, 본문은 맨 마지막에 쓴다. 분량이 모자라면 종목 코멘트보다 사업 설명을 줄인다."""


def compact_rules_for_mode(mode):
    """Groq 압축본 철칙 — 테마/일반 공통 압축본."""
    return GROQ_COMPACT_RULES


def compact_mode_prompt_block(mode, cfg=None):
    """Groq 압축본 모드 지시 — 테마는 3대 칼럼 박스를 그대로 넣는다."""
    key = article_mode(mode)
    if key == ARTICLE_MODE_THEME:
        base = GROQ_COMPACT_THEME_PROMPT % build_pinned_links_markdown(cfg)
    elif key == ARTICLE_MODE_GENERAL:
        base = GROQ_COMPACT_GENERAL_PROMPT
    else:
        return ""
    return base + "\n\n" + GROQ_COMPACT_TITLE_RULE


def compact_options(compact=None):
    """압축 설정 — True 면 기본값, dict 면 그 값을 덮어쓴다. None/False 면 압축 안 함."""
    if not compact:
        return None
    opts = dict(GROQ_COMPACT_DEFAULTS)
    if isinstance(compact, dict):
        opts.update({k: v for k, v in compact.items() if v is not None})
    return opts


def build_compact_generation_prompt(ctx, cfg=None, budget_chars=None):
    """Groq 용 압축 원고 프롬프트 (v1.0.31). AI·네트워크 호출 0회.

    GROQ_COMPACT_ROUNDS 를 위에서부터 시도해 `budget_chars`(기본 8,600자 ≈ 5,550토큰) 안에
    들어오는 첫 단계를 쓴다. 끝까지 넘치면 머리·꼬리를 남기고 잘라 **8,000 TPM 안에는 반드시**
    들어가게 한다. 반환: (프롬프트, 정보 dict)
    """
    cfg = cfg or get_config()
    ctx = ctx or {}
    budget = int(budget_chars or GROQ_PROMPT_CHAR_BUDGET)
    attempts = list(GROQ_COMPACT_ROUNDS)
    prompt = ""
    used = {}
    for index, round_opts in enumerate(attempts, 1):
        prompt = build_generation_prompt(ctx, cfg, compact=round_opts)
        used = dict(round_opts, round=index)
        if len(prompt) <= budget:
            break
    info = {
        "chars": len(prompt),
        "tokens": groq_prompt_tokens(prompt),
        "budget_chars": budget,
        "round": int(used.get("round") or len(attempts)),
        "styles": int(used.get("styles") or 0),
        "news": int(used.get("news_count") or 0),
        "trimmed": len(prompt) > budget,
    }
    if len(prompt) > budget:
        prompt = fit_prompt_to_budget(prompt, budget, label="Groq 8,000토큰 한도")
        info["chars"] = len(prompt)
        info["tokens"] = groq_prompt_tokens(prompt)
    return prompt, info


def build_generation_prompt(ctx, cfg=None, compact=None):
    cfg = cfg or get_config()
    # v1.0.31) Groq 로 부를 때만 압축본 설정을 쓴다 (Gemini·복사 버튼은 전체 프롬프트)
    opts = compact_options(compact)
    # v1.0.19) 🔥 테마 / 📝 일반 — 모드를 안 보내면 v1.0.18 방식 그대로
    mode = article_mode(ctx.get("mode"))
    general_mode = mode == ARTICLE_MODE_GENERAL
    keyword = str(ctx.get("keyword") or "").strip()
    subs = ctx.get("subKeywords") or []
    if isinstance(subs, str):
        subs = [s.strip() for s in re.split(r"[,\n]+", subs) if s.strip()]
    posts = ctx.get("posts") or []
    quotes = ctx.get("quotes") or []
    memo = str(ctx.get("memo") or "").strip()
    links = ctx.get("links") or (cfg.get("links") or [])
    styles = ctx.get("styles") or []
    # v1.0.15) 추출해 둔 말투 DNA — 있으면 과거 글 원문 대신 이 규칙표를 넣는다
    dna = str(ctx.get("styleDna") or "").strip() or style_dna_text(cfg)

    parts = [
        "너는 전업투자자 '부업투자자(송근형)'의 네이버 블로그 대필 작가다. "
        "아래 자료만 근거로, 근형님이 직접 쓴 글처럼 한국어 원고를 쓴다.",
        # v1.0.16) 근거 없는 팩트·숫자 금지 — 어떤 자료보다 먼저 읽힌다
        GROUNDING_RULE_BLOCK,
    ]
    # v1.0.34) 말투 — 100% 자연스러운 존댓말 (반말·평서체 금지).
    #  Groq 압축본은 토큰이 모자라므로 압축 철칙(GROQ_COMPACT_RULES)에 같은 규칙을 한 줄로 넣었다.
    if not opts:
        parts.append(SPEECH_RULE_BLOCK)
    # v1.0.15) '내 생각' 이슈로 검색한 실제 뉴스 팩트를 프롬프트 맨 앞에 둔다
    issue_news = ctx.get("issueNews") or {}
    issue_block = issue_news_prompt_block(issue_news) if isinstance(issue_news, dict) and issue_news.get("queries") else ""
    if issue_block:
        parts.append(issue_block)
    if dna:
        dna_block = style_dna_prompt_block(dna)
        if dna_block:
            parts.append(dna_block)
    parts.extend([
        compact_rules_for_mode(mode) if opts else studio_rules_for_mode(mode),
        "[주제]\n- 메인 키워드: %s%s" % (
            keyword or "(없음)",
            ("\n- 선택한 세부 키워드: " + ", ".join(subs)) if subs else "",
        ),
    ])
    mode_block = compact_mode_prompt_block(mode, cfg) if opts else article_mode_prompt_block(mode, cfg)
    if mode_block:
        parts.append(mode_block)
    # v1.0.12) 설계도(제목·배치)와 통합 입력창의 수정 지시를 먼저 읽힌다
    plan = ctx.get("plan") or {}
    plan_note = str(ctx.get("planNote") or "").strip()
    plan_title = str(ctx.get("planTitle") or "").strip()
    faq = faq_mode(ctx.get("faq"))
    if plan:
        block = ["[글 설계도 — 이 글은 아래 순서·배치로 쓴다]"]
        detailed = not (opts and not opts.get("plan_detail"))
        for sec in plan.get("structure") or []:
            # v1.0.14) Q&A 칸은 설정이 '넣지 않음'이면 쓰지 않는다
            if faq == "none" and is_faq_section((sec or {}).get("section")):
                continue
            line = "%d) %s — %s" % (sec.get("order") or 0, sec.get("section") or "", sec.get("role") or "")
            if detailed and sec.get("why"):
                line += " (이유: %s)" % sec["why"]
            block.append(line)
        placements = plan.get("placements") or {}
        if placements:
            block.append(
                "- 배치: 표=%s / 리스크=%s / Q&A=%s"
                % (
                    placements.get("table") or "도입 직후",
                    placements.get("risk") or "마무리 전",
                    placements.get("faq") or "맨 마지막",
                )
            )
            if faq == "none":
                block.append("- 단, 이 글은 하단 Q&A를 넣지 않는다(설정: 넣지 않음). 위 Q&A 위치는 쓰지 않는다.")
        for idea in plan.get("story") or []:
            if not detailed:
                break
            block.append("- 차별화 삽입 포인트: %s" % idea)
        if plan.get("note"):
            block.append("- 설계 메모: %s" % plan["note"])
        if faq == "none":
            block.append(
                "- 위 순서를 그대로 따르되, 주제에 맞지 않는 칸은 합쳐도 된다. 표·리스크는 반드시 이 글에 한 번씩 들어간다. Q&A는 넣지 않는다."
            )
        else:
            block.append(
                "- 위 순서를 그대로 따르되, 주제에 맞지 않는 칸은 합쳐도 된다. 표·리스크·Q&A는 반드시 이 글에 한 번씩 들어간다."
            )
        parts.append("\n".join(block))
    if plan_title:
        parts.append(
            "[정한 제목]\n- 이 글의 대표 제목은 '%s' 이다. titles 배열의 첫 번째에 이 제목을 그대로 넣고, "
            "나머지 안은 다른 훅으로 채운다." % plan_title
        )
    if plan_note:
        parts.append(
            "[수정·배치·추가 지시 — 최우선]\n"
            "아래는 글쓴이가 통합 입력창에 직접 적은 지시다. 제목 선택·표/섹션 위치 이동·추가할 스토리·뺄 내용이 섞여 있다.\n"
            "- 이 지시는 다른 어떤 자료보다 먼저 따른다. 구조·배치·제목에서 충돌하면 이 지시가 이긴다.\n"
            "- '제목 2번으로' 같은 말은 바로 위 설계도 제목 중 그 번호를 대표 제목으로 쓰라는 뜻이다.\n"
            "- '표를 중간으로' 같은 말은 위 설계도의 표 위치를 그 자리로 옮기라는 뜻이다.\n"
            "- 추가하라는 경험·내용은 그 자리에 실제 문단으로 녹인다. 적힌 사실만 쓰고 없는 경험을 지어내지 않는다.\n"
            "---\n" + plan_note
        )
    if memo:
        # v1.0.16) '?'·'~인가'로 적은 불확실 숫자에는 경고 표시를 붙여 1차 생성부터 막는다
        marked_memo = mark_uncertain_memo_numbers(memo)
        parts.append(
            "[내 생각 · 꼭 들어갈 내용 — 이 글의 최우선 핵심 논지]\n"
            "아래는 글쓴이가 직접 적은 관점이다. 다른 참고자료보다 먼저 읽고, 모든 문단의 기준으로 삼는다.\n"
            "- 여기 적힌 관점·판단·꼭 넣을 내용은 본문에 실제로 드러나야 한다. 빠지면 실패다.\n"
            "- 분량이 남거나 모자라면 다른 군더더기를 줄이고 이 내용을 더 풀어 쓴다.\n"
            "- 여기 없는 사실·수치를 지어내지 않는다. 문장을 그대로 베끼지 말고 근형님 말투로 녹인다.\n"
            + (
                "- '%s' 표시가 붙은 숫자는 글쓴이가 확실하지 않다고 적은 값이다. [실제 뉴스 팩트] 기사에서 "
                "같은 값이 확인될 때만 쓰고, 확인되지 않으면 그 숫자를 빼고 기사에 있는 숫자로 쓴다.\n" % UNCERTAIN_NUMBER_NOTE
                if marked_memo != memo else ""
            )
            + "---\n" + marked_memo
        )
    if posts:
        # v1.0.29) 원문 2,100자 덤프 → 로컬 해부 요약(수백 자). Groq 입력 토큰을 줄인다.
        block = competitor_prompt_block(posts, keyword, total=ctx.get("total"))
        # v1.0.31) Groq 압축본은 상위 글 요약도 예산만큼만 넣는다
        if block and opts:
            block = shorten_text_cleanly(block, opts.get("competitor_chars")) if opts.get("competitor_chars") else ""
        if block:
            parts.append(block)
    if styles:
        # v1.0.15) 말투 DNA 가 있으면 과거 글 원문은 붙이지 않는다(문장 복붙 방지)
        if not dna:
            if not opts:
                parts.append(style_reference_block(styles))
            elif opts.get("styles"):
                parts.append(
                    style_reference_block(styles, max_rows=opts["styles"], max_chars=opts.get("style_chars"))
                )
    if quotes and not general_mode:
        # v1.0.19) 테마 3단 양식은 비교표 없이 종목 풀이로 바로 들어간다
        parts.append(stock_prompt_block(quotes, table=(mode != ARTICLE_MODE_THEME), compact=bool(opts)))
    if links:
        block = ["[내부 링크 후보 — 이 URL 만 사용]"]
        for l in links[:6]:
            block.append("- %s : %s" % (l.get("title") or "", l.get("url") or ""))
        parts.append("\n".join(block))
    news = ctx.get("news") or []
    if news:
        block = [
            "[최신 뉴스 팩트 — 오늘 기준. 여기 적힌 사실·맥락만 근거로 쓰고, 분량은 컴팩트하게]",
        ]
        news_rows = news[: (opts.get("news_count") or 5)] if opts else news[:5]
        desc_limit = int(opts.get("news_desc") or 160) if opts else 160
        for index, item in enumerate(news_rows, 1):
            if not isinstance(item, dict):
                continue
            head = str(item.get("title") or "").strip()
            when = str(item.get("pub_text") or "").strip()
            press = str(item.get("press") or "").strip()
            tail = " ".join(x for x in (when, press) if x)
            block.append("%d) %s%s" % (index, head, ("  (" + tail + ")") if tail else ""))
            summary = str(item.get("description") or "").strip()
            if summary:
                block.append("   - %s" % _short(summary, desc_limit))
        block.append(
            "- 기사에 없는 숫자·발언·사건은 만들지 않는다. 뉴스끼리 엇갈리면 양쪽 다 적거나 뺀다."
        )
        parts.append("\n".join(block))
    parts.append("[오늘 날짜]\n" + now_kst().strftime("%Y년 %m월 %d일"))
    if memo:
        parts.append(
            "[출력 전 점검]\n- [내 생각 · 꼭 들어갈 내용]의 논지가 본문 문단에 실제로 들어갔는지 확인한 뒤 출력한다.\n"
            "- 글 설계도의 순서·배치와 [수정·배치·추가 지시]가 본문에 반영됐는지도 확인한다."
            if (plan or plan_note)
            else "[출력 전 점검]\n- [내 생각 · 꼭 들어갈 내용]의 논지가 본문 문단에 실제로 들어갔는지 확인한 뒤 출력한다."
        )
    elif plan or plan_note:
        parts.append(
            "[출력 전 점검]\n- 글 설계도의 순서·배치와 [수정·배치·추가 지시]가 본문에 반영됐는지 확인한 뒤 출력한다."
        )
    # v1.0.13) 표로 뭉뚱그리지 않고 종목별 개별 풀이를 썼는지 마지막에 한 번 더 점검시킨다
    # v1.0.14) 몇 개 중 몇 개를 썼는지 숫자로 되짚게 한다 — 20종목 중 6개만 쓰는 누락 방지
    stock_names = stock_name_list(quotes)
    if len(stock_names) >= 2 and not general_mode:
        if opts:
            # v1.0.31) 압축본은 종목 누락 점검을 한 줄로 줄인다(이름은 [전 종목 필수] 블록에 있다)
            parts.append(
                "[출력 전 점검 — 종목]\n- 넘겨받은 종목 %d개를 빠짐없이 하나씩 썼는지 확인한다. 빠지면 지어내지 말고 그 종목 문단을 채운 뒤 출력한다."
                % len(stock_names)
            )
        elif mode == ARTICLE_MODE_THEME:
            parts.append(
                "[출력 전 점검 — 종목별 개별 풀이]\n"
                "- 이 글에 넘긴 종목은 총 %d개다: %s\n"
                "- 도입 뒤 비교표 없이 바로 `1. 종목명(코드)`, `2.` … 번호 소제목으로 %d개 전부가 하나씩 풀렸는지 확인한다.\n"
                "- 표를 넣었거나, 본문 풀이가 없는 종목이 하나라도 있으면 그 종목 문단을 채워 넣고 표는 지운 뒤 출력한다. 5~6개만 쓰고 끝내면 실패다."
                % (len(stock_names), ", ".join(stock_names), len(stock_names))
            )
        else:
            parts.append(
                "[출력 전 점검 — 종목별 개별 풀이]\n"
                "- 이 글에 넘긴 종목은 총 %d개다: %s\n"
                "- 표에 %d개 전부가 행으로 들어갔는지, 표 아래 본문에서 %d개 전부가 하나씩 소제목으로 떼어졌는지 확인한다.\n"
                "- 표에만 있고 본문 풀이가 없는 종목이 하나라도 있으면 그 종목 문단을 채워 넣은 뒤 출력한다.\n"
                "- 빠진 종목이 있으면 출력을 마치기 전에 반드시 채워 넣는다. 5~6개만 쓰고 끝내면 실패다."
                % (len(stock_names), ", ".join(stock_names), len(stock_names), len(stock_names))
            )
    # v1.0.15) 반복 글리세·샘플 문장 복사·기사에 없는 수치를 출력 전에 스스로 지우게 한다
    if opts:
        review = [
            "[출력 전 점검 — 문장·수치]",
            "- 첫 3줄이 인사말·예고·반전 없이 확인된 사실로 시작하는지, 금지 문형·교과서 어미가 없는지 본다.",
            "- 제목이 25자 안팎이고 메인 키워드가 첫 20자 안에 있는지, 없는 숫자를 만들지 않았는지 확인한다.",
        ]
    else:
        review = [
            "[출력 전 점검 — 문장·수치]",
            # v1.0.28) 모드별 제목 규칙·독자 궁금증 3단 구조를 마지막에 한 번 더 되짚는다
            "- 제목을 다시 본다: 25자 안팎(최대 30자), 메인 키워드가 첫 20자 안. 일반 글은 사실형, 테마주 글은 숫자·반전·손실 회피 훅. 본문 근거 없는 과장은 지운다.",
            "- 본문이 ① 왜 중요한가+핵심 답 → ② 구체 근거·종목·사례 → ③ 실전 판단 기준 순서로 이어지는지, 앞 절 내용을 다른 말로 반복하는 소제목이 없는지 확인한다.",
            "- '실측해서 공개하겠습니다'·'모두 공개하겠습니다'·'오늘 전부 공개하겠습니다'·'끝까지 읽어보시면' 같은 예고 문장이 하나라도 있으면 지우고 사실 문장으로 바꿉니다.",
            "- '하지만 많은 투자자가 ~ 손실을 봅니다'·'단순 뉴스만 보고 놓치는 ~' 같은 개론·반전 문단도 넣지 않는다.",
        ]
    if styles:
        review.append(
            "- [문체 참고 전용] 글의 문장을 1구절이라도 그대로 옮겼다면 이번 주제의 말로 새로 쓴다. 과거 글과 같은 소제목·같은 예시가 보이면 실패다."
        )
    if dna:
        review.append(
            "- [내 말투 DNA] 규칙을 모든 문장에 적용했는지 확인한다. '~할 수 있습니다'·'~것입니다'·'~살펴보겠습니다'·'~하는 것이 중요합니다' 가 하나라도 남아 있으면 ~거든요/~더라고요/~죠/~봅니다/~네요로 바꾼다."
        )
    if issue_block:
        review.append(
            "- [실제 뉴스 팩트] 기사에 없는 숫자·기업명은 넣지 않는다. 사용자가 '?'로 적은 숫자는 기사에 있을 때만 쓴다."
        )
    if mode == ARTICLE_MODE_THEME:
        review.append(
            "- [🔥 테마 모드] 도입(오늘 최신 뉴스 + 과거 흐름) → 비교표 없이 바로 전 종목 번호 소제목(`1.` `2.` …) → "
            "마무리·고정 엔딩 → 면책 → 맨 하단 📌 3대 칼럼 박스 순서인지 확인한다. 마크다운 표가 있으면 지운다."
        )
    elif mode == ARTICLE_MODE_GENERAL:
        review.append(
            "- [📝 일반 모드] 밸류체인 표·종목별 개별 풀이·번호 소제목을 넣지 않았는지, "
            "`>` 인용구 소제목 3~5개와 차트/자료 자리 1~2곳으로 서술형 칼럼이 됐는지 확인한다."
        )
    parts.append("\n".join(review))
    # v1.0.14) 하단 Q&A는 필요할 때만 — 기본은 넣지 않음
    parts.append(faq_prompt_block(faq))
    if opts:
        parts.append(GROQ_COMPACT_LENGTH_HINT)
        parts.append(GROQ_COMPACT_OUTPUT_SPEC)
    else:
        parts.append(output_spec_for_mode(mode))
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# 4-B) 글 설계도(제목·구조) 추천 + 수정·배치·추가 지시 (v1.0.12)
# ---------------------------------------------------------------------------


BLUEPRINT_SPEC = """[출력 형식]
아래 키를 가진 JSON 객체 하나만 출력한다. 코드블록 없이 순수 JSON 만.
{
  "titles": [
    {"hook": "착각/반전", "title": "제목안1"},
    {"hook": "숫자/사례", "title": "제목안2"},
    {"hook": "실전 시선·롱테일", "title": "제목안3"}
  ],
  "structure": [
    {"order": 1, "section": "도입 스토리", "role": "이 칸에서 할 일", "why": "이 주제라서 여기에 두는 이유"}
  ],
  "placements": {"table": "2번", "risk": "5번", "faq": "마지막"},
  "story": ["3번 섹션 — 어떤 경험을 넣으면 차별화되는지"],
  "note": "이 글의 배치를 이렇게 잡은 이유 한 줄"
}
- titles 는 정확히 3개. hook 은 "착각/반전"·"숫자/사례"·"실전 시선·롱테일" 세 가지를 하나씩 쓴다.
- title 은 전부 '[메인 이슈/검색 키워드], [1년 내내 검색되는 세부키워드·질문]' 조합, **25자 안팎(최대 30자)**. 메인 키워드를 제목 첫 20자 안에 둔다.
- 테마·관련주 글은 메인 키워드 뒤에 구체적 숫자·통념 반전·손실 회피 훅을 붙인다. 본문이 뒷받침하지 않는 과장으로 낚시하지 않는다.
- structure 는 5~8칸. 표(table)·리스크(risk)는 반드시 넣고, FAQ(faq) 칸은 [하단 Q&A] 설정이 있을 때만 넣는다(기본은 넣지 않음).
  표·리스크를 어디에 둘지는 주제 성격에 맞춰 매번 다르게 정한다.
  (정책·제도 이슈면 표를 앞에, 종목·테마면 이야기로 시작해 표를 중간에, 기준 정리 글이면 표를 기준 설명 뒤에)
- [중요] 종목·테마 글(종목 자료가 주어진 글)은 표 바로 뒤에 반드시 `종목별 개별 풀이` 칸을 넣는다.
  표는 요약 지도일 뿐이고 표로 종목 설명을 끝내면 안 된다. 전달된 종목을 하나씩 떼어내어 사업·시총/거래대금·차트·모멘텀을
  개별 분석하는 칸이다. 종목이 많아도 이 칸은 하나만 두되, role 에 ‘전달된 N종목 전부’를 적는다.
- story 는 2~3개. 근형님이 직접 채울 '전업투자자 실전 경험'을 어디에 넣으면 다른 블로그와 달라지는지만 제안한다.
  경험 내용을 지어내지 않는다. "무엇을 넣으면 되는지"만 쓴다.
- 모든 문장은 한국어, 각 항목 40자 안팎으로 짧게."""

# v1.0.19) 🔥 테마 모드 — 구조는 앱이 고정하므로 제목·스토리 자리·메모만 받는다
THEME_BLUEPRINT_SPEC = """[출력 형식]
아래 키를 가진 JSON 객체 하나만 출력한다. 코드블록 없이 순수 JSON 만.
{
  "titles": [
    {"hook": "착각/반전", "title": "제목안1"},
    {"hook": "숫자/사례", "title": "제목안2"},
    {"hook": "실전 시선·롱테일", "title": "제목안3"}
  ],
  "story": ["3번 섹션(전 종목 개별 풀이) — 어떤 경험을 넣으면 차별화되는지"],
  "note": "이 주제에서 강조할 한 줄"
}
- titles 는 정확히 3개. hook 은 "착각/반전"·"숫자/사례"·"실전 시선·롱테일" 세 가지를 하나씩 쓴다.
- title 은 전부 '[메인 이슈/검색 키워드], [1년 내내 검색되는 세부키워드·질문]' 조합, **25자 안팎(최대 30자)**. 메인 키워드를 제목 첫 20자 안에 둔다.
- 테마·관련주 글은 메인 키워드 뒤에 구체적 숫자·통념 반전·손실 회피 훅을 붙인다. 본문이 뒷받침하지 않는 과장으로 낚시하지 않는다.
- story 는 2~3개. 근형님이 직접 채울 '전업투자자 실전 경험'을 어디에 넣으면 다른 블로그와 달라지는지만 제안한다.
- structure 는 보내지 않는다. 글 구조는 앱이 3단(도입: 오늘 뉴스 핵심 3~4줄 → 비교표 없이 전 종목 번호 소제목 → 마무리·고정 엔딩 → 맨 하단 3대 칼럼 박스)으로 정한다."""

# v1.0.19) 📝 일반 모드 — 표·종목 강제 없이 서술형 칼럼 구조
GENERAL_BLUEPRINT_SPEC = """[출력 형식]
아래 키를 가진 JSON 객체 하나만 출력한다. 코드블록 없이 순수 JSON 만.
{
  "titles": [
    {"hook": "착각/반전", "title": "제목안1"},
    {"hook": "숫자/사례", "title": "제목안2"},
    {"hook": "실전 시선·롱테일", "title": "제목안3"}
  ],
  "structure": [
    {"order": 1, "section": "도입부", "role": "이 칸에서 할 일", "why": "이 주제라서 여기에 두는 이유"}
  ],
  "placements": {"risk": "5번", "faq": "마지막"},
  "story": ["3번 섹션 — 어떤 경험을 넣으면 차별화되는지"],
  "note": "이 칼럼의 논지를 한 줄로"
}
- titles 는 정확히 3개. hook 은 "착각/반전"·"숫자/사례"·"실전 시선·롱테일" 세 가지를 하나씩 쓴다.
- title 은 담백한 사실형으로 25자 안팎(최대 30자), 메인 키워드를 첫 20자 안에 둔다. 선정적 표현 없이 기준·비교·전망으로 끝낸다.
- structure 는 4~7칸. `도입부 → 문제·맥락 → 기준·해석 → 숫자 예시 → 리스크·반대 시각 → (필요시 전업투자자 기준) → 마무리·고정 엔딩` 중 주제에 맞게 고른다.
- **밸류체인 표·종목별 개별 풀이 칸을 넣지 않는다.** 표는 주제상 꼭 필요할 때만 3행 이내 1개.
- 모든 문장은 한국어, 각 항목 40자 안팎으로 짧게."""


def _plan_text(value, limit=200):
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def blueprint_stock_names(quotes, limit=None):
    """전달된 종목 이름 목록 — 설계도 프롬프트에는 전 종목을 넘긴다(v1.0.14)."""
    names = []
    for quote in quotes or []:
        if not isinstance(quote, dict):
            continue
        name = str(quote.get("name") or quote.get("query") or "").strip()
        if name and name not in names:
            names.append(name)
    return names[:limit] if limit else names


# v1.0.19) 🔥 테마·관련주 글 — 3단 고정 양식 (비교표 없음)
def theme_fixed_structure(quotes=None, faq="none"):
    names = blueprint_stock_names(quotes)
    count = len(names)
    if count:
        breakdown_role = (
            "표 없이 바로 — 전달된 %d종목 전부를 `1. 종목명(코드) — 한 줄 설명` `2.` … 번호 소제목으로 떼어내어 "
            "종목마다 [차트 위치] → 시가총액·거래대금 한 줄 → 사업 2~3줄+실전 코멘트 → [재무제표 위치] → 재무 한 줄 평 순서로 쓴다" % count
        )
    else:
        breakdown_role = (
            "표 없이 바로 — 관련 기업·ETF를 `1. 종목명(코드) — 한 줄 설명` `2.` … 번호 소제목으로 하나씩 떼어내어 "
            "종목마다 [차트 위치] → 시가총액·거래대금 한 줄 → 사업 2~3줄+실전 코멘트 → [재무제표 위치] → 재무 한 줄 평 순서로 쓴다"
        )
    structure = [
        {
            "order": 1,
            "section": "도입부",
            "role": "인사말·예고·반전 없이 [실제 뉴스 팩트]의 오늘 소식 3~4줄로 바로 시작(무슨 일 → 왜 이 테마 → 무엇을 볼지)",
            "why": "뉴스 핵심으로 바로 들어가야 읽히고, 왜 지금인지가 잡힌다",
        },
        {"order": 2, "section": STOCK_BREAKDOWN_SECTION, "role": breakdown_role, "why": STOCK_BREAKDOWN_WHY},
        {
            "order": 3,
            "section": "마무리·고정 엔딩·3대 칼럼 박스",
            "role": "리스크·전업투자자 기준 정리 → 고정 엔딩 → 면책 → 맨 하단 📌 3대 칼럼 박스",
            "why": "깔끔하게 끝내고 모든 테마 글에서 내 기준 칼럼으로 독자를 보낸다",
        },
    ]
    return apply_faq_option(structure, faq)


# v1.0.19) 📝 일반 경제·투자 글 — 표·종목 강제 없음
def general_fixed_structure(faq="none"):
    structure = [
        {
            "order": 1,
            "section": "도입부",
            "role": "확인된 기사 사실 3줄 훅 — 인사말·예고 없이",
            "why": "예고·반전 없이 사실로 바로 들어가야 읽힌다",
        },
        {
            "order": 2,
            "section": "문제·맥락",
            "role": "왜 지금 이 이야기인지 배경과 숫자로 짚기",
            "why": "시의성은 앞에서만",
        },
        {
            "order": 3,
            "section": "기준·해석",
            "role": "내 기준으로 풀어 쓰는 서술형 본론 (글의 70%)",
            "why": "1년 내내 검색되는 부분",
        },
        {
            "order": 4,
            "section": "숫자 예시",
            "role": "실제 금액으로 계산한 예시 1개",
            "why": "추상적 설명을 실전 감각으로 바꾼다",
        },
        {
            "order": 5,
            "section": "리스크·반대 시각",
            "role": "이런 경우엔 얘기가 달라집니다 — 조건 2~3가지",
            "why": "확인할 조건 제시",
        },
        {
            "order": 6,
            "section": "전업투자자 기준 공개",
            "role": "내가 보는 기준을 한 문단으로",
            "why": "전업투자자 시선이 드러나는 자리",
        },
        {
            "order": 7,
            "section": "마무리·고정 엔딩",
            "role": "리스크 한 줄 → 고정 엔딩 → 면책",
            "why": "매번 같은 마무리로 브랜딩",
        },
    ]
    return apply_faq_option(structure, faq)


# v1.0.13) 테마·종목 글은 표 아래에서 종목을 하나씩 떼어 개별 풀이한다.
STOCK_BREAKDOWN_SECTION = "종목별 개별 풀이"
STOCK_BREAKDOWN_ROLE = (
    "표로 끝내지 않고 전달된 종목을 하나씩 떼어내어 사업·시총/거래대금·차트·모멘텀을 개별 분석"
)
STOCK_BREAKDOWN_WHY = "표만 보고 끝나는 얕은 글을 막고 검색 체류시간을 늘린다"


def has_stock_breakdown_section(structure):
    """설계도에 종목별 개별 풀이 칸이 있는지."""
    for sec in structure or []:
        name = str((sec or {}).get("section") or "")
        if "개별 풀이" in name or ("종목" in name and "풀이" in name):
            return True
    return False


def ensure_stock_breakdown_section(structure, quotes):
    """v1.0.13) 종목이 2개 이상인 글은 설계도에 ‘종목별 개별 풀이’ 칸을 반드시 넣는다.

    Gemini 설계도가 표만 넣고 개별 풀이 칸을 빼면 표로 뭉뚱그린 원고가 나온다.
    표가 있으면 바로 뒤에, 없으면 도입 다음에 되살리고 순서 번호를 다시 매긴다.
    """
    sections = list(structure or [])
    stock_count = len([q for q in (quotes or []) if isinstance(q, dict)])
    if stock_count < 2 or has_stock_breakdown_section(sections):
        return sections
    card = {
        "section": STOCK_BREAKDOWN_SECTION,
        "role": STOCK_BREAKDOWN_ROLE,
        "why": STOCK_BREAKDOWN_WHY,
    }
    table_at = next(
        (i for i, sec in enumerate(sections) if "표" in str((sec or {}).get("section") or "")), None
    )
    if table_at is not None:
        insert_at = table_at + 1
    elif len(sections) > 1:
        insert_at = 1
    else:
        insert_at = len(sections)
    sections.insert(insert_at, card)
    for index, sec in enumerate(sections, 1):
        if isinstance(sec, dict):
            sec["order"] = index
    return sections


def default_blueprint(keyword="", quotes=None, fill_titles=True, faq="none", mode=None):
    """설계도를 못 만들 때(키 없음·응답 깨짐)에도 화면이 비지 않도록 쓰는 기본 구조.

    v1.0.14) 하단 Q&A 칸은 faq 설정이 있을 때만 넣는다(기본 넣지 않음).
    v1.0.19) mode=theme → 고정 7단계(표·전 종목·3대 박스), mode=general → 표·종목 없는 칼럼 구조.
    mode 를 안 넘기면 v1.0.18 방식 그대로다(예전 API·테스트 호환).
    """
    keyword = str(keyword or "").strip()
    names = blueprint_stock_names(quotes)
    is_stock = bool(names)
    mode_key = article_mode(mode)
    if mode_key in (ARTICLE_MODE_THEME, ARTICLE_MODE_GENERAL):
        titles = []
        if fill_titles:
            if mode_key == ARTICLE_MODE_THEME:
                titles = [
                    {"hook": "착각/반전", "title": "%s 급등, 지금 따라 사면 순서를 놓칩니다" % keyword},
                    {"hook": "숫자/사례", "title": "%s, 1,000만 원 넣으면 수익은 얼마일까" % keyword},
                    {"hook": "실전 시선·롱테일", "title": "%s 대장주와 부품주 가르는 기준 3가지" % keyword},
                ]
            else:
                titles = [
                    {"hook": "착각/반전", "title": "%s, 발표만 됐지 아직 적용은 아닙니다" % keyword},
                    {"hook": "숫자/사례", "title": "%s, 3,000만 원이면 세금은 얼마일까" % keyword},
                    {"hook": "실전 시선·롱테일", "title": "%s 뜻과 계산법, 1년 뒤에도 쓰는 기준" % keyword},
                ]
        if mode_key == ARTICLE_MODE_GENERAL:
            return {
                "keyword": keyword,
                "mode": mode_key,
                "titles": titles,
                "structure": general_fixed_structure(faq),
                "placements": {"table": "", "risk": "5번", "faq": "마지막"},
                "story": [
                    "3번 섹션(기준·해석) — 제도가 바뀔 때 시장이 어떻게 반응했는지 직접 본 기억을 넣으면 좋습니다",
                    "5번 섹션 — 예전에 같은 이슈로 한 번 놓친 경험을 짧게 넣으면 리스크 설명이 살아납니다",
                ],
                "note": "일반 경제·투자 글이라 표·종목 강제 없이 서술형 칼럼으로 짜니다.",
                "fallback": False,
                "warning": "",
            }
        return {
            "keyword": keyword,
            "mode": mode_key,
            "titles": titles,
            "structure": theme_fixed_structure(quotes, faq),
            "placements": {"table": "표 없음", "risk": "3번", "faq": "마지막"},
            "story": [
                "2번 섹션(전 종목 개별 풀이) — 대장주 칸에 어제 장 마감 후 호가창을 보면서 느낀 점을 넣으면 다른 테마 정리 글과 달라집니다",
                "3번 섹션 — 예전에 비슷한 테마에서 눌림목을 탔던 경험을 한 문단 넣으면 마무리가 살아납니다",
            ],
            "note": "테마·관련주 글 3단 양식 — 최신·과거 뉴스 도입 → 비교표 없이 전 종목 번호 소제목 → 마무리·고정 엔딩 → 맨 하단 3대 칼럼 박스.",
            "pinned_links": clean_pinned_links(DEFAULT_PINNED_LINKS),
            "fallback": False,
            "warning": "",
        }
    titles = []
    if fill_titles:
        if is_stock:
            titles = [
                {"hook": "착각/반전", "title": "%s 급등, 지금 따라 사면 순서를 놓칩니다" % keyword},
                {"hook": "숫자/사례", "title": "%s, 1,000만 원 넣으면 수익은 얼마일까" % keyword},
                {"hook": "실전 시선·롱테일", "title": "%s 대장주와 부품주 가르는 기준 3가지" % keyword},
            ]
        else:
            titles = [
                {"hook": "착각/반전", "title": "%s, 발표만 됐지 아직 적용은 아닙니다" % keyword},
                {"hook": "숫자/사례", "title": "%s, 3,000만 원이면 세금은 얼마일까" % keyword},
                {"hook": "실전 시선·롱테일", "title": "%s 뜻과 계산법, 1년 뒤에도 쓰는 기준" % keyword},
            ]
    if is_stock:
        structure = [
            {"order": 1, "section": "도입 스토리", "role": "확인된 기사 사실로 시작해 이 글의 결론을 첫 3줄에 보여준다", "why": "테마 글은 숫자보다 상황 이야기로 잡아야 체류가 길다"},
            {"order": 2, "section": "밸류체인 표", "role": "종목 / 포지션·사업 위치 / 최근 실적·수치 / 확인할 핵심 변수", "why": "같은 테마여도 돈 버는 길이 다르다는 걸 3초에 보여준다"},
            {"order": 3, "section": STOCK_BREAKDOWN_SECTION, "role": STOCK_BREAKDOWN_ROLE, "why": STOCK_BREAKDOWN_WHY},
            {"order": 4, "section": "숫자 예시", "role": "1,000만 원·3,000만 원 기준으로 손익을 계산해 보여준다", "why": "추상적 설명을 실전 감각으로 바꾼다"},
            {"order": 5, "section": "리스크 변수", "role": "이런 경우엔 얘기가 달라집니다 — 전제가 깨지는 조건 2~3가지", "why": "확인할 조건을 주면 신뢰도와 체류시간이 올라간다"},
            {"order": 6, "section": "기준 공개", "role": "내가 보는 차트·수급 기준과 내부 링크", "why": "전업투자자 시선이 드러나는 자리"},
            {"order": 7, "section": "마무리·고정 엔딩", "role": "리스크 한 줄 → 고정 엔딩 → 면책", "why": "매번 같은 마무리로 브랜딩"},
            {"order": 8, "section": "자주 묻는 질문", "role": "Q. / A. 2~3개", "why": "AI 브리핑 인용과 롱테일 유입"},
        ]
        story = [
            "3번 섹션(종목별 개별 풀이) — 대장주 칸에 어제 장 마감 후 호가창을 보면서 느낀 점을 넣으면 다른 테마 정리 글과 달라집니다",
            "5번 섹션 — 예전에 비슷한 테마에서 눌림목을 탔던 경험을 한 문단 넣으면 리스크 설명이 살아납니다",
        ]
        note = "테마·종목 글이라 표를 맨 앞이 아니라 도입 스토리 뒤에 둡니다."
    else:
        structure = [
            {"order": 1, "section": "도입 스토리", "role": "오늘 기사에서 확인된 사실로 시작해 결론을 첫 3줄에 보여준다", "why": "예고·반전 없이 사실로 바로 들어가야 읽힌다"},
            {"order": 2, "section": "현행 vs 변경안 표", "role": "구분 / 현행 / 변경안(추진) 3칸", "why": "정책·세제 글은 표가 결론을 가장 빨리 전한다"},
            {"order": 3, "section": "이슈 30%", "role": "오늘 무엇이 바뀌었는지 짧게", "why": "시의성은 앞에서만"},
            {"order": 4, "section": "기준·계산법 70%", "role": "적용 시점·공제·신고 의무·계산법", "why": "1년 내내 검색되는 부분"},
            {"order": 5, "section": "숫자 예시", "role": "3,000만 원 기준으로 세금이 얼마인지 계산", "why": "제도 글을 실전 감각으로"},
            {"order": 6, "section": "리스크 변수", "role": "이런 경우엔 얘기가 달라집니다 — 시행령·적용 시점 변화", "why": "확인할 조건 제시"},
            {"order": 7, "section": "마무리·고정 엔딩", "role": "리스크 한 줄 → 고정 엔딩 → 면책", "why": "매번 같은 마무리로 브랜딩"},
            {"order": 8, "section": "자주 묻는 질문", "role": "Q. / A. 2~3개", "why": "AI 브리핑 인용과 롱테일 유입"},
        ]
        story = [
            "4번 섹션 — 제도가 바뀔 때마다 시장이 어떻게 반응했는지 직접 본 기억을 넣으면 좋습니다",
            "6번 섹션 — 예전에 같은 이슈로 한 번 놓친 경험을 짧게 넣으면 리스크 설명이 살아납니다",
        ]
        note = "정책·제도 글이라 현행/변경안 표를 도입 바로 뒤에 둡니다."
    structure = apply_faq_option(structure, faq)
    return {
        "keyword": keyword,
        "titles": titles,
        "structure": structure,
        "placements": {"table": "2번", "risk": "6번", "faq": "마지막"},
        "story": story,
        "note": note,
        "fallback": False,
        "warning": "",
    }


def _plan_titles(raw, fill=True, keyword="", quotes=None):
    out = []
    seen = set()
    for item in raw or []:
        hook, title = "", ""
        if isinstance(item, dict):
            hook = _plan_text(item.get("hook") or item.get("type") or "", 24)
            title = _plan_text(
                item.get("title") or item.get("text") or item.get("name") or "", 90
            )
        elif isinstance(item, str):
            title = _plan_text(item, 90)
        if not title:
            continue
        key = re.sub(r"\s+", "", title)
        if key in seen:
            continue
        seen.add(key)
        out.append({"hook": hook or "제목", "title": title})
        if len(out) >= 3:
            break
    if fill and len(out) < 3:
        for extra in default_blueprint(keyword, quotes).get("titles") or []:
            if len(out) >= 3:
                break
            if re.sub(r"\s+", "", extra["title"]) in seen:
                continue
            seen.add(re.sub(r"\s+", "", extra["title"]))
            out.append(extra)
    return out


def _plan_structure(raw, base):
    out = []
    for index, item in enumerate(raw or [], 1):
        if isinstance(item, dict):
            section = _plan_text(item.get("section") or item.get("title") or item.get("name") or "", 40)
            role = _plan_text(item.get("role") or item.get("desc") or item.get("detail") or "", 160)
            why = _plan_text(item.get("why") or item.get("reason") or "", 160)
        else:
            section = _plan_text(item, 40)
            role, why = "", ""
        if not section:
            continue
        out.append({"order": index, "section": section, "role": role, "why": why})
    return out or base.get("structure") or []


def _strip_theme_sections(structure):
    """📝 일반 모드 — 모델이 넣은 밸류체인 표·종목 개별 풀이 칸을 뺀다."""
    out = []
    for sec in structure or []:
        name = str((sec or {}).get("section") or "")
        if any(word in name for word in ("밸류체인", "개별 풀이", "종목별")):
            continue
        out.append(dict(sec))
    for index, sec in enumerate(out, 1):
        sec["order"] = index
    return out


def _ensure_named_section(structure, needle, card):
    """칼럼 구조에 꼭 있어야 하는 칸(리스크·마무리)이 없으면 마지막에 붙인다."""
    sections = [dict(sec) for sec in (structure or [])]
    if any(needle in str(sec.get("section") or "") for sec in sections):
        return sections
    sections.append(dict(card))
    for index, sec in enumerate(sections, 1):
        sec["order"] = index
    return sections


def normalize_blueprint(payload, keyword="", quotes=None, fill=True, faq="none", mode=None):
    """Gemini 응답·사용자 재전송 어느 쪽이 와도 화면·프롬프트가 쓰는 모양으로 맞춘다."""
    mode_key = article_mode(mode)
    base = default_blueprint(keyword, quotes, fill_titles=fill, faq=faq, mode=mode_key or None)
    data = payload if isinstance(payload, dict) else {}
    titles = _plan_titles(data.get("titles"), fill=fill, keyword=keyword, quotes=quotes)
    structure = _plan_structure(data.get("structure"), base)
    if mode_key == ARTICLE_MODE_GENERAL:
        # v1.0.19) 표·종목 개별 풀이 강제 없음 — 모델이 넣은 테마 칸은 빼고 칼럼 구조를 보장한다
        structure = _strip_theme_sections(structure)
        if len(structure) < 3:
            structure = list(base.get("structure") or [])
        structure = _ensure_named_section(
            structure,
            "리스크",
            {"section": "리스크·반대 시각", "role": "전제가 깨지는 조건 2~3가지", "why": "확인할 조건 제시"},
        )
        structure = _ensure_named_section(
            structure,
            "마무리",
            {"section": "마무리·고정 엔딩", "role": "리스크 한 줄 → 고정 엔딩 → 면책", "why": "매번 같은 마무리"},
        )
    elif mode_key == ARTICLE_MODE_THEME:
        # v1.0.19) 테마 글은 3단 양식 고정 — 제목·스토리·메모만 모델 것을 쓰고 구조는 고정
        structure = theme_fixed_structure(quotes, faq)
    else:
        # v1.0.13) 종목이 2개 이상인데 설계도에 개별 풀이 칸이 없으면 표 뒤에 되살린다
        structure = ensure_stock_breakdown_section(structure, quotes)
    # v1.0.14) 하단 Q&A 칸은 설정(넣지 않음/필요시/꼭)에 맞춰 넣거나 뺀다
    structure = apply_faq_option(structure, faq)
    story_raw = data.get("story") or data.get("stories") or []
    story = []
    for item in story_raw if isinstance(story_raw, list) else [story_raw]:
        if isinstance(item, dict):
            where = _plan_text(item.get("where") or item.get("section") or "", 30)
            idea = _plan_text(item.get("idea") or item.get("text") or item.get("desc") or "", 160)
            text = ("%s — %s" % (where, idea)) if where else idea
        else:
            text = _plan_text(item, 200)
        if text and text not in story:
            story.append(text)
    placements = data.get("placements")
    if not isinstance(placements, dict) or not placements:
        placements = base.get("placements") or {}
    return {
        "keyword": keyword or str(data.get("keyword") or "").strip(),
        "mode": mode_key,
        "titles": titles,
        "structure": structure,
        "placements": {str(k): _plan_text(v, 24) for k, v in placements.items()},
        "story": story[:3] or base.get("story") or [],
        "note": _plan_text(data.get("note") or base.get("note") or "", 200),
        "fallback": bool(data.get("fallback")),
        "warning": str(data.get("warning") or ""),
    }


def parse_blueprint(text):
    """설계도 JSON — 깨져도 살릴 수 있는 만큼만 살린다."""
    raw = _strip_json_fence(str(text or ""))
    # 모델이 흔히 붙이는 마지막 쉼표({"a": 1,}) 를 먼저 지운다
    no_trailing = re.sub(r",(\s*[}\]])", r"\1", raw)
    for candidate in (raw, no_trailing, _repair_json_text(raw), _repair_json_text(no_trailing)):
        if not candidate:
            continue
        try:
            loaded = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(loaded, dict):
            return loaded
    return {}


def blueprint_prompt_block(ctx):
    """설계도 요청 프롬프트에 들어가는 자료 블록 (네트워크는 쓰지 않는다)."""
    keyword = str(ctx.get("keyword") or "").strip()
    subs = ctx.get("subKeywords") or []
    if isinstance(subs, str):
        subs = [s.strip() for s in re.split(r"[,\n]+", subs) if s.strip()]
    lines = ["[주제]\n- 메인 키워드: %s%s" % (keyword or "(없음)", ("\n- 세부 키워드: " + ", ".join(subs)) if subs else "")]
    names = blueprint_stock_names(ctx.get("quotes"))
    if names:
        lines.append("[종목·테마 자료]\n- %s" % ", ".join(names))
    news = [n for n in (ctx.get("news") or []) if isinstance(n, dict)]
    if news:
        block = ["[오늘 뉴스 — 시의성 재료]"]
        for i, item in enumerate(news[:4], 1):
            block.append("%d) %s" % (i, _plan_text(item.get("title"), 120)))
        lines.append("\n".join(block))
    posts = [p for p in (ctx.get("posts") or []) if isinstance(p, dict)]
    if posts:
        block = ["[이미 1~3위에 있는 글 제목 — 같은 제목은 쓰지 않는다]"]
        for i, post in enumerate(posts[:3], 1):
            block.append("%d) %s" % (i, _plan_text(post.get("title"), 120)))
        lines.append("\n".join(block))
    memo = _plan_text(ctx.get("memo"), 600)
    if memo:
        lines.append("[근형님이 넣고 싶은 내용]\n- %s" % memo)
    return "\n\n".join(lines)


def build_blueprint_prompt(ctx, cfg=None):
    cfg = cfg or get_config()
    mode = article_mode(ctx.get("mode"))
    general_mode = mode == ARTICLE_MODE_GENERAL
    parts = [
        "너는 네이버 블로그 상위노출을 설계하는 편집자다. 전업투자자 '송근형'의 블로그 글 한 편의 "
        "'제목·구조 설계도'만 만든다. 본문은 쓰지 않는다.",
        "목표: 1~3위 블로그의 공식(첫 3줄 후킹·비교표·숫자 예시·리스크 변수·Q&A)을 쓰되, "
        "매 글 똑같은 배치를 복제하지 않고 주제 성격에 맞춰 배치를 바꾸고, "
        "근형님만의 실전 경험이 들어갈 자리를 미리 잡아 둔다.",
    ]
    if general_mode:
        parts.append(
            "이 글은 📝 **일반 경제·투자 글(서술형 칼럼)** 이다. 밸류체인 표·종목별 개별 풀이 칸을 "
            "**넣지 않는다.** 표는 주제상 꼭 필요할 때만 3행 이내 1개, 아니면 0개다. "
            "`도입부 → 문제·맥락 → 기준·해석 → 숫자 예시 → 리스크·반대 시각 → (필요시 전업투자자 기준) → 마무리·고정 엔딩` "
            "순서로 4~7칸을 짜고, 종목 나열 대신 기준·해석을 깊게 쓴다."
        )
    elif mode == ARTICLE_MODE_THEME:
        parts.append(
            "이 글은 🔥 **테마·관련주 글(3단 양식)** 이다. 구조는 앱이 아래 3단으로 고정한다: "
            "① 도입(오늘 최신 뉴스 + 이 테마의 과거 흐름) → ② 비교표 없이 바로 전 종목 개별 풀이(번호 소제목 `1.` `2.` …) → "
            "③ 마무리·고정 엔딩·면책 → 맨 하단 3대 칼럼 박스. 비교표·손익 계산 같은 중간 장식 섹션은 넣지 않는다. "
            "너는 `structure` 를 만들지 말고 **제목 3안·스토리 자리·한 줄 메모**만 채운다."
        )
    # v1.0.13) 테마·종목 글은 표 뒤에 ‘종목별 개별 풀이’ 칸을 반드시 넣게 한다(표로 뭉뚱그리는 원고 방지)
    # v1.0.14) 종목이 몇 개든 전 종목 이름을 넘기고, 그 칸이 ‘N종목 전부’를 담당하게 한다
    names = blueprint_stock_names(ctx.get("quotes"))
    if names and not general_mode:
        if mode == ARTICLE_MODE_THEME:
            parts.append(
                "이 글은 종목·테마 글이다 (전달된 종목은 총 %d개: %s). 비교표 없이 도입 직후 바로 `%s` 칸을 두고, "
                "전달된 %d개 종목 전부를 `1. 종목명(코드)`, `2.`, `3.` … 번호 소제목으로 하나씩 풀게 한다."
                % (len(names), ", ".join(names), STOCK_BREAKDOWN_SECTION, len(names))
            )
        else:
            parts.append(
                "이 글은 종목·테마 글이다 (전달된 종목은 총 %d개: %s). 글 구조에 밸류체인/포지션 표를 넣고, "
                "그 표 바로 뒤에 `%s` 칸을 반드시 넣는다. 이 칸은 **전달된 %d개 종목 전부**를 하나씩 개별 분석하는 칸이다"
                "(종목이 12개를 넘으면 각 2~3줄로 짧게). "
                "표는 3초 요약 지도일 뿐이고, 표 아래에서 전달된 종목을 하나씩 떼어내어 사업 위치·시총/거래대금·차트 흐름·모멘텀을 "
                "개별로 풀어 쓰는 칸이다. 표만 넣고 끝나는 설계도는 틀린 설계도다."
                % (
                    len(names),
                    ", ".join(names),
                    STOCK_BREAKDOWN_SECTION,
                    len(names),
                )
            )
    # v1.0.14) 하단 Q&A는 필요할 때만 — 설계도에도 설정을 알려 준다
    if faq_mode(ctx.get("faq")) == "none":
        parts.append(
            "이 글에는 하단 Q&A(자주 묻는 질문) 칸을 **넣지 않는다.** 표·리스크·마무리 칸까지만 설계한다. "
            "Q&A 칸을 넣은 설계도는 틀린 설계도다."
        )
    else:
        parts.append("이 글에는 하단 Q&A(자주 묻는 질문) 칸을 맨 마지막에 넣는다.")
    # v1.0.17) 사용자가 종목을 번호 소제목으로 달라고 했을 때 설계도에도 그렇게 적게 한다
    if not general_mode:
        parts.append(
            "사용자가 `내 생각`에 `>` 소제목 대신 번호 소제목(`1. 종목명`)을 달라고 했으면, "
            "`%s` 칸의 role 에 \"종목마다 1., 2., 3. … 번호를 차례로 올려 소제목으로 쓴다\"를 넣는다. "
            "모든 종목을 `1.` 로 반복하는 설계도는 틀린 설계도다." % STOCK_BREAKDOWN_SECTION
        )
    spec = GENERAL_BLUEPRINT_SPEC if general_mode else (THEME_BLUEPRINT_SPEC if mode == ARTICLE_MODE_THEME else BLUEPRINT_SPEC)
    parts.extend([studio_rules_for_mode(mode), blueprint_prompt_block(ctx), spec])
    issue_news = ctx.get("issueNews") or {}
    if isinstance(issue_news, dict) and issue_news.get("queries"):
        # v1.0.15) '내 생각' 이슈의 실제 기사를 제목·구조 설계 근거로도 쓴다
        parts.insert(2, issue_news_prompt_block(issue_news))
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# 5) 무료 사진 — Unsplash / Pexels
# ---------------------------------------------------------------------------

UNSPLASH_URL = "https://api.unsplash.com/search/photos"


def has_unsplash(cfg):
    return bool(str((cfg.get("unsplash") or {}).get("access_key") or "").strip())


def has_pexels(cfg):
    return bool(str((cfg.get("pexels") or {}).get("api_key") or "").strip())


def search_unsplash(cfg, query, count=3):
    key = str((cfg.get("unsplash") or {}).get("access_key") or "").strip()
    if not key:
        raise ApiError(
            "Unsplash Access Key 가 없습니다. [API 설정]에서 키를 넣으면 사진 3장을 자동으로 찾아옵니다.",
            400,
        )
    params = urllib.parse.urlencode(
        {"query": query, "per_page": max(1, min(30, count)), "orientation": "landscape", "content_filter": "high"}
    )
    data, headers = http_json(
        UNSPLASH_URL + "?" + params,
        headers={"Authorization": "Client-ID " + key, "Accept-Version": "v1"},
        timeout=20,
    )
    record_call("unsplash")
    photos = []
    for item in (data.get("results") or [])[:count]:
        if not isinstance(item, dict):
            continue
        urls = item.get("urls") or {}
        user = item.get("user") or {}
        links = item.get("links") or {}
        photos.append(
            {
                "id": item.get("id"),
                "source": "Unsplash",
                "thumb": urls.get("small") or urls.get("thumb"),
                "regular": urls.get("regular"),
                "full": urls.get("full") or urls.get("regular"),
                "page": links.get("html"),
                "download": links.get("download"),
                "author": user.get("name") or "",
                "author_url": (user.get("links") or {}).get("html") or "",
                "alt": item.get("alt_description") or item.get("description") or "",
            }
        )
    return {
        "photos": photos,
        "total": data.get("total"),
        "source": "Unsplash",
        "remaining": headers.get("X-Ratelimit-Remaining") or headers.get("x-ratelimit-remaining"),
    }


def search_pexels(cfg, query, count=3):
    key = str((cfg.get("pexels") or {}).get("api_key") or "").strip()
    if not key:
        raise ApiError(
            "Pexels API Key 가 없습니다. [API 설정]에서 Pexels 키를 넣거나 Unsplash 키를 넣어 주세요.",
            400,
        )
    params = urllib.parse.urlencode(
        {"query": query, "per_page": max(1, min(30, count)), "orientation": "landscape"}
    )
    data, _ = http_json(
        "https://api.pexels.com/v1/search?" + params,
        headers={"Authorization": key},
        timeout=20,
    )
    record_call("pexels")
    photos = []
    for item in (data.get("photos") or [])[:count]:
        if not isinstance(item, dict):
            continue
        src = item.get("src") or {}
        photos.append(
            {
                "id": str(item.get("id") or ""),
                "source": "Pexels",
                "thumb": src.get("medium") or src.get("small"),
                "regular": src.get("large") or src.get("medium"),
                "full": src.get("original") or src.get("large2x") or src.get("large"),
                "page": item.get("url"),
                "download": src.get("original"),
                "author": item.get("photographer") or "",
                "author_url": item.get("photographer_url") or "",
                "alt": item.get("alt") or "",
            }
        )
    return {"photos": photos, "total": data.get("total_results"), "source": "Pexels", "remaining": None}


def search_photos(cfg, query, count=3, source="auto"):
    q = str(query or "").strip()
    if not q:
        raise ApiError("사진 검색어를 입력해 주세요. (영어가 더 잘 나옵니다: robot arm, stock chart)")
    source = (source or "auto").lower()
    order = []
    if source == "pexels" and has_pexels(cfg):
        order = ["pexels"]
    elif source == "unsplash" and has_unsplash(cfg):
        order = ["unsplash"]
    else:
        if has_unsplash(cfg):
            order.append("unsplash")
        if has_pexels(cfg):
            order.append("pexels")
    if not order:
        raise ApiError(
            "사진 API 키가 없습니다. [API 설정]에서 Unsplash Access Key (무료) 또는 Pexels API Key 를 넣어 주세요.",
            400,
        )
    last = None
    for name in order:
        try:
            if name == "unsplash":
                result = search_unsplash(cfg, q, count)
            else:
                result = search_pexels(cfg, q, count)
            if result.get("photos"):
                result["query"] = q
                return result
            last = ApiError("‘%s’ 로 사진을 찾지 못했습니다. 다른 검색어로 시도해 보세요." % q)
        except ApiError as e:
            last = e
    raise last or ApiError("사진을 찾지 못했습니다.")


ALLOWED_PHOTO_HOSTS = ("images.unsplash.com", "plus.unsplash.com", "images.pexels.com")


def fetch_photo_bytes(url, timeout=25):
    parsed = urllib.parse.urlparse(str(url or ""))
    if parsed.scheme not in ("https", "http") or parsed.hostname not in ALLOWED_PHOTO_HOSTS:
        raise ApiError("허용되지 않은 사진 주소입니다.", 400)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read(8 * 1024 * 1024), resp.headers.get("Content-Type") or "image/jpeg"
    except urllib.error.HTTPError as e:
        raise ApiError("사진을 내려받지 못했습니다. (HTTP %d)" % e.code, status=502)
    except (urllib.error.URLError, TimeoutError):
        raise ApiError("사진을 내려받지 못했습니다. 인터넷 연결을 확인해 주세요.", status=502)


# ---------------------------------------------------------------------------
# 6) 스타일 파일 관리
# ---------------------------------------------------------------------------


def sanitize_style_name(name):
    base = str(name or "").strip().replace("\\", " ").replace("/", " ")
    base = re.sub(r"[\x00-\x1f<>:\"|?*]", "", base)
    base = re.sub(r"\s+", " ", base).strip().strip(".")
    if not base:
        base = "style_" + now_kst().strftime("%Y%m%d_%H%M%S")
    if not re.search(r"\.(md|txt)$", base, re.I):
        base += ".md"
    return base[:80]


def style_path(name):
    safe = sanitize_style_name(name)
    path = (Path(STYLES_DIR) / safe).resolve()
    root = Path(STYLES_DIR).resolve()
    if root != path.parent:
        raise ApiError("허용되지 않는 파일 이름입니다.", 400)
    return path


def list_styles():
    rows = []
    root = Path(STYLES_DIR)
    if not root.exists():
        return rows
    for path in sorted(root.glob("*")):
        if path.suffix.lower() not in (".md", ".txt") or not path.is_file():
            continue
        try:
            text = decode_text_bytes(path.read_bytes())
            stat = path.stat()
        except OSError:
            continue
        preview = re.sub(r"\s+", " ", text).strip()[:140]
        rows.append(
            {
                "name": path.name,
                "chars": len(text),
                "size": stat.st_size,
                "mtime": datetime.fromtimestamp(stat.st_mtime, KST).strftime("%Y-%m-%d %H:%M"),
                "mtime_ts": stat.st_mtime,
                "preview": preview,
                "sample": path.name.startswith("00_"),
            }
        )
    # 기본 가이드(00_)를 맨 위에, 나머지는 방금 학습한 글이 먼저 오게 정렬한다.
    rows.sort(key=lambda r: (0 if r["sample"] else 1, -float(r["mtime_ts"] or 0), r["name"]))
    for row in rows:
        row.pop("mtime_ts", None)
    return rows


def save_style(name, text=None, content_b64=None):
    if content_b64:
        try:
            raw = base64.b64decode(str(content_b64))
        except Exception:  # noqa: BLE001
            raise ApiError("파일 내용을 읽지 못했습니다. 다시 올려 주세요.", 400)
        text = decode_text_bytes(raw)
    text = normalize_newlines(text)
    if not str(text).strip():
        raise ApiError("빈 파일은 저장할 수 없습니다.", 400)
    if len(text) > 400000:
        raise ApiError("파일이 너무 큽니다. (400,000자 이하)", 400)
    path = style_path(name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    # v1.0.19) 학습한 스타일도 ~/.trader315/styles 에 자동 백업
    if global_sync_active():
        try:
            _copy_file(path, _global_paths()["styles"] / path.name)
        except OSError:
            pass
    return path.name


def read_style(name):
    path = style_path(name)
    if not path.exists():
        raise ApiError("스타일 파일을 찾지 못했습니다: %s" % name, 404)
    return decode_text_bytes(path.read_bytes())


def delete_style(name):
    path = style_path(name)
    if not path.exists():
        raise ApiError("이미 없는 파일입니다: %s" % name, 404)
    path.unlink()
    # v1.0.19) 백업본도 같이 지워야 다음 기동에 되살아나지 않는다
    if global_sync_active():
        try:
            backup = _global_paths()["styles"] / path.name
            if backup.exists():
                backup.unlink()
        except OSError:
            pass
    return True


# ---------------------------------------------------------------------------
# 7) 마크다운 → 네이버 스마트에디터 ONE HTML (1초 복붙)
# ---------------------------------------------------------------------------

NAVER_STYLES = {
    "p": "margin:0 0 12px;font-size:16px;line-height:1.85;color:#222222;letter-spacing:-0.2px;",
    "head": "margin:18px 0 8px;color:#111111;font-size:19px;font-weight:700;line-height:1.5;",
    # v1.0.17) 번호 소제목 — 원래 숫자를 그대로 살린 문단(<ol> 로 바꾸면 네이버가 1부터 다시 매긴다)
    "numhead": "margin:18px 0 8px;color:#111111;font-size:19px;font-weight:700;line-height:1.5;",
    "quote": "margin:20px 0 22px;padding:14px 18px;border-left:4px solid #222222;background:#f5f5f5;font-size:16px;line-height:1.75;font-weight:700;color:#222222;",
    "list": "margin:4px 0 16px;padding-left:22px;",
    "li": "margin:0 0 8px;font-size:16px;line-height:1.8;color:#222222;",
    "img": "margin:24px 0;padding:18px 14px;border:1px dashed #9aa4b2;border-radius:10px;background:#eef4fb;text-align:center;font-size:14px;line-height:1.6;font-weight:700;color:#3b5b7a;",
    "note": "margin:16px 0 6px;font-size:13px;line-height:1.7;color:#888888;",
}
GAP_HTML = '<p style="margin:0;padding:0;line-height:1.8;"><br></p>'
HR_RE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
PLACEHOLDER_RE = re.compile(
    r"^\[\s*(재무제표|손익계산서|재무상태표|재무표|사진|이미지|그림|차트|그래프|image|img|photo|chart|fig)"
    r"\s*(?:이미지|사진|차트|그래프)?\s*(?:위치|자리)?\s*(\d+)?\s*[:：]?\s*([^\]]*?)\s*\]$",
    re.I,
)

# v1.0.12) 상단 비교표 — 마크다운 표를 네이버 스마트에디터 표로 바꿔 준다.
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$")
TABLE_STYLES = {
    "table": "border-collapse:collapse;width:100%;margin:14px 0 20px;font-size:15px;line-height:1.65;",
    "th": "border:1px solid #cfd8e3;background:#f2f5f9;padding:9px 10px;font-weight:700;color:#111111;text-align:left;",
    "td": "border:1px solid #dfe4ea;padding:9px 10px;color:#222222;vertical-align:top;",
}


def table_cells(line):
    """`| a | b |` 한 줄을 칸 목록으로 나눈다."""
    text = str(line or "").strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [c.strip() for c in text.split("|")]


def find_markdown_tables(lines):
    """마크다운 표(머리줄 + |---| 구분선 + 본문행)를 찾아 위치·칸·행 수를 돌려준다."""
    tables = []
    items = list(lines or [])
    n = len(items)
    i = 0
    while i < n - 1:
        head = str(items[i]).strip()
        sep = str(items[i + 1]).strip()
        if "|" in head and TABLE_SEP_RE.match(sep):
            header = table_cells(head)
            if len(header) >= 2:
                rows = []
                j = i + 2
                while j < n:
                    row_text = str(items[j]).strip()
                    if not row_text or "|" not in row_text:
                        break
                    rows.append(table_cells(row_text))
                    j += 1
                tables.append(
                    {"start": i, "end": j - 1, "columns": len(header), "rows": len(rows), "header": header}
                )
                i = j
                continue
        i += 1
    return tables


def render_table_html(header, rows):
    head = "".join(
        '<th style="%s">%s</th>' % (TABLE_STYLES["th"], inline_md(c)) for c in (header or []) if str(c).strip()
    )
    body = "".join(
        "<tr>%s</tr>"
        % "".join('<td style="%s">%s</td>' % (TABLE_STYLES["td"], inline_md(c)) for c in row)
        for row in (rows or [])
    )
    return '<table style="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (
        TABLE_STYLES["table"],
        head,
        body,
    )



def esc_html(value):
    return (
        str("" if value is None else value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def strip_md(value):
    s = str(value or "")
    s = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\*\*([^*]+?)\*\*", r"\1", s)
    s = re.sub(r"(^|[^*])\*([^*\s][^*]*?)\*(?!\*)", r"\1\2", s)
    s = re.sub(r"`([^`]+?)`", r"\1", s)
    return s.strip()


def inline_md(value):
    t = esc_html(value)
    t = re.sub(r"\*\*([^*]+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(
        r"(^|[^*])\*([^*\s][^*]*?)\*(?!\*)", r"\1<em>\2</em>", t
    )
    t = re.sub(
        r"`([^`]+?)`",
        r'<code style="background:#f3f4f6;padding:1px 5px;border-radius:4px;font-size:14px;">\1</code>',
        t,
    )
    t = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        r'<a href="\2" style="color:#0b6bcb;text-decoration:underline;">\1</a>',
        t,
    )
    return t


def match_placeholder(line):
    m = PLACEHOLDER_RE.match(str(line or "").strip())
    if not m:
        return None
    kind = m.group(1)
    name = (m.group(3) or "").strip().strip("()[]").strip()
    return {"kind": kind.lower(), "name": name}


def placeholder_label(kind, name):
    k = str(kind or "")
    is_fin = any(w in k for w in ("재무제표", "손익", "재무상태", "재무표"))
    is_chart = any(w in k for w in ("차트", "그래프", "chart"))
    if is_fin:
        icon = "📊 [재무제표 자리]"
        tail = "여기에 재무제표 이미지를 넣고 이 줄 지우기"
    elif is_chart:
        icon = "📉 [차트 자리]"
        tail = "여기에 차트 캡처를 넣고 이 줄 지우기"
    else:
        icon = "📷 [사진 자리]"
        tail = "여기에 사진을 넣고 이 줄 지우기"
    what = (" " + name) if name else ""
    return "%s%s · %s" % (icon, what, tail)


def _is_plain_numbered_run(numbers):
    """1부터 1씩 이어지는 진짜 순서 목록인지 (v1.0.17).

    네이버 스마트에디터는 붙여넣은 `<ol>` 을 만나면 안에 있던 번호를 버리고 1부터 다시 매긴다.
    그래서 `<ol>` 은 실제로 1, 2, 3 … 으로 이어지는 목록에만 쓰고, 중간에 끊긴 번호 줄은
    숫자를 그대로 살린 문단으로 보낸다.
    """
    if len(numbers or []) < 2:
        return False
    return list(numbers) == list(range(1, len(numbers) + 1))


def to_blocks(lines):
    blocks = []
    i = 0
    lines = list(lines)
    n = len(lines)
    while i < n:
        raw = lines[i]
        text = str(raw).strip()
        if not text or HR_RE.match(text):
            i += 1
            continue
        ph = match_placeholder(text)
        if ph:
            blocks.append({"type": "image", "kind": ph["kind"], "name": ph["name"]})
            i += 1
            continue
        if text.startswith(">"):
            quote = []
            while i < n and str(lines[i]).strip().startswith(">"):
                quote.append(re.sub(r"^\s*>\s?", "", str(lines[i]).strip()))
                i += 1
            # v1.0.20) 📌 3대 칼럼 박스는 일반 인용구 대신 1칸 표 박스로 보낸다
            pinned = parse_pinned_box(quote)
            if pinned:
                blocks.append({"type": "pinbox", "title": pinned["title"], "items": pinned["items"]})
            else:
                blocks.append({"type": "quote", "text": "\n".join(quote).strip()})
            continue
        m = re.match(r"^(?:\*\*)?\s*■\s*(.*?)\s*(?:\*\*)?$", text)
        if m and m.group(1):
            blocks.append({"type": "head", "text": m.group(1).replace("**", "").strip()})
            i += 1
            continue
        if re.match(r"^#{1,6}\s+", text):
            # v1.0.34) `## `·`### `·`#### ` 소제목은 네이버 인용구 박스로 보낸다(`> ` 줄과 같은 서식).
            #  Gemini 웹이 `### 1. …` 로 답해도 [1초 복붙]만 하면 인용구 박스가 된다. `# ` 한 줄만 예전처럼 ■ 굵은 소제목.
            hm = re.match(r"^(#{1,6})\s+(.*)$", text)
            level = len(hm.group(1))
            head_text = hm.group(2).replace("**", "").strip()
            if head_text:
                blocks.append({"type": "head" if level == 1 else "quote", "text": head_text})
            i += 1
            continue
        if re.match(r"^[-*+•]\s+", text):
            items = []
            while i < n and re.match(r"^\s*[-*+•]\s+", str(lines[i])):
                items.append(re.sub(r"^\s*[-*+•]\s+", "", str(lines[i])).strip())
                i += 1
            blocks.append({"type": "ul", "items": items})
            continue
        if re.match(r"^\d+[.)]\s+\S", text):
            numbers, markers, items = [], [], []
            while i < n and re.match(r"^\s*\d+[.)]\s+\S", str(lines[i])):
                lm = re.match(r"^\s*(\d+)([.)])\s+(.+)$", str(lines[i]).strip())
                numbers.append(int(lm.group(1)))
                markers.append(lm.group(1) + lm.group(2))
                items.append(lm.group(3).strip())
                i += 1
            if _is_plain_numbered_run(numbers):
                blocks.append({"type": "ol", "items": items})
            else:
                # v1.0.17) 문단·이미지 자리로 끊긴 한 줄짜리 번호 줄(종목 소제목)은 번호를 그대로 살린다
                for number, marker, item in zip(numbers, markers, items):
                    blocks.append({"type": "numline", "number": number, "marker": marker, "text": item})
            continue
        if text.startswith("※"):
            blocks.append({"type": "note", "text": text})
            i += 1
            continue
        if "|" in text and i + 1 < n and TABLE_SEP_RE.match(str(lines[i + 1]).strip()):
            header = table_cells(text)
            rows = []
            j = i + 2
            while j < n:
                row_text = str(lines[j]).strip()
                if not row_text or "|" not in row_text:
                    break
                rows.append(table_cells(row_text))
                j += 1
            blocks.append({"type": "table", "header": header, "rows": rows})
            i = j
            continue
        blocks.append({"type": "p", "text": text})
        i += 1
    return blocks


SECTION_ALIASES = [
    ("title", re.compile(r"^(제목|글\s*제목|title)$", re.I)),
    ("tags", re.compile(r"^(태그|해시\s*태그|tags?|keywords?)$", re.I)),
    ("category", re.compile(r"^(카테고리|분류|category)$", re.I)),
    ("body", re.compile(r"^(본문|내용|body|content|article)$", re.I)),
]


def split_sections(md):
    text = normalize_newlines(md)
    lines = text.split("\n")
    sec = {"title": [], "category": [], "tags": [], "body": []}
    pre = []
    cur = None
    body_declared = False
    any_section = False
    for line in lines:
        m = re.match(r"^\s{0,3}##\s+(.+?)\s*$", line)
        if m:
            any_section = True
            label = re.sub(r"\s*#+\s*$", "", m.group(1)).strip()
            matched = False
            for key, rx in SECTION_ALIASES:
                if rx.match(label):
                    cur = key
                    if key == "body":
                        body_declared = True
                    matched = True
                    break
            if not matched:
                # v1.0.34) 본문 속 모르는 `## 소제목` 은 줄을 그대로 남긴다 —
                #  to_blocks 가 `> ` 인용구와 같은 네이버 blockquote 로 바꿔 준다.
                if not body_declared and cur != "body" and pre:
                    sec["body"].extend(pre)
                    pre.clear()
                cur = "body"
                body_declared = True
                sec["body"].append(line)
            continue
        if re.match(r"^\s{0,3}#\s+", line):
            if cur == "body":
                sec["body"].append(line)
            continue
        if cur and cur != "body" and HR_RE.match(line):
            continue
        if cur:
            sec[cur].append(line)
        else:
            pre.append(line)
    return {
        "sec": sec,
        "pre": pre,
        "lines": lines,
        "body_declared": body_declared,
        "any_section": any_section,
    }


def clean_line(value):
    return re.sub(r"^[\s#>]+", "", str(value or "").replace("**", "")).strip()


def parse_tags(text):
    parts = re.split(r"[,，、\s]+", str(text or ""))
    out = []
    seen = set()
    for part in parts:
        p = part.strip().lstrip("#").strip()
        p = re.sub(r"[.,;]+$", "", p).strip()
        if not p:
            continue
        if p.lower() in seen:
            continue
        seen.add(p.lower())
        out.append(p)
    return out


def pinned_plain_text(value):
    """박스 항목의 제목·설명을 글자만 남긴다 (마크다운 `**`·`*`·`` ` `` 제거)."""
    text = strip_md(value)
    text = text.replace("**", "").replace("*", "").replace("`", "")
    return re.sub(r"\s+", " ", text).strip()


def render_pinned_box_table(pinned):
    """📌 하단 3대 칼럼 박스 → 네이버가 스타일을 깎지 않는 1행 1열 표 (v1.0.20).

    - 칸 안: `📌 제목`(굵게) → 항목마다 `1. 제목` + 짧은 설명 + `보러가기 →` 링크.
    - raw URL 글자는 남기지 않는다. 링크는 <a> 로만 넣어 네이버가 글자로 보여 주지 않게 한다.
    """
    data = pinned or {}
    items = []
    for index, item in enumerate(data.get("items") or [], 1):
        title = pinned_plain_text(item.get("title"))
        if not title:
            continue
        row = "<strong>%d. %s</strong>" % (index, esc_html(title))
        if pinned_plain_text(item.get("desc")):
            row += "<br>" + esc_html(pinned_plain_text(item["desc"]))
        url = str(item.get("url") or "").strip()
        if url:
            row += '<br><a href="%s" style="%s">%s</a>' % (
                esc_html(url),
                PINNED_BOX_LINK_STYLE,
                PINNED_BOX_LINK_LABEL,
            )
        items.append(row)
    head = "%s %s" % (PINNED_BOX_ICON, esc_html(pinned_plain_text(data.get("title"))))
    inner = '<strong style="%s">%s</strong>' % (PINNED_BOX_HEAD_STYLE, head.strip())
    if items:
        inner += "<br><br>" + "<br><br>".join(items)
    return '<table style="%s"><tbody><tr><td style="%s">%s</td></tr></tbody></table>' % (
        PINNED_BOX_TABLE_STYLE,
        PINNED_BOX_CELL_STYLE,
        inner,
    )


def render_blocks_html(blocks):
    pieces = []
    for b in blocks:
        t = b["type"]
        if t == "p":
            pieces.append('<p style="%s">%s</p>' % (NAVER_STYLES["p"], inline_md(b["text"])))
        elif t == "head":
            pieces.append('<p style="%s">■ %s</p>' % (NAVER_STYLES["head"], inline_md(b["text"])))
        elif t == "quote":
            pieces.append(
                '<blockquote style="%s">%s</blockquote>'
                % (NAVER_STYLES["quote"], inline_md(b["text"]).replace("\n", "<br>"))
            )
        elif t == "pinbox":
            # v1.0.20) 네이버 에디터가 배경·테두리를 유지하는 1칸 표 박스 + '보러가기 →' 링크
            pieces.append(render_pinned_box_table(b))
        elif t == "numline":
            # 원래 숫자(15., 16. …)를 그대로 살려 굵은 한 줄로 — 네이버가 1부터 다시 매기지 않는다
            pieces.append(
                '<p style="%s"><strong>%s %s</strong></p>'
                % (
                    NAVER_STYLES["numhead"],
                    esc_html(b.get("marker") or ("%d." % int(b.get("number") or 0))),
                    inline_md(b["text"]),
                )
            )
        elif t in ("ul", "ol"):
            tag = "ul" if t == "ul" else "ol"
            lis = "".join(
                '<li style="%s">%s</li>' % (NAVER_STYLES["li"], inline_md(it)) for it in b["items"]
            )
            pieces.append('<%s style="%s">%s</%s>' % (tag, NAVER_STYLES["list"], lis, tag))
        elif t == "image":
            pieces.append(
                '<p style="%s">%s</p>'
                % (NAVER_STYLES["img"], esc_html(placeholder_label(b.get("kind"), b.get("name"))))
            )
        elif t == "note":
            pieces.append('<p style="%s">%s</p>' % (NAVER_STYLES["note"], inline_md(b["text"])))
        elif t == "table":
            pieces.append(render_table_html(b.get("header") or [], b.get("rows") or []))
    joiner = "\n" + GAP_HTML + "\n"
    return joiner.join(pieces)


def render_blocks_text(blocks):
    out = []
    for b in blocks:
        t = b["type"]
        if t in ("p", "head", "note"):
            out.append(strip_md(b["text"]))
        elif t == "numline":
            out.append(("%s %s" % (b.get("marker") or "", strip_md(b["text"]))).strip())
        elif t == "quote":
            out.append("\n".join("> " + strip_md(l) for l in b["text"].split("\n")))
        elif t == "pinbox":
            lines = ["> %s %s" % (PINNED_BOX_ICON, strip_md(b.get("title") or ""))]
            for index, item in enumerate(b.get("items") or [], 1):
                line = "> %d. %s" % (index, strip_md(item.get("title") or ""))
                if item.get("desc"):
                    line += " — " + strip_md(item["desc"])
                lines.append(line)
                if item.get("url"):
                    lines.append("> " + item["url"])
            out.append("\n".join(lines))
        elif t in ("ul", "ol"):
            for it in b["items"]:
                out.append("- " + strip_md(it))
        elif t == "image":
            out.append(placeholder_label(b.get("kind"), b.get("name")))
        elif t == "table":
            header = [strip_md(c) for c in (b.get("header") or [])]
            out.append(" | ".join(header))
            for row in b.get("rows") or []:
                out.append(" | ".join(strip_md(c) for c in row))
    return "\n\n".join(x for x in out if x != "")


def md_to_naver(md):
    sp = split_sections(md)
    sec = sp["sec"]
    title = clean_line(" ".join(sec["title"]))
    if not title:
        for line in sp["lines"]:
            m = re.match(r"^\s{0,3}#\s+(.+?)\s*$", line)
            if m and not re.search(r"원고|임시\s*저장|draft", m.group(1), re.I):
                title = clean_line(m.group(1))
                break
    category = clean_line(" ".join(sec["category"]))
    tags = parse_tags("\n".join(sec["tags"]))

    if sp["body_declared"]:
        body_lines = sec["body"]
    elif sp["any_section"]:
        body_lines = sp["pre"]
    else:
        body_lines = sp["lines"][:]
    body_lines = [l for l in body_lines if not re.match(r"^\s{0,3}#\s+", l)]

    blocks = to_blocks(body_lines)
    html = render_blocks_html(blocks)
    text = render_blocks_text(blocks)
    chars = len(re.sub(r"\s", "", text))
    return {
        "title": title,
        "category": category,
        "tags": tags,
        "html": html,
        "text": text,
        "chars": chars,
        "paragraphs": len([b for b in blocks if b["type"] not in ("image", "table")]),
        "images": len([b for b in blocks if b["type"] == "image"]),
        "tables": len([b for b in blocks if b["type"] == "table"]),
        "blocks": len(blocks),
    }


def compose_markdown(title, tags, body):
    tag_text = ", ".join(tags) if isinstance(tags, (list, tuple)) else str(tags or "")
    return "## 제목\n%s\n\n## 태그\n%s\n\n## 본문\n\n%s\n" % (
        str(title or "").strip(),
        tag_text.strip(),
        normalize_newlines(body).strip(),
    )


# ---------------------------------------------------------------------------
# 8) 홈판 발행 체크리스트 + 썸네일 문구 (v1.0.3)
# ---------------------------------------------------------------------------

# v1.0.12 기준 항목 수(비교표·하단 Q&A 포함). v1.0.14부터 Q&A·종목 항목은 조건부로 붙는다.
CHECKLIST_TOTAL = 10
FIXED_ENDING_HEAD = "시장은 흔들려도"
FIXED_ENDING_TAIL = "기준은 흔들리지"
# v1.0.14) 첫 3줄 훅 — 인사말·예고로 시작하면 실패. 숫자·날짜는 참고 정보로만 본다.
HOOK_GREETING_RE = re.compile(
    r"^\s*(?:안녕하(?:세요|십니까|십시오)|반갑(?:습니다| 습니다)|반가워요|좋은\s*(?:아침|하루|저녁)|좋은\s*하루\s*되세요|어서\s*오세요|다들\s*(?:안녕|좋은)|오늘도\s*(?:좋은|행복))",
    re.I,
)
HOOK_PREVIEW_RE = re.compile(
    r"(?:알아보(?:겠|도록)|살펴보(?:겠|도록)|이야기해\s*보겠|정리해\s*보겠|소개해\s*보겠|다뤄보겠)"
)
DISCLAIMER_RE = re.compile(
    r"(매수\s*[·,\s]*\s*매도\s*추천이\s*(?:아닙|아니))|(투자\s*권유가\s*(?:아닙|아니))|(※\s*본\s*글)",
    re.I,
)
URL_RE = re.compile(r"https?://[^\s<>\[\]()\"']+")

# v1.0.17) 규칙상 모든 글에 고정으로 들어가는 문장 — 과거 글 복사 검사에서 뺀다.
#  고정 엔딩·면책 문구·마무리 상투 문장은 과거 글에도, 이번 글에도 반드시 들어간다.
#  이걸 '복사'로 잡으면 다듬기가 고칠 수 없는 문장(프롬프트가 금지함)을 계속 고치라고 해서
#  "AI가 고칠 문장을 돌려주지 않았습니다"로 끝나게 된다.
RULE_FIXED_PHRASES = (
    "반드시 아래 글을 읽고 또 읽고 외우세요",
    "본 글은 전업투자자 관점의",
    "매수·매도 추천이 아닙니다",
    "매수/매도 추천이 아닙니다",
    "투자 권유가 아닙니다",
)


def _squash_text(value):
    """비교용 — 따옴표·백틱·공백을 모두 지운 문자열 (v1.0.17)."""
    text = re.sub(r"[\s`\"'“”‘’]+", "", str(value or ""))
    return text


def is_rule_fixed_sentence(sentence):
    """고정 엔딩·면책·마무리 상투 문장인지 (v1.0.17).

    과거 글 샘플에서 이 문장을 꺼내 이번 글과 비교하면 매번 '복사'로 걸린다.
    규칙이 모든 글에 넣으라고 하는 문장이므로 복사 검사 대상이 아니다.
    """
    raw = str(sentence or "")
    key = _squash_text(raw)
    if not key:
        return False
    if _squash_text(FIXED_ENDING_HEAD) in key and _squash_text(FIXED_ENDING_TAIL) in key:
        return True
    if DISCLAIMER_RE.search(raw):
        return True
    return any(_squash_text(phrase) in key for phrase in RULE_FIXED_PHRASES)


def _first_paragraph_lines(lines):
    block = []
    for raw in lines:
        line = str(raw).strip()
        if not line:
            if block:
                break
            continue
        block.append(line)
    return block


def count_quote_blocks(lines):
    """`>` 인용구 소제목 덩어리 수 (연속된 > 줄은 하나로 센다)."""
    count = 0
    inside = False
    for raw in lines:
        line = str(raw).strip()
        if line.startswith(">"):
            if not inside:
                count += 1
                inside = True
        elif line:
            inside = False
    return count


def count_placeholders(lines):
    return len([line for line in lines if match_placeholder(str(line).strip())])


# v1.0.12) 상위노출 구조 점검 — 상단 비교표 · 하단 Q&A · 리스크 변수 블록
QA_PREFIX = r"^\s*(?:[>#*\-•]\s*)*(?:\*\*)?\s*"
QA_Q_RE = re.compile(QA_PREFIX + r"Q\s*[.:)]\s*\S", re.I)
QA_A_RE = re.compile(QA_PREFIX + r"A\s*[.:)]\s*\S", re.I)
QA_HEAD_RE = re.compile(r"(자주\s*묻는\s*질문|자주하는\s*질문|Q\s*&\s*A|FAQ)", re.I)
RISK_HEAD_RE = re.compile(
    r"(이런\s*경우엔|이런\s*때는\s*얘기가|주의할\s*변수|리스크|반전\s*변수|전제가\s*깨)", re.I
)
LIST_LINE_RE = re.compile(r"^(?:[-*•]|\d+[.)])\s+\S")


def count_qa_pairs(lines):
    """하단 Q&A — `Q.` / `A.` 짝이 몇 개인지, `자주 묻는 질문` 소제목이 있는지."""
    questions = [i for i, line in enumerate(lines) if QA_Q_RE.match(str(line))]
    answers = [i for i, line in enumerate(lines) if QA_A_RE.match(str(line))]
    head = next((i for i, line in enumerate(lines) if QA_HEAD_RE.search(str(line))), None)
    return {
        "questions": len(questions),
        "answers": len(answers),
        "pairs": min(len(questions), len(answers)),
        "head": head,
        "start": questions[0] if questions else None,
        "total": len(lines),
    }


def find_risk_block(lines):
    """`이런 경우엔 얘기가 달라집니다` 블록과 그 아래 조건 항목 수."""
    items = list(lines or [])
    for idx, line in enumerate(items):
        if not RISK_HEAD_RE.search(str(line)):
            continue
        count = 0
        for follow in items[idx + 1 : idx + 14]:
            text = str(follow).strip()
            if not text:
                continue
            if LIST_LINE_RE.match(text):
                count += 1
        return {"line": idx, "items": count}
    return None


def find_internal_links(body, links=None):
    """본문에 들어간 내부 링크. 내 블로그 글이 우선, 없으면 넘겨받은 후보 URL 도 본다."""
    text = str(body or "")
    found = []
    for url in URL_RE.findall(text):
        clean = url.rstrip(".,)]}>") 
        if clean not in found:
            found.append(clean)
    blog_links = [u for u in found if "blog.naver.com" in u or ".blog.me" in u]
    if blog_links:
        return blog_links
    for link in links or []:
        url = str((link or {}).get("url") or "").strip()
        if url and url in text and url not in found:
            found.append(url)
    return found


def _style_sentences(styles, min_chars=12):
    """문체 샘플 글의 문장 목록 (12자 이상).

    v1.0.17) 고정 엔딩·면책·마무리 상투 문장은 규칙상 이번 글에도 들어가므로 미리 뺀다.
    """
    out = []
    for style in styles or []:
        if not isinstance(style, dict):
            continue
        text = normalize_newlines(style.get("text") or "")
        for line in re.split(r"\n+|(?<=[.!?])\s+", text):
            piece = re.sub(r"^[>\-*\d.)\s]+", "", str(line or "")).strip()
            piece = re.sub(r"\s+", " ", piece)
            if len(piece) < min_chars:
                continue
            if is_rule_fixed_sentence(piece):
                continue
            out.append(piece)
    return out


def _sentence_in_plain_lines(body, sentence):
    """그 문장이 표·소제목·사진 자리 같은 '고칠 수 없는 줄'이 아닌 본문 줄에 있는지 (v1.0.17)."""
    needle = re.sub(r"\s+", " ", str(sentence or "")).strip()
    if not needle:
        return False
    for line in normalize_newlines(body).split("\n"):
        line_text = re.sub(r"\s+", " ", str(line or "")).strip()
        if needle in line_text and not _polish_line_protected(line_text):
            return True
    return False


def copied_style_sentences(body, styles, min_chars=12):
    """원고가 문체 샘플의 문장을 그대로 옮겼는지 — 12자 이상 문장이 그대로 있으면 복사로 본다.

    v1.0.17) 고정 엔딩·면책처럼 규칙이 정한 문장은 빼고, 표·소제목·사진 자리 줄에만 보이는
    문장도 뺀다(다듬기가 그 줄은 고치지 않기로 되어 있어 걸리기만 하고 해결되지 않는다).
    """
    text = re.sub(r"\s+", " ", normalize_newlines(body))
    found = []
    for sentence in _style_sentences(styles, min_chars):
        if sentence in found:
            continue
        if sentence not in text:
            continue
        if not _sentence_in_plain_lines(body, sentence):
            continue
        found.append(sentence)
    return found[:3]


def leaked_uncertain_numbers(body, memo, news_text=""):
    """사용자가 '?'·'~인가'로 적은 숫자가 실제 기사에 없는데 본문에 들어갔는지."""
    text = re.sub(r"\s+", "", normalize_newlines(body))
    pool = re.sub(r"\s+", "", str(news_text or ""))
    out = []
    for number in uncertain_memo_numbers(memo):
        key = re.sub(r"\s+", "", number)
        if len(key) < 2:
            continue
        if key in text and key not in pool:
            out.append(number)
    return out


# ---------------------------------------------------------------------------
# v1.0.28) 발행 전 로컬 점검 — AI·네트워크 호출 0회, 파이썬만으로 본다
#   @nal._.aram 블로그 방식에서 가져온 세 가지:
#   ① 제목 30자 초과·메인 키워드 뒤배치 ② 같은 어미 3문장 연속 ③ 180자 넘는 모바일 긴 문단
# ---------------------------------------------------------------------------
PREPUBLISH_TITLE_MAX = 30
PREPUBLISH_TITLE_RECOMMEND = 25
PREPUBLISH_KEYWORD_WINDOW = 20
PREPUBLISH_PARAGRAPH_MAX = 180
PREPUBLISH_ENDING_RUN = 3
PREPUBLISH_ENDINGS = (
    "거든요", "더라고요", "잖아요", "이에요", "습니다", "입니다", "ㅂ니다",
    "니다", "해요", "어요", "아요", "예요", "네요", "까요", "죠", "다", "요",
)
# 소제목·표·사진 자리·면책·링크 줄은 문장·문단 검사에서 뺀다
PREPUBLISH_SKIP_LINE = ("|", ">", "#", "[", "※", "---", "===", "<")


def prepublish_title_length(title):
    """제목 길이 — 공백은 한 칸으로 합쳐 센다."""
    return len(re.sub(r"\s+", " ", str(title or "")).strip())


def prepublish_sentences(body):
    """본문에서 문장만 순서대로 뽑는다 (소제목·표·자리 표시 제외)."""
    out = []
    for raw in normalize_newlines(str(body or "")).split("\n"):
        line = raw.strip()
        if not line or line.startswith(PREPUBLISH_SKIP_LINE):
            continue
        for part in re.split(r"(?<=[.!?。？！])\s+", line):
            part = part.strip()
            if part:
                out.append(part)
    return out


def prepublish_ending(sentence):
    """문장 끝맺음 — 따옴표·마침표를 떼고 마지막 어미만 돌려준다."""
    text = re.sub(r"[\s\"'”’」』\)\]\}]+$", "", str(sentence or "").strip())
    text = text.rstrip(".!?。？！…~-")
    if not text:
        return ""
    for ending in PREPUBLISH_ENDINGS:
        if text.endswith(ending):
            return ending
    return ""


def prepublish_ending_runs(body):
    """같은 어미로 끝난 문장이 3개 이상 연속된 곳을 찾는다."""
    seq = [(prepublish_ending(s), s) for s in prepublish_sentences(body)]
    runs = []
    i = 0
    while i < len(seq):
        ending, _sentence = seq[i]
        j = i + 1
        if ending:
            while j < len(seq) and seq[j][0] == ending:
                j += 1
        count = j - i
        if ending and count >= PREPUBLISH_ENDING_RUN:
            runs.append(
                {
                    "ending": ending,
                    "count": count,
                    "first": seq[i][1],
                    "last": seq[j - 1][1],
                }
            )
        i = j if j > i else i + 1
    return runs


def prepublish_long_paragraphs(body, limit=PREPUBLISH_PARAGRAPH_MAX):
    """빈 줄로 나눈 문단 중 limit 자를 넘는 것을 찾는다. 표·소제목 블록은 뺀다."""
    blocks = []
    buf = []
    for raw in normalize_newlines(str(body or "")).split("\n"):
        if raw.strip():
            buf.append(raw.strip())
        elif buf:
            blocks.append(buf)
            buf = []
    if buf:
        blocks.append(buf)
    out = []
    for block in blocks:
        lines = [ln for ln in block if not ln.startswith(PREPUBLISH_SKIP_LINE)]
        if not lines:
            continue
        text = " ".join(lines)
        # 내부 링크 URL만 있는 줄은 문단으로 보지 않는다
        if re.fullmatch(r"(?:https?://\S+\s*)+", text):
            continue
        chars = len(text)
        if chars > limit:
            out.append({"chars": chars, "text": _short(text, 60)})
    return out


def prepublish_keyword_head_ok(title, keyword, window=PREPUBLISH_KEYWORD_WINDOW):
    """메인 키워드가 제목 첫 window(20)자 안에 있는지 — 띄어쓰기·대소문자는 무시한다."""
    key = re.sub(r"\s+", "", str(keyword or "")).lower()
    if not key:
        return True, ""
    head = re.sub(r"\s+", "", str(title or ""))[:window].lower()
    return key in head, head


def prepublish_check(title="", body="", keyword=""):
    """발행 전 로컬 점검 — 제목 길이·키워드 앞배치·같은 어미 반복·모바일 긴 문단.

    v1.0.28) AI·네트워크를 전혀 쓰지 않는다. `/api/generate` 가 원고 직후에 부르고,
             화면은 본문을 고칠 때마다 `POST /api/prepublish` 로 다시 부른다.
    """
    title = str(title or "").strip()
    body_text = normalize_newlines(str(body or ""))
    items = []
    title_len = prepublish_title_length(title)

    if title:
        ok = title_len <= PREPUBLISH_TITLE_MAX
        if ok:
            detail = "%d자 (권장 %d자 이내)" % (title_len, PREPUBLISH_TITLE_RECOMMEND)
        else:
            detail = "%d자 — %d자를 넘으면 모바일 검색에서 뒤가 잘립니다 (%d자 안팎 권장)" % (
                title_len,
                PREPUBLISH_TITLE_MAX,
                PREPUBLISH_TITLE_RECOMMEND,
            )
        items.append({"key": "title_length", "label": "제목 길이", "ok": ok, "detail": detail, "chars": title_len})

    keyword = str(keyword or "").strip()
    if title and keyword:
        ok, head = prepublish_keyword_head_ok(title, keyword)
        if ok:
            detail = "'%s'가 첫 %d자 안에 있음" % (keyword, PREPUBLISH_KEYWORD_WINDOW)
        else:
            detail = "'%s'가 첫 %d자에 없습니다 — 지금 앞부분: '%s'" % (
                keyword,
                PREPUBLISH_KEYWORD_WINDOW,
                head,
            )
        items.append(
            {
                "key": "keyword_front",
                "label": "메인 키워드 앞배치",
                "ok": ok,
                "detail": detail,
            }
        )

    if body_text.strip():
        runs = prepublish_ending_runs(body_text)
        if not runs:
            detail = "같은 어미 3문장 연속 없음"
        else:
            first = runs[0]
            detail = "'~%s'로 끝난 문장 %d개 연속 — %s…" % (
                first["ending"],
                first["count"],
                _short(first["first"], 30),
            )
            if len(runs) > 1:
                detail += " 외 %d곳" % (len(runs) - 1)
        items.append(
            {
                "key": "ending_repeat",
                "label": "같은 어미 연속 반복",
                "ok": not runs,
                "detail": detail,
                "count": len(runs),
            }
        )

        longs = prepublish_long_paragraphs(body_text)
        if not longs:
            detail = "%d자 넘는 문단 없음" % PREPUBLISH_PARAGRAPH_MAX
        else:
            detail = "%d자 넘는 문단 %d곳 — %s…" % (
                PREPUBLISH_PARAGRAPH_MAX,
                len(longs),
                longs[0]["text"],
            )
        items.append(
            {
                "key": "long_paragraph",
                "label": "모바일 긴 문단",
                "ok": not longs,
                "detail": detail,
                "count": len(longs),
            }
        )

    warnings = ["%s: %s" % (item["label"], item["detail"]) for item in items if not item["ok"]]
    return {
        "ok": not warnings,
        "empty": not title and not body_text.strip(),
        "title_len": title_len,
        "title_max": PREPUBLISH_TITLE_MAX,
        "title_recommend": PREPUBLISH_TITLE_RECOMMEND,
        "keyword_window": PREPUBLISH_KEYWORD_WINDOW,
        "paragraph_max": PREPUBLISH_PARAGRAPH_MAX,
        "items": items,
        "warnings": warnings,
        "checked": {"title": bool(title), "body": bool(body_text.strip())},
        "ai_calls": 0,
    }


def build_homeplate_checklist(body, title="", tags=None, links=None, stock_quotes=None, faq="none", memo="", styles=None, news_text="", mode=None, pinned=None):
    """발행 전 자동 점검 — 첫 3줄 훅·`>` 소제목·사진 자리·내부 링크·고정 엔딩·면책 문구.

    v1.0.14) 종목 자료(quotes)를 함께 넘기면 ‘종목 반영: 20 / 20개’ 항목이 붙는다.
    v1.0.14) 하단 Q&A 항목은 faq 설정이 있거나 본문에 Q&A가 실제로 있을 때만 점검한다(기본 넣지 않음).
    v1.0.15) 반복 클리셰(‘실측해서 공개하겠습니다’ 등)·과거 글 문장 복사·사용자가 ‘?’로 적은
             불확실 수치 누출을 함께 점검한다.
    v1.0.19) mode=theme → 표·전 종목·📌 3대 칼럼 박스까지 / mode=general → 표·종목 점검 없이 칼럼 구조만.
    """
    text = normalize_newlines(body)
    lines = text.split("\n")
    items = []
    mode_key = article_mode(mode)
    general_mode = mode_key == ARTICLE_MODE_GENERAL
    theme_mode = mode_key == ARTICLE_MODE_THEME

    first = _first_paragraph_lines(lines)
    hook = " ".join(first)
    hook_number = bool(re.search(r"\d", hook))
    # v1.0.14) 첫 문단에 숫자·날짜가 없어도 통과다. 인사말·예고로 시작하면 실패로 본다.
    hook_greeting = bool(HOOK_GREETING_RE.match(hook) or HOOK_PREVIEW_RE.search(hook))
    hook_ok = bool(hook) and len(first) <= 4 and len(hook) >= 25 and not hook_greeting
    if not hook:
        hook_detail = "본문이 비어 있습니다"
    elif len(first) > 4:
        hook_detail = "첫 문단이 %d줄입니다 (4줄 이내로)" % len(first)
    elif hook_greeting:
        hook_detail = "인사말·예고로 시작합니다 — 확인된 사실 문장으로"
    elif len(hook) < 25:
        hook_detail = "첫 문단이 %d자로 너무 짧습니다" % len(hook)
    else:
        hook_detail = "첫 문단 %d줄 · 인사말 없음" % len(first)
        hook_detail += " · 숫자/날짜 포함" if hook_number else " · 숫자 없음(참고)"
    items.append(
        {
            "key": "hook",
            "label": "첫 3줄 훅",
            "ok": hook_ok,
            "count": len(first),
            "need": "4줄 이내 · 25자 이상 · 인사말 없이",
            "detail": hook_detail,
        }
    )

    quotes = count_quote_blocks(lines)
    items.append(
        {
            "key": "quotes",
            "label": "인용구 소제목 (>)",
            "ok": quotes >= 2,
            "count": quotes,
            "need": "2개 이상",
            "detail": "%d개" % quotes if quotes else "인용구 소제목이 없습니다",
        }
    )

    images = count_placeholders(lines)
    if general_mode:
        image_need = 1
    elif theme_mode and len(stock_name_list(stock_quotes)) < 2:
        image_need = 2  # 종목 1개면 차트+재무제표 자리 2곳으로 충분
    else:
        image_need = 3
    items.append(
        {
            "key": "images",
            "label": "[사진/차트 위치]",
            "ok": images >= image_need,
            "count": images,
            "need": "%d곳 이상" % image_need,
            "detail": "%d곳" % images if images else "사진·차트 자리가 없습니다",
        }
    )

    internal = find_internal_links(text, links)
    blog_only = [u for u in internal if "blog.naver.com" in u or ".blog.me" in u]
    items.append(
        {
            "key": "links",
            "label": "내부 링크",
            "ok": bool(blog_only),
            "count": len(blog_only),
            "need": "1개 이상",
            "detail": "%d개" % len(blog_only) if blog_only else ("다른 링크만 있습니다" if internal else "내부 링크가 없습니다"),
        }
    )

    ending_ok = FIXED_ENDING_HEAD in text and FIXED_ENDING_TAIL in text
    items.append(
        {
            "key": "ending",
            "label": "고정 엔딩",
            "ok": ending_ok,
            "count": 1 if ending_ok else 0,
            "need": "시장은 흔들려도, 기준은 흔들리지 맙시다",
            "detail": "포함" if ending_ok else "고정 엔딩 문장이 없습니다",
        }
    )

    disclaimer_ok = bool(DISCLAIMER_RE.search(text))
    items.append(
        {
            "key": "disclaimer",
            "label": "면책 문구",
            "ok": disclaimer_ok,
            "count": 1 if disclaimer_ok else 0,
            "need": "매수·매도 추천이 아닙니다",
            "detail": "포함" if disclaimer_ok else "면책 한 줄이 없습니다",
        }
    )

    # v1.0.12) 1~3위 공식 — 비교표 1개 (설계도로 중간에 옮겼여도 통과)
    # v1.0.19) 📝 일반 모드에서는 표를 강제하지 않는다 → 점검 항목 자체를 만들지 않는다
    tables = find_markdown_tables(lines)
    filled = [line for line in lines if str(line).strip()]
    table_ok = False
    table_detail = "비교표가 없습니다"
    if tables:
        first_table = tables[0]
        pos = len([line for line in lines[: first_table["start"]] if str(line).strip()])
        near_top = max(18, int(len(filled) * 0.45))
        mid = max(near_top, int(len(filled) * 0.6))
        if first_table["columns"] < 2 or first_table["rows"] < 1:
            table_detail = "표가 %d칸·%d행입니다 (2칸·1행 이상)" % (first_table["columns"], first_table["rows"])
        elif pos <= near_top:
            table_ok = True
            table_detail = "도입 직후 %d칸 × %d행" % (first_table["columns"], first_table["rows"])
        elif pos <= mid:
            table_ok = True
            table_detail = "중간 배치 %d칸 × %d행" % (first_table["columns"], first_table["rows"])
        else:
            table_detail = "표가 맨 아래(%d번째 줄)로 밀렸습니다 — 위로 올려 주세요" % (pos + 1)
    # v1.0.19) 테마·일반 모드에서는 표 없음이 정상 — 비교표 점검 항목을 만들지 않는다
    if not mode_key:
        items.append(
            {
                "key": "table",
                "label": "비교표",
                "ok": table_ok,
                "count": len(tables),
                "need": "표 1개 (도입 직후 또는 설계도 위치)",
                "detail": table_detail,
            }
        )

    # v1.0.12) 1~3위 공식 — 맨 아래 Q&A 2개 이상
    # v1.0.14) Q&A는 기본으로 넣지 않는다 → 설정이 없고 본문에도 없으면 점검 항목을 만들지 않는다
    qa = count_qa_pairs(lines)
    faq = faq_mode(faq)
    if faq != "none" or qa["questions"]:
        qa_low = qa["start"] is None or qa["start"] >= len(lines) * 0.5
        qa_ok = qa["pairs"] >= 2 and qa_low
        if qa_ok:
            qa_detail = "Q %d개 · 하단" % qa["questions"]
        elif not qa["questions"]:
            qa_detail = "Q&A 넣기로 했는데 자주 묻는 질문이 없습니다"
        elif qa["pairs"] < 2:
            qa_detail = "Q %d개뿐입니다 (2개 이상)" % qa["pairs"]
        else:
            qa_detail = "Q&A가 본문 중간에 있습니다 — 맨 아래로"
        items.append(
            {
                "key": "qa",
                "label": "하단 Q&A",
                "ok": qa_ok,
                "count": qa["questions"],
                "need": "Q&A 2개 이상",
                "detail": qa_detail,
            }
        )

    # v1.0.14) 전 종목 반영 — 표와 본문에 전달된 종목이 다 들어갔는지 (종목이 2개 이상일 때만)
    # v1.0.19) 📝 일반 모드에서는 종목 개별 풀이를 강제하지 않는다
    stock_names = stock_name_list(stock_quotes)
    if len(stock_names) >= 2 and not general_mode:
        coverage = stock_coverage(text, stock_quotes, table_required=not theme_mode)
        stock_item = stock_check_item(coverage)
        if stock_item:
            items.append(stock_item)

    # v1.0.19) 🔥 테마 글 — 맨 아래 📌 3대 칼럼 박스에 설정된 링크가 다 들어갔는지
    if theme_mode and pinned_enabled(pinned):
        box = find_pinned_box(text, pinned)
        if box["total"]:
            if box["ok"]:
                box_detail = "링크 %d / %d개" % (len(box["found"]), box["total"])
            elif box["found"]:
                box_detail = "링크 %d / %d개 — %s 빠짐" % (
                    len(box["found"]),
                    box["total"],
                    box["missing"][0],
                )
            else:
                box_detail = "📌 3대 칼럼 박스가 없습니다 (맨 하단)"
            items.append(
                {
                    "key": "pinned",
                    "label": "하단 3대 칼럼 박스",
                    "ok": box["ok"],
                    "count": len(box["found"]),
                    "need": "%d개 링크 고정 삽입" % box["total"],
                    "detail": box_detail,
                }
            )

    # v1.0.15) 반복 클리셰·문체 샘플 문장 복사·불확실 수치 누출 점검
    cliches = find_cliche_phrases(text)
    items.append(
        {
            "key": "cliche",
            "label": "AI 클리셰 문형",
            "ok": not cliches,
            "count": len(cliches),
            "need": "예고·반전 문장 없이",
            "detail": ("발견: " + " / ".join(cliches[:3])) if cliches else "예고·반전 클리셰 없음",
        }
    )
    style_list = [s for s in (styles or []) if isinstance(s, dict)]
    if style_list:
        copied = copied_style_sentences(text, style_list)
        items.append(
            {
                "key": "style_copy",
                "label": "과거 글 문장 복사",
                "ok": not copied,
                "count": len(copied),
                "need": "문체만 참고 · 문장 복사 금지",
                "detail": ("과거 글 문장이 그대로 있습니다: " + copied[0][:40]) if copied else "모두 새로 쓴 문장",
            }
        )
    ai_endings = find_ai_endings(text)
    items.append(
        {
            "key": "ai_ending",
            "label": "AI 교과서 어미",
            "ok": not ai_endings,
            "count": len(ai_endings),
            "need": "~거든요·~더라고요·~죠·~봅니다·~네요",
            "detail": ("발견: " + " / ".join(ai_endings[:4])) if ai_endings else "사람 말투 어미",
        }
    )
    if str(memo or "").strip():
        leaked = leaked_uncertain_numbers(text, memo, news_text)
        items.append(
            {
                "key": "uncertain_number",
                "label": "불확실 수치 차단",
                "ok": not leaked,
                "count": len(leaked),
                "need": "기사에 확인된 수치만",
                "detail": ("‘?’로 적은 숫자가 본문에 있습니다: " + ", ".join(leaked)) if leaked else "기사에 없는 추측 수치 없음",
            }
        )

    # 배지) 리스크·반전 변수 블록 — 통과·실패에는 넣지 않고 알려만 준다
    risk = find_risk_block(lines)
    risk_ok = bool(risk and risk["items"] >= 2)
    if risk_ok:
        risk_detail = "%d가지 조건" % risk["items"]
    elif risk:
        risk_detail = "조건이 %d개입니다 (2~3가지)" % risk["items"]
    else:
        risk_detail = "‘이런 경우엔 얘기가 달라집니다’ 블록 없음"
    badges = [
        {"key": "risk", "label": "리스크 변수 블록", "ok": risk_ok, "detail": risk_detail},
    ]
    if theme_mode:
        badges.append(
            {"key": "mode", "label": "🔥 테마·관련주 글", "ok": True, "detail": "3단 양식 — 최신·과거 뉴스 도입 · 비교표 없이 전 종목 번호 소제목 · 맨 하단 3대 칼럼 박스"}
        )
    elif general_mode:
        badges.append(
            {"key": "mode", "label": "📝 일반 경제·투자 글", "ok": True, "detail": "표·종목 강제 없음 — 서술형 칼럼"}
        )

    passed = len([item for item in items if item["ok"]])
    return {
        "items": items,
        "badges": badges,
        "passed": passed,
        "total": len(items),
        "score": int(round(passed / float(len(items)) * 100)) if items else 0,
        "ok": passed == len(items),
        "title_set": bool(str(title or "").strip()),
        "tags": len(tags or []) if isinstance(tags, (list, tuple)) else 0,
        "mode": mode_key,
    }


THUMB_MAX_LINE = 20


def _thumb_pair_from_text(text):
    """'첫 줄 / 둘째 줄' 또는 줄바꿈으로 된 썸네일 문구를 (line1, line2) 로 나눈다."""
    raw = str(text or "").strip().strip('"').strip("'").strip()
    raw = re.sub(r"^[-*\d.)\s]+", "", raw)
    if "\n" in raw:
        parts = [p.strip() for p in raw.split("\n") if p.strip()]
    elif " / " in raw:
        parts = [p.strip() for p in raw.split(" / ") if p.strip()]
    elif "|" in raw:
        parts = [p.strip() for p in raw.split("|") if p.strip()]
    else:
        parts = [raw] if raw else []
    if not parts:
        return None
    line1 = parts[0][:THUMB_MAX_LINE].strip()
    line2 = parts[1][:THUMB_MAX_LINE].strip() if len(parts) > 1 else ""
    if not line1:
        return None
    return {"line1": line1, "line2": line2}


def parse_thumb_options(raw):
    """Gemini 응답의 썸네일 문구를 최대 2안으로 정리한다. (dict/list/str 모두 허용)"""
    if isinstance(raw, dict):
        if any(k in raw for k in ("line1", "first", "top", "head", "text", "copy")):
            raw = [raw]
        else:
            # {"1": {...}, "2": {...}} 형태로 오는 경우
            raw = list(raw.values())
    if isinstance(raw, str):
        return [p for p in [_thumb_pair_from_text(raw)] if p][:2]
    if not isinstance(raw, list):
        return []
    out = []
    for item in raw:
        pair = None
        if isinstance(item, dict):
            line1 = str(item.get("line1") or item.get("first") or item.get("top") or item.get("head") or "").strip()
            line2 = str(item.get("line2") or item.get("second") or item.get("bottom") or item.get("sub") or "").strip()
            if line1:
                pair = {"line1": line1[:THUMB_MAX_LINE], "line2": line2[:THUMB_MAX_LINE]}
            elif item.get("text") or item.get("copy"):
                pair = _thumb_pair_from_text(item.get("text") or item.get("copy"))
        elif isinstance(item, (list, tuple)) and item:
            pair = _thumb_pair_from_text(" / ".join(str(x) for x in item[:2]))
        elif isinstance(item, str):
            pair = _thumb_pair_from_text(item)
        if pair and pair["line1"] and pair not in out:
            out.append(pair)
        if len(out) >= 2:
            break
    return out


def _thumbs_from_text(raw):
    """JSON 파싱이 안 됐을 때 본문 텍스트에서 썸네일 문구를 건진다."""
    text = str(raw or "")
    match = re.search(r"##\s*썸네일[^\n]*\n([\s\S]{0,600})", text)
    if not match:
        return []
    out = []
    for line in match.group(1).split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith("##"):
            break
        pair = _thumb_pair_from_text(line)
        if pair:
            out.append(pair)
        if len(out) >= 2:
            break
    return out


# ---------------------------------------------------------------------------
# 상태 조회
# ---------------------------------------------------------------------------


def market_state():
    now = now_kst()
    if now.weekday() >= 5:
        return {"open": False, "label": "주말 · 종가 기준"}
    minutes = now.hour * 60 + now.minute
    if 9 * 60 <= minutes <= 15 * 60 + 30:
        return {"open": True, "label": "장중"}
    if minutes < 9 * 60:
        return {"open": False, "label": "장 시작 전"}
    return {"open": False, "label": "장 마감"}


def status_payload():
    # 화면(브라우저)이 처음 열릴 때 내 블로그 글을 한 번만 조용히 긁어온다 (논블로킹).
    start_auto_sync()
    # 정책·거시 속보도 켜져 있는 동안 15분마다 백그라운드에서 다시 모은다 (v1.0.5).
    start_macro_watch()
    cfg = get_config()
    nmode = naver_api_mode(cfg)
    naver_note = (
        "NAVER API HUB 방식입니다 — 검색 API 하루 25,000건 · 이번 달 775,000건 기준으로 쏩니다."
        if nmode == NAVER_MODE_APIHUB
        else "구 개발자센터(레거시) 키입니다 — 하루 25,000건 기준. 2027-06-30 이후에는 NAVER API HUB 키로 바꿔야 합니다."
    )
    return {
        "app": APP_NAME,
        "version": VERSION,
        "now": now_kst().strftime("%Y-%m-%d %H:%M"),
        "market": market_state(),
        "config": public_config(cfg),
        "usage": usage_summary(cfg),
        "styles": list_styles(),
        "links": cfg.get("links") or [],
        "links_sync": links_sync_state(),
        "macro": macro_watch_state(),
        "env": env_info(),
        "global_data": global_data_info(),
        "migration": dict(_MIGRATION_REPORT),
        "article_modes": [
            {"key": key, "label": ARTICLE_MODE_LABELS[key]} for key in ARTICLE_MODES
        ],
        "pinned_links": pinned_links_config(cfg),
        "naver_api_mode": nmode,
        # v1.0.26) AI 엔진 선택 — 화면이 '자동/Gemini/Groq' 중 무엇으로 도는지 보여 준다
        "ai_provider": ai_provider(cfg),
        "ai_provider_label": ai_provider_label(cfg),
        "ai_engines": list(ai_chain(cfg)),
        "ready": {
            "ai": has_ai(cfg),
            "gemini": has_gemini(cfg),
            "groq": has_groq(cfg),
            "searchad": has_searchad(cfg),
            "naver_open": has_naver_open(cfg),
            "unsplash": has_unsplash(cfg),
            "pexels": has_pexels(cfg),
        },
        "notes": {
            "gemini": "무료 한도 기본값은 하루 250회·분당 10회입니다. 실제 한도가 다르면 API 설정에서 숫자를 바꾸세요.",
            "groq": (
                "Groq 무료 플랜은 카드 없이 쓸 수 있고, 한도는 분당 30회·하루 1,000회·분당 8,000토큰·"
                "하루 200,000토큰입니다. 긴 원고(10종목 이상)는 분당 토큰 한도에 걸릴 수 있어 Gemini 가 낫습니다."
            ),
            "searchad": "검색광고 API 는 공식 일일 한도가 공개돼 있지 않아 호출 횟수만 표시합니다.",
            "naver_open": naver_note,
            "unsplash": "Unsplash Demo 앱은 시간당 50회 기준입니다 (Production 승인 시 5,000회).",
        },
    }


# ---------------------------------------------------------------------------
# API 처리
# ---------------------------------------------------------------------------


def api_keywords(body):
    cfg = get_config()
    keyword = re.sub(r"\s+", " ", str(body.get("keyword") or "")).strip()
    if not keyword:
        raise ApiError("키워드를 입력해 주세요.")
    deep = body.get("deep", True) is not False
    mode = article_mode(body.get("mode"))   # v1.0.32) 화면이 보내는 글 모드(theme/general)
    result = {
        "keyword": keyword,
        "rows": [],
        "posts": [],
        "total": 0,
        "warnings": [],
        "hidden": [],
        "hidden_count": 0,
        "noise_count": 0,
        "off_topic_count": 0,
        "topics": keyword_topic_words(keyword),
        # v1.0.29) 표를 읽지 않아도 바로 쓸 키워드 1개 + 한 줄 이유
        "recommended_keyword": "",
        "recommended_reason": "",
        "recommended": None,
        # v1.0.29) 상위 1~3위 본문 해부(로컬) — 화면용 2~3줄 · 글별 구조
        "competitor_summary": None,
        "autocomplete": [],
        "seeds": [],
        # v1.0.32) 이 분석을 부를 때 화면이 알려준 글 모드
        "mode": mode,
        # v1.0.6) 검색광고에 실제로 보낸 hintKeywords (공백·구두점 없음)
        "searchad_hints": sanitize_hint_keywords(keyword),
        "ready": {"searchad": has_searchad(cfg), "naver_open": has_naver_open(cfg)},
    }

    if has_searchad(cfg):
        # 1) 네이버 검색창 자동완성 — 실패해도 분석은 계속된다
        autocomplete = []
        try:
            autocomplete = fetch_naver_autocomplete(keyword)
        except ApiError as exc:
            result["warnings"].append(
                "네이버 자동완성을 못 읽었습니다(%s). 검색광고 연관어만으로 분석합니다." % exc.message
            )
        result["autocomplete"] = autocomplete[:12]
        result["seeds"] = [
            hint for group in keyword_hint_groups(keyword, autocomplete, mode) for hint in group
        ]

        # 2) 자동완성·주식 시드까지 넘겨 검색량 조회 → 관련도 순으로 정렬·필터
        raw_rows, expand_warnings = fetch_keyword_rows(cfg, keyword, autocomplete, mode)
        result["warnings"].extend(expand_warnings)
        ranked = rank_keyword_rows(raw_rows, keyword, limit=40, autocomplete=autocomplete)
        result["rows"] = ranked["rows"]
        result["hidden"] = ranked["hidden"][:30]
        result["hidden_count"] = ranked["hidden_count"]
        result["noise_count"] = ranked["noise_count"]
        result["off_topic_count"] = ranked.get("off_topic_count") or 0
        result["topics"] = ranked.get("topics") or result["topics"]
    else:
        result["warnings"].append(
            "검색광고 키가 없어 검색량·세부키워드를 건너뜁니다. [API 설정]에서 넣으면 켜집니다."
        )

    if has_naver_open(cfg):
        blog = fetch_blog_search(cfg, keyword, display=3)
        parsed = parse_blog_items(blog)
        result["posts"] = parsed["items"]
        result["total"] = parsed["total"]
        for row in result["posts"]:
            row["excerpt"] = ""
        if deep and result["posts"]:
            # v1.0.29) 글마다 1,200자 → 7,000자. HTTP 요청 수는 그대로(3회)다.
            limit = max(TOP_POST_BODY_LIMIT, int((cfg.get("options") or {}).get("excerpt_chars") or 0))
            with ThreadPoolExecutor(max_workers=3) as pool:
                futures = [
                    pool.submit(fetch_blog_excerpt, p["link"], limit) for p in result["posts"]
                ]
                for p, fut in zip(result["posts"], futures):
                    try:
                        p["excerpt"] = fut.result(timeout=12)
                    except Exception:  # noqa: BLE001
                        p["excerpt"] = ""
            # v1.0.29) 상위 1~3위 본문 해부 — 파이썬만으로. AI 추가 호출 0회.
            for post in result["posts"]:
                post["analysis"] = analyze_top_post_text(
                    post.get("excerpt") or "", post.get("title") or "", keyword
                )
            _, analysis_summary = build_competitor_analysis(result["posts"], keyword)
            result["competitor_summary"] = analysis_summary
    else:
        result["warnings"].append(
            "%s 키가 없어 문서 수·상위 1~3위·최신 뉴스를 건너뜁니다."
            % NAVER_API_MODE_LABELS.get(naver_api_mode(cfg), "네이버 검색 API")
        )

    # 세부키워드 경쟁률(문서 수) — 관련도 상위 10개만
    if result["rows"] and has_naver_open(cfg):
        for row in result["rows"][:10]:
            try:
                row["docs"] = int(fetch_blog_search(cfg, row["keyword"], display=1).get("total") or 0)
            except ApiError:
                row["docs"] = None
            if row.get("docs") and row.get("total"):
                row["ratio"] = round(row["docs"] / float(row["total"]), 1)
    for row in result["rows"]:
        if row.get("ratio") is None and row.get("docs") and row.get("total"):
            row["ratio"] = round(row["docs"] / float(row["total"]), 1)

    # v1.0.29) 표 맨 위에 바로 쓸 세부 키워드 1개 — 문서수·경쟁률까지 채운 뒤에 고른다 (AI 0회)
    if result["rows"]:
        pick = recommend_keyword(result["rows"], keyword, result["topics"], autocomplete=autocomplete)
        result["recommended"] = pick
        result["recommended_keyword"] = pick.get("keyword") or ""
        result["recommended_reason"] = pick.get("reason") or ""

    # 최신 뉴스 3~5건 — AI 원고에도 같은 목록이 들어간다. 실패해도 분석은 그대로 간다.
    result["news"] = []
    if has_naver_open(cfg):
        try:
            news_payload = fetch_news_search(cfg, keyword, display=5, sort="date")
            result["news"] = parse_news_items(news_payload)[:5]
        except ApiError as exc:
            result["warnings"].append(
                "최신 뉴스를 못 가져왔습니다(%s). 키워드 분석·원고는 뉴스 없이 그대로 진행됩니다."
                % exc.message
            )
    result["usage"] = usage_summary(cfg)
    return result


def _safe_quote(query):
    """병렬 조회용 — 종목 하나 실패해도 전체를 죽이지 않는다."""
    try:
        return query, fetch_stock_quote(query), None
    except ApiError as e:
        return query, None, e


def api_stocks(body):
    queries = body.get("queries")
    if isinstance(queries, str):
        queries = re.split(r"[,\n]+", queries)
    quotes, errors = [], []
    # v1.0.7) 관련주를 한 번에 여러 개 넣을 수 있도록 10 → 25 (병렬 조회로 기다리는 시간도 줄인다)
    wanted = [str(x).strip() for x in (queries or []) if str(x).strip()][:25]
    if wanted:
        with ThreadPoolExecutor(max_workers=min(6, len(wanted))) as pool:
            for query, quote, err in pool.map(_safe_quote, wanted):
                if quote:
                    quotes.append(quote)
                else:
                    errors.append(
                        {"query": query, "message": err.message if err else "종목 시세를 읽지 못했습니다."}
                    )
    return {
        "quotes": quotes,
        "errors": errors,
        "block": stock_prompt_block(quotes),
        "usage": usage_summary(),
        "market": market_state(),
    }


def api_related_stocks(body):
    """③번 [🔍 관련주 자동 찾기] — 테마명을 받아 관련 종목·시세를 돌려준다."""
    body = body if isinstance(body, dict) else {}
    theme = str(body.get("theme") or body.get("query") or body.get("keyword") or "").strip()
    limit = body.get("limit") or 20
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 20
    return discover_related_stocks(theme, limit=limit)


def api_blueprint(body):
    """[✨ 제목·글 구조 먼저 추천받기] — 원고 생성 전 설계도만 만든다. (v1.0.12)"""
    cfg = get_config()
    body = body if isinstance(body, dict) else {}
    keyword = str(body.get("keyword") or "").strip()
    if not keyword:
        raise ApiError("먼저 주제(키워드)를 정해 주세요. 1단계에서 세부키워드를 클릭하면 자동으로 들어갑니다.")
    quotes = [q for q in (body.get("quotes") or []) if isinstance(q, dict)]
    news = [n for n in (body.get("news") or []) if isinstance(n, dict)]
    faq = faq_mode(body.get("faq"))
    # v1.0.19) 글 모드 — 안 보내면 v1.0.18 방식 그대로
    mode = article_mode(body.get("mode"))
    # v1.0.15) 설계도도 '내 생각' 이슈의 실제 기사를 보고 제목·구조를 짜게 한다
    issue_news = body.get("issueNews")
    if not (isinstance(issue_news, dict) and issue_news.get("queries")):
        try:
            issue_news = fetch_issue_news_facts(cfg, body.get("memo") or "", keyword)
        except Exception:  # noqa: BLE001 — 뉴스 검색이 실패해도 설계도는 만든다
            issue_news = {"queries": [], "items": [], "sources": [], "warnings": []}
    ctx = {
        "keyword": keyword,
        "subKeywords": body.get("subKeywords") or [],
        "posts": body.get("posts") or [],
        "quotes": quotes,
        "news": news,
        "memo": body.get("memo") or "",
        "faq": faq,
        "mode": mode,
        "issueNews": issue_news if isinstance(issue_news, dict) else {},
    }
    base = default_blueprint(keyword, quotes, faq=faq, mode=mode or None)
    base["keyword"] = keyword
    base["mode"] = mode
    base["issue_news"] = ctx["issueNews"]
    if not has_ai(cfg):
        base["fallback"] = True
        base["warning"] = (
            "AI 키가 없어 기본 설계도로 보여드립니다. [API 설정]에서 Gemini 또는 Groq(무료) 키를 넣으면 "
            "주제에 맞춰 다시 짜 줍니다."
        )
        base["usage"] = usage_summary(cfg)
        return base
    try:
        raw = call_ai(cfg, build_blueprint_prompt(ctx, cfg), timeout=120)
        parsed = parse_blueprint(raw)
        if not parsed:
            raise ApiError("설계도 응답을 이해하지 못했습니다.", 502)
        plan = normalize_blueprint(parsed, keyword, quotes, faq=faq, mode=mode or None)
    except Exception as exc:  # noqa: BLE001 — 설계도가 실패해도 화면은 기본 구조로 이어간다
        plan = base
        plan["fallback"] = True
        plan["warning"] = "설계도를 만들지 못해 기본 구조로 보여드립니다. (%s)" % str(exc)[:120]
    plan["keyword"] = keyword
    plan["mode"] = mode
    plan["issue_news"] = ctx["issueNews"]
    plan["usage"] = usage_summary(cfg)
    return plan


def prepare_generation_context(body, cfg=None):
    """원고 생성 요청(body) → 프롬프트 재료(ctx) (v1.0.31).

    `/api/generate` 와 `[📋 Gemini용 프롬프트 복사]`(`/api/copy-prompt`)가 **같은 재료**로
    같은 프롬프트를 만들도록 한 곳에 모았습니다. AI 호출은 하지 않습니다.
    (뉴스·이슈 팩트가 비어 있으면 지금처럼 네이버 검색으로 한 번 채웁니다)
    """
    cfg = cfg or get_config()
    # v1.0.19) 🔥 테마(기본) / 📝 일반 — 화면이 항상 보낸다. 없으면 v1.0.18 방식.
    mode = article_mode(body.get("mode"))
    general_mode = mode == ARTICLE_MODE_GENERAL
    keyword = str(body.get("keyword") or "").strip()
    if not keyword:
        raise ApiError("먼저 주제(키워드)를 정해 주세요. 1단계에서 세부키워드를 클릭하면 자동으로 들어갑니다.")
    style_names = body.get("styleNames") or []
    if isinstance(style_names, str):
        style_names = [style_names]
    styles = []
    for name in style_names[:3]:
        try:
            styles.append({"name": name, "text": read_style(name)[:6000]})
        except ApiError:
            continue

    quotes = list(body.get("quotes") or [])
    if not quotes and body.get("stockQueries"):
        queries = body.get("stockQueries")
        if isinstance(queries, str):
            queries = re.split(r"[,\n]+", queries)
        wanted = [str(x).strip() for x in queries if str(x).strip()][:25]
        if wanted:
            with ThreadPoolExecutor(max_workers=min(6, len(wanted))) as pool:
                for _query, quote, _err in pool.map(_safe_quote, wanted):
                    if quote:
                        quotes.append(quote)
    quotes = quotes or []

    news = body.get("news")
    if not isinstance(news, list) or not news:
        news = []
        if has_naver_open(cfg):
            try:
                news = parse_news_items(fetch_news_search(cfg, keyword, display=4, sort="date"))[:4]
            except ApiError:
                news = []
    news = [item for item in news if isinstance(item, dict)][:5]

    # v1.0.15) '내 생각' 이슈로 실제 뉴스 팩트를 먼저 검색한다 (화면이 미리 찾아 둠 결과가 있으면 그걸 쓴다)
    issue_news = body.get("issueNews")
    if not (isinstance(issue_news, dict) and issue_news.get("queries")):
        try:
            issue_news = fetch_issue_news_facts(cfg, body.get("memo") or "", keyword)
        except Exception as exc:  # noqa: BLE001 — 뉴스 검색이 실패해도 원고 생성은 그대로
            issue_news = {"queries": [], "items": [], "sources": [], "warnings": [str(exc)[:120]]}
    issue_text = " ".join(
        str(item.get("title") or "") + " " + str(item.get("description") or "")
        for item in (issue_news.get("items") or [])
        if isinstance(item, dict)
    )

    ctx = {
        "keyword": keyword,
        "subKeywords": body.get("subKeywords") or [],
        "posts": body.get("posts") or [],
        "total": body.get("total"),
        "quotes": quotes,
        "news": news,
        "memo": body.get("memo") or "",
        "links": body.get("links") or cfg.get("links") or [],
        "styles": styles,
        "mode": mode,
        # v1.0.12) 설계도 + 수정·배치·추가 지시 (통합 입력창)
        "plan": normalize_blueprint(body.get("plan") or {}, keyword, quotes, fill=False, faq=body.get("faq"), mode=mode or None)
        if isinstance(body.get("plan"), dict) and body.get("plan")
        else {},
        "planNote": body.get("planNote") or "",
        "planTitle": body.get("planTitle") or "",
        # v1.0.14) 하단 Q&A — none(기본) / auto(AI 판단) / always(꼭)
        "faq": faq_mode(body.get("faq")),
        # v1.0.15) '내 생각' 이슈 실제 뉴스 팩트
        "issueNews": issue_news if isinstance(issue_news, dict) else {},
    }
    return {
        "cfg": cfg,
        "ctx": ctx,
        "mode": mode,
        "general_mode": general_mode,
        "keyword": keyword,
        "styles": styles,
        "quotes": quotes,
        "news": news,
        "issue_news": issue_news if isinstance(issue_news, dict) else {},
        "issue_text": issue_text,
    }


def api_generate(body):
    body = body if isinstance(body, dict) else {}
    prepared = prepare_generation_context(body)
    cfg = prepared["cfg"]
    ctx = prepared["ctx"]
    mode = prepared["mode"]
    general_mode = prepared["general_mode"]
    keyword = prepared["keyword"]
    styles = prepared["styles"]
    quotes = prepared["quotes"]
    news = prepared["news"]
    issue_news = prepared["issue_news"]
    issue_text = prepared["issue_text"]
    prompt = build_generation_prompt(ctx, cfg)
    # v1.0.31) Groq 로 부를 때는 8,000토큰 압축본을 쓴다 (Gemini 는 전체 프롬프트 · AI 호출 0회)
    compact_prompt = None
    compact_info = None
    if AI_PROVIDER_GROQ in ai_chain(cfg):
        compact_prompt, compact_info = build_compact_generation_prompt(ctx, cfg)
    # v1.0.14) 종목이 10개를 넘으면 출력 토큰을 32768 로 올려 표+개별 풀이가 잘리지 않게 한다
    quote_count = len(quote_dicts(quotes))
    # v1.0.15) Google Search Grounding — 지원하면 켜고, 거부하면 서버가 모은 뉴스 팩트로만 간다
    grounding_meta = {}
    raw = call_gemini_stock(
        cfg,
        prompt,
        quote_count,
        grounding=grounding_available(cfg),
        meta=grounding_meta,
        compact_prompt=compact_prompt,
    )
    parsed = parse_generation(raw)
    parsed["grounding"] = grounding_meta
    parsed["issue_news"] = {
        "queries": list(issue_news.get("queries") or []),
        "query_source": issue_news.get("query_source") or "",
        "relaxed_query": issue_news.get("relaxed_query") or "",
        "items": list(issue_news.get("items") or []),
        "sources": list(issue_news.get("sources") or []),
        "warnings": list(issue_news.get("warnings") or []),
        "uncertain": list(issue_news.get("uncertain") or []),
    }
    parsed["usage"] = usage_summary(cfg)
    parsed["prompt_chars"] = len(prompt)
    # v1.0.31) Groq 로 넘어갈 때 쓰는 압축본의 크기 — 화면·디버깅용(실제로 쓴 엔진만 의미 있음)
    parsed["prompt_chars_groq"] = len(compact_prompt) if compact_prompt else 0
    parsed["prompt_compact"] = compact_info or None
    parsed["styles_used"] = [s["name"] for s in styles]
    parsed["quotes"] = quotes
    parsed["news"] = news
    # v1.0.21) 원고 1편 = Gemini 1회 — 빠진 종목 사후 보완 호출을 자동으로 하지 않는다.
    #           프롬프트의 [전 종목 필수] 지시는 그대로 두고, 여기서는 빠진 종목만 세어 화면에 알린다.
    # v1.0.19) 📝 일반 모드에서는 종목 개별 풀이를 강제하지 않으므로 건너뛴다
    if general_mode:
        parsed["stock_check"] = None
    else:
        parsed["stock_check"] = stock_check_report(
            parsed.get("body") or "", quotes, table_required=(mode != ARTICLE_MODE_THEME)
        )
    # v1.0.10) 생성 직후 팩트·시세 자동 검증 — 숫자는 즉시 교정, 문장 모순은 경고
    body_text = parsed.get("body") or ""
    facts = None
    try:
        facts = verify_article_facts(cfg, body_text, quotes, find_new_stocks=True)
    except Exception as exc:  # noqa: BLE001 — 검증이 실패해도 원고는 그대로 돌려보낸다
        facts = None
        parsed["facts_error"] = str(exc)
    if facts:
        parsed["body"] = facts.get("body") or body_text
        parsed["quotes"] = facts.get("quotes") or quotes
        parsed["facts"] = facts
    # v1.0.14) 숫자 교정 뒤 본문 기준으로 ‘종목 반영: N / M개’를 다시 센다
    if isinstance(parsed.get("stock_check"), dict):
        final_coverage = stock_coverage(
            parsed.get("body") or "", quotes, table_required=(mode != ARTICLE_MODE_THEME)
        )
        parsed["stock_check"].update(
            {
                "coverage": final_coverage,
                "total": final_coverage["total"],
                "reflected": final_coverage["reflected"],
                "label": final_coverage["label"],
                "missing": list(final_coverage["missing"]),
                # 화면이 다시 점검을 요청할 때 ‘처음 넣은 종목’만 비교하게 한다
                "names": stock_name_list(quotes),
            }
        )
    parsed["checklist"] = build_homeplate_checklist(
        parsed.get("body") or "",
        title=(parsed.get("titles") or [""])[0],
        tags=parsed.get("tags") or [],
        links=ctx["links"],
        stock_quotes=quotes,
        faq=ctx.get("faq"),
        # v1.0.15) 반복 클리셰·샘플 문장 복사·사용자가 '?'로 적은 수치 누출 점검
        memo=ctx.get("memo") or "",
        styles=styles,
        news_text=issue_text,
        # v1.0.19) 모드별 점검 — 테마: 표·전 종목·3대 박스 / 일반: 표·종목 없이 칼럼
        mode=mode,
        pinned=cfg.get("pinned_links"),
    )
    # v1.0.21) 원고 1편 = Gemini 1회 — 생성 직후 자동 다듬기는 하지 않는다.
    #           [✨ 걸린 항목 자동 다듬기](POST /api/polish)를 누를 때만 1회 돕니다.
    parsed["polish"] = {
        "called": False,
        "applied": False,
        "fixed": [],
        "remaining": [],
        "message": AUTO_POLISH_SKIP_MESSAGE,
    }
    # v1.0.19) 🔥 테마 글 — 모델이 빠뜨린 📌 3대 칼럼 박스를 고정 엔딩 직전에 서버가 직접 넣는다
    parsed["mode"] = mode
    parsed["pinned_inserted"] = False
    if mode == ARTICLE_MODE_THEME and pinned_enabled(cfg.get("pinned_links")):
        new_body, inserted = ensure_pinned_link_box(parsed.get("body") or "", cfg.get("pinned_links"))
        if inserted:
            parsed["body"] = new_body
            parsed["pinned_inserted"] = True
            if isinstance(facts, dict):
                facts["body"] = new_body
            parsed["checklist"] = build_homeplate_checklist(
                new_body,
                title=(parsed.get("titles") or [""])[0],
                tags=parsed.get("tags") or [],
                links=ctx["links"],
                stock_quotes=quotes,
                faq=ctx.get("faq"),
                memo=ctx.get("memo") or "",
                styles=styles,
                news_text=issue_text,
                mode=mode,
                pinned=cfg.get("pinned_links"),
            )
    # v1.0.28) 발행 전 로컬 점검 — AI 0회, 최종 본문·대표 검색 제목 기준
    parsed["prepublish"] = prepublish_check(
        (parsed.get("titles") or [""])[0],
        parsed.get("body") or "",
        keyword=keyword,
    )
    return parsed


# v1.0.31) [📋 Gemini용 프롬프트 복사] — Gemini 웹에 붙여넣고, 답을 본문 칸에 되붙이는 왕복 안내
PASTE_GUIDE_BLOCK = """[붙여넣기 안내 — 이 지시문을 받은 쪽에 대한 요청]
- 본문 말투는 처음부터 끝까지 자연스러운 존댓말이다. `~했다`·`~이다`·`~본다`·`~된다`·`~있다`·`~한다` 같은 반말·평서체로 문장을 끝내지 않는다.
- 이 지시문에 대한 답은 위 [출력 형식]의 **JSON 객체 하나**로만 준다. 인사말·설명·코드블록(```) 없이 JSON만 답한다.
- 그 JSON을 Trader315 블로그 스튜디오 ⑤번 원고 결과의 **본문 칸에 그대로 붙여넣으면** 제목·본문·태그·썸네일 문구가 자동으로 나뉘어 들어간다. (AI 호출 0회 — 붙여넣기만으로 채워집니다)"""


def api_copy_prompt(body):
    """POST /api/copy-prompt — Gemini 웹(@trader315-blog-writer)에 붙여넣을 **전체 프롬프트** (v1.0.31).

    AI 호출은 0회입니다. `/api/generate` 와 **같은 재료·같은 함수**로 프롬프트를 만들어,
    화면에서 누른 [AI 원고 생성] 과 복사한 프롬프트가 달라지지 않게 합니다.
    (Gemini API·Groq 로 보낼 때는 압축본을 쓰지만, 복사용은 사람이 읽고 붙여넣을 전체본입니다)
    """
    body = body if isinstance(body, dict) else {}
    prepared = prepare_generation_context(body)
    cfg = prepared["cfg"]
    ctx = prepared["ctx"]
    prompt = build_generation_prompt(ctx, cfg)
    copy_prompt = prompt + "\n\n" + PASTE_GUIDE_BLOCK
    issue_news = prepared["issue_news"] or {}
    return {
        "ok": True,
        "prompt": copy_prompt,
        "chars": len(copy_prompt),
        "tokens_est": groq_prompt_tokens(copy_prompt),
        "keyword": prepared["keyword"],
        "mode": prepared["mode"],
        "styles_used": [s["name"] for s in prepared["styles"]],
        "news_count": len(prepared["news"]),
        "quote_count": len(quote_dicts(prepared["quotes"])),
        "issue_queries": list(issue_news.get("queries") or []),
        "usage": usage_summary(cfg),
    }


# ---------------------------------------------------------------------------
# 4-C) 원고 자동 사후 다듬기 (v1.0.16)
#   체크리스트가 느낌표로 잡아만 주고 고쳐 주지 않던 4가지를 원고 직후 1회 교정한다.
#   · AI 클리셰 문형 · AI 교과서 어미 · 과거 글 문장 복사 · 불확실 수치
#   표·종목 개수·전체 구조·이미 실측된 시총/거래대금은 절대 건드리지 않는다.
# ---------------------------------------------------------------------------

# v1.0.21) 원고 1편 = Gemini 1회 — 생성 직후 자동 다듬기를 돌리지 않는다.
AUTO_POLISH_SKIP_MESSAGE = (
    "자동 다듬기는 꺼져 있습니다(원고 1회 호출). 필요하면 [✨ 걸린 항목 자동 다듬기]를 눌러 1회만 고치세요."
)

# v1.0.16) 자동 다듬기 대상 — 체크리스트 항목 key (textbook/uncertain_num 은 별칭도 받는다)
POLISH_CANONICAL_KEYS = ("cliche", "ai_ending", "style_copy", "uncertain_number")
# v1.0.16) 다듬기는 창작이 아니라 교정 — 낮은 온도로 원문을 붙잡아 둔다
POLISH_TEMPERATURE = 0.35
POLISH_KEY_ALIASES = {
    "textbook": "ai_ending",
    "ai_textbook": "ai_ending",
    "uncertain_num": "uncertain_number",
    "uncertain": "uncertain_number",
}


def normalize_polish_key(key):
    """`textbook`·`uncertain_num` 같은 별칭을 체크리스트 표준 key 로 맞춘다."""
    text = str(key or "").strip()
    return POLISH_KEY_ALIASES.get(text, text)


def polish_target_items(checklist):
    """체크리스트에서 자동 다듬기 대상(4가지) 중 실패한 항목만 모은다."""
    out = []
    for item in (checklist or {}).get("items") or []:
        if not isinstance(item, dict):
            continue
        key = normalize_polish_key(item.get("key"))
        if key not in POLISH_CANONICAL_KEYS:
            continue
        if item.get("ok"):
            continue
        out.append(dict(item, key=key))
    return out


def needs_auto_polish(checklist):
    """체크리스트에 자동 다듬기 대상이 하나라도 걸렸는지."""
    return bool(polish_target_items(checklist))


def polish_issue_list(body, targets, styles=None, memo="", news_text=""):
    """걸린 항목에서 '실제로 고쳐야 할 문장·표현'만 뽑는다."""
    keys = [normalize_polish_key(t.get("key")) for t in targets or [] if isinstance(t, dict)]
    style_list = [s for s in (styles or []) if isinstance(s, dict)]
    text = str(body or "")
    issues = []
    if "cliche" in keys:
        phrases = find_cliche_phrases(text)
        if phrases:
            issues.append(
                {
                    "key": "cliche",
                    "label": "AI 클리셰 문형",
                    "phrases": phrases[:6],
                    "how": "예고·반전 문장은 지우고, 바로 앞뒤 사실 문장으로 자연스럽게 잇는다.",
                }
            )
    if "ai_ending" in keys:
        phrases = find_ai_endings(text)
        if phrases:
            issues.append(
                {
                    "key": "ai_ending",
                    "label": "AI 교과서 어미",
                    "phrases": phrases[:6],
                    "how": "뜻은 그대로 두고 사람이 말하듯 ~거든요·~더라고요·~죠·~봅니다·~네요 로 맺는다.",
                }
            )
    if "style_copy" in keys and style_list:
        sentences = copied_style_sentences(text, style_list)
        if sentences:
            issues.append(
                {
                    "key": "style_copy",
                    "label": "과거 글 문장 복사",
                    "phrases": sentences[:3],
                    "how": "과거 글에서 그대로 온 문장은 이번 주제의 사실로 새로 쓴다(말투만 닮게).",
                }
            )
    if "uncertain_number" in keys and str(memo or "").strip():
        numbers = leaked_uncertain_numbers(text, memo, news_text)
        if numbers:
            issues.append(
                {
                    "key": "uncertain_number",
                    "label": "불확실 수치",
                    "phrases": numbers[:5],
                    "how": "기사에서 확인되지 않은 숫자는 빼고, 기사에 있는 숫자로 바꾸거나 숫자 없이 다시 쓴다.",
                }
            )
    return issues


POLISH_PROTECTED_PREFIXES = ("|", ">", "[", "#", "※", "```")


def _polish_line_protected(line):
    """표 줄·소제목·사진 자리·링크·엔딩·면책은 교정 대상에서 뺀다."""
    text = str(line or "").strip()
    if not text:
        return True
    if text.startswith(POLISH_PROTECTED_PREFIXES):
        return True
    if "blog.naver.com" in text or "http://" in text or "https://" in text:
        return True
    if FIXED_ENDING_HEAD in text or FIXED_ENDING_TAIL in text:
        return True
    if "매수·매도 추천이 아닙니다" in text:
        return True
    return False


def _polish_find(text, old):
    """원고에서 old 를 찾는다 — 띄어쓰기·따옴표·말줄임표가 조금 달라도 같은 문장으로 본다.

    (찾은 문자열, 원고에서의 시작 위치). 못 찾으면 ("", -1).
    """
    for candidate in _polish_candidates(old):
        found, pos = _polish_find_once(text, candidate)
        if pos >= 0:
            return found, pos
    return "", -1


def _polish_candidates(old):
    """Gemini 가 문장을 감싼 따옴표·끝 문장부호를 붙였을 때를 대비한 후보들 (v1.0.17)."""
    text = str(old or "").strip()
    out = []
    for candidate in (text, text.strip("\"'“”‘’`"), text.rstrip(" .,!?:;…")):
        candidate = str(candidate or "").strip()
        if candidate and candidate not in out:
            out.append(candidate)
    return out


def _polish_compact(value):
    """따옴표·공백 차이를 지운 비교용 문자열과, 각 글자가 원문 어디였는지 위치표 (v1.0.17)."""
    chars, index = [], []
    for i, ch in enumerate(str(value or "")):
        if ch.isspace():
            continue
        chars.append(ch)
        index.append(i)
    return "".join(chars), index


def _polish_find_once(text, old):
    if not old:
        return "", -1
    pos = text.find(old)
    if pos >= 0:
        return old, pos
    parts = [part for part in old.split() if part]
    if len(parts) >= 2:
        pattern = re.compile(r"\s+".join(re.escape(part) for part in parts))
        match = pattern.search(text)
        if match:
            return match.group(0), match.start()
    # v1.0.17) 띄어쓰기·따옴표 모양이 달라도 글자만 같으면 같은 문장으로 본다
    body_key, index = _polish_compact(text)
    old_key, _ = _polish_compact(old)
    if len(old_key) < 4:
        return "", -1
    at = body_key.find(old_key)
    if at < 0:
        return "", -1
    start = index[at]
    end = index[at + len(old_key) - 1] + 1
    # 단어 중간에서 잘린 우연한 일치(예: '중요합니다' 만 같은 경우)는 문장이 아니므로 버린다
    before = text[start - 1] if start > 0 else ""
    after = text[end] if end < len(text) else ""
    if (before and before.isalnum()) or (after and after.isalnum()):
        return "", -1
    return text[start:end], start


def _polish_pick(mapping, keys):
    """딕셔너리에서 keys 순서대로 첫 번째 비지 않은 문자열을 꺼낸다 (v1.0.17)."""
    if not isinstance(mapping, dict):
        return ""
    for key in keys:
        value = mapping.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


POLISH_OLD_KEYS = ("old", "before", "original", "from", "find", "source", "old_text", "original_text")
POLISH_NEW_KEYS = (
    "new",
    "after",
    "replacement",
    "rewrite",
    "to",
    "fixed",
    "new_text",
    "suggested",
    "suggestion",
)


def normalize_polish_replacements(data):
    """Gemini 응답에서 {old, new} 교체 목록을 최대한 뽑아낸다 (v1.0.17).

    `replacements` 대신 `edits`·`changes`·`fixes` 로 오거나, {"원문": "고친 문장"} 맵으로 오거나,
    ["원문", "고친 문장"] 짝으로 와도 받아준다.
    """
    entries = data
    if isinstance(data, dict):
        entries = None
        for key in (
            "replacements",
            "replace",
            "edits",
            "changes",
            "fixes",
            "corrections",
            "pairs",
            "items",
            "sentences",
        ):
            if key in data:
                entries = data.get(key)
                break
        if entries is None:
            if _polish_pick(data, POLISH_OLD_KEYS):
                entries = [data]
            else:
                # {"원문": "고친 문장"} 맵 모양
                entries = {k: v for k, v in data.items() if isinstance(v, str)}
    if isinstance(entries, str):
        # {"replacements": "[{...}]"} 처럼 문자열로 한 번 더 감싸서 오는 경우
        loaded = _loads_json_object(entries)
        if loaded is None:
            try:
                loaded = json.loads(_strip_json_fence(entries))
            except ValueError:
                loaded = None
        return normalize_polish_replacements(loaded) if loaded is not None else []
    if isinstance(entries, dict):
        if _polish_pick(entries, POLISH_OLD_KEYS):
            entries = [entries]
        else:
            entries = [{"old": k, "new": v} for k, v in entries.items() if isinstance(v, str)]
    out = []
    for item in entries or []:
        if isinstance(item, dict):
            old = _polish_pick(item, POLISH_OLD_KEYS)
            new = _polish_pick(item, POLISH_NEW_KEYS)
            if old and new:
                out.append({"old": old, "new": new})
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            old, new = str(item[0] or "").strip(), str(item[1] or "").strip()
            if old and new:
                out.append({"old": old, "new": new})
    return out


def _unescape_json_string(value):
    try:
        return json.loads('"%s"' % value)
    except ValueError:
        return str(value or "").replace('\\n', "\n").replace('\\"', '"')


def parse_polish_reply(raw):
    """다듬기 응답 → [{old, new}] (v1.0.17).

    JSON 이 깨졌거나 객체가 아니라 목록·문자열로 와도, "old"/"new" 짝은 긁어서 살린다.
    """
    text = _strip_json_fence(raw)
    loaded = _loads_json_object(text)
    if loaded is not None:
        found = normalize_polish_replacements(loaded)
        if found:
            return found
    try:
        loaded = json.loads(text)
    except ValueError:
        loaded = None
    if loaded is not None:
        found = normalize_polish_replacements(loaded)
        if found:
            return found
    pairs = re.findall(
        r'"?(?:old|before|original|from)"?\s*:\s*"((?:[^"\\]|\\.)*)"\s*,\s*'
        r'"?(?:new|after|replacement|rewrite|to)"?\s*:\s*"((?:[^"\\]|\\.)*)"',
        text,
        re.I,
    )
    out = []
    for old, new in pairs:
        old_text = _unescape_json_string(old).strip()
        new_text = _unescape_json_string(new).strip()
        if old_text and new_text:
            out.append({"old": old_text, "new": new_text})
    return out


def apply_polish_replacements(body, replacements):
    """Gemini 가 준 {old, new} 를 본문에 그대로 적용 → (본문, 적용, 건너뜀).

    표·소제목·사진 자리·링크·고정 엔딩·면책 문구를 건드리는 교체는 적용하지 않는다.
    """
    text = normalize_newlines(body)
    applied, skipped = [], []
    for item in replacements or []:
        if not isinstance(item, dict):
            continue
        old = str(item.get("old") or item.get("before") or "").strip()
        new = str(item.get("new") or item.get("after") or "").strip()
        if not old or not new or old == new:
            continue
        if _polish_line_protected(old) or _polish_line_protected(new.split("\n")[0]):
            skipped.append(old[:80])
            continue
        if "\n|" in new or "\n>" in new or "\n[" in new:
            skipped.append(old[:80])
            continue
        found, pos = _polish_find(text, old)
        if pos < 0:
            skipped.append(old[:80])
            continue
        # 문장 하나를 통째로 다시 쓰는 건 되지만, 원문의 2배를 넘는 교체는 구조를 흔든다
        if len(new) > len(found) * 2 + 80:
            skipped.append(old[:80])
            continue
        text = text[:pos] + new + text[pos + len(found):]
        applied.append({"old": found, "new": new})
    return text, applied, skipped


def polish_structure_signature(body, quotes=None):
    """자동 다듬기 전후 구조 지문 — 표·소제목·사진 자리·종목·엔딩·분량."""
    text = normalize_newlines(body)
    lines = text.split("\n")
    tables = find_markdown_tables(lines)
    return {
        "table_lines": [str(line).strip() for line in lines if str(line).strip().startswith("|")],
        "quote_lines": [str(line).strip() for line in lines if str(line).strip().startswith(">")],
        "tables": len(tables),
        "table_rows": sum(int(t.get("rows") or 0) for t in tables),
        "placeholders": count_placeholders(lines),
        "ending": FIXED_ENDING_HEAD in text and FIXED_ENDING_TAIL in text,
        "disclaimer": bool(DISCLAIMER_RE.search(text)),
        "stocks": (stock_coverage(text, quotes)["reflected"] if quotes else None),
        "chars": len(text),
    }


def polish_keeps_structure(before, after, quotes=None):
    """다듬은 원고가 표·종목·구조를 건드렸는지 → (지켰는지, 이유)."""
    a = polish_structure_signature(before, quotes)
    b = polish_structure_signature(after, quotes)
    if a["table_lines"] != b["table_lines"]:
        return False, "표가 바뀌었습니다"
    if a["quote_lines"] != b["quote_lines"]:
        return False, "인용구 소제목이 바뀌었습니다"
    if a["ending"] and not b["ending"]:
        return False, "고정 엔딩이 빠졌습니다"
    if a["disclaimer"] and not b["disclaimer"]:
        return False, "면책 문구가 빠졌습니다"
    if a["placeholders"] and b["placeholders"] < a["placeholders"]:
        return False, "사진·차트 자리가 빠졌습니다"
    if a["stocks"] is not None and b["stocks"] < a["stocks"]:
        return False, "종목이 빠졌습니다"
    if a["chars"] and not (0.85 <= b["chars"] / float(a["chars"]) <= 1.15):
        return False, "분량이 크게 달라졌습니다"
    return True, ""


def build_polish_prompt(body, issues, news_text="", dna="", quotes=None):
    """자동 다듬기 1회 호출용 프롬프트 — 걸린 문장만 바꾸는 교체 목록을 받는다."""
    parts = [
        "너는 네이버 블로그 원고의 마지막 사후 교정 담당이다. 아래 원고에서 걸린 문장만 최소한으로 고쳐 JSON 으로 돌려준다.",
        # v1.0.16) 교정 단계에서도 근거 없는 숫자·사실을 만들거나 남기지 않는다
        "[근거 없는 팩트·숫자 생성 절대 금지 — 최우선 원칙]\n"
        "- 이 원고의 모든 뉴스·계약·납품·수주·규모·금액·주가·시총·거래대금·실적 수치는 오직 아래 [실제 뉴스 팩트]와 [종목 수치]에 적힌 값만 맞다.\n"
        "- [실제 뉴스 팩트]·[종목 수치]에 없는 금액·계약·납품·수주·실적 수치·날짜는 지우거나 확인된 기사 팩트로 바꿔라. 그럴듯하게 추측해 남기지 않는다.\n"
        "- 고치는 과정에서도 새로운 숫자·사실을 만들어내지 않는다.",
        "[절대 건드리지 말 것]",
        "- 마크다운 표(| ... |) 줄: 행·칸·숫자를 하나도 바꾸지 않고 그대로 둔다. 새 행을 만들지도 않는다.",
        "- 종목 개수와 종목별 소제목(`> 종목명`), 종목별 문단 수",
        "- `>` 인용구 소제목의 순서와 문구, 문단 순서와 전체 구조",
        "- 이미 실측된 시총·거래대금 숫자 (아래 [종목 수치] 값 그대로 둔다. 다른 숫자로 바꾸지 않는다)",
        "- `[사진 위치: ...]` · `[차트 위치: ...]` 표시 줄",
        "- 내부 링크 URL 줄, 고정 엔딩(`> 시장은 흔들려도, 기준은 흔들리지 맙시다`), 마지막 면책 문구",
        "- 길이: 고친 뒤에도 원고 분량이 거의 같아야 한다(문장만 고치고, 문단을 통째로 빼지 않는다).",
        "[고칠 것 — 아래 걸린 항목만]",
    ]
    for index, issue in enumerate(issues, 1):
        parts.append(
            "%d) %s\n   - 걸린 표현: %s\n   - 고치는 법: %s"
            % (
                index,
                issue.get("label") or "",
                " / ".join(str(p) for p in issue.get("phrases") or []),
                issue.get("how") or "",
            )
        )
    parts.append(
        "%d) 근거 없는 숫자·사실: [실제 뉴스 팩트]·[종목 수치]에 없는 금액·계약·납품·수주·실적 수치는 지우거나 확인된 기사 팩트로 바꾼다. "
        "사용자가 '?'·'인가'로 적은 미검증 수치(예: 800억)도 기사에 없으면 반드시 빼거나 기사 수치로 대체한다."
        % (len(issues) + 1)
    )
    parts.append(
        "- 걸린 표현이 들어 있는 문장을 찾아, 그 문장만 새로 쓴다. 걸리지 않은 문장은 한 글자도 바꾸지 않는다.\n"
        "- 뜻·사실·숫자(실측값)는 그대로 유지한다. 없는 사실을 새로 만들지 않는다.\n"
        "- 사람이 말하듯 담백한 구어체(~거든요·~더라고요·~죠·~봅니다·~네요)로 맺고, 같은 어미를 연속 두 문장에 쓰지 않는다."
    )
    if str(news_text or "").strip():
        parts.append(
            "[실제 뉴스 팩트 — 숫자를 바꿀 때 이 안의 값만 쓴다]\n" + _short(str(news_text), 1500)
        )
    else:
        parts.append(
            "[실제 뉴스 팩트]\n- 없음. 기사에 확인되지 않은 금액·계약·납품·실적 수치는 빼고, 숫자 없이 문장을 다시 쓴다."
        )
    if quotes:
        try:
            quote_lines, _uses_month = stock_quote_lines(quotes)
        except Exception:  # noqa: BLE001 — 종목 줄 생성이 실패해도 교정은 그대로
            quote_lines = []
        if quote_lines:
            parts.append(
                "[종목 수치 — 실측값이므로 그대로 둔다]\n" + "\n".join(quote_lines[:30])
            )
    if str(dna or "").strip():
        parts.append("[내 말투 DNA — 고친 문장에 적용]\n" + _short(str(dna), 900))
    parts.append("[원고 본문]\n" + normalize_newlines(body))
    parts.append(
        "[출력 형식]\n코드블록 없이 JSON 객체 하나만 출력한다.\n"
        '{"replacements": [{"old": "원고에 있는 문장 그대로", "new": "고친 문장"}]}\n'
        "- old 는 원고에 있는 문장을 한 글자도 바꾸지 않고 그대로 복사한다(앞뒤 공백 제외).\n"
        "- 표 줄·소제목·사진 자리·링크·고정 엔딩·면책 문구는 old 에 넣지 않는다.\n"
        "- 한 항목은 문장 1~2개 단위로 넣고, 고칠 필요가 없는 문장은 넣지 않는다.\n"
        "- 고칠 것이 없으면 {\"replacements\": []} 만 출력한다."
    )
    return "\n\n".join(parts)


def auto_polish_draft(
    cfg,
    body,
    checklist=None,
    memo="",
    news_text="",
    styles=None,
    quotes=None,
    links=None,
    title="",
    tags=None,
    faq="none",
    dna="",
):
    """원고 직후 1회 자동 다듬기.

    체크리스트에 걸린 AI 클리셰·교과서 어미·과거 글 복사·불확실 수치만 Gemini 1회로 교정하고,
    표·종목 개수·구조·실측 수치가 그대로인지 확인한 뒤에만 본문을 바꾼다.
    """
    text = normalize_newlines(body)
    style_list = [s for s in (styles or []) if isinstance(s, dict)]
    quotes = quotes or []

    def _checklist(target_text):
        return build_homeplate_checklist(
            target_text,
            title=title or "",
            tags=tags or [],
            links=links or [],
            stock_quotes=quotes,
            faq=faq,
            memo=memo or "",
            styles=style_list,
            news_text=news_text or "",
        )

    if checklist is None:
        checklist = _checklist(text)
    result = {
        "ok": True,
        "called": False,
        "applied": False,
        "body": text,
        "checklist": checklist,
        "fixed": [],
        "remaining": [],
        "replaced": [],
        "skipped": [],
        "message": "",
    }
    if not str(text).strip():
        result.update({"ok": False, "message": "다듬을 본문이 비어 있습니다."})
        return result
    targets = polish_target_items(checklist)
    keys = [t["key"] for t in targets]
    result["targets"] = keys
    if not targets:
        result["message"] = "걸린 항목이 없습니다."
        return result
    issues = polish_issue_list(text, targets, styles=style_list, memo=memo, news_text=news_text)
    if not issues:
        result.update({"remaining": keys, "message": "고칠 문장을 찾지 못했습니다."})
        return result
    if not has_ai(cfg):
        result.update({
            "ok": False,
            "remaining": keys,
            "message": "AI API 키가 없어 자동 다듬기를 건너뛰었습니다. [API 설정]에서 Gemini 또는 Groq(무료) 키를 넣어 주세요.",
        })
        return result
    prompt = build_polish_prompt(
        text, issues, news_text=news_text, dna=dna or style_dna_text(cfg), quotes=quotes
    )
    result["called"] = True
    try:
        # 걸린 문장만 정확히 바꾸는 작업이라 온도를 낮춘다(창작 금지)
        raw = call_ai(cfg, prompt, timeout=120, temperature=POLISH_TEMPERATURE)
    except ApiError as exc:
        result.update({
            "ok": False,
            "remaining": keys,
            "message": "자동 다듬기 호출에 실패했습니다: %s" % getattr(exc, "message", str(exc)),
        })
        return result
    data = _loads_json_object(raw) or {}
    replacements = parse_polish_reply(raw) if raw else []
    if not replacements and isinstance(data.get("replacements"), list):
        replacements = data.get("replacements")
    new_body, applied, skipped = apply_polish_replacements(text, replacements)
    result["skipped"] = skipped[:5]
    if not applied:
        # v1.0.17) 비어 있을 때 이유를 말해 준다 — 수정안은 왔는데 원문과 안 맞은 건지, 아예 안 온 건지
        if skipped:
            message = (
                "AI가 준 수정안 %d개가 원고 문장과 맞지 않아 적용하지 못했습니다. "
                "잠시 뒤 [✨ 걸린 항목 자동 다듬기]를 한 번 더 눌러 주세요." % len(skipped)
            )
        else:
            message = "AI가 고칠 문장을 돌려주지 않았습니다."
        result.update({"remaining": keys, "message": message})
        return result
    keeps, reason = polish_keeps_structure(text, new_body, quotes)
    if not keeps:
        result.update({
            "ok": False,
            "remaining": keys,
            "message": "다듬은 원고가 표·구조를 건드려 되돌렸습니다(%s)." % reason,
        })
        return result
    after = _checklist(new_body)
    after_keys = [t["key"] for t in polish_target_items(after)]
    fixed = [key for key in keys if key not in after_keys]
    remaining = [key for key in keys if key in after_keys]
    message = "%d문장 자동 교정" % len(applied)
    if fixed:
        message += " · 해결: %s" % polish_labels(fixed)
    if remaining:
        message += " · 남음: %s" % polish_labels(remaining)
    result.update(
        {
            "ok": True,
            "applied": True,
            "body": new_body,
            "checklist": after,
            "fixed": fixed,
            "remaining": remaining,
            "replaced": applied,
            "message": message,
        }
    )
    return result


POLISH_KEY_LABELS = {
    "cliche": "AI 클리셰 문형",
    "ai_ending": "AI 교과서 어미",
    "style_copy": "과거 글 문장 복사",
    "uncertain_number": "불확실 수치",
}


def polish_labels(keys):
    """['cliche', 'ai_ending'] → 'AI 클리셰 문형, AI 교과서 어미'."""
    labels = [POLISH_KEY_LABELS.get(normalize_polish_key(k), str(k)) for k in keys or []]
    return ", ".join(labels)


def api_polish(body):
    """[✨ 걸린 항목 자동 다듬기] — 이미 화면에 있는 본문의 걸린 항목을 1회 교정한다."""
    cfg = get_config()
    body = body if isinstance(body, dict) else {}
    text = str(body.get("body") or "")
    if not text.strip():
        raise ApiError("다듬을 본문이 비어 있습니다.", 400)
    style_names = body.get("styleNames") or body.get("styles") or []
    if isinstance(style_names, str):
        style_names = [style_names]
    styles = []
    for name in list(style_names)[:3]:
        try:
            styles.append({"name": name, "text": read_style(name)[:6000]})
        except ApiError:
            continue
    tags = body.get("tags")
    if isinstance(tags, str):
        tags = parse_tags(tags)
    quotes = list(body.get("quotes") or [])
    links = body.get("links") or []
    title = str(body.get("title") or "")
    memo = str(body.get("memo") or "")
    news_text = str(body.get("newsText") or body.get("news_text") or "")
    if not news_text and isinstance(body.get("issueNews"), dict):
        news_text = " ".join(
            str(item.get("title") or "") + " " + str(item.get("description") or "")
            for item in (body.get("issueNews") or {}).get("items") or []
            if isinstance(item, dict)
        )
    faq = body.get("faq")
    checklist = build_homeplate_checklist(
        text,
        title=title,
        tags=tags or [],
        links=links,
        stock_quotes=quotes,
        faq=faq,
        memo=memo,
        styles=styles,
        news_text=news_text,
    )
    if not polish_target_items(checklist):
        return {
            "ok": True,
            "called": False,
            "applied": False,
            "body": normalize_newlines(text),
            "checklist": checklist,
            "fixed": [],
            "remaining": [],
            "replaced": [],
            "message": "걸린 항목이 없습니다.",
            "usage": usage_summary(cfg),
        }
    if not has_ai(cfg):
        raise ApiError(
            "AI API 키가 없어 자동 다듬기를 할 수 없습니다. [API 설정]에서 Gemini 또는 Groq(무료) 키를 넣어 주세요.",
            400,
        )
    result = auto_polish_draft(
        cfg,
        text,
        checklist=checklist,
        memo=memo,
        news_text=news_text,
        styles=styles,
        quotes=quotes,
        links=links,
        title=title,
        tags=tags or [],
        faq=faq,
    )
    if not isinstance(result.get("checklist"), dict):
        result["checklist"] = checklist
    result["usage"] = usage_summary(cfg)
    return result


def api_macro_news(force=False):
    """GET(저장된 결과) / 새로고침(즉시 재수집) 공통 응답.

    네트워크·키 문제로 실패해도 ApiError 로만 끝나고 서버는 그대로 살아 있다.
    """
    start_macro_watch()
    payload = fetch_macro_breaking_news(force=True) if force else macro_news_cached_only()
    payload["usage"] = usage_summary()
    payload["auto"] = macro_watch_state()
    return payload


def api_env_import(body):
    """업로드한 .env 를 읽어 설정에 반영하고 config.json + .env 에 함께 저장한다."""
    text = body.get("text")
    if body.get("contentBase64"):
        try:
            raw = base64.b64decode(str(body.get("contentBase64")))
        except Exception:  # noqa: BLE001
            raise ApiError(".env 파일을 읽지 못했습니다. 다시 올려 주세요.", 400)
        text = decode_text_bytes(raw)
    env = parse_env(str(text or ""))
    if not env:
        raise ApiError(
            ".env 파일에서 설정을 찾지 못했습니다. GEMINI_API_KEY=... 처럼 KEY=VALUE 형식인지 확인해 주세요.",
            400,
        )
    known = {env_key for _, _, env_key in ENV_MAP} | {"INTERNAL_LINKS"}
    used = {k: v for k, v in env.items() if k in known}
    if not used:
        raise ApiError(
            ".env 에 아는 항목이 없습니다. GEMINI_API_KEY / NAVER_AD_CUSTOMER_ID 같은 이름을 써 주세요.",
            400,
        )
    cfg = get_config()
    cfg = apply_env_values(cfg, used)
    put_config(cfg)
    sync_env_file(cfg)
    ready = status_payload()["ready"]
    return {
        "ok": True,
        "imported": len([k for k, v in used.items() if str(v).strip()]),
        "keys": sorted(used.keys()),
        "config": public_config(cfg),
        "ready": ready,
        "env": env_info(),
    }


# ---------------------------------------------------------------------------
# v1.0.18) 종목 차트 + 13개 재무제표 — 실데이터 조회
#   - 일봉 : fchart.stock.naver.com/sise.nhn (EUC-KR XML, 날짜|시가|고가|저가|종가|거래량)
#   - 재무 : navercomp.wisereport.co.kr cF1001.aspx (네이버 금융 기업실적분석 표)
#            + m.stock.naver.com/api/stock/{code}/finance/{annual|quarter} (컨센서스(E) 열·보정)
#   - 13개 항목: 매출액·영업이익·당기순이익·자본금·유보율·부채비율·ROE·PER·PBR·ROE/PER·
#               배당DPS·배당수익률·배당성향  (없는 값은 None → 화면에서 '–')
# ---------------------------------------------------------------------------

STOCK_CHART_URL = (
    "https://fchart.stock.naver.com/sise.nhn?symbol=%s&timeframe=day&count=%d&requestType=0"
)
STOCK_COMP_URL = (
    "https://navercomp.wisereport.co.kr/v2/company/cF1001.aspx"
    "?cmp_cd=%s&finGubun=MAIN&frq=0&rpt=0&fin_query_type=1"
)
STOCK_FIN_URL = "https://m.stock.naver.com/api/stock/%s/finance/%s"
STOCK_BASIC_INFO_URL = "https://m.stock.naver.com/api/stock/%s/basic"
STOCK_DETAIL_BARS = 260
STOCK_DETAIL_CACHE_TTL = 300  # 초 — 같은 종목을 다시 눌러도 5분 안에는 저장분을 쓴다
STOCK_DETAIL_CACHE_MAX = 24
STOCK_DETAIL_CACHE = {}
STOCK_DETAIL_LOCK = threading.Lock()

# (키, 표시 이름, 단위) — 화면·이미지의 13줄 순서
FINANCE_ROWS = (
    ("sales", "매출액", "amount"),
    ("op", "영업이익", "amount"),
    ("net", "당기순이익", "amount"),
    ("capital", "자본금", "amount"),
    ("reserve", "유보율", "percent"),
    ("debt", "부채비율", "percent"),
    ("roe", "ROE", "percent"),
    ("per", "PER", "multiple"),
    ("pbr", "PBR", "multiple"),
    ("roe_per", "ROE/PER", "ratio"),
    ("dps", "배당DPS", "won"),
    ("div_yield", "배당수익률", "percent"),
    ("payout", "배당성향", "percent"),
)
FINANCE_UNIT_LABEL = {
    "amount": "억원",
    "won": "원",
    "percent": "%",
    "multiple": "배",
    "ratio": "",
}

# 네이버 표의 줄 이름 → 우리 13개 키 (표마다 조금씩 다르다)
FINANCE_LABEL_MAP = {
    "매출액": "sales",
    "영업이익": "op",
    "영업이익(발표기준)": "op",
    "당기순이익": "net",
    "자본금": "capital",
    "자본유보율": "reserve",
    "유보율": "reserve",
    "부채비율": "debt",
    "ROE(%)": "roe",
    "ROE": "roe",
    "PER(배)": "per",
    "PER": "per",
    "PBR(배)": "pbr",
    "PBR": "pbr",
    "현금DPS(원)": "dps",
    "주당배당금": "dps",
    "DPS": "dps",
    "EPS(원)": "eps",
    "EPS": "eps",
    "현금배당수익률": "div_yield",
    "배당수익률": "div_yield",
    "시가배당률": "div_yield",
    "현금배당성향(%)": "payout",
    "배당성향": "payout",
}


def _fin_number(value):
    """'3,336,059' · '-720' · '38,144.29' · '' · '-' → float 또는 None."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().replace("\u00a0", " ").replace(",", "")
    s = s.replace("%", "").replace("배", "").replace("원", "").strip()
    if s in ("", "-", "--", "N/A", "n/a", "NA"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _fin_value_for_unit(value, unit):
    """13줄 단위에 맞춰 반올림한다 (금액·DPS 는 정수)."""
    if value is None:
        return None
    if unit in ("amount", "won"):
        return int(round(value))
    return round(float(value), 2)


def parse_naver_chart_xml(raw):
    """fchart 일봉 XML → {name, bars:[{d,o,h,l,c,v}]}  (EUC-KR)."""
    text = raw.decode("euc-kr", "replace") if isinstance(raw, (bytes, bytearray)) else str(raw or "")
    name = ""
    m = re.search(r"<chartdata[^>]*\bname=\"([^\"]*)\"", text)
    if m:
        name = m.group(1).strip()
    bars = []
    for item in re.findall(r"<item\s+data=\"([^\"]+)\"", text):
        parts = str(item).split("|")
        if len(parts) < 6:
            continue
        date = parts[0].strip()
        if not re.fullmatch(r"\d{8}", date):
            continue
        numbers = [_fin_number(p) for p in parts[1:6]]
        if any(v is None for v in numbers):
            continue
        o, h, l, c, v = numbers
        bars.append(
            {
                "d": "%s-%s-%s" % (date[:4], date[4:6], date[6:]),
                "o": int(o),
                "h": int(h),
                "l": int(l),
                "c": int(c),
                "v": int(v),
            }
        )
    if not bars:
        raise ApiError("네이버 금융에서 일봉을 읽지 못했습니다. 잠시 뒤 다시 시도해 주세요.", 502)
    return {"name": name, "bars": bars}


def moving_average(bars, window=20):
    """종가 단순이동평균 — 앞쪽 (window-1)개는 None."""
    out = []
    total = 0.0
    for i, bar in enumerate(bars):
        total += bar["c"]
        if i >= window:
            total -= bars[i - window]["c"]
        out.append(round(total / window, 2) if i >= window - 1 else None)
    return out


def build_chart_payload(bars, source=""):
    """일봉 목록 → 차트에 필요한 요약 (최고가 대비·20일선·거래량)."""
    if not bars:
        raise ApiError("일봉이 비어 있습니다.", 502)
    ma20 = moving_average(bars, 20)
    last = bars[-1]
    prev = bars[-2] if len(bars) > 1 else None
    change = last["c"] - prev["c"] if prev else 0
    change_pct = round(change / prev["c"] * 100, 2) if prev and prev["c"] else 0.0
    top = max(bars, key=lambda b: b["h"])
    bottom = min(bars, key=lambda b: b["l"])
    vs_high = round((last["c"] / top["h"] - 1) * 100, 2) if top["h"] else 0.0
    ma_last = ma20[-1] if ma20 else None
    ma_gap = round((last["c"] / ma_last - 1) * 100, 2) if ma_last else None
    recent = bars[-20:]
    vol_avg = int(round(sum(b["v"] for b in recent) / float(len(recent)))) if recent else 0
    return {
        "bars": bars,
        "ma20": ma20,
        "count": len(bars),
        "first_date": bars[0]["d"],
        "last": {
            "d": last["d"],
            "o": last["o"],
            "h": last["h"],
            "l": last["l"],
            "c": last["c"],
            "v": last["v"],
        },
        "change": change,
        "change_pct": change_pct,
        "high": {"price": top["h"], "date": top["d"]},
        "low": {"price": bottom["l"], "date": bottom["d"]},
        "vs_high_pct": vs_high,
        "ma20_last": ma_last,
        "ma20_gap_pct": ma_gap,
        "volume_avg20": vol_avg,
        "source": source,
    }


def parse_naver_comp_finance(html):
    """네이버 금융 기업실적분석 표(cF1001) → {basis, rows:{key:[8개]}, annual_hint, quarter_hint}.

    표는 8칸 = 연간 4 + 분기 4 이다. 머리글에는 화면 탭용 기간이 더 많이 들어 있어
    (20개) 순서로 맞추지 않고, 기간 이름은 m.stock 응답에서 따로 잡는다.
    """
    text = str(html or "")
    if "주요재무정보" not in text or "매출액" not in text:
        raise ApiError("네이버 금융 재무제표 표를 읽지 못했습니다.", 502)
    rows = {}
    for m in re.finditer(r"<tr><th scope='row'[^>]*>(.*?)</th>(.*?)</tr>", text, re.S):
        label = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        key = FINANCE_LABEL_MAP.get(label)
        if not key or key in rows:
            continue
        cells = [
            re.sub(r"<[^>]+>", "", c).replace("\u00a0", " ").strip()
            for c in re.findall(r"<td[^>]*>(.*?)</td>", m.group(2), re.S)
        ]
        if len(cells) < 8:
            continue
        rows[key] = [_fin_number(c) for c in cells[:8]]
    if "sales" not in rows:
        raise ApiError("네이버 금융 재무제표 표에서 매출액을 찾지 못했습니다.", 502)
    basis = ""
    bm = re.search(r"\((IFRS[^)]*|K-GAAP[^)]*)\)", text)
    if bm:
        basis = bm.group(1).strip()
    hints = re.findall(r'<th scope="col" class="sub line[^"]*">\s*(\d{4})/(\d{2})', text)
    annual_hint = hints[:4]
    quarter_hint = hints[10:14]
    return {
        "basis": basis,
        "rows": rows,
        "annual_hint": annual_hint,
        "quarter_hint": quarter_hint,
    }


def parse_mobile_finance(payload, period_type="annual"):
    """m.stock finance JSON → {periods:[{key,label,consensus}], rows:{key:{period:값}}}."""
    info = (payload or {}).get("financeInfo") or {}
    periods = []
    for item in info.get("trTitleList") or []:
        key = str(item.get("key") or "").strip()
        if not key:
            continue
        periods.append(
            {
                "key": key,
                "label": period_label(item.get("title")),
                "consensus": str(item.get("isConsensus") or "").upper() == "Y",
            }
        )
    rows = {}
    for row in info.get("rowList") or []:
        key = FINANCE_LABEL_MAP.get(str(row.get("title") or "").strip())
        if not key or key in rows:
            continue
        values = {}
        for period_key, cell in (row.get("columns") or {}).items():
            values[str(period_key)] = _fin_number((cell or {}).get("value"))
        rows[key] = values
    if not periods:
        raise ApiError("네이버 금융 재무 기간 정보를 읽지 못했습니다.", 502)
    return {"period": period_type, "periods": periods, "rows": rows}


def period_label(value):
    """'2026.12.' → '2026/12'."""
    m = re.match(r"(\d{4})[./-](\d{2})", str(value or ""))
    return "%s/%s" % (m.group(1), m.group(2)) if m else str(value or "").strip()


def recent_quarter_labels(count=4, days_lag=40):
    """오늘 기준 최근 4분기 이름 — m.stock 이 없을 때 표 머리글 대신 쓰는 마지막 수단."""
    now = datetime.now() - timedelta(days=days_lag)
    year, month = now.year, now.month
    # 그날까지 끝난 가장 최근 분기 (3·6·9·12월)
    q_end_month = ((month - 1) // 3) * 3
    if q_end_month == 0:
        q_end_month = 12
        year -= 1
    labels = []
    for _ in range(count):
        labels.append("%d/%02d" % (year, q_end_month))
        q_end_month -= 3
        if q_end_month <= 0:
            q_end_month += 12
            year -= 1
    return list(reversed(labels))


def _period_dict(label):
    label = str(label or "").strip()
    return {"label": label, "key": label.replace("/", "")}


def _mobile_column(period, mobile):
    key = period["key"]
    values = {}
    for row_key, row_values in ((mobile or {}).get("rows") or {}).items():
        values[row_key] = (row_values or {}).get(key)
    return {
        "label": period["label"],
        "key": key,
        "consensus": bool(period.get("consensus")),
        "values": values,
    }


def _roe_per_value(column):
    roe = (column or {}).get("roe")
    per = (column or {}).get("per")
    if roe is None or per is None or per <= 0:
        return None
    return round(roe / per, 2)


def assemble_finance(comp, mobile_annual, mobile_quarter, extra_warnings=None):
    """표 + m.stock 응답을 합쳐 화면용 13줄 × (연간 4, 분기 4)를 만든다."""
    warnings = list(extra_warnings or [])
    comp = comp or {"rows": {}, "basis": "", "annual_hint": [], "quarter_hint": []}
    comp_rows = comp.get("rows") or {}
    am_periods = [p for p in ((mobile_annual or {}).get("periods") or []) if p.get("key")]
    qm_periods = [p for p in ((mobile_quarter or {}).get("periods") or []) if p.get("key")]

    # --- 연간 4칸의 연도: m.stock 의 마지막 확정 연도에서 거꾸로 4개 ---
    last_year = None
    for p in am_periods:
        if not p.get("consensus") and re.fullmatch(r"\d{6}", p["key"]):
            last_year = int(p["key"][:4])
    if last_year is None:
        for hint in comp.get("annual_hint") or []:
            try:
                last_year = int(hint)
            except (TypeError, ValueError):
                continue
        if last_year:
            last_year += 3
    if last_year is None:
        last_year = int(time.strftime("%Y")) - 1
    comp_annual = [_period_dict("%d/12" % y) for y in range(last_year - 3, last_year + 1)]

    # --- 분기 4칸: m.stock 의 확정 분기 마지막 4개 (표의 4~7번째 칸과 같은 순서) ---
    confirmed_q = [p for p in qm_periods if not p.get("consensus")]
    comp_quarter = []
    for p in confirmed_q[-4:]:
        comp_quarter.append({"label": p["label"], "key": p["key"]})
    if len(comp_quarter) < 4:
        fallback = [_period_dict("%s/%s" % (h[0], h[1])) for h in (comp.get("quarter_hint") or [])]
        if len(fallback) == 4:
            comp_quarter = fallback
            warnings.append("분기 기간 이름을 표 머리글에서 읽었습니다. 값은 보고서 기준입니다.")
        else:
            comp_quarter = [_period_dict(label) for label in recent_quarter_labels(4)]
            warnings.append("네이버 분기 실적을 읽지 못해 분기 칸 이름을 최근 4분기 기준으로 붙였습니다.")

    # --- 표의 8칸 → 컬럼 (연간 4 + 분기 4) ---
    #   키는 (구분, 기간) 이다 — 연간 2025/12 와 분기 2025/12 는 다른 칸이다.
    columns = {}
    for idx, period in enumerate(comp_annual):
        columns[("annual", period["key"])] = {
            "label": period["label"],
            "key": period["key"],
            "consensus": False,
            "values": {k: (v[idx] if idx < len(v) else None) for k, v in comp_rows.items()},
        }
    for idx, period in enumerate(comp_quarter):
        columns[("quarter", period["key"])] = {
            "label": period["label"],
            "key": period["key"],
            "consensus": False,
            "values": {k: (v[4 + idx] if 4 + idx < len(v) else None) for k, v in comp_rows.items()},
        }

    # --- m.stock 값으로 덮어쓰기 + 컨센서스(E) 열 추가 ---
    for period in am_periods:
        col = _mobile_column(period, mobile_annual)
        lookup = ("annual", col["key"])
        base = columns.get(lookup)
        if base:
            base["values"].update({k: v for k, v in col["values"].items() if v is not None})
            base["consensus"] = base["consensus"] or col["consensus"]
        else:
            columns[lookup] = col
    for period in qm_periods:
        col = _mobile_column(period, mobile_quarter)
        lookup = ("quarter", col["key"])
        base = columns.get(lookup)
        if base:
            base["values"].update({k: v for k, v in col["values"].items() if v is not None})
            base["consensus"] = base["consensus"] or col["consensus"]
        else:
            columns[lookup] = col

    # --- 화면에 보일 4칸: 연간 = 최근 3개 확정 + 컨센서스 1개, 분기 = 확정 4개 ---
    annual_display = comp_annual[-3:]
    for period in am_periods:
        if period.get("consensus"):
            annual_display.append({"label": period["label"], "key": period["key"]})
            break
    if len(annual_display) < 4:
        # 컨센서스가 없으면 표의 4개 연도를 그대로 쓴다
        annual_display = comp_annual[:4]
    quarter_display = comp_quarter[:4]

    def column_values(kind, period):
        return (columns.get((kind, period["key"])) or {}).get("values") or {}

    rows_out = []
    for key, label, unit in FINANCE_ROWS:
        annual_values = []
        quarter_values = []
        for period in annual_display:
            values = column_values("annual", period)
            if key == "roe_per":
                raw = _roe_per_value(values)
            elif key == "payout" and values.get("payout") is None and values.get("dps") is not None and values.get("eps"):
                raw = values["dps"] / values["eps"] * 100
            else:
                raw = values.get(key)
            annual_values.append(_fin_value_for_unit(raw, unit))
        for period in quarter_display:
            values = column_values("quarter", period)
            if key == "roe_per":
                raw = _roe_per_value(values)
            elif key == "payout" and values.get("payout") is None and values.get("dps") is not None and values.get("eps"):
                raw = values["dps"] / values["eps"] * 100
            else:
                raw = values.get(key)
            quarter_values.append(_fin_value_for_unit(raw, unit))
        rows_out.append(
            {
                "key": key,
                "label": label,
                "unit": unit,
                "unit_label": FINANCE_UNIT_LABEL.get(unit, ""),
                "annual": annual_values,
                "quarter": quarter_values,
            }
        )

    filled = sum(
        1
        for row in rows_out
        for v in (row["annual"] + row["quarter"])
        if v is not None
    )
    if not filled:
        raise ApiError("재무제표 값을 하나도 읽지 못했습니다.", 502)

    return {
        "unit": "억원",
        "basis": comp.get("basis") or "K-IFRS 연결",
        "annual": [
            {
                "label": p["label"],
                "key": p["key"],
                "consensus": bool((columns.get(("annual", p["key"])) or {}).get("consensus")),
            }
            for p in annual_display
        ],
        "quarter": [
            {
                "label": p["label"],
                "key": p["key"],
                "consensus": bool((columns.get(("quarter", p["key"])) or {}).get("consensus")),
            }
            for p in quarter_display
        ],
        "rows": rows_out,
        "source": "네이버 금융 기업실적분석",
        "note": "금액 억원 · 비율 % · PER/PBR 배 · DPS 원 · – 는 미공시",
        "warnings": warnings,
    }


def _http_bytes(url, headers=None, timeout=20, max_bytes=3_000_000):
    """EUC-KR XML 처럼 바이트 그대로 받아야 하는 응답용."""
    hdrs = {
        "User-Agent": USER_AGENT,
        "Accept": "*/*",
        "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
    }
    if headers:
        hdrs.update({k: v for k, v in headers.items() if v is not None})
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read(max_bytes + 1)[:max_bytes]
    except urllib.error.HTTPError as e:
        raise ApiError(http_error_message(e.code, ""), status=e.code if e.code >= 400 else 502)
    except urllib.error.URLError as e:
        raise ApiError("인터넷 연결을 확인해 주세요. (%s)" % getattr(e, "reason", e), status=0)
    except TimeoutError:
        raise ApiError("네이버 금융 응답이 늦어 시간 초과됐습니다.", status=0)


def fetch_daily_chart(code, count=STOCK_DETAIL_BARS):
    raw = _http_bytes(
        STOCK_CHART_URL % (urllib.parse.quote(str(code)), int(count)),
        headers={"Referer": "https://finance.naver.com/"},
        timeout=15,
    )
    return parse_naver_chart_xml(raw)


def fetch_comp_finance(code):
    raw = _http_bytes(
        STOCK_COMP_URL % urllib.parse.quote(str(code)),
        headers={"Referer": "https://finance.naver.com/"},
        timeout=20,
    )
    return parse_naver_comp_finance(raw.decode("utf-8", "replace"))


def fetch_mobile_finance(code, period_type="annual"):
    data, _ = http_json(
        STOCK_FIN_URL % (urllib.parse.quote(str(code)), period_type),
        headers={"Referer": "https://m.stock.naver.com/"},
        timeout=15,
    )
    return parse_mobile_finance(data, period_type)


def _cached_stock_detail(code):
    now = time.time()
    with STOCK_DETAIL_LOCK:
        item = STOCK_DETAIL_CACHE.get(code)
        if item and now - item.get("ts", 0) < STOCK_DETAIL_CACHE_TTL:
            return item.get("payload")
        return None


def _store_stock_detail(code, payload):
    with STOCK_DETAIL_LOCK:
        if len(STOCK_DETAIL_CACHE) >= STOCK_DETAIL_CACHE_MAX:
            oldest = sorted(STOCK_DETAIL_CACHE.items(), key=lambda kv: kv[1].get("ts", 0))
            for key, _ in oldest[: max(1, len(oldest) // 3)]:
                STOCK_DETAIL_CACHE.pop(key, None)
        STOCK_DETAIL_CACHE[code] = {"ts": time.time(), "payload": payload}


def clear_stock_detail_cache():
    with STOCK_DETAIL_LOCK:
        STOCK_DETAIL_CACHE.clear()


def build_stock_detail(query, force=False):
    """종목명/코드 → 최근 1년 일봉 + 13개 재무제표 (실데이터)."""
    info = resolve_stock_code(query)
    code = str(info.get("code") or "")
    if not code:
        raise ApiError("‘%s’ 종목코드를 찾지 못했습니다." % query, 404)
    if not force:
        cached = _cached_stock_detail(code)
        if cached:
            return cached

    warnings = []
    chart_data = None
    comp = None
    mobile = {}

    def _chart():
        return fetch_daily_chart(code, STOCK_DETAIL_BARS)

    def _comp():
        return fetch_comp_finance(code)

    def _annual():
        return fetch_mobile_finance(code, "annual")

    def _quarter():
        return fetch_mobile_finance(code, "quarter")

    def _basic():
        data, _ = http_json(
            STOCK_BASIC_INFO_URL % urllib.parse.quote(code),
            headers={"Referer": "https://m.stock.naver.com/"},
            timeout=10,
        )
        return data

    results = {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {
            "chart": pool.submit(_chart),
            "comp": pool.submit(_comp),
            "annual": pool.submit(_annual),
            "quarter": pool.submit(_quarter),
            "basic": pool.submit(_basic),
        }
        for name, future in futures.items():
            try:
                results[name] = future.result()
            except ApiError as exc:
                results[name] = exc
            except Exception as exc:  # noqa: BLE001 — 한 소스가 죽어도 나머지로 계속
                results[name] = ApiError(str(exc), 502)

    chart_error = results.get("chart")
    if isinstance(chart_error, ApiError):
        raise chart_error
    chart_data = chart_error
    chart = build_chart_payload(chart_data["bars"], source="네이버 금융 일봉(fchart)")

    if isinstance(results.get("comp"), ApiError):
        warnings.append("재무제표 표를 읽지 못했습니다: %s" % results["comp"].message)
        comp = None
    else:
        comp = results.get("comp")
    for key, label in (("annual", "연간"), ("quarter", "분기")):
        value = results.get(key)
        if isinstance(value, ApiError):
            warnings.append("네이버 금융 %s 실적을 읽지 못했습니다: %s" % (label, value.message))
        elif value:
            mobile[key] = value

    finance = None
    try:
        finance = assemble_finance(comp, mobile.get("annual"), mobile.get("quarter"), warnings)
    except ApiError as exc:
        warnings.append(exc.message)
        finance = None

    basic = results.get("basic") if isinstance(results.get("basic"), dict) else {}
    market = info.get("market") or ((basic.get("stockExchangeType") or {}).get("nameKor") or "")
    name = info.get("name") or basic.get("stockName") or chart_data.get("name") or query
    payload = {
        "ok": True,
        "stock": {
            "code": code,
            "name": name,
            "market": market,
        },
        "chart": chart,
        "finance": finance,
        "warnings": warnings,
        "fetched_at": time.strftime("%Y-%m-%d %H:%M"),
        "basis_date": chart["last"]["d"],
    }
    if finance:
        _store_stock_detail(code, payload)
    return payload


def api_stock_detail(query, force=False):
    return build_stock_detail(str(query or "").strip(), force=force)


def api_stock_search(query, limit=8):
    """종목명·코드 자동완성 — 네이버 증권 ac.stock (국내 6자리 코드만)."""
    q = str(query or "").strip()
    if not q:
        return {"query": q, "items": []}
    data, _ = http_json(STOCK_AC_URL % urllib.parse.quote(q), timeout=10)
    items = []
    seen = set()
    for item in data.get("items") or []:
        if not isinstance(item, dict):
            continue
        code = str(item.get("code") or "")
        if not re.fullmatch(r"\d{6}", code) or code in seen:
            continue
        seen.add(code)
        items.append(
            {
                "code": code,
                "name": str(item.get("name") or code),
                "market": str(item.get("typeName") or ""),
            }
        )
        if len(items) >= limit:
            break
    return {"query": q, "items": items}


# ---------------------------------------------------------------------------
# HTTP 서버
# ---------------------------------------------------------------------------


class StudioServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class StudioHandler(BaseHTTPRequestHandler):
    server_version = "Trader315BlogStudio/" + VERSION
    protocol_version = "HTTP/1.1"

    # --- 응답 헬퍼 -------------------------------------------------------
    def log_message(self, fmt, *args):  # 콘솔은 조용히
        if os.environ.get("BLOG_STUDIO_DEBUG"):
            BaseHTTPRequestHandler.log_message(self, fmt, *args)

    def _send(self, status, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, obj, status=200):
        self._send(status, json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8")

    def _error(self, err):
        status = err.status or 400
        if status < 400:
            status = 400
        self._json({"error": err.message, "hint": err.hint}, status)

    def _body_json(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            length = 0
        if length <= 0:
            return {}
        if length > 25 * 1024 * 1024:
            raise ApiError("요청이 너무 큽니다.", 413)
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ApiError("요청 형식이 올바르지 않습니다. (JSON)", 400)
        return data if isinstance(data, dict) else {}

    def _serve_file(self, name):
        path = (Path(WEB_DIR) / name).resolve()
        root = Path(WEB_DIR).resolve()
        if root != path.parent or not path.exists():
            raise ApiError("파일을 찾지 못했습니다: %s" % name, 404)
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript",):
            ctype += "; charset=utf-8"
        self._send(200, path.read_bytes(), ctype)

    # --- 라우팅 ----------------------------------------------------------
    def do_GET(self):  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        try:
            if route in ("/", "/index.html"):
                return self._serve_file("index.html")
            if route == "/style.css":
                return self._serve_file("style.css")
            if route == "/app.js":
                return self._serve_file("app.js")
            if route == "/favicon.ico":
                return self._send(204, b"", "image/x-icon")
            if route == "/api/health":
                return self._json({"ok": True, "app": APP_NAME, "version": VERSION})
            if route == "/api/status":
                return self._json(status_payload())
            if route == "/api/internal-links":
                cfg = get_config()
                return self._json({"links": cfg.get("links") or [], "sync": links_sync_state()})
            if route == "/api/internal-links/sync":
                # 실패해도 200 + ok:false 로 답한다 (UI 가 마지막 동기화 상태를 그대로 보여줌)
                return self._json(sync_internal_links())
            if route == "/api/linkmap":
                # v1.0.8) 저장된 내부 링크 지도 (문단 본문 제외 · 스캔 진행 상태 포함)
                return self._json(linkmap_view())
            if route == "/api/linkmap/status":
                return self._json({"run": linkmap_run_state(), "map": linkmap_view()})
            if route == "/api/config":
                return self._json({"config": public_config()})
            if route == "/api/usage":
                return self._json({"usage": usage_summary()})
            if route == "/api/market":
                return self._json(market_state())
            if route == "/api/stock-detail":
                # v1.0.18) 종목 하나의 최근 1년 일봉 + 13개 재무제표
                #   /api/stock-detail?code=005930  또는  /api/stock-detail?q=삼성전자
                wanted = (query.get("code") or [""])[0] or (query.get("q") or [""])[0]
                if not str(wanted).strip():
                    raise ApiError("종목명 또는 6자리 코드를 넣어 주세요. (예: 삼성전자, 005930)", 400)
                force = (query.get("refresh") or [""])[0] in ("1", "true", "yes")
                return self._json(api_stock_detail(wanted, force=force))
            if route == "/api/stock-search":
                # v1.0.18) 종목명·코드 검색 (자동완성 칩)
                return self._json(api_stock_search((query.get("q") or [""])[0]))
            if route == "/api/styles":
                return self._json({"styles": list_styles()})
            if route == "/api/hot-issues":
                # 화면을 열 때는 저장된 마지막 결과만 준다 (네트워크를 기다리지 않게)
                return self._json(hot_issues_cached_only())
            if route == "/api/macro-news":
                # v1.0.5) 저장된 마지막 정책·거시 속보 (15분 자동 감지 결과 포함)
                return self._json(api_macro_news(force=False))
            if route == "/api/macro-news/refresh":
                # v1.0.5) [지금 새로고침] — 4갈래 쿼리를 즉시 다시 돌린다
                return self._json(api_macro_news(force=True))
            if route.startswith("/api/styles/"):
                name = urllib.parse.unquote(route[len("/api/styles/"):])
                return self._json({"name": name, "text": read_style(name)})
            if route == "/api/env/export":
                text = build_env_text(get_config())
                return self._send(
                    200,
                    text,
                    "text/plain; charset=utf-8",
                    {"Content-Disposition": 'attachment; filename="trader315_blogstudio_keys.env"'},
                )
            if route == "/api/photo-download":
                url = (query.get("url") or [""])[0]
                name = sanitize_photo_name((query.get("name") or ["photo"])[0], url)
                data, ctype = fetch_photo_bytes(url)
                return self._send(
                    200,
                    data,
                    ctype,
                    {"Content-Disposition": 'attachment; filename="%s"' % name},
                )
            raise ApiError("없는 주소입니다: %s" % route, 404)
        except ApiError as e:
            self._error(e)
        except Exception as e:  # noqa: BLE001
            self._error(ApiError("서버 오류: %s" % e, 500))

    def do_POST(self):  # noqa: N802
        route = urllib.parse.urlparse(self.path).path
        try:
            body = self._body_json()
            if route == "/api/config":
                cfg = update_config(body)
                return self._json({"ok": True, "config": public_config(cfg), "ready": status_payload()["ready"]})
            if route == "/api/keywords":
                return self._json(api_keywords(body))
            if route == "/api/stocks":
                return self._json(api_stocks(body))
            if route in ("/api/stocks/discover", "/api/related-stocks"):
                return self._json(api_related_stocks(body))
            if route == "/api/generate":
                return self._json(api_generate(body))
            if route == "/api/copy-prompt":
                # v1.0.31) [📋 Gemini용 프롬프트 복사] — AI 호출 0회, 전체 프롬프트만 돌려준다
                return self._json(api_copy_prompt(body))
            if route == "/api/polish":
                # v1.0.16) [✨ 걸린 항목 자동 다듬기] — 이미 나온 글의 클리셰·어미·복사·미검증 수치 교정
                return self._json(api_polish(body))
            if route == "/api/blueprint":
                # v1.0.12) [✨ 제목·글 구조 먼저 추천받기]
                return self._json(api_blueprint(body))
            if route == "/api/issue-news":
                # v1.0.15) [🔎 이슈 뉴스 찾아보기] — '내 생각' 이슈의 실제 기사를 원고 전에 확인
                return self._json(api_issue_news(body))
            if route == "/api/style-dna":
                # v1.0.15) [🧬 내 말투 DNA 추출] — 과거 글에서 문체 규칙만 뽑아 저장
                return self._json(api_style_dna(body))
            if route == "/api/verify-facts":
                # v1.0.10) [🔍 본문 팩트 검증] — 본문만 넣어도 새로 나온 종목까지 실측 조회
                return self._json(api_verify_facts(body))
            if route == "/api/fact-fix":
                # v1.0.10) [✨ 모순 문장 AI 보정] — Gemini 1회로 방향이 어긋난 문장만 고친다
                return self._json(api_fact_fix(body))
            if route == "/api/photos":
                cfg = get_config()
                source = body.get("source") or (cfg.get("options") or {}).get("photo_source") or "auto"
                count = int(body.get("count") or 3)
                result = search_photos(cfg, body.get("query"), count, source)
                result["usage"] = usage_summary(cfg)
                return self._json(result)
            if route == "/api/to-naver-html":
                md = body.get("markdown")
                if not md and body.get("body"):
                    md = compose_markdown(body.get("title"), body.get("tags"), body.get("body"))
                md = str(md or "")
                # v1.0.33) 테마 글인데 📌 3대 칼럼 박스가 빠졌으면 [1초 복붙] 시점에 서버가 맨 하단에 넣는다.
                #  (Gemini 답을 그대로 붙인 본문처럼 박스가 없는 원고도 인용구·표 서식과 함께 들어가게)
                if article_mode(body.get("mode")) == ARTICLE_MODE_THEME:
                    pinned = get_config().get("pinned_links")
                    md, _boxed = ensure_pinned_link_box(md, pinned)
                    result = md_to_naver(md)
                    result["pinned_box"] = bool(find_pinned_box(md, pinned)["ok"])
                    return self._json(result)
                return self._json(md_to_naver(md))
            if route == "/api/styles":
                name = save_style(
                    body.get("name"),
                    text=body.get("text"),
                    content_b64=body.get("contentBase64"),
                )
                return self._json({"ok": True, "name": name, "styles": list_styles()})
            if route == "/api/styles/delete":
                delete_style(body.get("name"))
                return self._json({"ok": True, "styles": list_styles()})
            if route == "/api/styles/learn":
                cfg = get_config()
                result = learn_style_from_url(body.get("url"), cfg)
                result["styles"] = list_styles()
                return self._json(result)
            if route == "/api/hot-issues":
                result = fetch_hot_issues(force=body.get("refresh", True) is not False)
                result["usage"] = usage_summary()
                return self._json(result)
            if route == "/api/macro-news":
                return self._json(api_macro_news(force=body.get("refresh") is True))
            if route == "/api/macro-news/refresh":
                return self._json(api_macro_news(force=True))
            if route == "/api/checklist":
                tags = body.get("tags")
                if isinstance(tags, str):
                    tags = parse_tags(tags)
                # v1.0.16) 화면 점검도 메모·스타일·뉴스 팩트를 받아 클리셰·복사·미검증 수치까지 같이 본다
                style_names = body.get("styleNames") or body.get("styles") or []
                if isinstance(style_names, str):
                    style_names = [style_names]
                styles = []
                for name in list(style_names)[:3]:
                    try:
                        styles.append({"name": name, "text": read_style(name)[:6000]})
                    except ApiError:
                        continue
                return self._json(
                    build_homeplate_checklist(
                        body.get("body") or "",
                        title=body.get("title") or "",
                        tags=tags or [],
                        links=body.get("links") or [],
                        # v1.0.14) 종목 반영: N / M개 — 화면에서 고친 본문도 같은 기준으로 점검
                        stock_quotes=body.get("quotes") or [],
                        # v1.0.14) 하단 Q&A는 켠 경우에만 점검
                        faq=body.get("faq"),
                        # v1.0.16) 메모·스타일·기사 팩트가 있으면 미검증 수치·문장 복사도 잡는다
                        memo=body.get("memo") or "",
                        styles=styles,
                        news_text=str(body.get("newsText") or body.get("news_text") or ""),
                        # v1.0.19) 모드별 점검 (테마: 표·전 종목·3대 박스 / 일반: 표·종목 없이)
                        mode=body.get("mode"),
                        pinned=body.get("pinnedLinks") or body.get("pinned_links") or get_config().get("pinned_links"),
                    )
                )
            if route == "/api/prepublish":
                # v1.0.28) 발행 전 로컬 점검 — AI·네트워크 0회.
                # 화면이 본문을 고칠 때마다 불러 통과/고칠 것을 바로 보여준다.
                return self._json(
                    prepublish_check(
                        body.get("title") or "",
                        body.get("body") or "",
                        keyword=body.get("keyword") or "",
                    )
                )
            if route == "/api/save-md":
                path = save_markdown_file(body.get("name"), str(body.get("markdown") or ""))
                return self._json({"ok": True, "path": str(path), "name": path.name})
            if route == "/api/env/import":
                return self._json(api_env_import(body))
            if route == "/api/internal-links/sync":
                return self._json(sync_internal_links())
            if route == "/api/linkmap/scan":
                # v1.0.8) [블로그 글 전체 스캔] — 백그라운드로 돌리고 진행률을 돌려준다
                result = start_linkmap_scan(body.get("limit"), body.get("force") is True)
                result["map"] = linkmap_view()
                return self._json(result)
            if route == "/api/linkmap/analyze":
                # v1.0.8) [내부 링크 연결 점검]
                result = api_linkmap_analyze(body)
                result["usage"] = usage_summary()
                return self._json(result)
            raise ApiError("없는 주소입니다: %s" % route, 404)
        except ApiError as e:
            self._error(e)
        except ValueError as e:
            self._error(ApiError("입력값이 올바르지 않습니다: %s" % e, 400))
        except Exception as e:  # noqa: BLE001
            self._error(ApiError("서버 오류: %s" % e, 500))

    def do_DELETE(self):  # noqa: N802
        route = urllib.parse.urlparse(self.path).path
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        try:
            if route.startswith("/api/styles/"):
                name = urllib.parse.unquote(route[len("/api/styles/"):])
                delete_style(name)
                return self._json({"ok": True, "styles": list_styles()})
            if route == "/api/styles":
                delete_style((query.get("name") or [""])[0])
                return self._json({"ok": True, "styles": list_styles()})
            raise ApiError("없는 주소입니다: %s" % route, 404)
        except ApiError as e:
            self._error(e)
        except Exception as e:  # noqa: BLE001
            self._error(ApiError("서버 오류: %s" % e, 500))


def sanitize_photo_name(name, url=""):
    base = re.sub(r"[^0-9A-Za-z가-힣._-]+", "_", str(name or "photo")).strip("._") or "photo"
    if not re.search(r"\.(jpg|jpeg|png|webp)$", base, re.I):
        base += ".jpg"
    return base[:80]


def save_markdown_file(name, markdown):
    if not str(markdown).strip():
        raise ApiError("저장할 원고가 비어 있습니다.", 400)
    out_dir = Path(DATA_DIR) / "drafts"
    out_dir.mkdir(parents=True, exist_ok=True)
    base = sanitize_photo_name(name or "draft", "").replace(".jpg", "")
    base = re.sub(r"[^0-9A-Za-z가-힣._-]+", "_", base) or "draft"
    if not base.lower().endswith(".md"):
        base += ".md"
    path = out_dir / base[:100]
    with open(path, "w", encoding="utf-8") as f:
        f.write(markdown)
    return path


def build_server(port=DEFAULT_PORT, tries=6):
    last = None
    for p in range(port, port + max(1, tries)):
        try:
            server = StudioServer(("127.0.0.1", p), StudioHandler)
            return server, server.server_address[1]
        except OSError as e:
            last = e
            continue
    raise ApiError("포트를 열 수 없습니다 (%s). 다른 프로그램이 8766~8771 을 쓰고 있는지 확인해 주세요." % last)


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ensure_dirs()
    # v1.0.19) 새 zip 으로 바꿔도 ~/.trader315 의 설정·API 키·스타일을 자동으로 다시 불러온다
    migrate_global_data()
    # v1.0.21) 예전 기본값(GEMINI_GROUNDING=1)이 남아 있으면 한 번만 0 으로 내린다
    migrate_grounding_setting()
    # 시작하자마자 내 블로그 최신 글을 백그라운드에서 1회 동기화 (실패해도 앱은 그대로 뜼다)
    start_auto_sync()
    # 정책·거시 속보도 시작하자마자 1회 → 15분마다 자동 감지 (v1.0.5)
    start_macro_watch()
    port = int(os.environ.get("BLOG_STUDIO_PORT") or DEFAULT_PORT)
    try:
        server, port = build_server(port)
    except ApiError as e:
        print("[오류] " + e.message)
        return 1
    url = "http://127.0.0.1:%d" % port
    print("=" * 58)
    print(" %s v%s" % (APP_NAME, VERSION))
    print(" 주소: %s" % url)
    print(" 종료: 이 창에서 Ctrl+C 를 누르거나 창을 닫으세요.")
    print(" 데이터: %s" % Path(DATA_DIR))
    print("=" * 58)
    if "--no-browser" not in (argv or sys.argv[1:]):
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n종료합니다.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
