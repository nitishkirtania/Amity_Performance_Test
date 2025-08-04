import os
import json
import subprocess
from datetime import datetime
import webbrowser

# === CONFIG ===
URL = "https://amityonline.com"
RETRIES = 5
REPORTS_DIR = "../Report/JSON_Report"
HTML_REPORT = "../Report/HTML_Report/consolidated_desktop_mobile_report.html"

# Lighthouse args for desktop/mobile
DEVICES = {
    "desktop": ["--preset=desktop"],
    "mobile": [
        "--form-factor=mobile",
        "--screenEmulation.mobile=true",
        "--screenEmulation.width=375",
        "--screenEmulation.height=667",
        "--screenEmulation.deviceScaleFactor=2",
        "--throttling-method=simulate",
        "--emulated-user-agent=Mozilla/5.0 (iPhone; CPU iPhone OS 13_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.1.2 Mobile/15E148 Safari/604.1"
    ]
}

os.makedirs(REPORTS_DIR, exist_ok=True)

def run_lighthouse(report_index, device_type):
    output_file = os.path.join(REPORTS_DIR, f"{device_type}_report_{report_index}.json")
    cmd = [
        "lighthouse",
        URL,
        "--output=json",
        f"--output-path={output_file}",
        "--chrome-flags=--headless"
    ] + DEVICES[device_type]
    print(f"▶️ Running Lighthouse ({device_type}) audit {report_index + 1}...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0 or not os.path.exists(output_file):
        print(f"❌ Failed to run Lighthouse for {device_type} on attempt {report_index + 1}")
        print(result.stderr)
        return None
    return output_file

def extract_scores(json_file):
    with open(json_file, "r") as f:
        data = json.load(f)
    categories = data.get("categories", {})
    return {
        "performance": round(categories["performance"]["score"] * 100, 1),
        "accessibility": round(categories["accessibility"]["score"] * 100, 1),
        "best-practices": round(categories["best-practices"]["score"] * 100, 1),
        "seo": round(categories["seo"]["score"] * 100, 1),
        "pwa": round(categories.get("pwa", {}).get("score", 0) * 100, 1)
    }

def classify(score):
    if score >= 90:
        return "🟢 Good"
    elif score >= 50:
        return "🟠 Needs Improvement"
    else:
        return "🔴 Poor"

def generate_html_report(desktop_scores, mobile_scores):
    metrics = ["performance", "accessibility", "best-practices", "seo", "pwa"]
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Lighthouse Summary</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                padding: 20px;
            }}
            h2, h3 {{
                text-align: center;
            }}
            table {{
                width: 90%;
                margin: 20px auto;
                border-collapse: collapse;
            }}
            th, td {{
                border: 1px solid #ccc;
                padding: 10px;
                text-align: center;
            }}
            th {{
                background-color: #f5f5f5;
            }}
            .good {{ color: green; }}
            .medium {{ color: orange; }}
            .bad {{ color: red; }}
        </style>
    </head>
    <body>
        <h2>📊 Lighthouse Comparison Summary</h2>
        <p style="text-align:center;"><strong>URL:</strong> {URL}<br><strong>Generated:</strong> {timestamp}</p>
        <table>
            <tr>
                <th>Metric</th>
                <th>Desktop Avg (%)</th>
                <th>Desktop Status</th>
                <th>Mobile Avg (%)</th>
                <th>Mobile Status</th>
            </tr>
    """

    for metric in metrics:
        d_vals = [run[metric] for run in desktop_scores if metric in run]
        m_vals = [run[metric] for run in mobile_scores if metric in run]
        d_avg = round(sum(d_vals) / len(d_vals), 1) if d_vals else 0
        m_avg = round(sum(m_vals) / len(m_vals), 1) if m_vals else 0

        d_label = classify(d_avg)
        m_label = classify(m_avg)

        d_class = "good" if d_avg >= 90 else "medium" if d_avg >= 50 else "bad"
        m_class = "good" if m_avg >= 90 else "medium" if m_avg >= 50 else "bad"

        html += f"""
            <tr>
                <td>{metric.title()}</td>
                <td>{d_avg}</td>
                <td class="{d_class}">{d_label}</td>
                <td>{m_avg}</td>
                <td class="{m_class}">{m_label}</td>
            </tr>
        """

    html += "</table></body></html>"

    with open(HTML_REPORT, "w") as f:
        f.write(html)

    print(f"✅ HTML report generated: {HTML_REPORT}")
    webbrowser.open(HTML_REPORT)

def main():
    desktop_scores = []
    mobile_scores = []

    for i in range(RETRIES):
        desktop_file = run_lighthouse(i, "desktop")
        mobile_file = run_lighthouse(i, "mobile")

        if desktop_file:
            desktop_scores.append(extract_scores(desktop_file))
        else:
            print(f"⚠️ Skipping desktop run {i + 1}")

        if mobile_file:
            mobile_scores.append(extract_scores(mobile_file))
        else:
            print(f"⚠️ Skipping mobile run {i + 1}")

    if desktop_scores or mobile_scores:
        generate_html_report(desktop_scores, mobile_scores)
    else:
        print("❌ No reports generated. Exiting.")

if __name__ == "__main__":
    main()
