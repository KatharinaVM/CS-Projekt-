# The following code was developed with the assistance of OpenAI's ChatGPT.
#!/bin/bash

# Navigate to the project folder
cd "$(dirname "$0")" || exit 1

echo "===================================="
echo " Swiss Hiking Matcher - Starting"
echo "===================================="

# Check whether the virtual environment exists
if [ ! -x ".venv/bin/python" ]; then
    echo "The application has not been installed yet."
    echo "Please run install_mac.command first."
    read -r -p "Press Enter to close..."
    exit 1
fi

# Start the Streamlit application
.venv/bin/python -m streamlit run app.py

read -r -p "Press Enter to close..."