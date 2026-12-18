# 회고 d727 (범위 d661~d727, auditor 1명 40.6k 토큰)

## 발견
| id | 문제 | 원인 | 심각도 |
|---|---|---|---|
| A-1 | runlog 66일에 5줄, 메인 토큰 칸 없음 | 칸이 서브에이전트 usage 만 가리킴, 분석가 0 이면 건너뜀 | high |
| A-2 | '미용 하한 $150' 미확인 가정으로 대응 4번 미룸, 시뮬 1순위가 인력 제약 모름 | lessons 에만 기록, 절차에 '확인함/미확인' 구분 없음 | high |
| A-3 | 행동력 26/일 대부분 폐기, 미사용 도구 53개 주인 요청 전까지 점검 안 함 | 남은 AP 사용처 규칙 약함 | med |
| A-4 | scorecard 만기 공란, 정산 점검에 '만기 없음' 오기 | 날짜 비교 없이 판단 | med |
| A-5 | 시뮬이 실행 가능성(인력·입지) 모름 | sim_refresh 는 손익만 갱신 | med |
| A-6 | issues 상태 칸과 비고 모순(fixed 인데 open) | 닫을 때 상태 칸 미변경 | low |
| A-7 | 본대회 폴더 복사 시 오염·id 점검 반복 없음 | 초기화 목록·반복 점검 없음 | high |

## 고친 것
- ops·strategy SKILL.md 문제 기록: 루프마다 반드시 한 줄 + 메인 토큰 추정 (A-1)
- ops SKILL.md 5.1: 제약은 '확인함/미확인 가정' 표시, 2번 미루면 재시험 (A-2)
- ops SKILL.md 4절: AP 8↑ 남으면 미사용 도구·survey_block 시험 (A-3)
- checklist_settlement.md 5번: 만기 줄 grep 전부, '만기 없음'엔 최초 만기일 (A-4) + scorecard 3줄 채움
- strategy SKILL.md 1.6: 시뮬 1순위 실행 전 labor·입지 조회 후 게이트 (A-5)
- issues.md 규칙 줄 + I-038·d194·d217 fixed, d205·d209 wontfix, I-043 low·관찰 (A-6)
- agentgames-eval: 스킬·점검표·playbook·lessons·watch.py 동기화, START.md 첫 루프 점검, ops/strategy 첫 단계 id 확인 (A-7)

## 고치지 않음(잘 되는 것)
4단 결정 형식(d690 이후 준수), watch.py 정산 멈춤 감지, 정산 현금 관리(d714 선제 대출·d722 상환), 단일 실행자 규칙.

## 다음 회고 지표
- runlog 줄 수 ÷ (결정 수 + 조치 없음 루프) ≥ 0.8, 토큰 칸 공란 0
- '미루기' 2번 연속 항목 0
- AP 사용률(runlog), 사용 도구 종류 수(actions.jsonl)
- scorecard 만기 지난 공란 0
