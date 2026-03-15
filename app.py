from __future__ import annotations

import ipaddress
import json
import socket
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import Flask, render_template, request

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"
SCREENSHOTS_DIR = RESULTS_DIR / "screenshots"
VISUAL_DIR = RESULTS_DIR / "visual"
WORDLISTS_DIR = BASE_DIR / "wordlists"

for path in [RESULTS_DIR, SCREENSHOTS_DIR, VISUAL_DIR, WORDLISTS_DIR]:
    path.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)


def is_safe_target(target: str) -> tuple[bool, str]:
    target = target.strip().lower()

    if target in {"localhost", "127.0.0.1", "::1"}:
        return True, "localhost allowed"

    try:
        ip = ipaddress.ip_address(target)
        if ip.is_private or ip.is_loopback:
            return True, "private or loopback IP allowed"
        return False, "Only localhost, private IPs, or local hostnames are allowed in this classroom-safe version."
    except ValueError:
        pass

    if target.endswith(".local") or target.endswith(".lan"):
        return True, "local hostname allowed"

    return False, "Only localhost, private IPs, or local hostnames (.local/.lan) are allowed."


def resolve_target(target: str) -> dict[str, Any]:
    data: dict[str, Any] = {"target": target}
    try:
        ip = socket.gethostbyname(target)
        data["resolved_ip"] = ip
    except OSError as exc:
        data["resolved_ip_error"] = str(exc)
    return data


def dns_summary(target: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "hostname": target,
        "canonical_name": None,
        "aliases": [],
        "ip_addresses": [],
        "notes": [],
    }

    try:
        cname, aliases, addresses = socket.gethostbyname_ex(target)
        result["canonical_name"] = cname
        result["aliases"] = aliases
        result["ip_addresses"] = addresses
    except OSError as exc:
        result["notes"].append(f"DNS lookup unavailable: {exc}")

    return result


def passive_os_guess(target: str) -> dict[str, Any]:
    return {
        "guess": "Not performed in the classroom-safe version.",
        "notes": [
            "Real OS fingerprinting is intentionally disabled here.",
            "You can describe TTL-based fingerprinting conceptually in your assignment."
        ],
    }


def local_port_observation(target: str) -> dict[str, Any]:
    observed_ports = [22, 53, 80, 135, 139, 443, 445, 5000, 8000, 8080]
    findings = []

    for port in observed_ports:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.4)
        try:
            result = sock.connect_ex((target, port))
            findings.append(
                {
                    "port": port,
                    "status": "open_or_responding" if result == 0 else "not_observed",
                }
            )
        except OSError as exc:
            findings.append({"port": port, "status": "error", "error": str(exc)})
        finally:
            sock.close()

    open_count = sum(1 for item in findings if item["status"] == "open_or_responding")

    return {
        "mode": "limited local observation",
        "open_count": open_count,
        "notes": [
            "This is intentionally limited to a fixed small port list.",
            "No broad or aggressive scanning is performed."
        ],
        "findings": findings,
    }


def http_headers_check(target: str) -> dict[str, Any]:
    import requests
    import urllib3

    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    candidates = [
        f"http://{target}:80",
        f"https://{target}:443",
        f"http://{target}:5000",
        f"http://{target}:8000",
        f"http://{target}:8080",
    ]

    results = []
    for url in candidates:
        try:
            response = requests.get(url, timeout=1.5, verify=False)
            results.append(
                {
                    "url": url,
                    "status_code": response.status_code,
                    "server": response.headers.get("Server"),
                    "content_type": response.headers.get("Content-Type"),
                    "content_length": response.headers.get("Content-Length"),
                }
            )
        except Exception:
            continue

    if not results:
        return {
            "notes": ["No local HTTP service responded on the small checked set."],
            "results": [],
        }

    return {"results": results, "notes": ["Only local/basic header checks were performed."]}


def safe_directory_wordlist_preview() -> list[str]:
    wordlist_file = WORDLISTS_DIR / "common_dirs.txt"
    if not wordlist_file.exists():
        wordlist_file.write_text("admin\nlogin\napi\nhealth\nstatus\n", encoding="utf-8")
    return wordlist_file.read_text(encoding="utf-8").splitlines()


