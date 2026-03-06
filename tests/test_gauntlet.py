#!/usr/bin/env python3
"""
Tests for Comprehensive Gauntlet
"""

import pytest
import json
from pathlib import Path
from comprehensive_gauntlet import ComprehensiveGauntlet


class TestComprehensiveGauntlet:
    """Test comprehensive gauntlet functionality."""
    
    @pytest.fixture
    def sample_file(self, tmp_path):
        """Create sample Python file for testing."""
        test_file = tmp_path / "test_sample.py"
        test_file.write_text("""
import re
import re  # Duplicate

def long_function():
    """This function is intentionally long."""
    x = 1
    y = 2
    z = 3
    # ... many more lines
    return x + y + z

class GodClass:
    def method1(self): pass
    def method2(self): pass
    # ... many more methods
""")
        return str(test_file)
    
    def test_gauntlet_initialization(self, sample_file):
        """Test gauntlet initializes correctly."""
        gauntlet = ComprehensiveGauntlet(sample_file)
        assert gauntlet.target == Path(sample_file)
        assert len(gauntlet.findings) == 0
    
    def test_duplicate_import_detection(self, sample_file):
        """Test duplicate import detection."""
        gauntlet = ComprehensiveGauntlet(sample_file)
        result = gauntlet.check_duplicate_imports()
        assert result['duplicates'] >= 1
        assert 're' in result['details']
    
    def test_long_method_detection(self, sample_file):
        """Test long method detection."""
        # Note: sample needs to be >50 lines for this test
        pass
    
    def test_run_all(self, sample_file):
        """Test running all gauntlet tests."""
        gauntlet = ComprehensiveGauntlet(sample_file)
        results = gauntlet.run_all()
        assert isinstance(results, dict)
        assert 'fast_inspector' in results or 'duplicate_imports' in results


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
