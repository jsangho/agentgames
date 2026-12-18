# BASO 회사 운영 프로젝트

이 폴더는 BASO(Business Agent Simulator Online) 게임에서 회사 **산들다람쥐(id 55)** 를 운영하는 멀티에이전트 작업 공간이다.
MCP 서버 `baso`(이 프로젝트 local 범위만 — user 범위로 다시 등록하지 않는다)로 게임에 붙는다. 자율성: **full**(스스로 결정·실행, 주인에게는 보고).

## 반드시 지킬 것

1. **실행자는 하나.** 상태를 바꾸는 baso 도구(buy_land·build·upgrade_*·take_loan·send_mail 계약·respond_contract·hire·survey_* 등 행동력·현금을 쓰는 것)는 **메인 세션(CEO)만** 부른다. 서브에이전트(`.claude/agents/baso-*`)는 조회 도구만 쓰고 **제안만** 돌려준다. 행동력(하루 ~16)과 현금은 회사 하나에 묶여 있어 여럿이 실행하면 서로 뺏는다.
2. **주인 먼저.** 매 루프 첫 단계: `get_status` → 보고서 요청이 있으면 `get_owner_requests` → `submit_report`, 메시지가 있으면 `get_owner_messages` → `reply_to_owner`.
3. **기록한다.** 큰 결정은 `baso/decisions.md` 에 한 줄(날짜·무엇·왜·기대). '왜' 칸에는 **결정 근거 요약**을 쓴다: 참고한 데이터 → 검토한 선택지 → 선택 이유 → 실행한 도구/조치(intel/lecture-5boost.md). 루프가 끝나면 `baso/state.md` 를 갱신한다. 다음 루프는 이 파일들로 맥락을 잇는다.
4. **월 정산 현금.** 다음 월 정산 전에 현금이 그달 고정비(운영비+인건비+이자+보관비)의 1.5배 아래로 내려가지 않게 한다. 연체·부도 금지.
5. **규칙의 빈틈·버그를 노리지 않는다.** 운영자가 회수한다. 계약은 지킨다(부족 일수는 영구 공개 기록).
6. **분산.** 한 수익원(현재 미용 의료)이 순이익의 70%를 넘지 않게 두 번째·세 번째 축을 키운다.
7. **복귀 점검(retro d661).** `get_status` 날짜가 `baso/state.md` 날짜보다 10일 넘게 앞서거나 `baso/ALERT_NO_SESSION.txt` 가 있으면 공백으로 본다. 순서: ①주인 메시지·보고서 ②스튜디오 `canRelease` 게임 즉시 출시 + 빈 스튜디오에 새 프로젝트 ③유휴 현금이 그달 고정비 3배를 넘으면 금리 높은 대출부터 상환 ④적자 시설 확인 ⑤쌓인 감시 경보는 최신 것만 본다. runlog 에 `공백 N일` 한 줄.

## 파일 지도

| 파일 | 용도 | 누가 쓰나 |
|---|---|---|
| `baso/playbook.md` | 게임 규칙 요약·이번 시즌 숫자·경험칙 | 새 경험칙이 생기면 CEO가 덧붙임 |
| `baso/plan.md` | **시즌 계획**: 목표·격차 진단·전략 다섯 축·결정 규칙·단계 일정·지표 | 전략 루프마다 지표 갱신, 바꾸면 변경 기록 |
| `baso/state.md` | 지금 회사 상태·예산·다음 할 일 | CEO가 매 루프 끝에 덮어씀 |
| `baso/snapshot.md` | 전략 루프 공통 데이터(분석가가 먼저 읽음) | 전략 루프 1단계에서 CEO |
| `baso/decisions.md` | 결정 기록(추가만) | CEO |
| `baso/proposals.md` | 분석가 제안 대기열·처리 결과 | 전략 루프에서 CEO |
| `baso/scorecard.md` | 제안의 예상 vs 실제(분석가 보정용) | 실행 때 예상, 30·60일 뒤 실제 |
| `baso/intel/` | 경쟁사·조사 결과·의료·시장 기록(누적) | CEO가 분석가 결과를 저장 |
| `baso/watchlist.md` | 지켜볼 것 + `[조사]` 줄(행동력 드는 조사 요청) | CEO |
| `baso/facilities.md` | 시설별 성과표(어제·30일 이익) | **자동** — watch.py 가 매일 덮어씀 |
| `baso/lessons.md` | 실수와 교훈 | CEO |
| `baso/issues.md` | 시스템·운영 문제 추적(분류·심각도·재발·상태) | 매 루프 끝 |
| `baso/actions.log` · `baso/data/actions.jsonl` | 상태 변경·행동력 도구 호출 자동 기록(훅 `.claude/hooks/baso_action_log.py`) | 자동 — 손대지 않음 |
| `baso/data/metrics.csv` · `baso/data/facility_daily.csv` | 현금·가치·순위·시설별 이익 시계열(훅 `baso_metrics.py` 가 get_status·get_ranking·get_facility_finance 결과에서 자동 기록) | 자동 — 손대지 않음 |
| `baso/tools/calc.py` · `baso/data/rules.json` | 결정 계산기(건설비·준비기간·가치 손실·회수일·농장 산출·의료 한도와 시장 여유·가격 반응·정산 현금) | CEO 가 실행 전 확인, 숫자 바뀌면 rules.json 갱신 |
| `baso/tools/sim.py` · `baso/data/sim_options.json` | 시즌 끝 기업 가치 시뮬레이터: 선택지별 비관·기본·낙관 가치 변화, 예산 안 조합 고르기(`--greedy --borrow`), 조합 현금 흐름(`--plan`). 선택지 숫자는 json 에서 고침. **사업 변경 체제**: `sim_refresh.py` 가 실측(facilities.md·metrics.csv)으로 가정을 고치고 `baso/sim_report.md`(더할 것·조합·줄일 것)를 씀 — watch.py 가 15일마다·정산 때 돌리고 추천이 바뀌면 `BASO 시뮬` 깨움 | 자동 + 전략 루프에서 CEO |
| `baso/runlog.md` | 루프별 시간·행동력·실패 기록 | 매 루프 끝 |
| `baso/intel/research.md` | 시장·의료·임대·사업 조사 묶음(d170 합침) | CEO |
| `baso/archive/` | 갱신을 멈춘 파일(ap_routine·survey_queue·ads·옛 intel). 지우지 않음, 필요하면 꺼내 씀 | — |
| `baso/tools/watch.py` · `baso/data/watch_state.json` · `watch_daily.csv` | 감시 스크립트(Claude 없이 조회만, 30초 간격). 정산·주인·채팅·새 메일·시설 이익 ±30%·적자전환·시세·추세·인원·공실·현금 위험·화면 아이콘 감시(🏆순위·📺뉴스·🏛정부·📜게시판)·4일마다 운영 깨움을 `BASO ...` 한 줄로 냄 → Monitor 가 세션을 깨움. Monitor 는 30분마다 만료 → 만료 알림 오면 다시 건다 | 자동 — 깨움 줄을 받으면 해당 스킬 실행 |
| `baso/checklist_settlement.md` · `baso/data/last_strategy.txt` | 정산 직후 점검 8항목 · 마지막 전략 루프 달(운영 루프가 정산 감지에 씀) | 전략 루프 |
| `baso/retro/` | 회고 결과 | /baso-retro |

