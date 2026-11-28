# Tasks: Calendar Spread Advisor System

**Input**: Design documents from `/specs/001-calendar-spread-advisor/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks are included based on specification requirements (unit tests for calculations, integration tests for agents, e2e tests for pipeline)

**Organization**: Tasks grouped by user story for independent implementation and testing

---

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1-US6) or component this serves
- File paths are exact, based on project structure from plan.md

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create project directory structure: agents/, utils/, models/, config/, state/, logs/, tests/
- [x] T002 Create requirements.txt with dependencies: py_vollib, anthropic, PyYAML, APScheduler, pytest, pytest-mock (NOTE: kiteconnect SDK NOT included - using Kite MCP instead)
- [ ] T003 [P] Create .gitignore excluding state/, logs/, .env, __pycache__/
- [x] T004 [P] Create config/.env.example with template for ANTHROPIC_API_KEY, SMTP_USER, SMTP_PASSWORD, ALERT_RECIPIENT (NOTE: KITE_* credentials NOT needed - using Kite MCP OAuth)
- [ ] T005 [P] Create config/settings.yaml with system configuration per research.md R6
- [ ] T006 [P] Create config/trading_rules.yaml with entry/exit thresholds per constitution
- [ ] T007 [P] Create config/nse_holidays.yaml with 2026-2027 NSE holiday calendar

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure MUST be complete before ANY user story implementation

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Configuration & Utilities

- [ ] T008 Implement config_loader.py in utils/ with PyYAML parsing and Pydantic validation (FR-022)
- [ ] T009 [P] Implement market_hours.py in utils/ with NSE market hours checker (9:15 AM - 3:30 PM IST), holiday detection (FR-016)
- [ ] T010 [P] Implement llm_tracker.py in utils/ per LLM_TRACKING_SUMMARY.md with LLMUsageTracker class, context manager, session tracking
- [ ] T011 [P] Implement email_sender.py in utils/ with SMTP wrapper, retry logic, priority-based subjects (FR-014, FR-015)

### Data Models

- [ ] T012 [P] Create market_data.py in models/ with MarketDataSnapshot dataclass: symbol, spot_price, iv_percentile, volume, open_interest, timestamp (validation: spot_price > 0, 0 ≤ iv_percentile ≤ 100)
- [ ] T013 [P] Create position.py in models/ with PositionLeg dataclass: option_type (CE/PE), strike > 0, expiry_date, quantity > 0, entry_price > 0, current_price > 0, greeks dict, leg_type (FRONT/BACK); CalendarSpreadPosition dataclass with invariant validation (same strike, same option_type, back_expiry > front_expiry)
- [ ] T014 [P] Create recommendation.py in models/ with Recommendation dataclass: rec_type (ENTRY/ADJUSTMENT), priority (CRITICAL/WARNING/INFO), action, rationale (min 50 chars), symbol, position_ref (required if ADJUSTMENT), suggested_entry (required if ENTRY)
- [ ] T015 [P] Create alert.py in models/ with AlertRecord dataclass: alert_id (UUID), content_hash (SHA256), timestamp, sent (bool), position_id, alert_type, trigger_value, purge_date

### Kite Connect Integration

- [x] T016 Implement kite_mcp_client.py in utils/ as MCP wrapper (NOTE: KiteConnect SDK NOT used). Data fetched via MCP tools in Claude Code conversations and saved to JSON files for Python agents to read.

### Greeks Calculator

- [ ] T017 Implement greeks_calculator.py in utils/ using py_vollib for Black-Scholes Greeks (delta, theta, vega, gamma), inputs: option_type, spot, strike, expiry_date, iv, risk_free_rate=0.07, accuracy within 2% per SC-006

### Base Agent Infrastructure

- [ ] T018 Implement base_agent.py in agents/ with BaseAgent class: logging setup, LLM tracker integration, error handling framework, config loading

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - New Position Entry Signals (Priority: P1) 🎯 MVP

**Goal**: When no positions exist, generate 1-3 specific calendar spread entry recommendations with strikes, expiries, rationale

**Independent Test**: Run system with no active positions during market hours, verify entry recommendations generated with all required fields (symbol, strikes, expiries, rationale, risk/reward)

### Tests for User Story 1

- [ ] T019 [P] [US1] Unit test for Greeks calculation in tests/unit/test_greeks.py with known Black-Scholes test cases from quickstart.md Scenario 6
- [ ] T020 [P] [US1] Unit test for config loader in tests/unit/test_config_loader.py validating YAML parsing and Pydantic validation
- [ ] T021 [P] [US1] Integration test for Market Research Agent in tests/integration/test_market_research_agent.py with mocked LLM responses for each regime type
- [ ] T022 [P] [US1] Integration test for Strategy Advisor entry signals in tests/integration/test_strategy_advisor_agent.py with mocked LLM and filtered options chain

### Implementation for User Story 1

- [ ] T023 [P] [US1] Implement MarketResearchAgent in agents/market_research.py per contract: analyze_regime() method, LLM prompt from contract, 30-minute caching, returns MarketRegime with classification (TRENDING_BULL/TRENDING_BEAR/SIDEWAYS/HIGH_VOLATILITY), confidence 0-1, indicators dict
- [ ] T024 [P] [US1] Implement StrategyAdvisorAgent.generate_entry_signals() in agents/strategy_advisor.py per contract: filter options by liquidity (OI>1000, volume>500), IV percentile (<50), call LLM with market regime + filtered options, return 0-3 Recommendation objects with rec_type=ENTRY, all required fields per FR-006
- [ ] T025 [US1] Implement AlertEngineAgent.generate_email_content() in agents/alert_engine.py per contract: LLM prompt for email formatting, return subject and body with priority prefix, no credentials in body (FR-015)
- [ ] T026 [US1] Implement AlertEngineAgent.send_email() in agents/alert_engine.py using email_sender utility, SMTP with retry, log send status
- [ ] T027 [US1] Integrate Market Research + Strategy Advisor + Alert Engine in agents/orchestrator.py for entry signal flow: fetch market data → analyze regime → generate entry signals → send alerts
- [ ] T028 [US1] Add CLI entry point in main.py for running entry signal generation, integrate LLM tracker, log session summary

**Checkpoint**: User Story 1 complete - system generates entry recommendations when no positions exist, sends email alerts

---

## Phase 4: User Story 2 - Position Monitoring and Adjustment Alerts (Priority: P1)

**Goal**: Monitor active positions, calculate Greeks/P&L, detect triggers (profit target, stop loss, spot movement, IV spike), send adjustment recommendations

**Independent Test**: Create mock position with 30% profit, verify profit target alert sent; simulate -51% loss, verify critical stop loss alert sent

### Tests for User Story 2

- [ ] T029 [P] [US2] Unit test for trigger detection in tests/unit/test_position_monitor.py validating profit target (≥30%), stop loss (≤-50%), spot movement (>2.5%), IV spike (>20%)
- [ ] T030 [P] [US2] Integration test for Position Monitor in tests/integration/test_position_monitor_agent.py with mocked Kite API responses and Greeks calculation
- [ ] T031 [P] [US2] Integration test for Strategy Advisor adjustments in tests/integration/test_strategy_advisor_agent.py with mocked LLM and triggered positions

### Implementation for User Story 2

- [ ] T032 [P] [US2] Implement PositionMonitorAgent.fetch_and_analyze_positions() in agents/position_monitor.py per contract: fetch from Kite API, filter calendar spreads, calculate Greeks using greeks_calculator, calculate P&L, return List[CalendarSpreadPosition]
- [ ] T033 [P] [US2] Implement PositionMonitorAgent.detect_triggers() in agents/position_monitor.py per contract: check profit target (P&L% ≥ 30%), stop loss (P&L% ≤ -50%), spot movement (|current_spot - entry_spot| / entry_spot > 2.5%), IV spike (current_iv / entry_iv > 1.20), return list of triggered conditions per position
- [ ] T034 [US2] Implement StrategyAdvisorAgent.generate_adjustments() in agents/strategy_advisor.py per contract: for each triggered position, call LLM with position metrics + trigger, determine action (take_profit, exit_position, roll_strikes, close_early), assign priority (CRITICAL for stop loss, WARNING for profit target), return List[Recommendation] with rec_type=ADJUSTMENT
- [ ] T035 [US2] Integrate Position Monitor + Strategy Advisor in agents/orchestrator.py for position monitoring flow: fetch positions → detect triggers → generate adjustments → send alerts
- [ ] T036 [US2] Update main.py orchestrator to handle both entry signals (no positions) and position monitoring (positions exist)

**Checkpoint**: User Story 2 complete - system monitors positions, detects triggers, sends adjustment alerts

---

## Phase 5: User Story 4 - Alert Deduplication (Priority: P2)

**Goal**: Suppress duplicate alerts within same trading day, send only new or materially changed recommendations

**Independent Test**: Send alert, run system again with same condition, verify duplicate suppressed; increase profit by 6%, verify updated alert sent

### Tests for User Story 4

- [ ] T037 [P] [US4] Unit test for content hash calculation in tests/unit/test_alert_engine.py validating deterministic SHA256 hashing
- [ ] T038 [P] [US4] Unit test for material change detection in tests/unit/test_alert_engine.py with profit increase (+5%), loss increase (+10%), spot move (+1%)
- [ ] T039 [P] [US4] Integration test for deduplication in tests/integration/test_alert_engine_agent.py simulating duplicate alerts

### Implementation for User Story 4

- [ ] T040 [P] [US4] Implement AlertEngineAgent.calculate_content_hash() in agents/alert_engine.py: generate SHA256 hash from position_id + alert_type + action + trigger_threshold
- [ ] T041 [P] [US4] Implement AlertEngineAgent.should_send_alert() in agents/alert_engine.py per contract: load state/last_alerts.json, check content_hash against today's alerts, detect material change (profit +5%, loss +10%, spot +1%), return (bool, reason)
- [ ] T042 [P] [US4] Implement AlertEngineAgent.record_alert() in agents/alert_engine.py: append AlertRecord to state/last_alerts.json with atomic write per research.md R11
- [ ] T043 [P] [US4] Implement AlertEngineAgent.purge_old_alerts() in agents/alert_engine.py: remove alerts where purge_date != today, update last_purge timestamp
- [ ] T044 [US4] Integrate deduplication into AlertEngineAgent.process_and_send_alerts(): check should_send before sending, record after successful send, return status report with sent/suppressed counts
- [ ] T045 [US4] Add daily purge scheduler to main.py at market close (3:30 PM IST)

**Checkpoint**: User Story 4 complete - duplicate alerts suppressed, only new/changed recommendations sent

---

## Phase 6: User Story 5 - Scheduled Operation (Priority: P3)

**Goal**: Run automatically every 15 minutes during market hours, respect API limits, handle failures gracefully

**Independent Test**: Configure scheduler, verify runs only 9:15 AM - 3:30 PM IST, simulate API failure and verify graceful degradation

### Tests for User Story 5

- [ ] T046 [P] [US5] Unit test for market hours checker in tests/unit/test_market_hours.py with edge cases (before open, after close, holidays, weekends)
- [ ] T047 [P] [US5] E2E test for full pipeline in tests/e2e/test_full_pipeline.py with all agents mocked, verify <60s execution (SC-005)

### Implementation for User Story 5

- [ ] T048 [US5] Implement scheduler in agents/orchestrator.py using APScheduler with CronTrigger (every 15 min, 9-15 hours, Mon-Fri, Asia/Kolkata timezone), market hours check before execution, holiday check from config/nse_holidays.yaml
- [ ] T049 [US5] Add run_advisor() function in agents/orchestrator.py wrapping full pipeline with try/except, LLM tracker finalization, logging summary
- [ ] T050 [US5] Add scheduler mode to main.py CLI: --schedule flag starts APScheduler in blocking mode

**Checkpoint**: User Story 5 complete - system runs on schedule during market hours only

---

## Phase 7: User Story 3 - Market Regime Analysis (Priority: P2)

**Goal**: Regime analysis influences entry/adjustment recommendations (already implemented in US1/US2, this phase adds optimization)

**Independent Test**: Feed historical data for known regimes, verify correct classification; verify caching works (second call within 30min returns cached)

### Implementation for User Story 3

- [ ] T051 [US3] Implement regime caching decorator in agents/market_research.py: cache MarketRegime for 30 minutes using functools.lru_cache with time-based invalidation
- [ ] T052 [US3] Add conditional strategy calls in agents/strategy_advisor.py: skip LLM call if position metrics unchanged significantly (save costs per research.md R7)
- [ ] T053 [US3] Add regime influence to adjustment logic in agents/strategy_advisor.py: pass regime to LLM prompt, adjust recommendations based on TRENDING vs SIDEWAYS vs HIGH_VOLATILITY

**Checkpoint**: User Story 3 complete - regime analysis optimized and integrated

---

## Phase 8: User Story 6 - Greeks Calculation (Priority: P3)

**Goal**: Display detailed Greeks (delta, theta, vega, gamma) for each position leg and net position

**Independent Test**: Provide known option parameters, calculate Greeks, verify accuracy within 2% of standard calculators

### Implementation for User Story 6

- [ ] T054 [US6] Add Greeks display to email alerts in agents/alert_engine.py: format net Greeks in position details section, highlight key sensitivities (high vega, accelerated theta)
- [ ] T055 [US6] Add Greeks logging in agents/position_monitor.py: log individual leg Greeks and net position Greeks at debug level
- [ ] T056 [US6] Enhance P&L analysis in agents/strategy_advisor.py: use vega to explain IV-driven P&L, use theta for time decay impact

**Checkpoint**: User Story 6 complete - Greeks displayed and explained in alerts

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Improvements affecting multiple components

- [ ] T057 [P] Add comprehensive logging to all agents: structured JSON logs per research.md R10, session_id tracking, execution time metrics
- [ ] T058 [P] Implement CLI --validate command in main.py per quickstart.md: check Python version, directories, env vars, dependencies
- [ ] T059 [P] Create comprehensive integration test in tests/integration/test_orchestrator.py simulating full day: market open → entry signals → position monitoring → triggers → alerts → market close purge
- [ ] T060 [P] Performance optimization: batch API calls where possible, optimize LLM prompts for token reduction, implement prompt compression per research.md R7
- [ ] T061 [P] Security audit: verify no credentials in logs (FR-015), validate .gitignore excludes sensitive files, test with invalid tokens
- [ ] T062 [P] Create production deployment checklist in docs/DEPLOYMENT.md: cron setup, log rotation, monitoring, backup strategy
- [ ] T063 [P] Run all quickstart.md validation scenarios: Scenarios 1-8 from quickstart.md, verify all success criteria met
- [ ] T064 Document known limitations in README.md: partial fill handling, manual token refresh, single-symbol concurrent positions

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - start immediately
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **User Stories (Phase 3-8)**: All depend on Foundational completion
  - US1 (Entry Signals): Can start after Foundational ✅ **MVP Priority**
  - US2 (Position Monitoring): Can start after Foundational ✅ **MVP Priority**
  - US4 (Deduplication): Depends on US1/US2 for alert generation
  - US5 (Scheduler): Depends on US1/US2 for orchestration
  - US3 (Regime Optimization): Depends on US1 (regime already implemented there)
  - US6 (Greeks Display): Depends on US2 (Greeks already calculated there)
- **Polish (Phase 9)**: Depends on desired user stories

### Critical Path for MVP

```
Setup → Foundational → US1 (Entry) → US2 (Monitoring) → US4 (Dedup) → US5 (Scheduler) → MVP COMPLETE
```

### Parallel Opportunities

**Within Phase 2 (Foundational)**:
- T008-T011 (all utilities) can run in parallel
- T012-T015 (all models) can run in parallel
- T016 (Kite client), T017 (Greeks), T018 (base agent) can run in parallel after models

**Within Each User Story**:
- All test tasks marked [P] can run in parallel
- Models marked [P] can run in parallel
- Different user stories can be worked on by different developers simultaneously

**Example: US1 Parallel Execution**
```bash
# Launch tests together:
T019 (Greeks test) + T020 (Config test) + T021 (Market Research test) + T022 (Strategy test)

