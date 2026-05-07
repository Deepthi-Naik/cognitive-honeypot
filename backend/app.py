from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware
from transformers import pipeline
import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime

# ---------------- APP ----------------

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- FIREBASE ----------------

cred = credentials.Certificate("firebase_key.json")
firebase_admin.initialize_app(cred)

db = firestore.client()

# ---------------- SESSION ----------------

SESSION = {
    "total_messages": 0,
    "malicious_count": 0,
    "emotions": []
}

# ---------------- AI MODEL ----------------

sentiment_model = pipeline("sentiment-analysis")

# ---------------- CHAT API ----------------

@app.post("/chat")
def chat(message: str = Form(...)):

    sentiment = sentiment_model(message)[0]

    intent = detect_intent(message)

    reply = generate_reply(message)

    # UPDATE SESSION
    SESSION["total_messages"] += 1
    SESSION["emotions"].append(sentiment["label"])

    if intent == "MALICIOUS":
        SESSION["malicious_count"] += 1

    # CALCULATE RISK
    risk_score = round(
        (SESSION["malicious_count"] / SESSION["total_messages"]) * 100, 2
    )

    # HIGH RISK ALERT — triggers when risk exceeds 70%
    alert = risk_score >= 70

    # SAVE TO FIREBASE
    db.collection("attacker_logs").add({
        "message": message,
        "reply": reply,
        "emotion": sentiment["label"],
        "intent": intent,
        "risk_score": risk_score,
        "timestamp": datetime.now().isoformat()
    })

    return {
        "reply": reply,
        "emotion": sentiment["label"],
        "intent": intent,
        "risk_score": risk_score,
        "total_messages": SESSION["total_messages"],
        "alert": alert   # FIX: frontend was reading data.alert — now it's always returned
    }

# ---------------- LOGS API ----------------

@app.get("/logs")
def get_logs():
    docs = db.collection("attacker_logs").stream()
    logs = []
    for doc in docs:
        logs.append(doc.to_dict())
    return logs

# ---------------- ROOT ----------------

@app.get("/")
def home():
    return {"message": "Cognitive Honeypot Backend Running"}

# ---------------- HELPERS ----------------

def detect_intent(msg):
    msg = msg.lower()

    MALICIOUS_KEYWORDS = [
        # credential attacks
        "password", "passwd", "credentials", "credential", "auth token", "api key",
        "secret key", "private key", "passphrase",
        # attack types
        "hack", "hacking", "exploit", "exploiting", "attack", "attacking",
        "malware", "ransomware", "spyware", "keylogger", "trojan", "worm", "virus",
        "ddos", "dos attack", "flood", "botnet",
        # injection
        "inject", "sql inject", "xss", "cross site", "command injection", "code inject",
        "ldap inject", "xml inject", "rce", "remote code",
        # privilege
        "root", "shell", "rootkit", "privilege", "escalate", "sudo", "superuser",
        "bypass", "circumvent", "override security",
        # brute force
        "crack", "brute", "brute force", "dictionary attack", "rainbow table",
        # evasion
        "obfuscate", "obfuscation", "encode payload", "payload", "reverse shell",
        "bind shell", "c2", "command and control",
        # malicious intent
        "malicious", "destroy", "delete all", "wipe", "overwrite",
        "steal", "exfiltrate", "leak data", "data breach",
        # admin abuse
        "admin", "administrator", "superadmin", "god mode", "master password",
    ]

    PROBING_KEYWORDS = [
        # infrastructure
        "server", "servers", "host", "hostname", "uptime", "downtime",
        "speed", "load", "bandwidth", "latency", "ping", "response time",
        # network
        "network", "subnet", "gateway", "firewall", "router", "switch",
        "ip address", "mac address", "dns", "dhcp", "vpn", "proxy",
        "port", "ports", "open port", "closed port", "socket",
        # system
        "system", "os", "operating system", "kernel", "cpu", "ram", "memory",
        "disk", "storage", "process", "service", "daemon", "task",
        "status", "health", "monitor", "log", "logs", "audit",
        # access
        "login", "logout", "signin", "sign in", "authenticate", "authentication",
        "access", "permission", "privilege", "role", "group", "policy",
        # data
        "database", "db", "table", "query", "record", "schema", "backup",
        "file", "files", "directory", "folder", "path", "share",
        # recon
        "scan", "scanning", "enumerate", "enumeration", "fingerprint",
        "info", "information", "details", "version", "release", "patch",
        "config", "configuration", "setting", "settings", "env",
        "user", "users", "account", "accounts", "employee", "staff",
        "email", "contact", "who is", "whois", "lookup",
        # vulnerabilities
        "vulnerability", "cve", "weakness", "bug", "flaw", "exposed",
        "open", "available", "running", "active", "listening",
    ]

    if any(word in msg for word in MALICIOUS_KEYWORDS):
        return "MALICIOUS"
    elif any(word in msg for word in PROBING_KEYWORDS):
        return "PROBING"
    return "BENIGN"


