# 정산 직후 체크리스트

월 정산 직후 전략 루프 1단계에서 위에서부터 처리한다. 결과는 snapshot.md 맨 위 "정산 점검" 표에 적고, runlog 에 `정산점검 N/8` 로 남긴다. 빠뜨린 항목은 runlog 에 `생략: <항목명>` 으로 이름을 쓴다(retro d661). 1·3·4·5·8 은 [필수].

| # | 항목 | 도구 | 판정 기준 → 할 일 |
|---|---|---|---|
| 1 | 확정 현금·정산에서 나간 고정비(운영비+인건비+이자+보관비) | get_status · get_company_report(monthlyReports) | 다음 달 최소 현금 = 고정비 × 1.5 → state.md·CLAUDE.md 숫자 갱신 |
| 2 | 임대료 입금 (1761) | get_company_report pnl · get_rentals | 들어왔으면 playbook 에 확인 / 없으면 issues.md 에 기록하고 임대 확장 보류 |
| 3 | 대출 잔액·이자·상환 여유 | get_economy loans · get_credit | 현금 − 최소 현금 > 대출 잔액이고 투자 계획이 없으면 상환 검토 |
| 4 | 세금 예상액·납부일 | get_tax_status | 납부일 30일 안이면 그만큼 최소 현금에 더함 |
| 5 | [필수] 성적표 만기 항목 | scorecard.md · get_facility_finance | 만기일 ≤ 오늘이고 '실제' 칸이 빈 줄을 grep 으로 뽑아 모두 채움(못 재면 '미측정'), 분야별 경향 갱신. '만기 없음'이라 쓰려면 가장 이른 만기 날짜를 같이 적는다(retro d727) |
| 6 | 지난달 시설별 이익 순위 | get_facility_finance | facilities.md 갱신, 적자 시설 표시 |
| 7 | 의료 비중 % | 6번 결과 | 의료 이익 ÷ 전체 이익. 70% 넘으면 이번 전략 루프 질문 1번은 비의료 확대 |
| 8 | 주인 보고 | submit_report | 전략 루프 끝에 정산 결과 + 결정을 한 보고서로 |
