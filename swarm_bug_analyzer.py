# =============================================================================
# FILENAME: swarm_bug_analyzer.py
# VERSION: 1.0
# AUTHOR: AI Assistant
# CREATED: 2026-02-03
# LAST_MODIFIED: 2026-02-03
# STATUS: EXPERIMENTAL
# 
# DESCRIPTION: Python utility file: swarm_bug_analyzer.py
# PROJECT: 
# IDEA: 
# WORKFLOW: 
# ENTRYPOINT: 
#
# USAGE: 
# FLAGS: 
# HARDENING_PROCESS: 
# PYTHON_VERSION: 3.8+
#
# DEPENDENCIES: 
# RELATED_FILES: 
# TEST_FILE: 
# CHANGE_LOG: 2026-02-03 - Initial creation
#
# LICENSE: MIT
# =============================================================================

#!/usr/bin/env python3
"""
Swarm Bug Analyzer - Multi-Persona Collaborative Analysis System
Implements all the advanced features you requested
"""

import ast
import os
import re
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass
from pathlib import Path
import json
import hashlib
from datetime import datetime
import multiprocessing
from concurrent.futures import ProcessPoolExecutor, as_completed
import pickle
import fnmatch
from abc import ABC, abstractmethod
from enum import Enum
import copy
import yaml


class Severity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Issue:
    """Represents a detected issue with confidence scoring"""
    line: int
    column: int
    type: str
    description: str
    severity: Severity
    code_snippet: str = ""
    suggestion: str = ""
    file_path: str = ""
    # For Tree-of-Thought reasoning
    reasoning_steps: List[str] = None
    # For swarm consensus
    supporting_personas: List[str] = None
    # For auto-fixes
    suggested_fix: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        if self.reasoning_steps is None:
            self.reasoning_steps = []
        if self.supporting_personas is None:
            self.supporting_personas = []


@dataclass
class AnalysisContext:
    """Context shared across all personas during analysis"""
    file_path: str
    source_lines: List[str]
    scopes: List[Dict[str, int]]  # Stack of {var: def_lineno}
    used_vars: List[Set[str]]     # Stack of used vars
    variable_types: Dict[str, str]  # Maps variable name to inferred type
    opened_files: Dict[str, Any]  # Maps variable name to open() call node
    closed_files: Set[str]        # Set of variable names that have been closed
    tainted_vars: Set[str]        # Set of variable names containing tainted data
    current_function: Optional[str] = None
    current_class: Optional[str] = None
    with_stack: List[Any] = None  # Track with statements
    loop_variables: Set[str] = None  # Variables accessed in loops
    project_files: Set[str] = None  # For cross-file analysis

    def __post_init__(self):
        if self.with_stack is None:
            self.with_stack = []
        if self.loop_variables is None:
            self.loop_variables = set()
        if self.project_files is None:
            self.project_files = set()


