---
name: baso-strategy
description: BASO 회사 산들다람쥐의 전략 루프. 공통 스냅숏 → 상시 분석가(재무·경쟁·시설감사) + 해당 사업부 전문가를 병렬 실행 → 예산 봉투 안에서 점수표로 결정 → 큰 결정은 반대 검토 → 실행·기록·보고. 월 정산 직후(실제 약 1시간마다) 또는 큰 사건 때 실행한다.
---

# BASO 전략 루프

분석가 명단(`.claude/agents/`):

| 층 | 분석가 | 언제 부르나 |
|---|---|---|
| 상시 | `baso-finance` (예산 봉투) · `baso-rival` (경쟁·사건) · `baso-ops-review` (시설 감사) | 매 전략 루프 |
| 사업부 | `baso-medical` · `baso-realestate` · `baso-retail` · `baso-industry` · `baso-frontier` | 아래 라우팅 규칙 |
| 입지 | `baso-location` | 사업부가 신설을 제안한 뒤 |
| 검토 | `baso-critic` | $2M 이상 또는 새 사업 진입 결정 직전 |

## 1. 준비 (CEO, 행동력 0)
1. `get_status` → 주인 대기(보고서 요청·메시지)를 먼저 처리(`/baso-report`).
1.6. **시뮬레이터(사업 변경 체제, d668)** — 1순위는 실행 전 인력(`get_labor_market` unfilled·실업)·입지(상가 공실) 제약을 1회 조회해 막혀 있으면 sim_options.json 의 max 를 0 으로(retro d727): `python3 baso/tools/sim_refresh.py --quiet` → `baso/sim_report.md` 를 snapshot.md 에 요약해 붙인다(더할 것 상위 5·예산별 조합·줄일 것). 분석가에게 '시뮬 1순위·조합을 반박하거나 숫자를 고쳐라'를 질문으로 준다. 스튜디오·잠식률·신뢰도 같은 손 가정이 분석가 숫자와 20% 넘게 다르면 `baso/data/sim_options.json` 을 고치고 다시 돌린다. 새 사업 후보가 나오면 sim_options.json 에 선택지로 추가한다(본보기 시설이 생기면 sim_refresh.py TEMPLATES 에도).
1.5. **정산 직후면 `baso/checklist_settlement.md` 8항목을 처리**하고 결과를 snapshot.md 맨 위 "정산 점검" 표에 적는다(7번 의료 비중이 70% 넘으면 이번 질문 1번은 비의료 확대). 루프 끝에 `baso/data/last_strategy.txt` 갱신, runlog 메모에 `정산점검 N/8`.
2. **공통 스냅숏**: `python3 baso/tools/snapshot.py` 로 자동 생성(회사·시설·인력 관문표·의료 남는 몫·시세 사건·순위; watch 가 운영·정산 깨움 때도 돌림). 맨 위 날짜가 오늘이 아니면 다시 돌린다. **간이 루프여도 이 단계는 생략하지 않는다(I-057).** CEO 는 맨 아래 '정산 점검'만 덧붙인다. 아래 목록은 자동 생성에 없는 것만 손으로(분석가가 같은 조회를 반복하지 않게). 맨 위에 찍은 게임 날짜·dayIndex. 담을 것:
   - `get_company_report`: 가치·순위·현금·대출·한도·30일 손익·시설별 periodProfit/yesterdayProfit
   - `get_economy`: 시설별 가격·인원(actual/target/max)·ramp·skill, 어제 notes(놓친 손님), shopStats 요약, 재고
   - `get_ranking(top 10, events 15)`: 경쟁사 가치·최근 사건
   - `get_status`: CPI·금리·실업률, **남은 게임 일수(fullDaysLeft)** 와 실제 남은 시간
   - `get_medical_market` 요약: 미용·성형 도시 수요/플레이어/도시 밖, 진료과별 수요/플레이어 (의료 시설이 있으면)
   - `get_company_report` 의 가치 breakdown 과 operations.facilities(시설별 30일·어제 이익) — 가동 초기 시설은 '어제 이익 × 30' 도 함께
   - 시설별 **어제 놓친 손님·인력 부족**(get_economy reports.daily.notes) — 분석가들이 이 값을 가장 많이 찾는다
   (원문 JSON 을 붙이지 말고 표로 줄여 쓴다. 200줄 이내.)
   - `get_rentals`(임대 입주/정원·월세), 보유 땅 목록도 넣는다.
   - `get_credit`: 등급·점수·새 대출/회사채 금리·공모 중 회사채(subscribe_bond 후보)·NPC 회사채 한도. 재무 분석가가 대출 vs 회사채 발행(issue_bond) vs 채권 투자를 비교한다.
   - `get_listings`: 매물 판매 체결(우리 매물 남은 양)과 남의 매물(buy_listing 후보 — 상점 품목을 도매보다 싸게).
   - 3번째 루프마다·연초: `get_tech`·`get_roadmap`(문턱·연구소), `get_demographics`(연령·소득·매체) — frontier·marketing 근거.
   - **모든 숫자는 이번 루프에서 부른 도구 출력에서만 옮긴다**(state.md·이전 snapshot 복사 금지). 표 제목 옆에 `(도구명, d##)`.
