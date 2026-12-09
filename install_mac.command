# The following code was developed with the assistance of OpenAI's ChatGPT.
#!/bin/bash

# Navigate to the project folder
cd "$(dirname "$0")" || exit 1

echo "===================================="
echo " Swiss Hiking Matcher - Installation"
echo "===================================="

# Find a compatible Python installation
PYTHON=""

for candidate in python3.14 python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
        if "$candidate" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 14) else 1)'; then
            PYTHON="$candidate"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    echo "Python 3.14 is required."
    echo "Please install it from https://www.python.org/downloads/"
    read -r -p "Press Enter to close..."
    exit 1
fi

# Create a virtual environment
echo "Creating virtual environment..."

if ! "$PYTHON" -m venv .venv; then
    echo "Could not create virtual environment."
    read -r -p "Press Enter to close..."
    exit 1
fi

# Install required packages
echo "Installing required packages..."

if ! .venv/bin/python -m pip install -r requirements.txt; then
    echo "Installation failed."
    read -r -p "Press Enter to close..."
    exit 1
fi

echo ""
echo "Installation completed successfully!"
echo "You can now start Swiss Hiking Matcher."

read -r -p "Press Enter to close..."

