# 📈 Stock Catalyst — 워치리스트 Diff 샘플 리포트

**2026-12-18 (금) 20:31 KST** · watchlist 5종목: `MU` `NKE` `AMD` `ADBE` `MRVL`
**Diff 창**: 2026-12-17 20:15 KST → 2026-12-18 20:31 KST (24.3시간) · **"오늘 새로 뜬 재료"만** 표시
산출물: `sample-output.json` (기계용) · 이 저장소 [`src/stock_catalyst_mcp/`](src/stock_catalyst_mcp/) (같은 수집 로직을 담은 로컬 MCP 서버) · [`PRICING.md`](PRICING.md) (가격·검증 기준)

> 이 문서는 **샘플(첫 실행)** 입니다. 프로덕션에서는 종목별 KVS 스냅샷(공시 accession, Form 4 accession, 뉴스 URL, Bluesky post id)을 저장해 두고 다음 실행에서 **처음 보는 항목만** 남깁니다(첫 실행은 기준선만 저장, 알림 0 — 2호·4호 Actor와 같은 방식). 샘플은 기준선이 없어 최근 24시간 창 안에 접수된 항목 전체를 "새 재료"로 보여 줍니다.
> **투자 조언이 아닙니다 / Not investment advice.** 본문의 수치는 모두 2026-12-18 20:31 KST 기준 무료 공개 소스 실측값입니다.

---

## 1. 한눈에 보기

| 티커 | 우선순위 | 오늘 새로 뜬 재료 | 전일 종가 (12/17) | 프리마켓 (12/18 06:3x ET) | 뉴스 24h | 헤드라인 tone | Bluesky 언급 24h |
|---|---|---|---|---|---|---|---|
| **MU** | 🔴 high | **8-K 2.02 실적** + 10-Q + S-3ASR, 자사주 +$36B | $859.81 (+7.2%) | $810.68 (**-5.7%**) | 100+ (상한) | -4.0 (22+/26−) | 87+ (하한) |
| **NKE** | 🔴 high | **8-K 2.02 실적 쇼크** (매출 -11%, 중국 -29%) | $34.01 (+1.3%) | $32.95 (**-3.1%**) | 88 (**2.32x**) | -34.1 (6+/36−) | 140+ (하한) |
| **AMD** | 🔴 high | **CEO Lisa Su Form 4 매도 $16.4M** (+EVP $4.2M) | $507.18 (+11.6%) | $496.30 (-2.1%) | 100+ (상한) | +21.0 (33+/12−) | 85+ (하한) |
| **ADBE** | 🔴 high | **Narayen Form 4 매도 $19.85M** (+임원 3건 M/F) | $202.45 (+0.6%) | $203.66 (+0.6%) | 20 (0.54x) | -10.0 (1+/3−) | 97+ (하한) |
| **MRVL** | 🟠 medium | **S-4/A 합병 등록서류 수정**(Lumentum) + CEO Form 4 $1.1M | $176.69 (+11.0%) | $172.00 (-2.7%) | 47 (1.81x) | +10.6 (9+/4−) | 15 (1.36x) |

- 총 **새 SEC 공시 12건** (8-K 2건 · 10-Q 1건 · S-3ASR 1건 · S-4/A 1건 · Form 4 7건). 모두 이 24.3시간 창 안에 EDGAR에 접수된 것.
- 우선순위 규칙(투명 공개): **high** = 8-K 2.02 실적 + (|프리마켓| ≥ 3% 또는 뉴스 급증 ≥ 2x), 또는 장내 내부자 매도 ≥ $10M / **medium** = 그 외 실질 공시·내부자 매도 < $10M / **low** = 신규 재료 없음.
- Bluesky 수의 "**+ / 하한**"은 검색 API가 쿼리당 최대 100건까지만 돌려주기 때문입니다(24시간 안에 상한 도달). 자세한 한계는 §4.

---

## 2. 종목별 디테일

### 🟦 MU — Micron Technology ($859.81 → 프리마켓 $810.68, -5.7%)

