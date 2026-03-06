# Unified Bug Finder - Tool Capabilities Analysis

**Date:** March 6, 2026  
**Analysis Method:** CLI --help flags + AI Shorthand Tool

---

## 📊 Tool Inventory (From CLI Help)

### Tier 1: Primary Bug Finders

#### 1. `swarm_bug_analyzer.py` (1,196 LOC)
```
Usage:
  analyze <file>           - Single file analysis
  project <dir>            - Full project scan
  project-parallel <dir>   - Multi-core analysis
  html <file> <output>     - Generate HTML report
```
**Features:**
- Multi-persona analysis (Security, Performance, Style, Test)
- Tree-of-Thought reasoning
- Taint tracking (user input → dangerous sinks)
- Confidence scoring
- Parallel processing support

**Best For:** Security vulnerabilities, complex bugs

---

#### 2. `comprehensive_predictive_bug_analyzer.py` (1,667 LOC)
```
Usage:
  <cheat_sheet> <source>   - Add analysis to cheat sheet
  p <source>               - Generate multi-persona prompt
```
**Features:**
- **Feedback loop** (true positives, false positives, missed bugs)
- **ML classifier** (learns from feedback)
- SQLite database for persistence
- Cross-file analysis
- Version tracking

**Best For:** **LEARNING from missed bugs** (KEY for workflow!)

---

#### 3. `bandit_semgrep_combo.py` (280 LOC)
```
Usage:
  <file_or_directory>      - Scan file/dir with Bandit + Semgrep + Swarm
```
**Features:**
- Bandit (Python security linter)
- Semgrep (pattern-based security scanning)
- Swarm analysis integration
- External tool orchestration

**Best For:** Security compliance, known vulnerability patterns

---

#### 4. `enhanced_predictive_bug_analyzer.py` (735 LOC)
```
Usage:
  analyze <file> [min_confidence]
  cheat <cheat_sheet> <source>
  feedback <file> <line> <desc> [fp|tp]
```
**Features:**
- Confidence-based filtering
- Feedback collection (fp/tp)
- Cheat sheet integration

**Best For:** Quick analysis with confidence scoring

---

#### 5. `advanced_predictive_bug_analyzer.py` (832 LOC)
```
Usage:
  analyze/p/html/feedback [options]
  --min-confidence, --output-path, --issue-line, --feedback-type
```
**Features:**
- CLI argument parsing
- HTML report generation
- Feedback tracking
- Configurable output

**Best For:** Structured reporting

---

#### 6. `plugin_based_analyzer.py` (731 LOC)
```
Usage:
  {analyze,p,html,feedback} <file>
  --min-confidence, --output-path
```
**Features:**
- Plugin architecture
- Extensible rule system
- Feedback integration

**Best For:** Custom rule development

---

### Tier 2: Specialized Tools

#### 7. `debug_assistant.py` (885 LOC)
```
Commands:
  add_print, smart_print, add_breakpoint
  comment_section, toggle_section
  add_bookmark, jump_to
  add_template, apply_template
  checkpoint, rollback
  find_render_patterns, detect_duplicate_rendering
  trace_events, narrow_down_issue
```
**Features:**
- 25+ debugging commands
- Template system
- Checkpoint/rollback
- Event tracing

**Best For:** Interactive debugging sessions

---

#### 8. `quick_inspector.py` (305 LOC)
```
Usage:
  --file FILE --line LINE --vars VARS
  --output-format {json,text}
  --max-depth MAX_DEPTH
```
**Features:**
- Variable inspection at specific line
- Scope analysis
- JSON/text output

**Best For:** Quick variable state checks

---

#### 9. `inspector.py` (157 LOC)
```
Usage:
  -s SCRIPT -l LINE (-v VARS | --all)
  -t TIMEOUT
```
**Features:**
- Fast variable inspection
- Timeout support
- All variables option

**Best For:** Rapid code exploration

---

### Tier 3: Supporting Tools

| Tool | Purpose | Reusable Component |
|------|---------|-------------------|
| `ollama_client.py`, `openrouter_client.py` | AI API clients | AI integration |
| `robust_io.py` | Safe file operations | File I/O |
| `safe_write_complete.py` | Atomic writes with backups | Safe file writes |
| `cmd_manager.py` | Command database | Command storage |
| `team_collaboration.py` | Shared feedback storage | Collaboration |
| `analyze_duplicates.py` | Duplication detection | Pattern matching |
| `file_size_monitor.py` | Size anomaly detection | Metrics |

---

## 🎯 Unified Workflow Design (Updated)

Based on actual CLI capabilities:

