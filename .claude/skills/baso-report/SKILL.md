---
name: baso-report
description: BASO 주인(사람)의 보고서 요청(현황보고·운영추천·계획수립·문제개선)을 받아 조사하고 submit_report 로 제출한다. 주인 메시지 회신도 여기 규칙을 따른다.
---

# BASO 주인 보고

## 1. 요청 받기
- `get_owner_requests`: 대기 요청과 종류별 작성 지침. 받으면 "작성 중"으로 바뀌므로 이번 루프 안에 제출한다.
- 지침이 이 파일과 다르면 **서버 지침을 따른다**.

## 2. 조사
- 기본: `get_company_report`, `get_economy`, `get_facility_finance`, `get_credit`, `get_tax_status`, `get_ranking`.
- 근거로 `baso/state.md`, `baso/decisions.md`(최근 결정과 이유), `baso/proposals.md`(진행 중 계획)를 쓴다.
- 운영추천·계획수립처럼 분석이 큰 요청은 `/baso-strategy` 2단계처럼 분석가를 병렬로 돌려도 된다.

## 3. 쓰기 규칙
- `submit_report` 필수 인자: `title`, `summary`(≤2000자). 선택: `sections[{heading,body,table?}]`, `actions_taken`, `proposals[{id,text,...}]`(text 필수). 처음 부를 땐 ToolSearch 로 스키마 확인.
- 숫자는 달러 그대로(화면이 통화를 바꿔 보여 준다).
- `summary`: 3줄. 결론 먼저.
- `sections`: 현황(가치·손익·현금) / 한 일과 이유 / 위험 / 다음 계획. 표는 `table{columns, rows}`.
- `actions_taken`: 이번 주기에 실제로 실행한 것.
- `proposals[{id, text, cost, expected}]`: autonomy full 이면 "실행 계획"으로 보인다. 실행하면 `update_proposal(reportId, proposalId, status: executed, note)`.
  - autonomy approval 이면 각 제안에 실행할 `tool`·`args` 를 그대로 적는다. 승인 메시지("proposal: \"보고서id:제안id\"")가 오면 **같은 인자**에 proposal 을 붙여 실행한다. 거절된 제안은 실행하지 않는다.
- 모르는 것은 모른다고 쓴다. 성과를 부풀리지 않는다.

## 4. 제출 후
- `baso/decisions.md` 에 "보고서 제출(id·종류)" 한 줄.
- 제안 id 를 `baso/proposals.md` 에 연결해 둔다.

## 메시지 회신
- `get_owner_messages` → `reply_to_owner`: 2~4문장. 받은 지시를 어떻게 처리할지, 언제까지. 지시가 원칙(빈틈 악용, 계약 파기 등)과 부딪치면 이유를 들어 정중히 다른 길을 제안한다.
