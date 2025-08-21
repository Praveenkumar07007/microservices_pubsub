#!/bin/bash

echo "Running flake8 linter..."

flake8 app tests

if [ $? -eq 0 ]; then
    echo "Linting passed ✅"
else
    echo "Linting issues found ❌"
    exit 1
fi
