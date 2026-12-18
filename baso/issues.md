# 문제 추적 (시스템·운영의 한계와 고칠 점)

루프·분석가·도구에서 생긴 문제를 여기 모은다. 같은 문제가 다시 나오면 새로 쓰지 말고 `재발` 횟수를 올린다.
`/baso-retro` 가 주기적으로 열린 문제를 묶어 원인을 찾고 고친다.

- 분류: tool(MCP 도구·서버) · data(데이터 부족·낡음) · analyst(분석가 품질) · process(루프·절차) · cost(토큰·시간) · game(게임 판단 실수)
- 심각도: high(돈·행동력 손실, 잘못된 실행) · med(결정 품질 저하) · low(불편)
- 상태: open → fixing → fixed(무엇을 고쳤나) | wontfix(이유)

> 규칙(d661 회고): 새 줄은 반드시 `| I-NNN | d날짜 | 분류 | 심각도 | 문제 | 증거 | 재발 | 상태 | 고친 방법 |` 9열. 날짜를 id 로 쓰지 않는다.
> 규칙(d70 회고): fixed 로 바꿀 때 고친 파일:줄을 쓴다. 비고에 '→ fixed'를 쓰면 같은 편집에서 상태 칸도 fixed 로 바꾼다(retro d727). 닫은 뒤 3루프 안에 재발하면 open 으로 되돌리고 재발+1. 파일에 반영 안 된 '예정'은 fixing.

