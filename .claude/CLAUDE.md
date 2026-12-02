# Calendar Spread Advisor - Development Rules

## MANDATORY: Pre-Implementation Checklist

Before implementing, fixing, or modifying ANY code, you MUST complete this checklist:

### □ Constitution Check
- Read relevant sections of `.specify/memory/constitution.md`
- Verify no violations of NON-NEGOTIABLE principles (Sections I-VI)
- Section VI: Real market data requirement (no fake/fallback data)
- If touching cache/data: verify 5-minute freshness requirement

### □ Spec Verification  
- Read relevant sections of `specs/001-calendar-spread-advisor/spec.md`
- If touching agents: verify orchestrator workflow integration
- Check "Implementation Lessons Learned" section for similar patterns
- Verify data model signatures match spec

### □ Memory Review
- Search `MEMORY.md` index for relevant topics
- Read linked memory files (especially `feedback_*` patterns)
- Apply learned patterns from previous sessions
- Check if this mistake was made before

### □ End-to-End Verification
- After implementation: trace orchestrator → agent → data model flow
- Test with real user data when available
- Don't trust "✅ 0 results" without asking "Is that actually true?"
- Verify integration, not just isolated component

## When User Says "did you not check X?" → RED FLAG

This means you skipped verification. STOP and:
1. Read the relevant documentation
2. Acknowledge what you missed
3. Fix the gap
4. Update memory if it's a new pattern

## Documentation Locations

- **Constitution**: `.specify/memory/constitution.md` (v1.7.0, ratified 2026-11-25)
- **Spec**: `specs/001-calendar-spread-advisor/spec.md` (447 lines)
- **Memory**: `/Users/niraj_biyani/.claude/projects/-Users-niraj-biyani-Desktop-OptionsAnalysis/memory/MEMORY.md` (index + 12 files)
- **Config**: `config/settings.yaml`, `config/trading_rules.yaml`

## Exceptions (Checklist Not Required)

Simple operations that don't touch core logic:
- Committing changes (git operations)
- Deleting test files
- Formatting/linting
- Documentation updates
- Reading files for investigation

## Critical Areas (EXTRA Thorough)

Be especially careful with:
- Position monitoring (real money at risk)
- Cache/data handling (constitutional requirements)
- Orchestrator workflow (integration points)
- Agent method implementation (verify orchestrator calls it)
- Strike/expiry calculations (trading correctness)

## Example: Good vs Bad Approach

**❌ Bad (What happened on 2026-12-02)**:
1. User asks: "fix position identification"
2. Implement `PositionMonitorAgent._identify_calendar_spreads()`
3. Test it in isolation - works ✅
4. Ship it
5. User: "did you not review my open positions?" → System shows 0 positions
6. Debug: Orchestrator never calls the agent method (has own stub)

**✅ Good (What should happen)**:
1. User asks: "fix position identification"
2. **Check spec**: "How does orchestrator call position monitor?"
3. **Find**: Orchestrator has stub `_identify_calendar_spreads()` returning `[]`
4. Implement agent method
5. **Fix orchestrator**: Replace stub with call to `position_monitor_agent.fetch_and_analyze_positions()`
6. Test end-to-end with real user position
7. Verify: System shows user's actual position with correct P&L

---

**Remember**: Trust but verify. "0 positions" might be correct, or it might mean the integration is broken.
