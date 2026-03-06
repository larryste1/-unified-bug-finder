# Unified Bug Finder Workflow - Design Plan

**Date:** March 6, 2026  
**Goal:** Combine 20+ tools into unified 3-stage workflow with learning from missed bugs

---

## 📊 Current Tool Landscape Analysis

Analyzed 118 Python files in `_tools/` directory (39,974 lines). Found:

### Key Bug-Finding Tools

| Tool | LOC | Unique Features | Status |
|------|-----|-----------------|--------|
| `swarm_bug_analyzer.py` | 1,196 | Multi-persona AI analysis, taint tracking, security focus | ✅ Active |
| `comprehensive_predictive_bug_analyzer.py` | 1,667 | ML classifier, feedback loop, learns from missed bugs | ✅ **KEY** |
| `bandit_semgrep_combo.py` | 280 | External tools (Bandit + Semgrep), security rules | ✅ Active |
| `enhanced_predictive_bug_analyzer.py` | 735 | AST-based pattern detection | ⚠️ Duplicate |
| `advanced_predictive_bug_analyzer.py` | 832 | Enhanced AST analysis | ⚠️ Duplicate |
| `plugin_based_analyzer.py` | 731 | Plugin architecture | ⚠️ Complex |
| `debug_assistant.py` | 885 | Interactive debugging | ⚠️ Overlaps |
| `quick_inspector*.py` | 5 files | Fast variable inspection | ⚠️ Fragmented |
| `inspector.py` | 157 | Basic code inspection | ⚠️ Basic |

### Supporting Tools

| Tool | Purpose |
|------|---------|
| `ollama_client.py`, `openrouter_client.py` | AI API clients |
| `robust_io.py`, `robust_writer.py` | Safe file operations |
| `safe_write_complete.py` | Atomic writes with backups |
| `cmd_manager.py` | Command database |
| `team_collaboration.py` | Shared feedback storage |

---

## 🎯 Unified Workflow Design

### 3-Stage Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│  STAGE 1: Fast Sweep (script1_fast_scan.py)                │
│  Goal: Catch obvious bugs fast (60-70% of issues)          │
│  Tools combined: 10 basic analyzers                        │
│  Time: <1 minute                                           │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  STAGE 2: Deep Analysis (script2_deep_analysis.py)         │
│  Goal: Catch complex bugs (20-25% of issues)               │
│  Tools combined: swarm_bug_analyzer + bandit_semgrep       │
│  Time: 5-10 minutes                                        │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  STAGE 3: AI Enhancement (code_analyzer_tool)              │
│  Goal: Catch remaining subtle bugs (10-15% of issues)      │
│  Tools combined: code_analyzer.py with AI                  │
│  Time: 3-5 minutes                                         │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  LEARNING LOOP: Feedback → Improve Detection               │
│  Stores: Missed bugs, false positives, true positives      │
│  Uses: comprehensive_predictive_bug_analyzer feedback DB   │
└─────────────────────────────────────────────────────────────┘
```

---

## 📋 Stage 1: Fast Sweep (`script1_fast_scan.py`)

### Combined From:
- `quick_inspector.py` (variable inspection)
- `inspector.py` (basic code inspection)
- `analyze_duplicates.py` (duplication detection)
- `file_size_monitor.py` (size anomalies)
- `verify_counts.py` (count validation)
- `analyze_snippets.py` (snippet analysis)
- Basic AST patterns from `enhanced_predictive_bug_analyzer.py`

### Features:
```python
# Fast AST scanning (no AI, no external tools)
- Syntax errors
- Unused imports
- Undefined variables
- Duplicate code blocks
- Missing docstrings
- Long functions (>50 lines)
- Large classes (>20 methods)
- Dangerous imports (eval, exec, pickle)
- Basic security patterns (hardcoded passwords, etc.)
```

### Output:
```json
{
  "stage": 1,
  "time_seconds": 45,
  "issues_found": 23,
  "severity_breakdown": {
    "critical": 2,
    "high": 5,
    "medium": 10,
    "low": 6
  },
  "issues": [...]
}
```

---

## 📋 Stage 2: Deep Analysis (`script2_deep_analysis.py`)

### Combined From:
- `swarm_bug_analyzer.py` (multi-persona AI)
- `bandit_semgrep_combo.py` (security tools)
- `enhanced_state_machine_detector.py` (state machines)
- `taint tracking` from swarm_bug_analyzer

### Features:
```python
# Advanced analysis with external tools
- Security vulnerabilities (Bandit + Semgrep)
- Taint flow analysis (user input → dangerous sink)
- Multi-persona consensus (Security, Performance, Style, Test)
- State machine validation
- Resource leak detection (file handles, connections)
- SQL injection patterns
- Path traversal detection
- Command injection patterns
```

### Output:
```json
{
  "stage": 2,
  "time_seconds": 420,
  "issues_found": 12,
  "severity_breakdown": {
    "critical": 1,
    "high": 3,
    "medium": 5,
    "low": 3
  },
  "security_issues": 8,
  "performance_issues": 4,
  "issues": [...]
}
```

---

## 📋 Stage 3: AI Enhancement (`code_analyzer_tool`)

### Uses:
- `code_analyzer.py` (unified tool from code_analyzer_tool)
- Pattern extraction + dataflow + AI enhancement
- Design pattern detection
- Anti-pattern identification

### Features:
```python
# AI-powered analysis
- Design patterns (Visitor, Factory, Strategy, etc.)
- Anti-patterns (God Class, Tight Coupling, etc.)
- Architectural issues
- Hardening suggestions
- Feature recommendations
- Subtle bugs missed by rules-based tools
```

### Output:
```json
{
  "stage": 3,
  "time_seconds": 180,
  "issues_found": 8,
  "design_patterns": 15,
  "anti_patterns": 5,
  "hardening_suggestions": 12,
  "feature_ideas": 10,
  "issues": [...]
}
```

---

## 🔄 Learning Loop

### Based on: `comprehensive_predictive_bug_analyzer.py` FeedbackCollector

### Database Schema:
```sql
CREATE TABLE feedback (
    id INTEGER PRIMARY KEY,
    warning_id TEXT,
    user_decision TEXT,  -- 'true_positive', 'false_positive', 'ignored'
    feedback_timestamp TEXT,
    user_notes TEXT,
    stage_detected INTEGER  -- Which stage caught this?
);