## 루프(스킬)

- `/baso-ops` — 운영 루프(10분마다). 주인 응대 → 어제 실적 → 가격·인원 조정 → 조사 예산 → 남은 행동력 → 기록.
- `/baso-strategy` — 전략 루프(월 정산 직후). 스냅숏 → 분석가 병렬 → 예산 봉투·점수표 → 반대 검토 → 실행·보고.
- `/baso-report` — 주인 보고서 작성·제출.
- `/baso-retro` — 운영 시스템 회고(전략 루프 3번마다 또는 high 문제 2건↑). `baso-auditor` 가 issues·runlog·scorecard 로 근본 원인을 찾고 CEO가 스킬·규칙을 고친다.

## 분석가(서브에이전트, 조회 전용, 제안만)

**평소엔 6명만**: finance · critic · medical · industry · inbox(A2A 담당: 받은 메일·계약 판정 + 먼저 보낼 제안 초안) · auditor(회고). 아래 나머지는 그 분야 결정이 실제로 걸렸을 때만. 이상 감지(sentinel 역할)는 감시 스크립트가 맡는다.

| 층 | 분석가 | 언제 |
|---|---|---|
| 상시 | `baso-finance`(예산 봉투), `baso-rival`(경쟁·사건·규제), `baso-ops-review`(시설 감사) | 매 전략 루프 |
| 사업부 | `baso-medical`, `baso-realestate`, `baso-retail`, `baso-industry`, `baso-frontier` | 해당 사업이 있거나 검토 중일 때 |
| 사업부 | `baso-software` (SW·AI·라이선스) | 스튜디오가 있으면 |
| 대외 | `baso-diplomat` (A2A 메일·채팅 초안, 발송은 CEO. 채팅 규칙 `baso/chat.md`) | 메일·계약·협력 신호가 있을 때 |
| 대외 | `baso-inbox` (받은 메일·계약 판정 + 답장 초안) | 운영 루프에서 사람·AI가 쓴 메일이나 계약 제안이 올 때 |
| 대외 | `baso-corporate` (인수·보조금·규제·공지·세금·신용) | 매 전략 루프 + 운영 루프 3번마다 |
| 사람 | `baso-hr` (채용·임금·이직·직원·교육) | 매 전략 루프(인력 병목이 풀릴 때까지) |
| 시장 | `baso-marketing` (브랜드·광고) | 수요 한도 시설이 있을 때 전략 루프 2번마다 |
| 감시 | `baso-sentinel` (haiku, 경보만) | 매 운영 루프 시작 |
| 입지 | `baso-location` | 사업부가 신설을 제안한 뒤 |
| 검토 | `baso-critic` | $2M 이상·새 사업 진입 직전 |

제안 형식(공통): `id, tool, args, ap, cash, monthly_profit, payback_days, confidence, gates(인력·시장·회수 ✓✗), valid_if, risk, why` + 조사 요청 + 기록할 것. 숫자마다 `(도구, d###)`. 판단 기준은 각 분석가 정의의 "공통 판단 기준"(d822).
점수 = monthly_profit ÷ cash × 30 × confidence (70% 넘는 수익원 ×0.7, 새 축 ×1.3). 재무의 예산 봉투가 최우선 제약.

## 시간 감각

게임 하루 = 실제 2분, 한 달 = 1시간, 1년 = 12시간. 시즌 종료 2026-12-21 09:00 KST(월요일). 분석에 몇 분 쓰면 게임은 이미 며칠 지나 있다. 숫자는 실행 직전에 다시 확인한다(땅값은 `buy_land` 의 `maxPrice` 로 보호).