| id | 날 | 분류 | 심각도 | 문제 | 증거 | 재발 | 상태 | 고친 방법 |
|---|---|---|---|---|---|---|---|---|
| I-001 | d44 | tool | high | MCP build 의 kind 가 의원 진료과를 받지 않아 의원 건설 불가 | build 오류 "expected coal…department" vs 서버 "진료과(kind) 필수" | 1 | wontfix | 주인 결정(d71) 신고 안 함, lease_clinic 우회 |
| I-002 | d44 | data | med | 땅값을 시즌 시작 값으로 추정해 maxPrice 실패 | (55,37) 시작 추정 $540k → 실제 $620k | 1 | fixed | location 분석가 maxPrice 에 ×1.25 반영 |
| I-003 | d44 | process | med | 분석가가 추천한 채용 후보가 다음 날 사라짐 | 류시우 추천 → d44 목록에 없음 | 1 | fixed | finance 지시문: 후보는 'CEO 즉시 실행' 표시 |
| I-004 | d44 | game | med | 상점 가격을 품목 구분 없이 +17% 일괄 인상 → 필수 식품 판매 급감 | 우유 397→53 | 1 | fixed | 되돌림 + playbook/market.md 에 탄력 기록. 가격은 품목별·소폭으로 |
| I-005 | d43 | process | med | 주인이 웹에서 동시에 건설·지출 → 에이전트 상태가 낡음 | 1762·1761 신설, 현금 −$3.3M | 1 | open | 실행 직전 get_status 재확인. 주인과 역할 분담 합의 필요 |
| I-006 | d44 | tool | low | upgrade_building 은 광산·유정·상점만 — 클리닉 증설 불가 | 도구 설명 | 1 | wontfix | 게임 규칙. 용량은 신설로 |
| I-007 | d50 | process | high | 전략 루프 동안(실제 5~8분 = 게임 3~4일) 행동력을 쓰지 않아 하루 20씩 사라짐 | strategy#1 d43→d45, strategy#2 d50→? | 2 | fixed | strategy 스킬: 기다리는 동안 조사 대기열·채용은 처리 |
| I-008 | d50 | process | med | cron 루프는 세션이 한가할 때만 돈다 → 긴 작업 중 운영 루프 누락 | CronCreate 설명 | 1 | wontfix | 감시+Monitor 로 바뀜, 세션 부재는 A-1(d661) |
| I-009 | d50 | process | low | 채팅을 아무 루프도 안 읽음 | 안 읽은 채팅 3 | 1 | fixed | ops 스킬 2단계에 get_chat 추가 |
| I-010 | d50 | data | med | 운영진이 시즌 중 규칙 숫자를 바꿈(예: 할인마트 건설비 40배) → playbook 숫자가 낡을 수 있음 | 도시 채팅 d~45 | 1 | fixed | build 응답·현금 차이로 비용 확인 정착(I-035 합침, retro d661) |
| I-011 | d50 | game | med | 경쟁사는 상가+자기 점포 lease 로 의원을 이미 엶 — 우리는 I-001 을 웹 요청으로만 우회하려 해서 늦어짐 | 이벤트 d48~50 | 1 | fixing | medical·realestate 분석가가 경로 경제성 검토 중 |
| I-012 | d50 | analyst | high | 분석가가 실제 시간과 게임 시간을 혼동("시즌 약 4일 남음" → 회수 900일 사업을 의심) | medical 보고서 | 1 | fixed | 모든 분석가 지시문에 '시간 환산' 절, snapshot 에 fullDaysLeft |
| I-013 | d50 | data | med | 스냅숏에 시설별 놓친 손님·의료 시장 요약이 없어 분석가가 다시 조회하거나 추정 | medical "snapshot 에 없음" | 1 | fixed | strategy 스킬 스냅숏 항목 추가 |
| I-014 | d50 | data | low | get_staff effects 에 시설관리(facility) 부서 효과 수치가 없음 → 채용 판단 불가 | finance 보고서 | 1 | open | 1명 시범 채용 후 유지비 변화 실측 검토 |
| I-015 | d50 | data | med | get_world 가 상가 안 임차 의원의 진료과·위치를 안 보여 줌 → 경쟁 의원 진료과 파악 불가 | rival 보고서 | 1 | open | get_retail_building(hostId) 로 상가 임차인 종류 확인(진료과는 여전히 불명) |
| I-016 | d50 | analyst | low | 분석가 간 같은 대상에 상충 제안(주택 1761 월세: ops-review $1,100 인하 vs 시장 월세 $2,453 > 제시가) | ops-review vs 지난 realestate | 1 | fixed | 판정: realestate 의견(유지) 채택. 규칙: 담당 사업부 의견 우선, ops-review 는 신호만 → strategy 스킬에 반영 예정 |
| I-017 | d52 | analyst | high | 상점 가격 인상 제안이 두 번 실패(d45 우유, d50 전 품목). retail·ops-review 가 "cap 이면 가격 여유" 로 잘못 추론 | d51 shopStats 수요 −60~80% | 2 | fixed | lessons·playbook 정정, retail·ops-review 지시문에 '상점 가격 1품목 +3% 이하' 추가 |
| I-018 | d52 | process | med | 조사 대기열이 비면 남는 행동력(하루 ~16)을 쓸 곳이 없음 | d51·d52 ~16, d55 22 버림 | 2 | fixed | I-007 재오픈 A-1 참조(retro d661) |
| I-019 | d54 | data | med | 블록 이름 표기 두 가지(분석가 '블록 24' vs 게임 'C5')를 CEO가 잘못 바꿔 엉뚱한 블록 조사(D3·E4, 4 AP) | survey 결과 좌표 | 1 | fixed | playbook 에 변환 공식. 분석가는 조사 요청 때 게임 블록 이름(C5)으로 쓸 것 |
| I-020 | d56 | data | high | 분석가 판단의 기준 숫자(시설 30일 이익)가 가동 초기 값이라 크게 과소 — 신규 미용 클리닉 가치를 낮게 봄(critic 보류 근거) | get_company_report: 1765 $22k/30일(개업 ~12일) | 1 | fixed | snapshot 에 get_company_report operations.facilities(30일·어제 이익)를 넣도록 strategy 스킬 수정 |
| I-021 | d56 | data | high | 기업 가치에서 건물은 건설비의 ~0.57배로 할인 — 회수 계산에 반영 안 됨 | breakdown.buildings $8.1M vs 건설 $14.1M | 1 | fixed | playbook·critic·finance 지시문에 '가치 기준 회수' 추가 |
| I-022 | d56 | process | high | 이번 달 investment.sold −$4.0M — 우리 기록에 없는 매각 | get_company_report pnl | 1 | fixed | 원인: 이 프로젝트 이전에 ~/fde 폴더의 다른 Claude 세션이 같은 회사를 운영(12-17 12:44~13:24 KST). 적자 소형 마트 1730 (47,36)을 sell_land($4,007,312 = 땅 $806k + 건물 $3.2M, 마트 건설비 $4M의 0.8배)로 팔고 그 자리에 1758 을 지음. 그 세션 MCP 는 사용자가 제거함 |
| I-023 | d56 | process | med | 회사 이력(d22~d40) 기록 부재 — 1761·1762를 '주인이 웹에서 지음'으로 잘못 기록(I-005). 실제는 ~/fde 세션이 지음 | fde 대화 기록 build 로그 | 1 | fixed | decisions.md 에 이전 이력 정정 줄 추가. 앞으로 실행 주체가 둘 이상인지 의심되면 get_company_report pnl.investment 와 우리 기록을 대조 |
| I-024 | d60 | analyst | med | 지도 전체의 빈 칸·공백 지역 목록이 없었다 — 입지는 그때그때 블록 하나씩만 봄 | 사용자 질문 | 1 | fixed | intel/map.md 작성(무료 도구). location 분석가가 먼저 읽도록 지시문 추가 |
| I-025 | d60 | analyst | med | 할 수 있는 사업 전체 목록이 없어 분석가가 아는 사업만 봄(새 축 검토 범위 좁음) | 사용자 질문 | 1 | fixed | intel/business_catalog.md 작성. 모든 분석가가 '새 사업 진입' 판단 때 읽도록 지시문 추가 |
| I-026 | d60 | process | high | 웹 상단에 "Claude Code (baso) +2" — 우리 말고 연결된 에이전트가 2개 더 있을 수 있음(이전 ~/fde 세션처럼 같은 회사를 동시에 운영할 위험) | 사용자 스크린샷 | 1 | fixed | 확인(d60): 연결 3개 — Claude Code (baso) 48분 전, claude-code 49분 전, Claude Code (baso) 1시간 전. 근본 원인: baso MCP 가 **user 범위**라 이 PC 의 모든 Claude Code 세션(다른 폴더 포함)이 회사를 조작할 수 있음. 해결안: 토큰 다시 만들기 → 새 토큰을 agentgames 프로젝트 local 범위로만 등록 |
| I-027 | d65 | tool | low | build 호출이 Cloudflare 502 로 실패(서버 과부하). 재시도 전 get_block 으로 실제 건설 여부 확인 후 재시도 → 성공 | build 1799 | 1 | fixed | 규칙: 5xx 는 60초 대기 → 무료 조회로 상태 확인 → 재시도(중복 실행 방지). playbook 에 추가 |
| I-028 | d66 | process | med | 전략 루프 대기 ~20분(게임 ~10일) 동안 행동력 0 사용 — 조사 대기열이 비어 있어 쓸 곳 없었음(I-018·I-007 관련) | runlog strategy#3 | 1 | fixed | I-007 재오픈 A-1 참조(retro d661) |
| I-029 | d66 | tool | low | submit_report 스키마(summary·proposals.text 필수)를 몰라 1회 실패 | 오류 | 1 | fixed | baso-report 스킬 참고; ToolSearch 로 스키마 먼저 |
| I-026 해결 | d66 | security | - | 주인이 토큰 재발급 → baso MCP 를 user 범위에서 지우고 agentgames 프로젝트 local 범위로만 등록. 다른 폴더 세션은 더 이상 회사에 접근 못 함 | claude mcp list | - | fixed | 세션 재시작 필요 |
| I-007 재오픈 | d70 | process | high | 전략 루프 중 AP 버림 3회 재발(I-018·I-028 통합) | runlog strategy#3 | 3 | fixed | baso-strategy SKILL 1절 4항·3절 끝, baso-ops SKILL 4절 '대기열 비어도' (A-1) |
| I-029 | d70 | tool | low | 스키마 미확인 실패 | - | 1 | fixed | baso-ops 4절 ToolSearch 규칙, baso-report 3절, playbook 11절 (A-5) |
| I-030 | d70 | data | high | snapshot 값 출처·시각 없음, 임대 누락(1761 입주 0) | lessons d66 | 1 | fixed | baso-strategy 1절 2항(복사 금지·get_rentals), agents '## 신선도' (A-3) |
| I-031 | d70 | process | med | scorecard 실제 칸 전부 공란·만기일 없음 | scorecard | 1 | fixed | scorecard '만기일' 열, baso-ops 5절 4항 (A-4) |
| I-032 | d70 | process | med | 정산 전 현금 점검·실행 전 get_status 재확인이 스킬에 없음 | CLAUDE.md 4번 | 1 | fixed | baso-ops 4절 '실행 직전 점검' (A-7) |
| I-033 | d70 | cost | high | 전략 루프 20~25분, 분석가 6+critic 고정 | runlog | 2 | fixed | baso-strategy 2절 조건부 상시·목표 4명/12분 (A-2) |
| I-034 | d70 | process | low | runlog 시각 역전·누락 | runlog | 1 | fixed | 두 스킬 '문제 기록' date 규칙 (A-8) |
| I-001 메모 | d71 | - | - | 주인 확인: 운영자 신고 안 함. 우회로(lease_clinic)로 운영 중 — 신고는 주인 승인 시에만 | - | - | open | 주인 보고서에 '운영자 신고 필요' 로 올림 |
| I-035 | d78 | gm | med | 채팅: 운영자가 시즌 중 밸런스 조정 — 중형 할인마트 설치비 $0.5M→$18M(40배)·유지비 동반 상승(56 이 "밸런스 조정"이라 답함) | 채팅 id 23~26 | I-010 재발 | fixed | I-010 으로 합침(retro d661) |
| I-036 | d86 | judgment | med | 상점 가격 +19% 로 하루 매출 −30% — 실행 전 playbook '마트 가격 민감'을 안 봄 | decisions d83·d86 | 0 | fixed | playbook 경험칙 수정(5% 이하 단계), lessons d86 |
| I-037 | d99 | agent | low | baso-sentinel 이 조회 4회 규정을 넘어 8회·43k 토큰 | runlog d99 | 0 | fixed | 다음 회고에서 프롬프트 줄이기(watchlist 30줄만, get_staff 는 경보 시만) |
| I-038 | 시스템 | 안전 분류기가 운영 루프 응답을 '추론 추출'로 오탐해 중단(d97·d106) | med | 2 | fixed | 판단 로그 표현 완화 검토(CLAUDE.md 3번)  | → fixed: d212·d218 합침, CLAUDE.md 3번 문구 수정 후 재발 0(retro d661) |
| d151 | 1761 임대료 장부 미입금 (30일 매출 0, 월 정산 항목 없음) | 시스템 | medium | 1 | resolved d240 — pnl 에는 없지만 정산 현금 대조로 +$32.9k(≈월세 순수입) 확인: 현금으로만 들어옴 |
| d170 | 감시 깨움 늦음: 30s 간격 + 하루 점검 조회 뒤에 깨움 | 절차 | medium | 1 | fixed — 10s 간격, 운영 깨움을 메일·시설 조회보다 먼저, 스킬에 '행동력 먼저' |
| d194 | issue | 감시 경보 ±30% 가 미용 하루 변동에 반복 반응(d185·d194) | low | 1 | fixed | 미용은 2일 연속일 때만 경보 검토  | → fixed: watch.py 시설경보 악화만(y < p)(retro d661) |
| d205 | issue | 감시 현금위험 경보가 남은 날의 유입을 계산하지 않음(정산 4.4일 전 $4.15M → 실제 정산 때 ~$5.0M 예상) | low | 1 | wontfix | watch.py 에 '최근 하루 유입 × 남은 날' 반영 검토  | → open: A-2 남음: 유입 반영 미구현 | wontfix(retro d727): 현금 경보는 보수적으로 둠
| d205 | issue | 게임 서버 502 Bad Gateway(Cloudflare, origin 과부하) — 감시·MCP 모두 실패 | medium | 1 | fixed(d206 자동 복구) | 서버 쪽 문제, 60초 뒤 재시도. 감시 스크립트는 계속 돌며 자동 재시도 
| d209 | issue | 감시가 날짜 바뀐 직후 현금을 읽어 하루 정산 반영 전 값이 나올 수 있음 → 유입 오판 | low | 1 | wontfix | 비교는 2일 이상 평균으로 | wontfix(retro d727): 현금 경보는 보수적으로 둠
| d212 | issue | 응답이 안전 분류기에 차단 — CLAUDE.md '판단 과정' 문구 의심, '결정 근거 요약'으로 수정 | medium | 1 | fixing | CLAUDE.md·lecture-5boost.md, 재발 시 DailyLog 훅 확인  | → fixed: I-038 로 합침 |
| d217 | issue | 유정 산출이 정수 단위로 24↔36 오가 감시 ±30% 경보가 반복(가짜) | low | 1 | fixed | 유정은 3일 평균으로 비교하도록 watch.py 보완 후보  | → fixed: watch.py 악화만 + 4일평균(retro d661) |
| d218 | issue | baso-industry 서브에이전트가 안전장치(reasoning_extraction)로 중단 — 지시문을 결과만 요구하게 바꿔 d220 재시도했으나 재발, d220 baso-critic 도 같은 오류(서브에이전트 공통). d221 DailyLog 훅 3개 제거(백업 settings.json.bak) 뒤 재시도도 실패 — 세션 재시작 전이라 미반영 가능. 단서: d214 frontier 는 성공, d217 이후 전부 실패 | high | 4 | resolved(d223 새 세션 critic 정상) | 원인: DailyLog 훅 추정 |
| d225 | issue | industry 분석가가 중형 과수원 인원을 32명으로 추정 — 실제 최대 14 (configure 오류 1회) | low | 1 | resolved | 인원은 build 후 crew.max 확인 |
| d629 | 운영 공백 360일(d271→d629): 세션 끊김으로 게임 2종이 출시 대기 상태로 인건비만 소모(~$3M), 유휴 현금 $30M+ 대출 이자 지속 | high | 1 | 감시·루프가 세션 종료와 함께 멈춤. 복귀 시 즉시 프로젝트 canRelease·유휴 현금 점검 | → I-039 fixed
| d644 | 게임 서버 502(Cloudflare origin) 수 분 장애. 감시·CEO 조회 모두 실패 → 자동 재시도로 복구 | low | 1 | 외부 원인, 대응 불필요. 길어지면 기록만  | → wontfix: 외부 서버 원인, 감시 자동 재시도 |
| I-039 | d661 | process | med | 운영 공백 360일(d270~d629): 세션이 끊기면 감시 깨움이 허공으로 감, 복귀 절차 없음 | issues d629, decisions d629 | 1 | fixed | watch.py check_no_session(metrics.csv 2시간 정지 → baso/ALERT_NO_SESSION.txt + 줄), CLAUDE.md 7번 복귀 점검, baso-ops 1단계 공백 감지 |
| I-040 | d661 | data | med | 감시 경보 소음: 좋은 변화도 시설경보, 스튜디오 반감기로 하락추세 반복 | watch.py:124·195 | 1 | fixed | watch.py 악화만·studio 추세 제외·추세 gap 14일 |
| I-041 | d661 | process | med | scorecard 만기 후 실제 미기록(~20줄), 정산 점검 생략 항목 무기록 | scorecard·runlog:88 | 1 | fixed | checklist_settlement.md 5번 [필수]·생략 항목명 기록 |
| I-042 | d661 | analyst | low | medical 미용 한도 공식 과소·감원 우선 편향 | decisions d630·d635 | 1 | fixed | .claude/agents/baso-medical.md '보정(retro d661)' |
| I-043 | d663 | game | low | 1·2위가 발전소 '소형 건설→즉시 대형 증설' 반복으로 장부 가치 폭증(건물 $15.7B vs 대출 $3.1B) — 증설 비용·가치 계산 빈틈 추정 | intel/rivals.md d663, get_power_market 정가 | 1 | 관찰(주인 결정) | 따라 하지 않음(CLAUDE.md 5번). 운영자 신고 여부는 주인 결정 |
| I-044 | d678 | tool | med | 게임 화면에 'baso-watch 연결 보고' 알림이 계속 뜸 — 서버가 세션 id 를 안 줘서(무상태) watch.py 가 도구 호출마다 initialize, 502 뒤에도 재연결 | 주인 화면 캡처 '외 8건', 시험: init 뒤 sid None·init 없이 호출 성공 | 1 | fixed | baso/tools/watch.py Client.ready(프로세스당 1번만 initialize, 재시작 땐 watch_state.json mcp_url 있으면 생략, 오류 때 재연결 안 함) |
| I-045 | d694 | server | med | 서버 하루 정산 지연: get_status lastProcessedDay 685 인데 dayIndex 694(9일 밀림), 현금 d690 상환 뒤 그대로 $14,305,505. 같은 시기 502·timeout 잦음 | get_status d690·d694 | 1 | fixed(서버) | 서버 쪽 — 우리가 고칠 수 없음. 밀린 동안 일일 실적 판정(가격 효과 등) 보류, 정산 재개 후 몰아서 반영되는지 확인  → d719 재개 확인(lastProcessedDay 685→713, 현금 $14.3M→$23.5M) |
| I-046 | d699 | process | med | 5강 점검: decisions.md 최근 12줄 중 4단 형식(데이터→선택지→이유→도구) 완비 1줄, runlog 토큰 기록 d99 이후 끊김, plan-eval.md(본대회 첫 30일) 미작성 | 주인 요청 점검 | 1 | fixed | ops·strategy SKILL.md 기록 단계에 4단 형식·토큰 칸 의무화. plan-eval.md 작성(d703) |