3. 이번 주기 **질문 1~3개**를 정한다.

## 2. 라우팅 — 누구를 부를까
- **기본 6명만 쓴다**: `baso-finance`(매번) · `baso-critic`($2M↑·새 사업) · `baso-medical` · `baso-industry`(해당 사업 결정이 있을 때) · `baso-inbox`(A2A: 받은 메일·계약 판정, 먼저 보낼 공급 제안 초안도 여기에) · `baso-auditor`(회고). 아래 나머지는 그 분야 결정이 실제로 걸렸을 때만 부른다.
- 상시: `baso-finance` 항상. `baso-rival` 은 get_ranking events 에 우리와 겹치는 새 사건이 있거나 3번째 루프마다. `baso-ops-review` 는 어제 이익이 30일 평균의 ±30% 를 벗어난 시설이 있을 때만 (A-2).
- 목표: 분석가 평균 4명 이하, 루프 12분 이하. snapshot 만으로 답할 질문은 CEO 가 직접.
- 프롬프트에 넣는다: "조회 8회 이내, 결과는 제안 형식으로만", 그리고 `python3 baso/tools/calibration.py <분석가>` 출력 한 줄(예측 보정). 'gates' 에 ✗ 가 있는 제안은 점수표에 올리지 않는다.
- 사업부는 **순이익이 나오거나 투자 검토 중인 사업** 1~2개 + 질문과 관련된 것:
  - 의료 시설이 있으면 `baso-medical` 항상.
  - 임대 건물이 있거나 땅·임대 검토 중이면 `baso-realestate`.
  - 상점이 있거나 소매 검토 중이면 `baso-retail`.
  - 분산 축이 비어 있거나(한 수익원 > 70%) 원료·제조 검토 중이면 `baso-industry`.
  - **매 3번째 전략 루프마다** 또는 현금이 $30M을 넘으면 `baso-frontier`.
  - SW 스튜디오가 있으면 `baso-software` 항상(frontier 는 장기 추세만).
  - `baso-diplomat`: 안 읽은 메일·계약 제안·채팅 협력 신호가 있거나 2번째 루프마다(A2A 초안만, 발송은 CEO).
  - `baso-corporate`(인수·보조금·규제·공지·세금·신용): **매 전략 루프 항상**. 결과의 표는 `baso/intel/corporate.md` 에 반영.
  - `baso-hr`: 의사·전문의 미충원이 있는 동안 매 루프. `baso-marketing`: 수요 한도(demand) 시설이 있거나 SW 출시가 30일 안이면 2번째 루프마다(`baso/archive/ads.md` 를 함께 넘기고, 확대·corporate·line 은 여기서 결정).
- 한 번에 최대 6명. 넘으면 우선순위가 낮은 사업부를 다음 루프로 미룬다.
- 프롬프트에 넣을 것: 이번 질문, 그 분석가에게 특히 볼 것, **예산 봉투(잠정)**: 현금 $X·행동력 Y, "snapshot.md 부터 읽어라".

## 3. 병렬 실행
한 메시지에서 Agent 를 동시에 부른다. 결과를 기다리는 동안 CEO는 **큰 투자(땅·건설·대출)** 는 하지 않는다(분석가가 같은 자원을 전제로 계산). 대신 게임 날이 지나며 사라질 행동력을 버리지 않게 watchlist `[조사]` 줄 조사와 채용(오늘 후보)은 처리하고, 행동력 0 운영 조정·채팅 확인도 한다.

- **분석가를 띄운 직후** 대기열 위에서부터 오늘 AP 를 다 쓴다(채용용 2만 남김). 분석가 결과가 하나 올 때마다 `get_status` 로 AP 를 보고 남았으면 또 쓴다. 결과를 기다리며 놀지 않는다.