CREATE TABLE missed_bugs (
    id INTEGER PRIMARY KEY,
    file_path TEXT,
    line_number INTEGER,
    issue_description TEXT,
    code_snippet TEXT,
    rule_that_should_have_caught TEXT,
    reported_timestamp TEXT,
    stage_that_missed INTEGER
);

CREATE TABLE rule_performance (
    rule_id TEXT PRIMARY KEY,
    true_positives INTEGER DEFAULT 0,
    false_positives INTEGER DEFAULT 0,
    missed_count INTEGER DEFAULT 0,
    accuracy REAL DEFAULT 0.0,
    last_updated TEXT
);
```

### Learning Workflow:
```python
1. User reviews issues from all 3 stages
2. Marks each as: true_positive / false_positive / missed
3. Feedback stored in database
4. Weekly retraining:
   - Adjust rule thresholds based on accuracy
   - Add patterns from missed bugs
   - Deprioritize rules with high false positive rate
5. Update Stage 1/2 rules automatically
```

---

## 📁 Proposed File Structure

```
unified_bug_finder/
├── script1_fast_scan.py          # Stage 1: Fast sweep
├── script2_deep_analysis.py      # Stage 2: Deep analysis
├── run_all_stages.py             # Master orchestrator
├── feedback_db.py                # Learning database
├── update_rules.py               # Rule updater from feedback
├── config/
│   ├── stage1_rules.yaml         # Fast scan rules
│   ├── stage2_rules.yaml         # Deep analysis rules
│   └── thresholds.yaml           # ML thresholds
├── reports/
│   └── (output reports)
└── code_analyzer_tool/           # Symlink to code_analyzer_tool
    ├── code_analyzer.py
    └── ...
```

---

## 🚀 Implementation Plan

### Phase 1: Extract Best Features (Week 1)
- [ ] Analyze all 20 tools with AI Shorthand Tool
- [ ] Identify unique features from each
- [ ] Map features to Stage 1/2/3
- [ ] Create feature extraction list

### Phase 2: Create Stage 1 (Week 2)
- [ ] Combine 10 basic analyzers
- [ ] Implement fast AST scanning
- [ ] Add duplication detection
- [ ] Add basic security patterns
- [ ] Target: <1 min, 60-70% detection

### Phase 3: Create Stage 2 (Week 3)
- [ ] Integrate swarm_bug_analyzer personas
- [ ] Add Bandit + Semgrep integration
- [ ] Implement taint tracking
- [ ] Add state machine detection
- [ ] Target: 5-10 min, 85-90% detection

### Phase 4: Integrate Stage 3 (Week 4)
- [ ] Link code_analyzer_tool as Stage 3
- [ ] Add AI enhancement workflow
- [ ] Merge outputs from all stages
- [ ] Target: 90-95% detection

### Phase 5: Learning Loop (Week 5)
- [ ] Create feedback database
- [ ] Implement feedback collection UI
- [ ] Build rule updater
- [ ] Add weekly retraining automation
- [ ] Target: Improve detection by 5-10% over time

---

## 📊 Expected Detection Rates

| Stage | Time | Detection Rate | Issues Caught |
|-------|------|----------------|---------------|
| Stage 1: Fast Sweep | <1 min | 60-70% | Obvious bugs |
| Stage 2: Deep Analysis | 5-10 min | 85-90% | Complex bugs |
| Stage 3: AI Enhancement | 3-5 min | 90-95% | Subtle bugs |
| **All 3 Stages** | **~15 min** | **95-98%** | **All categories** |

**With Learning Loop:**
- After 1 month: +5% detection (98-99%)
- After 3 months: +8% detection (99-99.5%)

---

## 🎯 Next Steps

1. **Use AI Shorthand Tool** to analyze all 20 tools in detail
2. **Extract unique features** from each tool
3. **Create Stage 1** by combining fast analyzers
4. **Create Stage 2** by integrating swarm + bandit/semgrep
5. **Link Stage 3** to code_analyzer_tool
6. **Build feedback database** from comprehensive_predictive_bug_analyzer
7. **Test workflow** on real codebases
8. **Measure detection rates** at each stage

---

**Status:** Design Complete  
**Ready for:** Phase 1 Implementation  
**Estimated Total Time:** 5 weeks