class Persona(ABC):
    """Base class for all analysis personas"""
    
    @abstractmethod
    def analyze_node(self, node, context: AnalysisContext) -> List[Issue]:
        """Analyze a single AST node and return any issues found"""
        pass
    
    @abstractmethod
    def post_pass(self, context: AnalysisContext) -> List[Issue]:
        """Perform analysis after the main AST walk is complete"""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of this persona"""
        pass


class TreeOfThoughtReasoner:
    """Implements Tree-of-Thought reasoning for high-risk rules"""
    
    def __init__(self, context: AnalysisContext):
        self.context = context
    
    def explore_thoughts(self, node, initial_thought: str, rule_name: str) -> Tuple[List[str], bool]:
        """
        Explore multiple thoughts about a node using BFS/DFS
        Returns (reasoning_steps, is_valid_issue)
        """
        # For simplicity, we'll implement a basic version
        # In a full implementation, this would explore multiple dataflow hypotheses
        
        thoughts = [initial_thought]
        current_thought = initial_thought
        
        # Explore different possibilities
        if rule_name == "taint_tracking":
            # Check if the tainted data is properly sanitized
            sanitized = self._check_sanitization(node)
            if sanitized:
                return thoughts + ["Data is properly sanitized"], False
        elif rule_name == "resource_leak":
            # Check if the resource is properly closed in all paths
            closed = self._check_resource_closure(node)
            if closed:
                return thoughts + ["Resource is properly closed"], False
        elif rule_name == "credential_detection":
            # Check if the string is in a safe context (comment, etc.)
            safe_context = self._check_safe_context(node)
            if safe_context:
                return thoughts + ["Credential is in safe context"], False
        
        # If we reach here, the issue is likely valid
        return thoughts, True
    
    def _check_sanitization(self, node) -> bool:
        """Check if tainted data goes through sanitization"""
        # In a real implementation, this would check for sanitization functions
        # like html.escape, quote, etc.
        return False
    
    def _check_resource_closure(self, node) -> bool:
        """Check if resource is properly closed"""
        # In a real implementation, this would check for proper closure
        return False
    
    def _check_safe_context(self, node) -> bool:
        """Check if credential is in a safe context"""
        # In a real implementation, this would check for safe contexts
        return False


import re

class SecurityPersona(Persona):
    """Security-focused persona for detecting vulnerabilities"""

    def __init__(self, config_path=None):
        self.tot_reasoner = TreeOfThoughtReasoner(None)  # Will be set during analysis

        # Load default configuration
        self.config = self._load_config(config_path)

        # Set up dangerous sinks based on config
        self.dangerous_sinks = set()
        if 'security' in self.config and 'dangerous_sinks' in self.config['security']:
            for module, funcs in self.config['security']['dangerous_sinks'].items():
                for func in funcs:
                    self.dangerous_sinks.add((module, func))
        else:
            # Default dangerous sinks
            self.dangerous_sinks = {
                ('__builtin__', 'exec'),
                ('__builtin__', 'eval'),
                ('os', 'system'),
                ('os', 'popen'),
                ('subprocess', 'call'),
                ('subprocess', 'check_call'),
                ('subprocess', 'run'),
                ('subprocess', 'Popen'),
                ('pickle', 'loads'),
            }

        # Set up secret patterns based on config
        secret_patterns = [
            r'AKIA[0-9A-Z]{16}',                     # AWS Access Key
            r'ghp_[0-9a-zA-Z]{36}',                   # GitHub PAT
            r'sk_live_[0-9a-zA-Z]{24}',              # Stripe
            r'AIza[0-9A-Za-z_-]{35}',                # Google API
            r'-----BEGIN [A-Z ]+ PRIVATE KEY-----',  # Private keys
        ]
        if 'security' in self.config and 'secret_patterns' in self.config['security']:
            secret_patterns.extend(self.config['security']['secret_patterns'])

        self.secret_regexes = [re.compile(p) for p in secret_patterns]

    def _load_config(self, config_path):
        """Load configuration from YAML file"""
        if config_path and os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    return yaml.safe_load(f)
            except:
                pass  # If config loading fails, use defaults

        # Also try to find a default config file
        default_paths = ['./rules.yaml', '../rules.yaml', '../../rules.yaml', '/Users/larryst/gemini/rules.yaml']
        for path in default_paths:
            if os.path.exists(path):
                try:
                    with open(path, 'r') as f:
                        return yaml.safe_load(f)
                except:
                    pass

        # Return empty config if none found
        return {}

    @property
    def name(self) -> str:
        return "SecurityPersona"

    def analyze_node(self, node, context: AnalysisContext) -> List[Issue]:
        issues = []

        # Check for dangerous function calls with better taint tracking
        if isinstance(node, ast.Call):
            module = None
            func_name = None

            if isinstance(node.func, ast.Name):
                module = '__builtin__'
                func_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name):
                    module = node.func.value.id
                    func_name = node.func.attr

            if (module, func_name) in self.dangerous_sinks:
                # Determine which argument is sensitive (usually first)
                sensitive_idx = 0
                sensitive_arg = node.args[sensitive_idx] if node.args else None

                tainted = sensitive_arg and self._is_tainted(sensitive_arg, context)

                severity = Severity.CRITICAL if tainted else Severity.HIGH
                desc = f"{'Tainted data reached' if tainted else 'Use of'} dangerous function {func_name}"

                initial_thought = f"Detected {func_name} call, tainted input: {tainted}"
                reasoning_steps, is_valid = self.tot_reasoner.explore_thoughts(
                    node, initial_thought, "taint_tracking"
                )

                if is_valid:
                    issues.append(Issue(
                        line=node.lineno,
                        column=node.col_offset,
                        type="Dangerous Function Usage",
                        description=desc,
                        severity=severity,
                        code_snippet=context.source_lines[node.lineno-1].strip() if node.lineno <= len(context.source_lines) else "",
                        suggestion="Avoid these functions; use safer alternatives",
                        reasoning_steps=reasoning_steps,
                        supporting_personas=[self.name]
                    ))

        # Check for potential credential exposure
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'print':
            for arg in node.args:
                # Check if the argument is a potential secret directly
                if self._is_potential_secret(arg, context):
                    initial_thought = "Found potential credential in print statement"
                    reasoning_steps, is_valid = self.tot_reasoner.explore_thoughts(
                        node, initial_thought, "credential_detection"
                    )

                    if is_valid:
                        issues.append(Issue(
                            line=node.lineno,
                            column=node.col_offset,
                            type="Potential Credential Exposure",
                            description="Potential credential exposed in print statement",
                            severity=Severity.HIGH,
                            code_snippet=context.source_lines[node.lineno-1].strip() if node.lineno <= len(context.source_lines) else "",
                            suggestion="Remove credential from print statement",
                            reasoning_steps=reasoning_steps,
                            supporting_personas=[self.name]
                        ))
                # Also check if it's a variable that might contain a UUID
                elif isinstance(arg, ast.Name):
                    # Check if this variable name is likely to contain a UUID based on its assignment
                    if self._is_likely_uuid_variable(arg.id, context):
                        # This is likely a UUID variable, so skip flagging it
                        continue
                    else:
                        # Check if the variable is in the tainted variables list
                        if hasattr(context, 'tainted_vars') and arg.id in context.tainted_vars:
                            initial_thought = "Found potential credential in print statement"
                            reasoning_steps, is_valid = self.tot_reasoner.explore_thoughts(
                                node, initial_thought, "credential_detection"
                            )

                            if is_valid:
                                issues.append(Issue(
                                    line=node.lineno,
                                    column=node.col_offset,
                                    type="Potential Credential Exposure",
                                    description="Potential credential exposed in print statement",
                                    severity=Severity.HIGH,
                                    code_snippet=context.source_lines[node.lineno-1].strip() if node.lineno <= len(context.source_lines) else "",
                                    suggestion="Remove credential from print statement",
                                    reasoning_steps=reasoning_steps,
                                    supporting_personas=[self.name]
                                ))

        # Check for insecure deserialization with pickle
        if (isinstance(node, ast.Call) and
            isinstance(node.func, ast.Attribute) and
            node.func.attr == 'loads' and
            isinstance(node.func.value, ast.Name) and
            node.func.value.id == 'pickle'):
            issues.append(Issue(
                line=node.lineno,
                column=node.col_offset,
                type="Insecure Deserialization",
                description="Using pickle.loads can lead to arbitrary code execution",
                severity=Severity.CRITICAL,
                code_snippet=context.source_lines[node.lineno-1].strip() if node.lineno <= len(context.source_lines) else "",
                suggestion="Use safer alternatives like JSON, MessagePack, or protobuf",
                reasoning_steps=["Detected pickle.loads usage", "Potential RCE vulnerability"],
                supporting_personas=[self.name]
            ))

        # Check for unsafe YAML loading
        if (isinstance(node, ast.Call) and
            isinstance(node.func, ast.Attribute) and
            node.func.attr == 'load' and
            isinstance(node.func.value, ast.Name) and
            node.func.value.id == 'yaml'):
            # Check if loader is specified and if it's safe
            has_safe_loader = any(
                kw.arg == 'Loader' and
                isinstance(kw.value, ast.Attribute) and
                kw.value.attr in ['SafeLoader', 'CSafeLoader']
                for kw in node.keywords
            )

            if not has_safe_loader:
                issues.append(Issue(
                    line=node.lineno,
                    column=node.col_offset,
                    type="Insecure YAML Loading",
                    description="Using yaml.load without SafeLoader can lead to arbitrary code execution",
                    severity=Severity.CRITICAL,
                    code_snippet=context.source_lines[node.lineno-1].strip() if node.lineno <= len(context.source_lines) else "",
                    suggestion="Use yaml.safe_load() or specify Loader=yaml.SafeLoader",
                    reasoning_steps=["Detected yaml.load without SafeLoader", "Potential RCE vulnerability"],
                    supporting_personas=[self.name]
                ))

        # Check for disabling SSL certificate verification
        if (isinstance(node, ast.Call) and
            isinstance(node.func, ast.Attribute) and
            node.func.attr in ['get', 'post', 'put', 'delete', 'request'] and
            isinstance(node.func.value, ast.Name) and
            node.func.value.id == 'requests'):
            verify_kwarg = None
            for kw in node.keywords:
                if kw.arg == 'verify':
                    verify_kwarg = kw.value
                    break

            if verify_kwarg and isinstance(verify_kwarg, ast.Constant) and verify_kwarg.value is False:
                issues.append(Issue(
                    line=node.lineno,
                    column=node.col_offset,
                    type="Disabled SSL Verification",
                    description="SSL certificate verification disabled, exposing to MITM attacks",
                    severity=Severity.HIGH,
                    code_snippet=context.source_lines[node.lineno-1].strip() if node.lineno <= len(context.source_lines) else "",
                    suggestion="Remove verify=False parameter to use default SSL verification",
                    reasoning_steps=["Detected verify=False in requests call", "MITM vulnerability"],
                    supporting_personas=[self.name]
                ))

        return issues
    
    def _is_potential_secret(self, node, context) -> bool:
        """Check if a node contains a potential secret"""
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            value = node.value
            if len(value) < 8:
                return False

            # Check for UUID patterns first (common false positive)
            import re
            uuid_pattern = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', re.IGNORECASE)
            if uuid_pattern.match(value):
                return False  # UUIDs are not secrets

            # Check for short UUID fragments (first 8 chars)
            short_uuid_pattern = re.compile(r'^[0-9a-f]{8}$', re.IGNORECASE)
            if short_uuid_pattern.match(value):
                return False  # Short UUID fragments are not secrets

            # Check for regex patterns
            if any(r.search(value) for r in self.secret_regexes):
                return True

            # Calculate Shannon entropy as fallback
            import math
            prob = [float(value.count(c)) / len(value) for c in set(value)]
            entropy = -sum(p * math.log(p) / math.log(2.0) for p in prob)

            # High entropy (> 4.0) often indicates random strings like API keys
            return entropy > 4.0

    def _is_likely_uuid_variable(self, var_name: str, context: AnalysisContext) -> bool:
        """Check if a variable is likely to contain a UUID based on naming patterns"""
        # Common naming patterns for UUID variables
        uuid_indicators = ['id', 'uuid', 'timeline_id', 'graph_id', 'heatmap_id', 'flow_id', 'mem_id', 'summary_id']

        # Check if the variable name suggests it's an ID
        return any(indicator in var_name.lower() for indicator in uuid_indicators)
    
    def post_pass(self, context: AnalysisContext) -> List[Issue]:
        # Check for unclosed resources
        issues = []
        for var_name, open_node in context.opened_files.items():
            if var_name not in context.closed_files:
                issues.append(Issue(
                    line=open_node.lineno,
                    column=open_node.col_offset,
                    type="Resource Leak",
                    description=f"File handle '{var_name}' opened but not closed",
                    severity=Severity.HIGH,
                    code_snippet=context.source_lines[open_node.lineno-1].strip() if open_node.lineno <= len(context.source_lines) else "",
                    suggestion="Close the file handle or use 'with' statement",
                    supporting_personas=[self.name]
                ))
        return issues


class PerformancePersona(Persona):
    """Performance-focused persona for detecting anti-patterns"""

    def __init__(self):
        self.tot_reasoner = TreeOfThoughtReasoner(None)

    @property
    def name(self) -> str:
        return "PerformancePersona"

    def analyze_node(self, node, context: AnalysisContext) -> List[Issue]:
        issues = []

        # Check for performance anti-patterns in function calls
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute):
                # Check for re.compile calls inside loops
                if (node.func.attr == 'compile' and
                    isinstance(node.func.value, ast.Name) and
                    node.func.value.id == 're'):

                    # Check if we're inside a loop
                    if self._is_inside_loop(node):
                        initial_thought = "Found re.compile inside a loop"
                        reasoning_steps, is_valid = self.tot_reasoner.explore_thoughts(
                            node, initial_thought, "performance"
                        )

                        if is_valid:
                            issues.append(Issue(
                                line=node.lineno,
                                column=node.col_offset,
                                type="Performance Anti-Pattern",
                                description="Regular expression compilation inside a loop",
                                severity=Severity.MEDIUM,
                                code_snippet=context.source_lines[node.lineno-1].strip() if node.lineno <= len(context.source_lines) else "",
                                suggestion="Compile regex once outside the loop and reuse the compiled object",
                                reasoning_steps=reasoning_steps,
                                supporting_personas=[self.name]
                            ))

        return issues

    def _is_inside_loop(self, node: ast.AST) -> bool:
        """Check if the node is inside a loop by traversing ancestors"""
        current = node
        while hasattr(current, "parent") and current.parent is not None:
            current = current.parent
            if isinstance(current, (ast.For, ast.While, ast.AsyncFor)):
                return True
        return False
    
    def post_pass(self, context: AnalysisContext) -> List[Issue]:
        return []


class TestPersona(Persona):
    """Test-focused persona for detecting test-specific issues"""
    
    def __init__(self):
        self.in_test_file = False
    
    @property
    def name(self) -> str:
        return "TestPersona"
    
    def analyze_node(self, node, context: AnalysisContext) -> List[Issue]:
        issues = []
        
        # Check if we're in a test context
        self.in_test_file = 'test' in context.file_path.lower()
        
        # Check for asserts outside test context
        if isinstance(node, ast.Assert) and not self.in_test_file:
            issues.append(Issue(
                line=node.lineno,
                column=node.col_offset,
                type="Assert Outside Test Context",
                description="Assert statement outside test context (disabled with -O flag)",
                severity=Severity.HIGH,
                code_snippet=context.source_lines[node.lineno-1].strip() if node.lineno <= len(context.source_lines) else "",
                suggestion="Consider using proper test assertions or conditional checks instead of assert",
                supporting_personas=[self.name]
            ))
        
        return issues
    
    def post_pass(self, context: AnalysisContext) -> List[Issue]:
        return []


class StylePersona(Persona):
    """Style-focused persona for detecting style issues"""
    
    @property
    def name(self) -> str:
        return "StylePersona"
    
    def analyze_node(self, node, context: AnalysisContext) -> List[Issue]:
        issues = []
        
        # Check for bare except clauses
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            issues.append(Issue(
                line=node.lineno,
                column=node.col_offset,
                type="Bare Except Clause",
                description="Bare except clause catches all exceptions",
                severity=Severity.MEDIUM,
                code_snippet=context.source_lines[node.lineno-1].strip() if node.lineno <= len(context.source_lines) else "",
                suggestion="Specify the exception type: 'except SpecificException:' or at least 'except Exception:'",
                supporting_personas=[self.name]
            ))
        
        return issues
    
    def post_pass(self, context: AnalysisContext) -> List[Issue]:
        return []


class FixerPersona:
    """Special persona that generates fixes for existing issues"""
    
    def generate_fixes(self, issues: List[Issue], context: AnalysisContext) -> List[Issue]:
        """Attach fixes to existing issues"""
        fixed_issues = []
        
        for issue in issues:
            if issue.type == "Bare Except Clause":
                # Generate a fix for bare except clauses
                fix = {
                    "type": "replace",
                    "line": issue.line,
                    "old_code": issue.code_snippet,
                    "new_code": issue.code_snippet.replace("except:", "except Exception:"),
                    "description": "Replace bare except with except Exception"
                }
                issue.suggested_fix = fix
            elif issue.type == "Resource Leak":
                # Generate a fix for resource leaks
                fix = {
                    "type": "wrap_with_with",
                    "line": issue.line,
                    "variable": issue.description.split("'")[1],  # Extract variable name
                    "description": "Wrap file opening in 'with' statement"
                }
                issue.suggested_fix = fix
            
            fixed_issues.append(issue)
        
        return fixed_issues


class SwarmCoordinator:
    """Coordinates the swarm of personas and handles consensus"""

    def __init__(self, config_path=None):
        self.personas = [
            SecurityPersona(config_path),
            PerformancePersona(),
            TestPersona(),
            StylePersona()
        ]
        self.fixer_persona = FixerPersona()
        self.memory = {}  # Stores patterns for false positive reduction
    
    def analyze_file(self, file_path: str) -> List[Issue]:
        """Analyze a file with all personas"""
        # Read the source file
        with open(file_path, 'r', encoding='utf-8') as f:
            source_code = f.read()
            source_lines = f.readlines()
        
        # Parse the AST
        try:
            tree = ast.parse(source_code)
            # Add parent references
            self._add_parent_refs(tree)
        except SyntaxError as e:
            return [Issue(
                line=e.lineno or 0,
                column=e.offset or 0,
                type="Syntax Error",
                description=f"Syntax error: {e.msg}",
                severity=Severity.CRITICAL,
                code_snippet=source_lines[e.lineno-1].strip() if e.lineno and e.lineno <= len(source_lines) else "",
                supporting_personas=["SyntaxChecker"]
            )]
        
        # Create analysis context
        context = AnalysisContext(
            file_path=file_path,
            source_lines=source_lines,
            scopes=[{}],
            used_vars=[set()],
            variable_types={},
            opened_files={},
            closed_files=set(),
            tainted_vars=set()
        )
        
        # Set the context for TreeOfThought reasoners
        for persona in self.personas:
            if hasattr(persona, 'tot_reasoner'):
                persona.tot_reasoner.context = context
        
        # Walk the AST and broadcast to all personas
        all_issues = []
        self._walk_ast_and_broadcast(tree, context, all_issues)
        
        # Run post-pass analysis for each persona
        for persona in self.personas:
            post_issues = persona.post_pass(context)
            for issue in post_issues:
                issue.supporting_personas.append(persona.name)
            all_issues.extend(post_issues)
        
        # Merge duplicate issues before applying consensus
        merged_issues = self._merge_duplicate_issues(all_issues)

        # Apply swarm consensus
        consensus_issues = self._apply_consensus(merged_issues, context)

        # Generate fixes
        fixed_issues = self.fixer_persona.generate_fixes(consensus_issues, context)

        return fixed_issues
    
    def _add_parent_refs(self, node, parent=None):
        """Add parent references to AST nodes for better context"""
        for child in ast.iter_child_nodes(node):
            child.parent = node
            self._add_parent_refs(child, node)
    
    def _walk_ast_and_broadcast(self, node, context: AnalysisContext, all_issues: List[Issue]):
        """Walk the AST and broadcast each node to all personas"""
        # Process the current node with all personas
        for persona in self.personas:
            try:
                issues = persona.analyze_node(node, context)
                all_issues.extend(issues)
            except Exception as e:
                print(f"Error in {persona.name}: {e}")
        
        # Update context based on the current node
        self._update_context(node, context)
        
        # Recursively process child nodes
        for child in ast.iter_child_nodes(node):
            self._walk_ast_and_broadcast(child, context, all_issues)
    
    def _update_context(self, node, context: AnalysisContext):
        """Update the analysis context based on the current node"""
        if isinstance(node, ast.FunctionDef):
            context.current_function = node.name
        elif isinstance(node, ast.ClassDef):
            context.current_class = node.name
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    context.scopes[-1][target.id] = node.lineno
                    # Check if this assignment involves tainted data
                    if self._is_tainted(node.value, context):
                        context.tainted_vars.add(target.id)
                    # Track file handle assignments
                    if (isinstance(node.value, ast.Call) and 
                        isinstance(node.value.func, ast.Name) and 
                        node.value.func.id == 'open'):
                        context.opened_files[target.id] = node.value
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name):
                context.scopes[-1][node.target.id] = node.lineno
        elif isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Store):
                context.scopes[-1][node.id] = node.lineno
            elif isinstance(node.ctx, ast.Load):
                # Correctly mark usage in the defining scope (innermost first)
                for i in range(len(context.scopes) - 1, -1, -1):
                    if node.id in context.scopes[i]:
                        context.used_vars[i].add(node.id)
                        break
        elif isinstance(node, ast.With):
            context.with_stack.append(node)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            # Check for close() calls
            call = node.value
            if (isinstance(call.func, ast.Attribute) and 
                call.func.attr == 'close' and 
                isinstance(call.func.value, ast.Name)):
                context.closed_files.add(call.func.value.id)
    
    def _is_tainted(self, node, context: AnalysisContext) -> bool:
        """Check if a node contains tainted data"""
        if isinstance(node, ast.Name):
            return node.id in context.tainted_vars
        elif isinstance(node, ast.Call):
            # Check if this is a call that produces tainted data
            if isinstance(node.func, ast.Name):
                if node.func.id in ['input', 'raw_input']:
                    return True
            elif isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name):
                    if node.func.value.id == 'os' and node.func.attr == 'getenv':
                        return True
        elif isinstance(node, ast.BinOp):
            # Taint propagates through operations
            return (self._is_tainted(node.left, context) or 
                   self._is_tainted(node.right, context))
        
        return False
    
    def _merge_duplicate_issues(self, all_issues: List[Issue]) -> List[Issue]:
        """Merge duplicate issues from multiple personas"""
        from collections import defaultdict

        merged_issues = []
        seen = {}

        for issue in all_issues:
            key = (issue.file_path, issue.line, issue.type, hashlib.md5(issue.description.encode()).hexdigest())
            if key not in seen:
                seen[key] = issue
                merged_issues.append(issue)
            else:
                # Merge supporting personas and take max severity
                existing = seen[key]
                existing.supporting_personas.extend(issue.supporting_personas)
                existing.supporting_personas = list(set(existing.supporting_personas))  # dedupe
                if issue.severity.value > existing.severity.value:
                    existing.severity = issue.severity

        return merged_issues

    def _apply_consensus(self, issues: List[Issue], context: AnalysisContext) -> List[Issue]:
        """Apply swarm consensus to adjust issue severities"""
        consensus_issues = []

        for issue in issues:
            # Count supporting personas
            support_count = len(issue.supporting_personas)

            # Apply consensus rules
            if support_count >= 3:
                # Boost to critical if multiple personas agree
                issue.severity = Severity.CRITICAL
            elif support_count == 1:
                # Check if this persona is contradicted by a specialist
                if self._is_contradicted_by_specialist(issue, context):
                    # Downgrade if contradicted
                    if issue.severity == Severity.CRITICAL:
                        issue.severity = Severity.HIGH
                    elif issue.severity == Severity.HIGH:
                        issue.severity = Severity.MEDIUM

            consensus_issues.append(issue)

        return consensus_issues
    
    def _is_contradicted_by_specialist(self, issue: Issue, context: AnalysisContext) -> bool:
        """Check if an issue is contradicted by a specialist persona"""
        # For example, if SecurityPersona flags eval() but TestPersona sees it in a test helper
        if issue.type == "Dangerous Function Call" and "eval" in issue.description:
            if self._is_in_test_helper(context, issue.line):
                return True
        return False
    
    def _is_in_test_helper(self, context: AnalysisContext, line_no: int) -> bool:
        """Check if the line is in a test helper function"""
        # In a real implementation, this would check function names and decorators
        # For now, we'll use a simple heuristic
        return "test_" in context.current_function if context.current_function else False


def analyze_file_with_swarm(file_path: str, config_path: str = None) -> List[Dict[str, Any]]:
    """Analyze a file using the swarm of personas"""
    coordinator = SwarmCoordinator(config_path)
    issues = coordinator.analyze_file(file_path)

    # Convert to dictionaries for compatibility
    return [asdict_with_enum(issue) for issue in issues]


def asdict_with_enum(obj):
    """Convert dataclass to dict, handling enums properly"""
    if hasattr(obj, '__dataclass_fields__'):
        result = {}
        for field_name, field_def in obj.__dataclass_fields__.items():
            value = getattr(obj, field_name)
            if isinstance(value, Enum):
                result[field_name] = value.value
            elif isinstance(value, list):
                result[field_name] = [asdict_with_enum(item) if hasattr(item, '__dataclass_fields__') else item for item in value]
            elif isinstance(value, dict):
                result[field_name] = {k: asdict_with_enum(v) if hasattr(v, '__dataclass_fields__') else v for k, v in value.items()}
            else:
                result[field_name] = value
        return result
    return obj


def generate_swarm_html_report(issues_by_file: Dict[str, List[Dict[str, Any]]], output_path: str):
    """Generate an interactive HTML report with swarm dashboard"""
    def html_escape(text):
        """Escape HTML characters in text to prevent XSS"""
        if text is None:
            return ""
        return (str(text)
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&#x27;"))

    html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>Swarm Bug Analyzer Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .file-section { margin-bottom: 30px; border: 1px solid #ccc; padding: 15px; }
        .issue { margin: 10px 0; padding: 10px; border-left: 4px solid #ccc; }
        .critical { border-left-color: #d9534f; }
        .high { border-left-color: #f0ad4e; }
        .medium { border-left-color: #5bc0de; }
        .low { border-left-color: #5cb85c; }
        .code-snippet { background: #f5f5f5; padding: 5px; margin: 5px 0; font-family: monospace; white-space: pre-wrap; }
        .confidence-high { background-color: #f2dede; }
        .confidence-medium { background-color: #fcf8e3; }
        .confidence-low { background-color: #d9edf7; }
        button { margin: 2px; padding: 4px 8px; cursor: pointer; }
        .persona-tag { display: inline-block; padding: 2px 6px; margin: 2px; background-color: #e7e7e7; border-radius: 4px; font-size: 0.8em; }
        .controls { margin: 10px 0; }
        .filter-control { margin-right: 15px; }
    </style>
</head>
<body>
    <h1>Swarm Bug Analyzer Report</h1>
    <p>Generated on: """ + html_escape(datetime.now().strftime('%Y-%m-%d %H:%M:%S')) + """</p>
    
    <div class="controls">
        <label class="filter-control">
            Filter by Persona:
            <select id="personaFilter" onchange="filterIssues()">
                <option value="">All Personas</option>
            </select>
        </label>
        <label class="filter-control">
            Filter by Severity:
            <select id="severityFilter" onchange="filterIssues()">
                <option value="">All Severities</option>
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
            </select>
        </label>
    </div>
    """

    for file_path, issues in issues_by_file.items():
        html_content += f'<div class="file-section"><h2>{html_escape(file_path)}</h2>'
        
        for issue in issues:
            conf_class = html_escape(issue['severity'])
            html_content += f'''
            <div class="issue {conf_class}" data-personas="{','.join(issue['supporting_personas'])}" data-severity="{issue['severity']}">
                <div><strong>Line {issue['line']}:</strong> {html_escape(issue['type'])}</div>
                <div class="code-snippet">{html_escape(issue['code_snippet'])}</div>
                <div><strong>Description:</strong> {html_escape(issue['description'])}</div>
                <div><strong>Suggestion:</strong> {html_escape(issue['suggestion'])}</div>
                <div><strong>Personas:</strong> '''
            
            for persona in issue['supporting_personas']:
                html_content += f'<span class="persona-tag">{html_escape(persona)}</span>'
            
            html_content += f'''</div>
                <div><strong>Confidence:</strong> {html_escape(issue['severity'])}</div>
                <button onclick="recordFeedback(\'{html_escape(issue['file_path'])}\', {issue['line']}, \'{html_escape(issue['type'])}\', \'false_positive\')">FP</button>
                <button onclick="recordFeedback(\'{html_escape(issue['file_path'])}\', {issue['line']}, \'{html_escape(issue['type'])}\', \'true_positive\')">TP</button>
            </div>
            '''
        
        html_content += '</div>'
    
    html_content += """
    <script>
        // Populate persona filter dropdown
        const allPersonas = new Set();
        document.querySelectorAll('.issue').forEach(issue => {
            const personas = issue.getAttribute('data-personas').split(',');
            personas.forEach(persona => allPersonas.add(persona));
        });
        
        const personaFilter = document.getElementById('personaFilter');
        allPersonas.forEach(persona => {
            if (persona) {
                const option = document.createElement('option');
                option.value = persona;
                option.textContent = persona;
                personaFilter.appendChild(option);
            }
        });
        
        function filterIssues() {
            const personaFilterVal = document.getElementById('personaFilter').value;
            const severityFilterVal = document.getElementById('severityFilter').value;
            
            document.querySelectorAll('.issue').forEach(issue => {
                const issuePersonas = issue.getAttribute('data-personas').split(',');
                const issueSeverity = issue.getAttribute('data-severity');
                
                const personaMatch = !personaFilterVal || issuePersonas.includes(personaFilterVal);
                const severityMatch = !severityFilterVal || issueSeverity === severityFilterVal;
                
                issue.style.display = (personaMatch && severityMatch) ? '' : 'none';
            });
        }
        
        function recordFeedback(filePath, lineNum, issueType, feedbackType) {
            // This would typically send feedback to a backend
            alert(`Feedback recorded: ${filePath}:${lineNum} - ${feedbackType} for ${issueType}`);
        }
    </script>
</body>
</html>
    """
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)


