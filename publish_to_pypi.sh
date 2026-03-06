#!/bin/bash
# Publish unified-bug-finder to PyPI
# Usage: ./publish_to_pypi.sh [--test]

set -e

echo "============================================================"
echo "🚀 Publishing unified-bug-finder to PyPI"
echo "============================================================"

# Check if twine is installed
if ! command -v twine &> /dev/null; then
    echo "⚠️  twine not found, installing..."
    pip install twine build
fi

# Clean previous builds
echo "🧹 Cleaning previous builds..."
rm -rf dist/ build/ *.egg-info

# Build package
echo "📦 Building package..."
python3 -m build

# Check if --test flag was passed
if [ "$1" == "--test" ]; then
    echo "🧪 Publishing to TestPyPI..."
    twine upload --repository testpypi dist/*
    echo "✅ Published to TestPyPI!"
    echo "📊 TestPyPI URL: https://test.pypi.org/project/unified-bug-finder/"
else
    echo "🚀 Publishing to PyPI..."
    twine upload dist/*
    echo "✅ Published to PyPI!"
    echo "📊 PyPI URL: https://pypi.org/project/unified-bug-finder/"
fi

echo ""
echo "============================================================"
echo "✨ Publish Complete!"
echo "============================================================"
echo ""
echo "To install:"
if [ "$1" == "--test" ]; then
    echo "  pip install --index-url https://test.pypi.org/simple/ unified-bug-finder"
else
    echo "  pip install unified-bug-finder"
fi
echo ""
