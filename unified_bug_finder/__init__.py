"""
Unified Bug Finder - 3-Stage Code Analysis Pipeline

Deterministic by default (6000x faster), AI optional (--ai flag)
100% local, free, private code analysis
"""

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"

from .deterministic_analyzer import DeterministicAnalyzer
from .comprehensive_gauntlet import ComprehensiveGauntlet
from .ai_enhancer import AIEnhancer
from .issue_deduplicator import IssueDeduplicator
from .subprocess_wrapper import SubprocessRunner, run_command
from .ai_response_validator import AIResponseValidator, validate_ai_response

__all__ = [
    "DeterministicAnalyzer",
    "ComprehensiveGauntlet",
    "AIEnhancer",
    "IssueDeduplicator",
    "SubprocessRunner",
    "run_command",
    "AIResponseValidator",
    "validate_ai_response",
]
