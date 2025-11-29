# Setup Instructions

This guide will help you install and run the GST Invoice Billing App on your system.

## Prerequisites

- Python 3.7 or higher
- Git (to clone the repository)
- pip (Python package manager, usually comes with Python)

## Installation Steps

### 1. Clone the Repository
Download the app from GitHub using:
```bash
git clone <repository-url>
cd gst-invoice-billing-app_new
```
This downloads all the app files to your local machine and navigates into the project directory.

### 2. Create a Virtual Environment
```bash
python -m venv venv
```
**What it does:** Creates an isolated Python environment for this project. This keeps your project dependencies separate from your system Python, preventing conflicts with other projects.

### 3. Activate the Virtual Environment

**On Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

**On Windows (Command Prompt):**
```cmd
venv\Scripts\activate.bat
```

**On macOS/Linux:**
```bash
source venv/bin/activate
```

**What it does:** Activates the virtual environment. When active, your terminal prompt will show `(venv)` at the beginning. All subsequent pip installs will use this environment.

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```
**What it does:** Reads the `requirements.txt` file and installs all required Python packages (Flask, Jinja2, Werkzeug, etc.) into your virtual environment.

### 5. Run the Flask App
```bash
python app.py
```
**What it does:** Starts the Flask development server. The app will be accessible at `http://127.0.0.1:5000/` in your web browser.

## Troubleshooting

### Virtual Environment Not Activating
If the activate script doesn't work, try:
- Ensure you have sufficient permissions to execute the script
- On Windows, you may need to run PowerShell as Administrator
- Try using the Command Prompt instead of PowerShell

### Module Not Found Errors
If you get import errors after running the app:
1. Verify the virtual environment is activated (you should see `(venv)` in your prompt)
2. Reinstall dependencies: `pip install -r requirements.txt`
3. Check that you're in the correct project directory

### Port Already in Use
If you get an error that port 5000 is already in use:
1. Kill the existing process using port 5000
2. Or modify `app.py` to use a different port: `app.run(port=5001)`

## Deactivating the Virtual Environment
When you're done, deactivate the virtual environment:
```bash
deactivate
```

## Next Steps
- Open the app in your browser at `http://127.0.0.1:5000/`
- Configure your company details on the Company page
- Start creating invoices (purchase or sale)
- Manage your inventory and track profits