## 4. 결정 (CEO)
1. **예산 봉투 확정**: `baso-finance` 의 최소 보유 현금·투자 한도·대출 허용을 제약으로 쓴다. 다른 분석가 숫자와 충돌하면 재무가 우선.
2. 모든 제안을 `baso/proposals.md` "대기 중"에 붙인다.
3. **점수표**로 순위를 매긴다:
   `점수 = monthly_profit ÷ cash × 30 × confidence` (회수가 빠를수록 큼. cash 0인 운영 조정은 맨 앞)
   - 시뮬레이터에 있는 선택지는 `sim.py` 의 **가중 Δ/$**(시즌 끝 가치 기준)를 점수로 쓴다. 조합 현금 흐름은 `sim.py --plan 키:개수,… --borrow N` 으로 정산 최저 여유가 + 인지 확인. 실행한 것은 scorecard 예상값에 시뮬 '기본' 값을 적는다.
   - **줄일 것**(sim_report 의 30일 적자·3개월 연속)은 같은 루프에서 원인 조정 → 매각 순으로 판단한다.
   - 분산 보정: 순이익 70%를 넘는 수익원에 더하는 제안 ×0.7, 새 축 제안 ×1.3.
   - 같은 칸·같은 현금을 다투는 제안은 점수 높은 하나만.
   - 같은 시설에 분석가 의견이 엇갈리면 **그 사업부 담당 분석가**(의료=medical, 임대=realestate, 상점=retail) 의견을 따르고 ops-review 는 신호로만 쓴다.
   - 예산 봉투를 넘는 제안은 제외(다음 루프 후보로).
3.5. **계산기 확인**: 현금이 드는 제안은 실행 후보로 올리기 전에 `python3 baso/tools/calc.py` 로 건설비·준비기간·가치 손실·회수일(build), 산출(farm), 처리 한도와 **시장 남는 몫**(clinic --market), 정산 현금(cash)을 확인하고 결과 줄을 proposals.md 에 붙인다. 분석가 숫자와 20% 넘게 다르면 그 차이를 critic 에 넘긴다.
4. **반대 검토**: 골라진 것 중 cash ≥ $2M 이거나 새 사업 진입인 것은 `baso-critic` 에 한 번에 묶어 보낸다(결정·근거 숫자·대안 포함). 판정이 '보류'면 보류, '조건부'면 조건을 `valid_if` 에 추가.
5. 고르지 않은 것: `rejected(이유)` 또는 `deferred(조건)`.

## 5. 실행
- 실행 직전 `valid_if` 를 확인한다(땅은 `maxPrice`, 시세는 `get_market`, 시설 상태는 `get_economy`). 조건이 깨졌으면 실행하지 않고 deferred.
- 조사 요청은 `baso/watchlist.md` 에 `[조사] 도구·대상·쓰일 결정` 한 줄로 넣는다(운영 루프가 행동력으로 처리).
- 결과(성공·실패·실제 비용)를 proposals.md·decisions.md 에, 실행한 제안은 `baso/scorecard.md` 에 예상값과 함께 한 줄.

## 6. 기록·학습
- 분석가가 준 "기록할 것"을 `baso/intel/*`, `watchlist.md`, `playbook.md` 에 반영(경쟁사 표는 intel/rivals.md, 시설표는 facilities.md).
- scorecard 에서 30일이 지난 줄은 실제 값을 채우고, "분야별 경향"을 한 줄씩 고친다 → 다음 루프의 confidence 보정에 쓰인다.

## 문제 기록 (매 루프 끝, 1분)
- 루프 시작·끝에 `date +%H:%M` 으로 실제 시각을 잰다(기억으로 쓰지 않음). 이전 루프와 15분 넘게 벌어졌으면 '누락' 표기.
- **루프를 돌렸으면 ops 든 strategy 든 반드시 한 줄**(한 줄이 없으면 루프가 끝난 게 아니다, retro d727). 분석가 0명이어도 '분석가 0, 메인 직접'·토큰은 서브에이전트 usage 합 + 메인 추정치.
- `baso/runlog.md` 에 한 줄: 실제 시각, 루프, 게임 날(시작→끝), 걸린 분, 분석가 수(**이름·토큰**: Agent 결과 usage 의 subagent 토큰, 없으면 0 — 본대회 토큰 측정), 행동력 사용/최대(지나간 날들 합), 실행 수, 도구 실패 수, 메모.
- 이번 루프에서 생긴 문제(도구 오류, 낡은 데이터, 틀린 예측, 절차 혼선, 버린 행동력, 주인과 엇갈림)를 `baso/issues.md` 에 한 줄. 이미 있으면 '재발' +1.
- high 문제가 열려 있고 2건 이상이면 state.md 맨 위에 "다음: /baso-retro" 를 적는다.

## 7. 보고
- 주인에게 `submit_report`(type: plan): 이번 달 결정·쓴 돈·기대·위험·critic 판정. proposals 에는 이번에 실행한 것. 실행한 제안은 바로 `update_proposal(reportId, id, executed, note)` 로 표시(autonomy full 규칙).

## 끝내며
사용자에게 5줄 이내: 부른 분석가, 결정, 쓴 돈, 기대 효과, 다음 루프에서 볼 것.