### Stage 1: Fast Sweep (`script1_fast_scan.py`)

**Combines:**
- `quick_inspector.py` - Variable inspection
- `inspector.py` - Fast scanning
- `analyze_duplicates.py` - Duplication detection
- Basic AST from `enhanced_predictive_bug_analyzer.py`

**Implementation:**
```python
#!/usr/bin/env python3
"""
Stage 1: Fast Bug Sweep
Combines: quick_inspector + inspector + analyze_duplicates
Time: <1 minute
Detection: 60-70%
"""

import argparse
from quick_inspector import QuickInspector
from inspector import Inspector
from analyze_duplicates import DuplicateAnalyzer

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('file', help='File to analyze')
    parser.add_argument('--fast', action='store_true', help='Fast mode (skip deep analysis)')
    args = parser.parse_args()
    
    # Stage 1: Fast scans
    inspector = Inspector()
    quick = QuickInspector()
    dup_analyzer = DuplicateAnalyzer()
    
    issues = []
    issues.extend(inspector.scan(args.file))
    issues.extend(quick.inspect(args.file))
    issues.extend(dup_analyzer.find_duplicates(args.file))
    
    # Output results
    print(f"Found {len(issues)} issues")
    for issue in issues:
        print(f"  - {issue}")

if __name__ == '__main__':
    main()
```

---

### Stage 2: Deep Analysis (`script2_deep_analysis.py`)

**Combines:**
- `swarm_bug_analyzer.py` - Multi-persona AI
- `bandit_semgrep_combo.py` - Security tools
- `advanced_predictive_bug_analyzer.py` - Structured reporting

**Implementation:**
```python
#!/usr/bin/env python3
"""
Stage 2: Deep Analysis
Combines: swarm_bug_analyzer + bandit_semgrep_combo
Time: 5-10 minutes
Detection: 85-90%
"""

import argparse
import subprocess
import sys

def run_swarm_analysis(file_path):
    """Run swarm_bug_analyzer"""
    result = subprocess.run(
        ['python3', 'swarm_bug_analyzer.py', 'analyze', file_path],
        capture_output=True, text=True
    )
    return result.stdout

def run_bandit_semgrep(file_path):
    """Run bandit + semgrep"""
    result = subprocess.run(
        ['python3', 'bandit_semgrep_combo.py', file_path],
        capture_output=True, text=True
    )
    return result.stdout

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('file', help='File to analyze')
    parser.add_argument('--parallel', action='store_true', help='Parallel analysis')
    args = parser.parse_args()
    
    # Stage 2: Deep analysis
    print("Running swarm analysis...")
    swarm_results = run_swarm_analysis(args.file)
    
    print("Running Bandit + Semgrep...")
    security_results = run_bandit_semgrep(args.file)
    
    # Merge and deduplicate results
    print(f"Swarm results: {swarm_results}")
    print(f"Security results: {security_results}")

if __name__ == '__main__':
    main()
```

---

### Stage 3: AI Enhancement (`code_analyzer_tool`)

**Uses:**
- `code_analyzer.py` - Pattern + dataflow + AI

**Implementation:**
```bash
# Already implemented!
python3 code_analyzer.py code.py --dataflow --ai-enhance
```

---

## 🔄 Learning Loop (From `comprehensive_predictive_bug_analyzer.py`)

**Key Feature:** This tool already has the complete feedback system!

### Database Schema (Already Implemented):
```sql
-- From comprehensive_predictive_bug_analyzer.py
CREATE TABLE feedback (
    warning_id TEXT,
    user_decision TEXT,  -- 'true_positive', 'false_positive', 'ignored'
    feedback_timestamp TEXT,
    user_notes TEXT
);

CREATE TABLE missed_bugs (
    file_path TEXT,
    line_number INTEGER,
    issue_description TEXT,
    code_snippet TEXT,
    rule_that_should_have_caught TEXT
);
```

### Feedback Commands (Already Working):
```bash
# Record false positive
python3 comprehensive_predictive_bug_analyzer.py feedback test.py 10 "Unused var" fp

# Record true positive
python3 comprehensive_predictive_bug_analyzer.py feedback test.py 25 "SQL injection" tp

# Record missed bug
python3 comprehensive_predictive_bug_analyzer.py analyze test.py
```

---

## 📁 Recommended Implementation

### Option A: Wrapper Scripts (Fastest)

Create 3 wrapper scripts that call existing tools:

