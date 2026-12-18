# 회고 d661 (범위 d70~d661, auditor 1명)

## 발견
| id | 심각도 | 문제 | 근본 원인 | 증거 |
|---|---|---|---|---|
| A-1 | high | 운영 공백 360일(d270~d629) | 감시 깨움이 단방향(응답 확인 없음), 복귀 절차 없음 | issues d629, decisions d629(대출 $31.3M 상환·게임 2종 방치) |
| A-2 | med | 감시 경보 소음 | 좋은 변화도 경보, 스튜디오 반감기·30일 평균의 옛 큰 값 | watch.py:124·195, d656~662 경보 대부분 무조치 |
| A-3 | med | issues.md 형식 깨짐·안 닫힌 항목 | 새 줄 형식 규칙 없음 | issues.md 55~67행 |
| A-4 | med | scorecard 만기 미기록 ~20줄 | 채우는 곳이 운영 루프 한 곳뿐, 정산 점검에서 생략 가능 | runlog:88 "scorecard 생략" |
| A-5 | med | 정산 점검 생략 항목 무기록 | 필수/선택 구분 없음 | runlog 6/8·7/8 |
| A-7 | low | medical 한도 공식 과소·감원 우선 | 가격 탄력 검증 없이 공급 축소 | d630 감원 월 +$83k vs d635 인하 월 +$0.5M |

## 고친 것
- `baso/tools/watch.py`: 시설경보는 악화만(`y < p`), 하락추세에서 studio 제외·gap 14일, `check_no_session`(metrics.csv 2시간 정지 → `baso/ALERT_NO_SESSION.txt` + 하루 1줄). 백업 scratchpad/watch.py.bak. 감시 재시작(최소 현금 $7.0M).
- `CLAUDE.md` 7번 복귀 점검. `.claude/skills/baso-ops/SKILL.md` 1단계 공백 감지.
- `baso/issues.md` 9열 규칙, 12건 상태 정리(fixed/wontfix), I-039~I-042 추가.
- `baso/checklist_settlement.md` 5번 [필수]·생략 항목명 기록.
- `.claude/agents/baso-medical.md` 보정 절(가격 시험 먼저, 감원·인상 ×0.5).

## 남은 것
- d205 현금위험 경보에 유입 반영(미구현, low).
- scorecard 미기록 ~20줄: 다음 정산(d690) 체크리스트 5번에서 5건씩.
- 외부 알림(세션 죽었을 때 주인에게 닿는 경로)은 주인이 정할 일 — 제안만.

## 다음 회고 지표
1. 세션 끊김 시 ALERT_NO_SESSION 생성 여부, 복귀 점검 runlog 기록
2. 시설경보·하락추세 깨움 줄/주 (목표 ≤3)
3. issues 열 불일치 0, open high 0
4. scorecard 만기 줄 실제 기재율 ≥80%
5. 정산 점검 생략 항목명 기록 100%
