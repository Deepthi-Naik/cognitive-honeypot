const input = document.getElementById("userInput");
const chatBox = document.getElementById("chatBox");
const emotion = document.getElementById("emotion");
const intent = document.getElementById("intent");
const score = document.getElementById("score");
const count = document.getElementById("count");
const logsBox = document.getElementById("logsBox");
const alertBox = document.getElementById("alertBox");

let chart, pie;

input.addEventListener("keypress", async (e) => {
  if (e.key === "Enter") {

    // BUG FIX 1: was "userText" (undefined), must be "text"
    let text = input.value.trim();
    if (!text) return;
    input.value = "";

    addMsg(text, "user");
    let loading = addMsg("Analyzing...", "bot");

    try {
      let res = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        // BUG FIX 1: was encodeURIComponent(userText) — userText is undefined
        body: `message=${encodeURIComponent(text)}`
      });

      // BUG FIX 2: console.log(data) was BEFORE data was defined — moved after
      let data = await res.json();
      console.log(data);

      loading.remove();

      addMsg(data.reply || "No reply.", "bot");

      // BUG FIX 3: wrong variable names (emotionSpan, riskSpan, scoreSpan, countSpan)
      // correct names come from getElementById above: emotion, intent, score, count
      emotion.innerText = data.emotion || "-";
      intent.innerText = data.intent || "-";
      score.innerText = (data.risk_score ?? 0) + "%";
      count.innerText = data.total_messages ?? 0;

      // BUG FIX 4: data.alert never sent by backend — use risk_score threshold instead
      if (alertBox) {
        alertBox.classList.toggle("hidden", data.risk_score < 70);
      }

    } catch (err) {
      loading.remove();
      addMsg("Error: Could not reach backend. Is it running?", "bot");
      console.error(err);
    }

    loadLogs();
  }
});

function addMsg(text, type) {
  let div = document.createElement("div");
  div.className = "msg " + type;
  div.innerText = text;
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
  return div;
}

async function loadLogs() {
  try {
    let res = await fetch("http://127.0.0.1:8000/logs");
    let data = await res.json();

    logsBox.innerHTML = "";

    let labels = [], values = [];
    let countData = { BENIGN: 0, PROBING: 0, MALICIOUS: 0 };

    data.reverse().forEach((log, i) => {
      let div = document.createElement("div");
      div.className = "msg bot";
      div.innerText = (log.intent || "?") + " | " + (log.message || "");
      logsBox.appendChild(div);

      labels.push(i);
      values.push(log.risk_score ?? 0);
      if (log.intent in countData) countData[log.intent]++;
    });

    drawChart(labels, values);
    drawPie(countData);
  } catch (err) {
    console.error("Failed to load logs:", err);
  }
}

function drawChart(labels, data) {
  if (chart) chart.destroy();

  chart = new Chart(document.getElementById("riskChart"), {
    type: "line",
    data: {
      labels,
      datasets: [{
        label: "Risk Score %",
        data,
        borderColor: "#3b82f6",
        backgroundColor: "rgba(59,130,246,0.1)",
        fill: true,
        tension: 0.3
      }]
    },
    options: {
      scales: {
        y: { min: 0, max: 100 }
      }
    }
  });
}

function drawPie(data) {
  if (pie) pie.destroy();

  pie = new Chart(document.getElementById("intentChart"), {
    type: "pie",
    data: {
      labels: ["Benign", "Probing", "Malicious"],
      datasets: [{
        data: [data.BENIGN, data.PROBING, data.MALICIOUS],
        backgroundColor: ["#3b82f6", "#f97316", "#ef4444"]
      }]
    }
  });
}

window.onload = loadLogs;