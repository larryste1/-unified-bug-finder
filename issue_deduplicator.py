#!/usr/bin/env python3
"""
Issue Deduplication Module
Removes duplicate issues across different analysis tools
"""

import hashlib
from typing import Dict, List, Any


class IssueDeduplicator:
    """Deduplicates issues from multiple analysis tools."""
    
    def __init__(self):
        self.seen_hashes = set()
    
    def _create_hash(self, issue: Dict[str, Any]) -> str:
        """Create hash for issue deduplication."""
        # Use line, type, and description for hashing
        key_parts = [
            str(issue.get('line', '')),
            str(issue.get('type', '')),
            str(issue.get('description', ''))[:50],  # First 50 chars
            str(issue.get('name', '')),  # For method/class names
        ]
        key = '|'.join(key_parts)
        return hashlib.md5(key.encode()).hexdigest()
    
    def deduplicate(self, issues: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Remove duplicate issues.
        
        Returns:
            List of unique issues
        """
        unique_issues = []
        self.seen_hashes = set()
        
        for issue in issues:
            issue_hash = self._create_hash(issue)
            
            if issue_hash not in self.seen_hashes:
                self.seen_hashes.add(issue_hash)
                unique_issues.append(issue)
        
        return unique_issues
    
    def merge_results(self, *results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Merge and deduplicate results from multiple tools.
        
        Returns:
            Merged list of unique issues
        """
        all_issues = []
        for result in results:
            if isinstance(result, list):
                all_issues.extend(result)
            elif isinstance(result, dict):
                # Handle dict results (e.g., from gauntlet)
                if 'issues' in result:
                    all_issues.extend(result['issues'])
        
        return self.deduplicate(all_issues)


def deduplicate_issues(issues: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Convenience function to deduplicate issues."""
    dedup = IssueDeduplicator()
    return dedup.deduplicate(issues)


def merge_and_deduplicate(*results) -> List[Dict[str, Any]]:
    """Convenience function to merge and deduplicate multiple results."""
    dedup = IssueDeduplicator()
    return dedup.merge_results(*results)
