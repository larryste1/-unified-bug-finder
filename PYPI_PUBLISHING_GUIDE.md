# PyPI Publishing Guide

**Package:** unified-bug-finder  
**Version:** 1.0.0  
**Status:** ✅ **Build Successful, Ready to Publish**

---

## 📦 Build Status

```
✅ Successfully built unified_bug_finder-1.0.0.tar.gz
✅ Successfully built unified_bug_finder-1.0.0-py3-none-any.whl
```

**Location:** `dist/` directory

---

## 🚀 Publishing Steps

### Step 1: Create PyPI Account

1. Go to https://pypi.org/account/register/
2. Create account
3. Verify email

### Step 2: Configure Twine

```bash
# Create .pypirc in your home directory
cat > ~/.pypirc << EOF
[distutils]
index-servers =
    pypi
    testpypi

[pypi]
username = __token__
password = pypi-YOUR_PYPI_API_TOKEN

[testpypi]
repository = https://test.pypi.org/legacy/
username = __token__
password = pypi-YOUR_TESTPYPI_API_TOKEN
EOF
```

**Get API Token:**
- PyPI: https://pypi.org/manage/account/token/
- TestPyPI: https://test.pypi.org/manage/account/token/

### Step 3: Test with TestPyPI (Recommended)

```bash
cd /Users/larryst/gemini/unified_bug_finder

# Publish to TestPyPI first
./publish_to_pypi.sh --test

# Or manually:
twine upload --repository testpypi dist/*
```

**Test Installation:**
```bash
pip install --index-url https://test.pypi.org/simple/ unified-bug-finder

# Test it works
bug-finder --version
```

### Step 4: Publish to PyPI

```bash
# When ready for production
./publish_to_pypi.sh

# Or manually:
twine upload dist/*
```

---

## 📊 Package Info

**PyPI URL (after publish):**
- Production: https://pypi.org/project/unified-bug-finder/
- Test: https://test.pypi.org/project/unified-bug-finder/

**Install Commands:**
```bash
# Production
pip install unified-bug-finder

# Test
pip install --index-url https://test.pypi.org/simple/ unified-bug-finder

# With extras
pip install unified-bug-finder[dev]
pip install unified-bug-finder[ai]
pip install unified-bug-finder[all]
```

**CLI Commands (after install):**
```bash
bug-finder your_code.py
unified-bug-finder your_code.py
ubf your_code.py  # Short alias
```

---

## 📁 Package Contents

```
unified_bug_finder-1.0.0/
├── unified_bug_finder/
│   ├── __init__.py
│   ├── run_workflow.py              # Main CLI
│   ├── comprehensive_gauntlet.py    # Stage 1
│   ├── deterministic_analyzer.py    # Stage 3 (default)
│   ├── ai_enhancer.py               # Stage 3 (optional)
│   ├── ai_response_validator.py     # Validation
│   ├── ai_response_schema.json      # Schema
│   ├── issue_deduplicator.py        # Deduplication
│   └── subprocess_wrapper.py        # Error handling
├── tests/
│   ├── test_gauntlet.py
│   ├── test_validator.py
│   └── test_deduplicator.py
├── pyproject.toml
├── README.md
├── LICENSE
└── requirements.txt
```

---

## 🔧 Update Version

To release a new version:

1. **Update version in `pyproject.toml`:**
```toml
[project]
version = "1.0.1"  # Increment version
```

2. **Update `__init__.py`:**
```python
__version__ = "1.0.1"
```

3. **Clean and rebuild:**
```bash
rm -rf dist/ build/ *.egg-info
python3 -m build
```

4. **Publish:**
```bash
./publish_to_pypi.sh
```

---

## ✅ Pre-Publish Checklist

- [ ] All tests pass (`pytest tests/ -v`)
- [ ] Build succeeds (`python3 -m build`)
- [ ] README.md is complete
- [ ] LICENSE file exists
- [ ] Version number updated
- [ ] Tested on TestPyPI
- [ ] GitHub repo created
- [ ] Changelog updated

---

## 🎯 Next Steps

1. **Test on TestPyPI:**
   ```bash
   ./publish_to_pypi.sh --test
   pip install --index-url https://test.pypi.org/simple/ unified-bug-finder
   bug-finder --help  # Test it works
   ```

2. **Create GitHub Repo:**
   ```bash
   cd /Users/larryst/gemini/unified_bug_finder
   git remote add origin https://github.com/YOUR_USERNAME/unified-bug-finder.git
   git push -u origin main
   ```

3. **Publish to PyPI:**
   ```bash
   ./publish_to_pypi.sh
   ```

4. **Announce:**
   - Share on Twitter/LinkedIn
   - Post to r/Python
   - Add to Python Discord
   - Update documentation

---

## 📞 Support

**Issues:** https://github.com/YOUR_USERNAME/unified-bug-finder/issues  
**PyPI:** https://pypi.org/project/unified-bug-finder/  
**Documentation:** https://github.com/YOUR_USERNAME/unified-bug-finder#readme

---

**Status:** ✅ **Ready to Publish!**  
**Next:** Test on TestPyPI, then publish to PyPI