**새 재료 (시간순)**
| 시각 (KST) | 폼 | 내용 | 링크 |
|---|---|---|---|
| 12-18 06:02 | **8-K** (item 2.02, 9.01) | FQ1 2027 실적 발표 (Ex-99.1) | [8-K index](https://www.sec.gov/Archives/edgar/data/723125/000072312526000042/0000723125-26-000042-index.htm) · [실적 보도자료](https://www.sec.gov/Archives/edgar/data/723125/000072312526000042/a2027q1ex991-pressrelease.htm) |
| 12-18 09:07 | **10-Q** | 분기보고서 (기간 종료 2026-12-03) | [10-Q index](https://www.sec.gov/Archives/edgar/data/723125/000072312526000044/0000723125-26-000044-index.htm) |
| 12-18 09:20 | **S-3ASR** | 자동 일괄등록(shelf) 등록신고서 | [S-3ASR](https://www.sec.gov/Archives/edgar/data/723125/000110465926138624/tm2632039-1_s3asr.htm) |

**실적 하이라이트 (8-K Ex-99.1 원문에서 확인)**
- 매출 **$63.61B** (전분기 $54.23B, 전년동기 $13.64B) — 회사 발표상 record.
- GAAP EPS **$41.19** / Non-GAAP **$39.93**, GAAP 순이익 $47.21B, GAAP 총마진 86.7% (Non-GAAP 87.0%).
- **FQ2 2027 가이던스**: 매출 **$68.0B ± $1.5B**, 총마진 약 87%, Non-GAAP EPS **$43.50 ± $1.00** (GAAP $43.15 ± $1.00).
- 분기 배당 **$0.15/주** (2027-01-13 지급, 2026-12-28 기준) · **자사주 매입 한도 $36.00B 증액**.
- 영업현금흐름 $48.25B, capex net $11.73B, 조정 FCF $36.52B, 현금·유가증권 $119.15B.

**시장 반응**: 전일 종가 +7.2% ($859.81) 뒤 **프리마켓 -5.7%** ($810.68, 06:31 ET). 헤드라인: *"Why Micron Stock Is Falling Friday"*(Benzinga, 11:26 UTC) · *"Micron Is Up 281% in a Year. Wells Fargo Says That's Enough"*(Yahoo Finance) · *"Micron Technology 12-Month Price Target Cut to $1,443.51"*(TradingView).
**뉴스 24h**: 100건+ (구글뉴스 결과 상한 100) — 전일도 100+라 "급증률"은 산출 불가. tone -4.0 (100건 중 +22 / −26).
**Bluesky**: 87건+ (하한, 4.7h 만에 100건 상한) · 캐시태그 `$MU` 9건. 예: *"Micron $MU beat forecasts and said its AI memory chips are sold out for 2027, but the stock fell in extended trading. 1. It added $36B to its buyback…"*

**왜 high인가**: 8-K 2.02 + 프리마켓 |−5.7%| ≥ 3% + 사상 최대 실적·가이던스·자사주 증액이 같은 날 10-Q·S-3ASR과 함께 몰림.

---

### 🟧 NKE — Nike ($34.01 → 프리마켓 $32.95, -3.1%)

**새 재료**
| 시각 (KST) | 폼 | 내용 | 링크 |
|---|---|---|---|
| 12-18 06:15 | **8-K** (2.02, 9.01) | FQ2 2027 실적 발표 (Ex-99.1) | [8-K index](https://www.sec.gov/Archives/edgar/data/320187/000032018726000222/0000320187-26-000222-index.htm) · [실적 보도자료](https://www.sec.gov/Archives/edgar/data/320187/000032018726000222/q2fy27exhibit991er.htm) |

**실적 하이라이트 (Ex-99.1 원문에서 확인)**
- 매출 **$11.0B, -11%** (보고·환율중립 모두).
- 총마진 40.8% (+20bp), 판관비 $3.7B (-9%), 영업이익 **$820M (-18%)**, 희석 EPS **$0.37**.
- **Greater China $1,014M (전년 $1,423M, -29% / 환율중립 -32%)**; NIKE Direct $4.2B (-9%), 도매 $6.6B (-12%), Converse $218M (-27%).
- **FY2027 전망 재확인**: 매출 high-single-digit 감소, 영업이익은 매출보다 더 빠르게 감소, 조정 영업마진 약 6%.

**시장 반응**: 전일 종가 $34.01 (+1.3%) → 프리마켓 **-3.1%** ($32.95, 06:28 ET). 52주 저가 $31.97(-49% YoY). 헤드라인: *"Nike's earnings disaster shows its turnaround is going nowhere"*(Yahoo Finance) · *"Nike misses sales estimates as record China slump clouds Hill's turnaround"*(Reuters) · *"Nike stock rating reiterated by BMO Capital on FY28 earnings concerns"*.
**뉴스 24h**: 88건 vs 전일 38건 = **2.32x** · tone **-34.1** (88건 중 +6 / −36).
**Bluesky**: 140건+ (하한, "Nike" 쿼리 4.3h 상한) · 캐시태그 `$NKE` 29건. 예: *"$NKE fiscal Q2 revenue fell 11%, and the stock dropped after hours as China stayed weak."*

**왜 high인가**: 8-K 2.02 + 프리마켓 -3.1% + 뉴스 2.32x 급증 + tone -34.

---

### 🟨 AMD — Advanced Micro Devices ($507.18 → 프리마켓 $496.30, -2.1%)

**새 재료 (Form 4 × 2 — 둘 다 2026-12-15 체결분이 12-17 장 마감 후 공시)**
| 시각 (KST) | 공시자 | 역할 | 거래 (2026-12-15) | 금액 |
|---|---|---|---|---|
| 12-18 06:21 | **Lisa T. Su** | Chair, President & CEO | 장내 매도 **40,000주** (7,920 @ $410.05 + 32,080 @ $411.08) | **$16,435,042** |
| 12-18 06:19 | Forrest Eugene Norrod | EVP, Networking & Systems | 장내 매도 **10,000주** (9건, 평균 약 $416.53) | **$4,165,304** |
| | | | **합계** | **$20,600,347** |

- 링크: [Su Form 4](https://www.sec.gov/Archives/edgar/data/2488/000000248826000231/0000002488-26-000231-index.htm) · [Norrod Form 4](https://www.sec.gov/Archives/edgar/data/2488/000000248826000229/0000002488-26-000229-index.htm)
- **실적 일정**: Alpha Vantage 캘린더 기준 **다음 실적 2027-02-02** (FQ4 2026, EPS 추정 $2.59). 직전 8-K 2.02는 2026-11-03.
- **시장 반응**: 전일 종가 **+11.6%** ($507.18) → 프리마켓 -2.1%. 헤드라인: *"Chip Stocks SanDisk, Western Digital, Nvidia, and AMD Are Falling in Premarket Trading"*(TipRanks) · *"Why is Advanced Micro Devices stock sliding today?"*(Investing.com) · *"The A.I. Rally Is Back: Nvidia, Arm and AMD Jump More Than 11 Percent"*.
- **뉴스 24h**: 100+ (상한) · tone **+21.0** (100건 중 +33 / −12).
- **Bluesky**: 85건+ (하한, 5.8h 상한) · 캐시태그 `$AMD` 3건.

**왜 high인가**: CEO + EVP 장내 매도 합계 **$20.6M ≥ $10M** (급등 직후 공시).

---

### 🟪 ADBE — Adobe ($202.45 → 프리마켓 $203.66, +0.6%)

**새 재료 (Form 4 × 4, 12-18 07:39 KST 일괄 접수)**
| 공시자 | 역할 | 거래 | 내용 |
|---|---|---|---|
| **Shantanu Narayen** | Director (Executive Chair) | 12-15~16 장내 매도 **100,000주** (평균 약 $198.45) | **$19,845,474** |
| Steven Day | Interim CFO & SVP | M 312 → F 154주 ($30,510) | 옵션행사·세금 원천징수 (장내 매도 아님) |
| Adele Louise Pentland | Chief Legal Officer & EVP | M 1,950 → F 966주 ($191,384) | 동일 |
| Jillian Forusz | SVP & CAO | M 226 → F 112주 ($22,189) | 동일 |

- 링크: [Narayen Form 4](https://www.sec.gov/Archives/edgar/data/796343/000079634326000185/0000796343-26-000185-index.htm) · [Day](https://www.sec.gov/Archives/edgar/data/796343/000079634326000184/0000796343-26-000184-index.htm) · [Pentland](https://www.sec.gov/Archives/edgar/data/796343/000079634326000183/0000796343-26-000183-index.htm) · [Forusz](https://www.sec.gov/Archives/edgar/data/796343/000079634326000182/0000796343-26-000182-index.htm)
- **뉴스가 Form 4를 따라붙음**: 24h 뉴스 20건 중 대표 헤드라인 *"Adobe executive chair Shantanu Narayen sells $19.8M in stock"*(Investing.com, 09:47 UTC) · *"Adobe: Narayen Trust Sells 100K Shares for Tax, Estate Planning"*(StockTitan, 12-17 22:40 UTC). 24h 뉴스 20건 vs 전일 37건(0.54x) · tone -10.0 (20건 중 +1 / −3).
- **Bluesky**: 97건+ (하한) · 캐시태그 `$ADBE` 9건. 예: *"🚨 $ADBE NARAYEN SHANTANU (Insider) sold 100,000 shares at an average price of $198.4547…"*
- 직전 실적 8-K 2.02: 2026-12-09 (다음 분기 일정은 무료 캘린더에 없음).
- **시장 반응**: 전일 $202.45 (+0.6%) → 프리마켓 +0.6% (52주 저가 부근 $190.12, 1년 -41.8%).

**왜 high인가**: Executive Chair 장내 매도 **$19.85M ≥ $10M** + 뉴스가 이를 즉시 반영.

---

### 🟩 MRVL — Marvell Technology ($176.69 → 프리마켓 $172.00, -2.7%)

**새 재료**
| 시각 (KST) | 폼 | 내용 | 링크 |
|---|---|---|---|
| 12-18 06:22 | **S-4/A** (Amendment No. 1) | Lumentum Holdings 인수 합병 등록신고서 수정 (공동 위임장/설명서) | [S-4/A index](https://www.sec.gov/Archives/edgar/data/1835632/000110465926138474/0001104659-26-138474-index.htm) |
| 12-18 05:46 | **Form 4** | CEO **Matthew J. Murphy** 12-15 장내 매도 7,500주 @ $152.10 = **$1,140,750** | [Form 4](https://www.sec.gov/Archives/edgar/data/1835632/000162828026080036/0001628280-26-080036-index.htm) |

- **S-4/A 맥락**: 2026-11-01 체결된 Agreement and Plan of Merger(Marvell · Java Merger Sub I·II · Lumentum)에 따른 거래. Marvell이 Lumentum을 인수하는 합병의 등록서류 1차 수정(No. 333-300349) — **신규 딜 발표는 아니고 이미 발표된 딜의 진행 단계**.
- **시장 반응**: 전일 **+11.0%** ($176.69) → 프리마켓 -2.7%. 헤드라인: *"Chip Stocks Enter Bull Market – CRDO, LSCC, COHR, MRVL Lead Year-End Rebound"*(Yahoo Finance).
- **뉴스 24h**: 47건 vs 전일 26건 = **1.81x** · tone +10.6 (47건 중 +9 / −4).
- **Bluesky**: **15건 (24h) vs 11건 (전일) = 1.36x — 상한 미도달로 정확히 셈** · 캐시태그 `$MRVL` 12건.
- 직전 실적 8-K 2.02: 2026-12-01 (다음 분기 일정은 무료 캘린더에 없음).

**왜 medium인가**: 합병은 신규 발표가 아닌 S-4/A 수정이고, 내부자 매도도 $1.1M로 $10M 기준 미만. 다만 전일 +11% 급등·뉴스 1.81x와 겹쳐 관찰 가치 있음.

---

## 3. 번들 구성 — 무엇을 "한 장"으로 묶었나

| 재료 | 소스 (무료·공식/공개) | 이번 샘플에서 잡은 것 |
|---|---|---|
| 공시 (8-K·10-Q·S-3ASR·S-4/A) | SEC EDGAR submissions + Archives | 8-K 2.02 2건, 10-Q 1건, S-3ASR 1건, S-4/A 1건, item 설명 매핑 |
| 내부자 지분 (Form 4) | SEC EDGAR Form 4 XML 파싱 | 7건 — 장내 매도/세금 원천징수/옵션행사 구분·주수·단가·금액 |
| 실적 일정 | 8-K 2.02 이력 + Alpha Vantage EARNINGS_CALENDAR | 직전 실적일 5종목, 다음 실적일 AMD 2027-02-02 |
| 뉴스 촉매 | Google News RSS (24h + 전일) | 건수·급증률·상위 헤드라인 6개·헤드라인 tone |
| 소셜 언급 | Bluesky `api.bsky.app` searchPosts | 24h/6h 건수, 전일 대비 급증률(가능한 경우), 샘플 텍스트 |
| 가격 반응 | CNBC quick quote (전일 종가 + 프리마켓) | 전일 등락률·프리마켓 가격/등락률·52주 범위 |

**"감성 점수 상품"이 아님**: tone은 뉴스 헤드라인에 사전(lexicon)을 적용한 참고 수치 한 줄일 뿐이고, 상품의 핵심은 **여러 소스의 "오늘 처음 뜬 항목"을 한 JSON으로 묶은 diff**입니다.

---

## 4. 데이터 한계 & 품질 캐비앗 (정직하게 밝힘)

- **Bluesky 100건 상한**: `searchPosts`는 커서 2페이지가 HTTP 403이라 쿼리당 최신 100건만 받습니다. 24시간 안에 100건을 채운 종목(MU·NKE·AMD·ADBE)은 24h 언급 수가 **하한값(≥)** 이며, 전일 대비 급증률(`spike_x`)은 `null`로 둡니다. MRVL만 상한 미도달로 정확한 24h/전일 비교(15 vs 11)가 가능.
- **키워드 오염**: "Nike"·"Adobe" 키워드 검색에는 주식과 무관한 브랜드 잡담(운동화·디자인 툴)이 섞입니다. 그래서 `cashtag_mentions_24h`(예: `$NKE` 29건, `$MRVL` 12건)를 함께 저장해 구분할 수 있게 했습니다.
- **뉴스 건수 상한**: Google News RSS는 쿼리당 100건까지만 반환합니다. MU·AMD는 24h·전일 모두 100건 상한이라 급증률을 `null` 처리(`spike_capped: true`).
- **날짜 경계**: 전일 건수는 Google News의 `after:2026-12-16 before:2026-12-17` 연산자 결과(대략 미국 태평양일 기준 24h 창)로 셉니다. 24h 건수(`when:1d`)와 창이 몇 시간 어긋납니다.
- **가격 시점**: 프리마켓 값은 2026-12-18 06:2x~06:3x ET 스냅샷(정규장 개장 전)이라 장중에 변합니다. US 정규장은 이 리포트 생성 시점 기준 아직 개장 전(09:30 ET).
- **tone 사전**: 단순 단어 매칭(예: "cut"이 "price target cut"과 "job cuts" 모두 음성)이라 거친 지표입니다. 재료 중 하나로만 표시.

---

## 5. 원가 실측치 (이번 샘플 1회 실행, 5종목 · 24.3h 창)

| 소스 | HTTP 요청 | 바이트 | 429 | 비고 |
|---|---:|---:|---:|---|
| SEC EDGAR (`data.sec.gov` 5 + `www.sec.gov` 11) | 16 | 1.57 MB | 0 | User-Agent만 있으면 무료, fair access ≤10 req/s (0.12–0.15s 간격으로 호출) |
| CNBC quick quote | 5 | 11.8 KB | 0 | 키 없음, 비공식 공개 엔드포인트 |
| Google News RSS | 11 (10+재시도 1) | 823.8 KB | **1** | ADBE `when:1d` 첫 호출 429 → 2초 후 재시도 성공 |
| Bluesky `api.bsky.app` | 14 | 3.34 MB | 0 | 무인증, 레이트리밋 헤더 없음, 쿼리당 100건 상한 |
| Alpha Vantage EARNINGS_CALENDAR (demo) | 1 | 102.7 KB | 0 | demo 키로 동작 확인(무료 키는 25 req/일) |
| **합계** | **47** | **5.85 MB** | **1** | **소요 18.1초** · 오류(재시도 후) 0 |

- **종목당**: 9.4 요청 · 3.6초 · 1.17 MB.
- **Apify 컴퓨트 환산**: 256MB 런 기준 기존 실측(5~6초 ≈ $0.00117 → 약 $0.0002/초)으로 이번 18.1초 ≈ **$0.0035/런** → 종목당 **$0.00071**.
- **현금 지출 0원**. 무료 플랜 월 $5 크레딧으로 이 5종목 런을 약 **1,416회** 돌릴 수 있고, $0.05/종목 판가 기준 **원가 비중 1.4% (컴퓨트 기준 마진 98.6%)**.
- 참고: 세션 중 Yahoo Finance chart 엔드포인트를 빠르게 ~20회 찔러 보다 429가 나서 최종 수집기에서는 제외하고 CNBC quote로 대체했습니다(무인증 공개 소스의 숨은 레이트리밋 사례).

---

## 6. 이 리포트를 다시 만드는 방법

- `sample-output.json` — 이 리포트의 기계용 원본(요약·티커별 상세·비용·읽는 법).
- [`src/stock_catalyst_mcp/`](src/stock_catalyst_mcp/) — 같은 수집 로직(SEC EDGAR·CNBC·Google News·Bluesky·Alpha Vantage)을 담은 로컬 stdio MCP 서버. `watchlist_diff(["MU","NKE","AMD","ADBE","MRVL"], window_hours=24)`로 동일한 형태의 diff를 다시 뽑습니다(수치는 실행 시점 기준).
- [`tests/`](tests/) — 오프라인 단위 테스트와 실제 stdio JSON-RPC 테스트(`python tests/raw_jsonrpc_check.py`).
- [`PRICING.md`](PRICING.md) — 경쟁 앵커·단가안 A/B·원가·검증 게이트.
- 이 샘플은 기준선(baseline)이 없는 **최초 실행**이라 24시간 창 안의 모든 항목이 "새 재료"로 표시됩니다. 서버를 매일 돌리면 이전 출력과 비교해 실제 변화만 남길 수 있습니다.

*생성: 2026-12-18 20:31 KST · 무료 공개 소스 실측 · 투자 조언 아님*
