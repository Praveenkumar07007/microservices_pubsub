#!/bin/bash

# Display help information
show_help() {
    echo "Usage: ./run_tests.sh [options]"
    echo "Options:"
    echo "  -s, --service SERVICE    Run tests only for the specified service (order_service, user_service)"
    echo "  -v, --verbose            Run tests with verbose output"
    echo "  -k, --keyword KEYWORD    Only run tests that match the given keyword expression"
    echo "  -h, --help               Display this help message"
}

# Initialize variables
VERBOSE=""
SERVICE=""
KEYWORD=""

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    key="$1"
    case $key in
        -s|--service)
            SERVICE="$2"
            shift 2
            ;;
        -v|--verbose)
            VERBOSE="-v"
            shift
            ;;
        -k|--keyword)
            KEYWORD="-k $2"
            shift 2
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

# Ensure test dependencies are installed
echo "Installing test dependencies..."
pip install -r test-requirements.txt

# Add the current directory to PYTHONPATH
export PYTHONPATH=$PYTHONPATH:$(pwd)

# Run tests based on the provided options
echo "Running tests..."
if [ -n "$SERVICE" ]; then
    if [ "$SERVICE" = "order_service" ]; then
        python -m pytest tests/order_service $VERBOSE $KEYWORD
    elif [ "$SERVICE" = "user_service" ]; then
        python -m pytest tests/user_service $VERBOSE $KEYWORD
    else
        echo "Invalid service name. Use 'order_service' or 'user_service'."
        exit 1
    fi
else
    # Run all tests
    python -m pytest $VERBOSE $KEYWORD
fi

# Exit with the pytest exit code
exit $?
