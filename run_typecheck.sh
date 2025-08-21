#!/bin/bash

echo "Running mypy type checks..."

mypy order_service user_service shared_utils

if [ $? -eq 0 ]; then
    echo "Type checking passed ✅"
else
    echo "Type checking issues found ❌"
    exit 1
fi