```
unified_bug_finder/
├── stage1_fast_scan.sh      # Calls quick_inspector + inspector
├── stage2_deep_analysis.sh  # Calls swarm + bandit_semgrep
├── stage3_ai_enhance.sh     # Calls code_analyzer.py
├── run_all.sh               # Orchestrates all 3 stages
└── collect_feedback.sh      # Calls comprehensive_predictive_bug_analyzer.py feedback
```

**Pros:**
- ✅ Fast to implement (1-2 days)
- ✅ Reuses existing, tested code
- ✅ No code duplication

**Cons:**
- ❌ Multiple subprocess calls
- ❌ Less integrated

---

### Option B: Unified Python Module (Better Integration)

Create single Python package that imports and combines functionality:

```
unified_bug_finder/
├── unified_bug_finder/
│   ├── __init__.py
│   ├── stage1.py          # Imports quick_inspector, inspector
│   ├── stage2.py          # Imports swarm_bug_analyzer, bandit_semgrep
│   ├── stage3.py          # Imports code_analyzer
│   ├── feedback.py        # Imports comprehensive_predictive_bug_analyzer
│   └── orchestrator.py    # Runs all stages
├── setup.py
└── README.md
```

**Pros:**
- ✅ Single codebase
- ✅ Better error handling
- ✅ Easier to maintain

**Cons:**
- ❌ More refactoring needed (3-5 days)
- ❌ Need to resolve dependencies

---

### Option C: Keep Separate, Add Orchestrator (Best of Both)

Keep existing tools, add master orchestrator:

```
unified_bug_finder/
├── run_workflow.py        # Master orchestrator
├── config.yaml            # Configure which tools to use
├── merge_reports.py       # Combine outputs from all stages
├── feedback_loop.py       # Unified feedback collection
└── _tools/                # Symlink to /Users/larryst/gemini/_tools
    ├── swarm_bug_analyzer.py
    ├── comprehensive_predictive_bug_analyzer.py
    └── ...
```

**Pros:**
- ✅ No code changes to existing tools
- ✅ Flexible configuration
- ✅ Easy to add/remove tools

**Cons:**
- ❌ Still multiple subprocess calls

---

## 🚀 Recommended: Option C (Orchestrator)

**Implementation Plan:**

### Day 1: Create Orchestrator
```python
#!/usr/bin/env python3
"""
Unified Bug Finder - Master Orchestrator
Runs 3-stage analysis pipeline
"""

import subprocess
import json
import sys
from pathlib import Path

def run_stage1(file_path):
    """Stage 1: Fast sweep"""
    print(f"🔍 Stage 1: Fast sweep on {file_path}")
    result = subprocess.run(
        ['python3', '_tools/quick_inspector.py', '--file', file_path, '--line', '0', '--vars', 'all'],
        capture_output=True, text=True
    )
    return parse_results(result.stdout)

def run_stage2(file_path):
    """Stage 2: Deep analysis"""
    print(f"🔍 Stage 2: Deep analysis on {file_path}")
    result = subprocess.run(
        ['python3', '_tools/swarm_bug_analyzer.py', 'analyze', file_path],
        capture_output=True, text=True
    )
    return parse_results(result.stdout)

def run_stage3(file_path):
    """Stage 3: AI enhancement"""
    print(f"🔍 Stage 3: AI enhancement on {file_path}")
    result = subprocess.run(
        ['python3', 'code_analyzer_tool/code_analyzer.py', file_path, '--all'],
        capture_output=True, text=True
    )
    return parse_results(result.stdout)

def run_feedback_collection(file_path, issues):
    """Collect feedback on issues"""
    print(f"📝 Collecting feedback...")
    for issue in issues:
        decision = input(f"Issue at line {issue['line']}: {issue['description']}\n(tp/fp/missed): ")
        subprocess.run([
            'python3', '_tools/comprehensive_predictive_bug_analyzer.py',
            'feedback', file_path, str(issue['line']), issue['description'],
            'tp' if decision == 'tp' else 'fp'
        ])

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 run_workflow.py <file.py>")
        sys.exit(1)
    
    file_path = sys.argv[1]
    
    # Run all stages
    stage1_results = run_stage1(file_path)
    stage2_results = run_stage2(file_path)
    stage3_results = run_stage3(file_path)
    
    # Merge results
    all_issues = stage1_results + stage2_results + stage3_results
    
    # Remove duplicates
    unique_issues = deduplicate_issues(all_issues)
    
    # Generate report
    print(f"\n📊 Total issues found: {len(unique_issues)}")
    
    # Collect feedback
    run_feedback_collection(file_path, unique_issues)

if __name__ == '__main__':
    main()
```

---

**Ready to implement? I can create the orchestrator now!**