def build_visual_graph(target: str, resolved_ip: str | None, dns_info: dict[str, Any], ports: dict[str, Any], headers: dict[str, Any]) -> dict[str, Any]:
    nodes = []
    edges = []

    nodes.append({"id": target, "label": target, "type": "target"})

    if resolved_ip:
        nodes.append({"id": resolved_ip, "label": resolved_ip, "type": "ip"})
        edges.append({"source": target, "target": resolved_ip, "label": "resolves_to"})

    for alias in dns_info.get("aliases", []):
        alias_id = f"alias:{alias}"
        nodes.append({"id": alias_id, "label": alias, "type": "alias"})
        edges.append({"source": target, "target": alias_id, "label": "alias"})

    for item in ports.get("findings", []):
        port_id = f"port:{item['port']}"
        status = item.get("status", "unknown")
        nodes.append({"id": port_id, "label": f"Port {item['port']}", "type": "port_open" if status == "open_or_responding" else "port"})
        edges.append({"source": resolved_ip or target, "target": port_id, "label": status})

    for result in headers.get("results", []):
        url = result["url"]
        url_id = f"url:{url}"
        nodes.append({"id": url_id, "label": url, "type": "service"})
        edges.append({"source": resolved_ip or target, "target": url_id, "label": "http"})

    return {"nodes": nodes, "edges": edges}


def save_report(target: str, report: dict[str, Any]) -> str:
    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    safe_target = target.replace("/", "_").replace(":", "_")
    filename = f"{safe_target}_{stamp}.json"
    path = RESULTS_DIR / filename
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return filename


def list_saved_reports(limit: int = 10) -> list[dict[str, Any]]:
    files = sorted(RESULTS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    output = []
    for file in files[:limit]:
        output.append(
            {
                "name": file.name,
                "modified": datetime.fromtimestamp(file.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "size_kb": round(file.stat().st_size / 1024, 2),
            }
        )
    return output


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template(
            "index.html",
            results=None,
            error=None,
            report_filename=None,
            saved_reports=list_saved_reports(),
        )

    target = request.form.get("target", "").strip()
    if not target:
        return render_template(
            "index.html",
            results=None,
            error="Please enter a target.",
            report_filename=None,
            saved_reports=list_saved_reports(),
        )

    allowed, reason = is_safe_target(target)
    if not allowed:
        return render_template(
            "index.html",
            results=None,
            error=reason,
            report_filename=None,
            saved_reports=list_saved_reports(),
        )

    resolved = resolve_target(target)
    dns_info = dns_summary(target)
    os_guess = passive_os_guess(target)
    ports = local_port_observation(target)
    headers = http_headers_check(target)
    wordlist_preview = safe_directory_wordlist_preview()
    graph = build_visual_graph(
        target,
        resolved.get("resolved_ip"),
        dns_info,
        ports,
        headers,
    )

    report = {
        "meta": {
            "target": target,
            "timestamp_utc": datetime.utcnow().isoformat() + "Z",
            "mode": "classroom-safe local recon dashboard",
        },
        "warnings": [
            "Only localhost, private IPs, and local hostnames are allowed.",
            "High-risk features are intentionally replaced with safe placeholders.",
        ],
        "summary": {
            "resolved_ip": resolved.get("resolved_ip"),
            "dns_alias_count": len(dns_info.get("aliases", [])),
            "http_service_count": len(headers.get("results", [])),
            "observed_open_ports": ports.get("open_count", 0),
        },
        "target_resolution": resolved,
        "dns_summary": dns_info,
        "passive_os_guess": os_guess,
        "local_port_observation": ports,
        "http_headers_check": headers,
        "directory_wordlist_preview": wordlist_preview,
        "placeholders": {
            "subdomain_enumeration": "Conceptual placeholder only.",
            "whois": "Disabled in this classroom-safe version.",
            "zone_transfer_check": "Disabled in this classroom-safe version.",
            "internet_device_search": "Disabled in this classroom-safe version.",
            "leaked_data_analysis": "Disabled in this classroom-safe version.",
            "directory_bruteforce": "Disabled in this classroom-safe version.",
            "evidence_collection": "Add screenshots manually for your class demo if needed.",
        },
        "visual_graph": graph,
    }

    report_filename = save_report(target, report)

    return render_template(
        "index.html",
        results=report,
        error=None,
        report_filename=report_filename,
        saved_reports=list_saved_reports(),
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)