# Launch implementations together:
T023 (Market Research) + T024 (Strategy Advisor entry)
```

---

## Parallel Example: MVP (US1 + US2)

```bash
# After Foundational phase complete:

# Developer A works on US1:
Task T023: Market Research Agent
Task T024: Strategy Advisor (entry signals)
Task T025-T026: Alert Engine (email)
Task T027-T028: Orchestrator integration

# Developer B works on US2 (simultaneously):
Task T032: Position Monitor (fetch)
Task T033: Position Monitor (triggers)
Task T034: Strategy Advisor (adjustments)
Task T035-T036: Orchestrator integration

# Both complete independently, then integrate at orchestrator level
```

---

## Implementation Strategy

### MVP First (US1 + US2 Only)

1. Complete Phase 1: Setup (~2 hours)
2. Complete Phase 2: Foundational (~1 day)
3. Complete Phase 3: US1 Entry Signals (~2 days)
4. Complete Phase 4: US2 Position Monitoring (~2 days)
5. **STOP and VALIDATE**: Test both stories independently per quickstart.md
6. Deploy and monitor for 1 week

**Estimated MVP Time**: 5-6 days (single developer)

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 → Entry signals working → Demo ✅
3. Add US2 → Position monitoring working → Demo ✅  **MVP COMPLETE**
4. Add US4 → Deduplication working → Production-ready
5. Add US5 → Automated scheduling → Fully automated
6. Add US3 + US6 → Optimization + Enhanced display → Polish

### Full Implementation Order

**Week 1**: Setup + Foundational + US1 + US2 (MVP)
**Week 2**: US4 (Dedup) + US5 (Scheduler) + Testing
**Week 3**: US3 (Optimization) + US6 (Greeks) + Polish + Production deployment

---

## Task Count Summary

- **Phase 1 (Setup)**: 7 tasks
- **Phase 2 (Foundational)**: 11 tasks (T008-T018)
- **Phase 3 (US1 Entry Signals)**: 10 tasks (T019-T028)
- **Phase 4 (US2 Position Monitoring)**: 8 tasks (T029-T036)
- **Phase 5 (US4 Deduplication)**: 9 tasks (T037-T045)
- **Phase 6 (US5 Scheduler)**: 5 tasks (T046-T050)
- **Phase 7 (US3 Regime Optimization)**: 3 tasks (T051-T053)
- **Phase 8 (US6 Greeks Display)**: 3 tasks (T054-T056)
- **Phase 9 (Polish)**: 8 tasks (T057-T064)

**Total**: 64 tasks

**MVP Tasks (Setup + Foundational + US1 + US2)**: 36 tasks (~56% of total)

---

## Notes

- Each task includes exact file paths for immediate execution
- [P] tasks can run in parallel (different files, no blocking dependencies)
- [Story] labels enable tracking of which user story each task serves
- MVP is US1 + US2 (entry signals + position monitoring)
- Tests included for critical calculations and agent integration
- Each user story checkpoint validates independent functionality
- Constitution compliance verified in Phase 2 (foundational infrastructure)
- LLM usage tracking integrated from the start (T010, used in T027-T028)
