#!/usr/bin/env python3
"""
Tests for Issue Deduplicator
"""

import pytest
from issue_deduplicator import IssueDeduplicator, deduplicate_issues


class TestIssueDeduplicator:
    """Test issue deduplication."""
    
    @pytest.fixture
    def deduplicator(self):
        """Create deduplicator instance."""
        return IssueDeduplicator()
    
    @pytest.fixture
    def duplicate_issues(self):
        """Create list with duplicate issues."""
        return [
            {"line": 10, "type": "long_method", "description": "Method too long"},
            {"line": 10, "type": "long_method", "description": "Method too long"},  # Duplicate
            {"line": 20, "type": "missing_doc", "description": "Missing docstring"},
        ]
    
    def test_deduplication(self, deduplicator, duplicate_issues):
        """Test basic deduplication."""
        unique = deduplicator.deduplicate(duplicate_issues)
        assert len(unique) == 2  # One duplicate removed
    
    def test_no_duplicates(self, deduplicator):
        """Test with no duplicates."""
        issues = [
            {"line": 10, "type": "long_method", "description": "Method too long"},
            {"line": 20, "type": "missing_doc", "description": "Missing docstring"},
        ]
        unique = deduplicator.deduplicate(issues)
        assert len(unique) == 2
    
    def test_convenience_function(self, duplicate_issues):
        """Test convenience function."""
        unique = deduplicate_issues(duplicate_issues)
        assert len(unique) == 2


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