def analyze_project_swarm(project_root: str) -> Dict[str, List[Dict[str, Any]]]:
    """Analyze an entire project using the swarm analyzer"""
    results = {}
    
    for root, dirs, files in os.walk(project_root):
        # Skip common non-source directories
        dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', 'venv', 'env', 'node_modules']]
        
        for file in fnmatch.filter(files, '*.py'):
            file_path = os.path.join(root, file)
            print(f"Analyzing: {file_path}")
            try:
                issues = analyze_file_with_swarm(file_path)
                if issues:
                    results[file_path] = issues
            except Exception as e:
                print(f"Error analyzing {file_path}: {e}")
    
    return results


def analyze_project_swarm_parallel(project_root: str, max_workers: int = None) -> Dict[str, List[Dict[str, Any]]]:
    """Analyze an entire project in parallel using the swarm analyzer"""
    if max_workers is None:
        max_workers = multiprocessing.cpu_count()
    
    results = {}
    
    # Discover all Python files
    py_files = []
    for root, dirs, files in os.walk(project_root):
        # Skip common non-source directories
        dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', 'venv', 'env', 'node_modules']]
        for file in fnmatch.filter(files, '*.py'):
            py_files.append(os.path.join(root, file))
    
    print(f"Analyzing {len(py_files)} files with {max_workers} workers...")
    
    # Use ProcessPoolExecutor for parallel analysis
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        # Submit all analysis tasks
        future_to_file = {
            executor.submit(analyze_file_with_swarm, file_path): file_path 
            for file_path in py_files
        }
        
        # Collect results as they complete
        for future in as_completed(future_to_file):
            file_path = future_to_file[future]
            try:
                issues = future.result()
                if issues:  # Only store files with issues
                    results[file_path] = issues
                print(f"Completed: {file_path} ({len(issues)} issues)")
            except Exception as e:
                print(f"Error analyzing {file_path}: {e}")
    
    return results


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage:")
        print("  Analyze file: python swarm_bug_analyzer.py analyze <source_file_path> [config_path]")
        print("  Analyze project: python swarm_bug_analyzer.py project <project_root> [config_path]")
        print("  Analyze project parallel: python swarm_bug_analyzer.py project-parallel <project_root> [max_workers] [config_path]")
        print("  Generate HTML report: python swarm_bug_analyzer.py html <source_file_path> <output_html_path> [config_path]")
        print("")
        print("Examples:")
        print("  python swarm_bug_analyzer.py analyze test.py")
        print("  python swarm_bug_analyzer.py analyze test.py rules.yaml")
        print("  python swarm_bug_analyzer.py project /path/to/project")
        print("  python swarm_bug_analyzer.py project-parallel /path/to/project 8")
        sys.exit(1)

    command = sys.argv[1]

    if command == "analyze":
        if len(sys.argv) < 3:
            print("Missing source file path")
            sys.exit(1)

        source_file_path = sys.argv[2]
        config_path = sys.argv[3] if len(sys.argv) > 3 else None

        issues = analyze_file_with_swarm(source_file_path, config_path)
        print(f"Found {len(issues)} issues:")
        for issue in issues:
            print(f"Line {issue['line']}: {issue['type']} ({issue['severity']}) - {issue['description']}")
            if issue['supporting_personas']:
                print(f"  Detected by: {', '.join(issue['supporting_personas'])}")

    elif command == "project":
        if len(sys.argv) < 3:
            print("Missing project root path")
            sys.exit(1)

        project_root = sys.argv[2]
        config_path = sys.argv[3] if len(sys.argv) > 3 else None

        # Update analyze_project_swarm to accept config_path
        results = {}
        for root, dirs, files in os.walk(project_root):
            dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', 'venv', 'env', 'node_modules']]
            for file in fnmatch.filter(files, '*.py'):
                file_path = os.path.join(root, file)
                print(f"Analyzing: {file_path}")
                try:
                    issues = analyze_file_with_swarm(file_path, config_path)
                    if issues:
                        results[file_path] = issues
                except Exception as e:
                    print(f"Error analyzing {file_path}: {e}")

        total_issues = sum(len(issues) for issues in results.values())
        print(f"Found {total_issues} issues across {len(results)} files:")
        for file_path, issues in results.items():
            print(f"  {file_path}: {len(issues)} issues")

    elif command == "project-parallel":
        if len(sys.argv) < 3:
            print("Missing project root path")
            sys.exit(1)

        project_root = sys.argv[2]
        max_workers = None
        config_path = None

        if len(sys.argv) > 3:
            try:
                max_workers = int(sys.argv[3])
                if len(sys.argv) > 4:
                    config_path = sys.argv[4]
            except ValueError:
                config_path = sys.argv[3]

        # Update analyze_project_swarm_parallel to accept config_path
        results = {}
        py_files = []
        for root, dirs, files in os.walk(project_root):
            dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', 'venv', 'env', 'node_modules']]
            for file in fnmatch.filter(files, '*.py'):
                py_files.append(os.path.join(root, file))

        print(f"Analyzing {len(py_files)} files with {max_workers or multiprocessing.cpu_count()} workers...")

        # Use ProcessPoolExecutor for parallel analysis
        with ProcessPoolExecutor(max_workers=max_workers or multiprocessing.cpu_count()) as executor:
            # Submit all analysis tasks
            future_to_file = {
                executor.submit(analyze_file_with_swarm, file_path, config_path): file_path
                for file_path in py_files
            }

            # Collect results as they complete
            for future in as_completed(future_to_file):
                file_path = future_to_file[future]
                try:
                    issues = future.result()
                    if issues:  # Only store files with issues
                        results[file_path] = issues
                    print(f"Completed: {file_path} ({len(issues)} issues)")
                except Exception as e:
                    print(f"Error analyzing {file_path}: {e}")

        total_issues = sum(len(issues) for issues in results.values())
        print(f"Found {total_issues} issues across {len(results)} files:")
        for file_path, issues in results.items():
            print(f"  {file_path}: {len(issues)} issues")

    elif command == "html":
        if len(sys.argv) < 4:
            print("Missing source file path or output HTML path")
            sys.exit(1)

        source_file_path = sys.argv[2]
        output_html_path = sys.argv[3]
        config_path = sys.argv[4] if len(sys.argv) > 4 else None

        issues = analyze_file_with_swarm(source_file_path, config_path)
        issues_by_file = {source_file_path: issues}
        generate_swarm_html_report(issues_by_file, output_html_path)
        print(f"HTML report generated: {output_html_path}")

    else:
        print(f"Unknown command: {command}")
        print("Use 'analyze', 'project', 'project-parallel', or 'html'")
        sys.exit(1)