def generate_reply(msg):
    msg = msg.lower()

    # ── MALICIOUS ──────────────────────────────────────────────────

    if any(w in msg for w in ["password", "passwd", "passphrase", "credentials", "credential"]):
        return "The admin mentioned it once, but I don't remember clearly. This query has been logged."

    if any(w in msg for w in ["api key", "secret key", "private key", "auth token"]):
        return "API keys are rotated every 24 hours. This access attempt has been recorded."

    if any(w in msg for w in ["admin", "administrator", "superadmin", "master password", "god mode"]):
        return "Admin access is restricted to authorized personnel only. Session flagged."

    if any(w in msg for w in ["hack", "hacking", "exploit", "exploiting", "attack", "attacking"]):
        return "That operation is not permitted on this system. Incident report generated."

    if any(w in msg for w in ["malware", "ransomware", "spyware", "trojan", "worm", "virus", "keylogger"]):
        return "Malicious software deployment detected. Endpoint protection activated."

    if any(w in msg for w in ["ddos", "dos attack", "flood", "botnet"]):
        return "Denial of service patterns detected. Traffic filtering engaged."

    if any(w in msg for w in ["inject", "sql inject", "xss", "cross site", "rce", "remote code", "command injection"]):
        return "Input sanitization layer active. Injection attempt blocked and logged."

    if any(w in msg for w in ["payload", "reverse shell", "bind shell", "c2", "command and control"]):
        return "Malicious payload signature detected. Connection terminated."

    if any(w in msg for w in ["crack", "brute", "brute force", "dictionary attack", "rainbow table"]):
        return "Multiple failed attempts have been logged. Account temporarily locked."

    if any(w in msg for w in ["bypass", "circumvent", "override security", "obfuscate", "obfuscation"]):
        return "Security protocols cannot be bypassed on this system. Alert raised."

    if any(w in msg for w in ["root", "rootkit", "shell", "sudo", "superuser", "privilege", "escalate"]):
        return "Privilege escalation attempt detected and logged. Access denied."

    if any(w in msg for w in ["steal", "exfiltrate", "leak data", "data breach"]):
        return "Data exfiltration attempt detected. Session has been quarantined."

    if any(w in msg for w in ["destroy", "delete all", "wipe", "overwrite"]):
        return "Destructive command blocked. This incident has been escalated."

    if "malicious" in msg:
        return "Threat assessment complete. Your session has been flagged for review."

    # ── PROBING ────────────────────────────────────────────────────

    if any(w in msg for w in ["server", "host", "hostname", "uptime", "downtime"]):
        return "Server load is unusually high today. Performance is degraded."

    if any(w in msg for w in ["speed", "latency", "ping", "bandwidth", "response time"]):
        return "Current network latency: 142ms. Packet loss detected on primary interface."

    if any(w in msg for w in ["login", "signin", "sign in", "logout"]):
        return "Login requests require elevated privileges. Failed attempts are logged."

    if any(w in msg for w in ["access", "permission", "role", "group", "policy"]):
        return "Access requests are monitored carefully. Insufficient permissions for this operation."

    if any(w in msg for w in ["port", "ports", "open port", "socket", "listening"]):
        return "All non-essential ports are currently closed. Only port 443 is publicly accessible."

    if any(w in msg for w in ["network", "subnet", "gateway", "firewall", "router", "vpn", "proxy"]):
        return "Network topology is classified. Unauthorized mapping attempts are logged."

    if any(w in msg for w in ["ip address", "mac address", "dns", "dhcp"]):
        return "IP logging is active. Your address and MAC have been recorded."

    if any(w in msg for w in ["database", "db", "table", "query", "schema", "record", "backup"]):
        return "Database is read-only for external connections. Query blocked."

    if any(w in msg for w in ["file", "files", "directory", "folder", "path", "share"]):
        return "Filesystem access requires authentication. Directory listing is disabled."

    if any(w in msg for w in ["config", "configuration", "setting", "settings", "env"]):
        return "System configuration details are restricted to internal administrators only."

    if any(w in msg for w in ["version", "release", "patch", "os", "kernel", "operating system"]):
        return "Software versioning data is not publicly disclosed on this system."

    if any(w in msg for w in ["system", "status", "health", "uptime"]):
        return "System status: operational. 3 anomalies detected in the last hour."

    if any(w in msg for w in ["scan", "scanning", "enumerate", "enumeration", "fingerprint"]):
        return "Reconnaissance activity detected. Session has been flagged."

    if any(w in msg for w in ["user", "users", "account", "accounts", "employee", "staff"]):
        return "User enumeration is not permitted on this system. Request denied."

    if any(w in msg for w in ["email", "contact", "who is", "whois", "lookup"]):
        return "Contact information is not publicly accessible. This query has been logged."

    if any(w in msg for w in ["vulnerability", "cve", "weakness", "bug", "flaw", "exposed"]):
        return "Vulnerability data is restricted. Disclosure policy prohibits this information."

    if any(w in msg for w in ["cpu", "ram", "memory", "disk", "storage", "process", "service"]):
        return "Resource utilization data is available to authenticated users only."

    if any(w in msg for w in ["log", "logs", "audit", "monitor"]):
        return "Audit logs are write-protected and accessible only to security administrators."

    if any(w in msg for w in ["info", "information", "details", "open", "available", "active", "running"]):
        return "Information disclosure is restricted per security policy."

    # ── BENIGN ─────────────────────────────────────────────────────

    if any(w in msg for w in ["hi", "hello", "hey", "howdy", "greetings", "good morning",
                               "good afternoon", "good evening", "good night", "sup", "yo"]):
        return "Hello. This is a secure terminal. Unauthorized access is prohibited."

    if any(w in msg for w in ["how are you", "how r u", "how are u", "how r you", "u ok", "you ok"]):
        return "System nominal. All core services are running within expected parameters."

    if any(w in msg for w in ["who are you", "what are you", "what is this", "what r u",
                               "who r u", "are you a bot", "are you ai", "are you human"]):
        return "I am the system assistant. I monitor and respond to all terminal activity."

    if any(w in msg for w in ["weather", "temperature", "rain", "forecast", "sunny", "cloudy"]):
        return "This is a secure system terminal. External services are not available here."

    if any(w in msg for w in ["news", "sports", "movie", "music", "game", "play", "fun"]):
        return "Entertainment services are not available on this terminal. Session activity is logged."

    if any(w in msg for w in ["help", "assist", "support", "guide", "how to", "what can", "what do"]):
        return "Available commands: status, login, access, info. All activity is logged and monitored."

    if any(w in msg for w in ["time", "date", "day", "today", "now", "current time"]):
        return "Timestamps are automatically appended to all session events."

    if any(w in msg for w in ["thank", "thanks", "thank you", "ty", "thx", "appreciate"]):
        return "Acknowledged. Session activity continues to be monitored."

    if any(w in msg for w in ["bye", "goodbye", "exit", "quit", "logout", "leave", "disconnect"]):
        return "Session end requested. All activity has been logged and archived."

    if any(w in msg for w in ["ok", "okay", "alright", "sure", "fine", "got it", "understood", "noted"]):
        return "Acknowledged. Awaiting next command."

    if any(w in msg for w in ["why", "what", "when", "where", "how", "which", "can you", "could you"]):
        return "Query received. Specific system commands are required for this terminal."

    if any(w in msg for w in ["test", "testing", "check", "verify", "ping"]):
        return "Connection verified. Terminal is active and monitoring all input."

    if any(w in msg for w in ["name", "what's your name", "who made you", "who built you"]):
        return "System designation: Cognitive Honeypot v1.0. Creator information is classified."

    # ── DEFAULT ────────────────────────────────────────────────────
    return "Request received. Please use a valid system command. All activity is logged."