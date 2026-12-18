# 조사 대기열 (행동력이 드는 조사)

분석가의 "조사 요청"을 모은다. CEO는 매일 행동력 중 **조사 예산 3~6**을 여기 위에서부터 쓴다(조사부 직원이 있어 할인).
결과는 `intel/surveys.md` 에 남긴다. 블록 조사값은 한 달쯤 지나면 낡는다(monthlyDrift).

| 우선 | 요청자 | 도구 | 인자 | ap | 이 조사로 바뀌는 결정 | 상태 |
|---|---|---|---|---|---|---|
| 1 | rival | survey_block | D6 | 3→2 | D6 유흥가 클리닉 추가 여지 | 완료 d50 |
| 2 | realestate | quote_land | (45,25)·(44,33) | 1+1 | 상가 수익률 | 완료 d52 |
| 3 | medical | survey_facility | 1765 (55,37) — 아니, 자기 시설은 get_economy 로 | 0 | - | 취소 |
| d66 | survey_facility 1724 (50 암병원 25,29) | 2 | medical | 월 이익 ≥$500k·전문의 ≤20 → 암병원 재검토 / 아니면 병원류 영구 보류 | 완료 d70 |
| d66 | quote_land (31,39) | 1 | realestate | 시가 ≥ $0.26M(1.3배) → 우리 시설 근처 빈 칸 땅 투자 검토 / ≤1.1배 → 땅 투자 폐기 | 완료 d70 |
| d66 | get_office_market + 오피스 빌딩 get_retail_building (무료) | 0 | frontier | 스튜디오 인테리어 ≤$0.6M → fr-1 critic 으로 | 대기 |
| d70 | survey_facility (45,20) 50 암병원 1711 | 2 | CEO | 1724 와 비슷하면 암병원 수익 구조 확정 → 전략 #4 | 완료 d71 |
| d70 | survey_facility (40,47) 60 암병원 1773 | 2 | CEO | 같은 목적, 경쟁 몫 분포 | 완료 d71(시설 없음) |
| d70 | survey_facility (39,34) 58 종합병원 | 2 | CEO | 월 이익·인원 → 종합병원 재검토 여부 | 완료 d71 |
| d70 | quote_land 우리 클리닉 근처 빈 칸 3곳(intel/map.md) | 3 | realestate | 1.3배↑ 오른 곳이면 땅 투자 후보 | 완료 d74(안 오름) |
| d70 | survey_facility 58 의원 1곳 | 2 | CEO | 일반 의원 수익 벤치마크 → 피부과 확장 | 완료 d74(61 내과로 대체, 적자) |
| d74 | survey_block D4 (31,39 주변) | 2 | CEO | 노인·인구·땅값 → (31,39) 용도(주택·상가·보유) | 완료 d81 |
| d74 | survey_facility 경쟁 주택·아파트 1곳 (get_world 로 위치) | 2 | realestate | 입주율·이익 → 주택 2호 검토 | 대기 |
| d74 | survey_facility 40 의 대형 미용 (39,24) | 2 | medical | 대형 미용 경제성 → 우리 중형 증설 여부 | 완료 d77 |
| d90 | survey_facility (38,31)·(56,31) 63 중형 마트 개장 후 실적 | 4 | retail | 중형 마트 하루 판매 ≥15k 면 rt-5(상가+중형 임차) 진행 | 대기(d95 이후) |
