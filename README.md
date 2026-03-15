# Recon Sentinel

Recon Sentinel is a local reconnaissance dashboard built with Python and Flask.  
It provides a visual interface for analyzing hosts in a safe classroom environment.

This project demonstrates how reconnaissance tools collect and visualize network
information using a web interface.

---

## Features

- Web-based reconnaissance dashboard
- Target resolution (hostname → IP)
- Basic service observation (common port checks)
- Network graph visualization
- JSON report generation
- Cybersecurity-style UI
- Safe scanning limited to localhost and private networks

---

## Technologies Used

- Python
- Flask
- HTML/CSS
- JavaScript
- SVG network visualization

---

## Project Structure
recon_app/
│
├── app.py
├── requirements.txt
├── README.md
├── prd.md
│
├── templates/
│ ├── base.html
│ └── index.html
│
├── static/
│ ├── style.css
│ └── app.js
│
├── wordlists/
│ └── common_dirs.txt
│
└── results/
├── screenshots/
└── visual/


---

## Installation

1. Clone the repository
git clone *put site link here*

2. Navigate to the project folder
cd recon_app

3. Create a virtual environment
python -m venv venv

4. Activate the environment

Windows:
venv\Scripts\activate

5. Install dependencies
pip install -r requirements.txt

---

## Running the Application

Start the Flask server:
python app.py

Open your browser and go to:
http://127.0.0.1:5000

---

## Example Use

Enter a local target such as:
localhost

The dashboard will display:

- Target resolution
- Observed open ports
- Network relationship graph
- Saved JSON report

---

## Security Notice

This tool is designed **for classroom demonstration purposes only**.

It intentionally restricts scanning to:

- localhost
- private IP addresses
- local hostnames

Do not use this tool for unauthorized network scanning.

---

## Future Improvements

Possible future enhancements include:

- Subdomain discovery modules
- Service fingerprinting
- Expanded network graph visualization
- OSINT integrations
- Exportable reports (PDF / HTML)

---

## Author
Alanna Gutierrez
IST 4620 Reconaissance App
Recon Sentinel