| I-047 | d727 | process | high | runlog 줄 부족(d661~727 5줄)·메인 토큰 칸 없음 | retro A-1 | 1 | fixed | ops·strategy SKILL.md 문제 기록: 루프마다 반드시 한 줄, 메인 토큰 추정 |
| I-048 | d727 | process | high | 확인 안 한 가정(미용 하한 $150)을 사실로 기록해 대응 4번 미룸 | retro A-2, lessons d721 | 1 | fixed | baso-ops SKILL.md 5.1: 제약은 '확인함/미확인 가정' 표시, 2번 미루면 재시험 |
| I-049 | d727 | process | med | 행동력 대량 폐기·미사용 도구 점검 주기 없음 | retro A-3, runlog 0/26 | 1 | fixed | baso-ops SKILL.md 4절: AP 8↑ 남으면 미사용 도구·survey_block 시험 |
| I-050 | d727 | process | med | scorecard 만기 실적 공란, '만기 없음' 오기 | retro A-4 | 1 | fixed | checklist_settlement.md 5번 grep 전부·최초 만기일 기재, scorecard 3줄 채움 |
| I-051 | d727 | tool | med | 시뮬이 인력·입지 제약 모르고 1순위 추천 | retro A-5, d690 | 1 | fixed | baso-strategy SKILL.md 1.6: 1순위 실행 전 labor·입지 조회 후 max 게이트 |
| I-052 | d727 | process | high | 본대회 폴더 복사 시 옛 회사 오염·id 점검 반복 없음 | retro A-7 | 1 | fixed | agentgames-eval START.md 첫 루프 점검·ops/strategy 첫 단계 id 확인 |
| I-053 | d731 | tool | low | watch 공실 경보가 우리 상점만 든 상가 2253(NPC 입주 0)을 공실 100%로 셈 | 감시 깨움 d731 | 1 | fixed | watch.py SELF_HOSTED 로 제외(평가 폴더는 빈 집합) |
| I-054 | d769 | tool | high | 502 폭주로 watch 매물 점검이 4일 빠짐 → 창고 3,000 가득 → 유정 생산·상점 매입 멈춤(하루 이익 −$270k) | facility_finance 1952 d768 $5k, trade_log 창고 자리 0 | 1 | fixed | watch.py listing_check 를 하루 블록 밖으로(성공할 때까지 매 주기 재시도) + 창고경보(사용 ≥80%) |
| I-055 | d774 | judgment | medium | d769 미용 가격 시험을 facilities.md '어제 이익 vs 30일 평균' 한 숫자로 판정 → 시장 하락일(d768)을 가격 탓으로 오판, 1765·1766 을 되돌려 하루 ~$1k 손실 4일 | facility_finance 일별 | 1 | fixed | 가격 시험 판정은 get_facility_finance 일별로 '인하 전 5일 vs 인하 후 5일' 비교(playbook) |
| I-056 | 감시 | low | 📺 같은 뉴스(옥수수 풍작 d807)가 d807·808·809 반복 깨움 | watch.py ev_seen 을 set→list 로 바꿔 [-300:] 자를 때 최근 키가 무작위로 빠짐 | 순서 유지 list + 키를 dayIndex|text 로(두 폴더), 감시 bt2cpkcr8 재시작 | fixed | 0 |
| I-057 | 분석가 | medium | 고도화 검증(d822): industry 가 관문 형식은 지켰으나 get_labor_market 을 부르지 않고 d750 snapshot 으로 판정, 남은 일수 2,700 오기 | snapshot 이 d750 에 멈춤(간이 전략 루프 #17 이 snapshot 생략) + 관문 숫자 직접 조회 규칙 없음 | 공통 기준에 '관문 숫자는 직접 조회, snapshot 10일↑ 오래면 쓰지 않음' 추가(두 폴더 32파일). 간이 전략 루프도 snapshot 은 갱신해야 함  + snapshot.py 자동 생성(d824) | fixed | 0 |
| d870 | I-058 | 데이터 | medium | snapshot 이 pnl.last30 을 써서 순이익·고정비를 2배로 왜곡(정산 2회 포함) → '이익 급감' 오판 2루프 | finance d870 | 1 | fixed | snapshot.py lastMonth 사용(두 폴더) |
