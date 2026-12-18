---
name: baso-retro
description: BASO 운영 시스템 회고. issues.md·runlog.md·scorecard.md·decisions.md·lessons.md 를 모아 baso-auditor 에이전트로 반복되는 문제와 근본 원인을 찾고, 스킬·에이전트·규칙 파일을 고친 뒤 기록한다. 전략 루프 3번마다 또는 high 문제가 2건 이상 열렸을 때 실행.
---

# BASO 회고 루프 (문제 파악 → 고치기)

## 1. 모으기 (CEO)
- 이번 회고 범위: 지난 회고 이후의 `baso/runlog.md` 줄, `baso/issues.md` 의 open·fixing, `baso/scorecard.md`, 최근 `baso/decisions.md`.
- 지난 회고 결과는 `baso/retro/` 의 가장 최근 파일.

## 2. 감사 (baso-auditor, 조회·읽기 전용)
`baso-auditor` 에이전트를 한 번 부른다. 프롬프트: 범위(날짜), "issues·runlog·scorecard·decisions·lessons·스킬과 에이전트 정의를 읽고 근본 원인과 고칠 곳을 제안하라".

## 3. 고치기 (CEO)
auditor 제안을 세 종류로 처리한다.
- **규칙·절차 수정**: `.claude/skills/baso-*/SKILL.md`, `.claude/agents/baso-*.md`, `CLAUDE.md`, `baso/playbook.md` 를 직접 고친다(작게, 한 문제당 한 곳).
- **게임 판단 교정**: playbook 경험칙·lessons 추가, 분석가 지시문의 기준 숫자 수정.
- **고칠 수 없는 것**(서버·도구 버그): issues 에 wontfix 또는 open 유지 + 주인 보고서에 "운영자 신고 필요"로 올린다. 사용자 승인 없이 외부(채팅·게시판)에 신고하지 않는다.
- 권한 설정(`.claude/settings*.json`)은 고치지 않는다 — 필요하면 사용자에게 제안만.

## 4. 기록
- `baso/retro/retro-<게임날>.md`: 발견(문제·원인·증거) / 고친 것(파일·줄) / 남은 것 / 다음 회고에서 확인할 지표.
- issues.md 상태 갱신(fixed 는 "고친 방법"에 파일명).
- decisions.md 에 "회고: N건 수정" 한 줄.

## 5. 확인 지표 (다음 회고에서 비교)
- 루프당 걸린 시간, 버린 행동력(최대 − 사용, runlog 'AP 버림'), 도구 실패 수 (runlog)
- 제안 적중률: scorecard 오차 평균
- 같은 문제 재발 수 (issues 재발 열)
