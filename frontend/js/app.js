const input = document.getElementById("userInput");
const chatBox = document.getElementById("chatBox");
const emotionSpan = document.getElementById("emotion");
const riskSpan = document.getElementById("risk");

input.addEventListener("keypress", async (e) => {
  if (e.key === "Enter" && input.value.trim() !== "") {
    const userText = input.value;

    addMessage(userText, "user");
    input.value = "";

    const loadingMsg = document.createElement("div");
loadingMsg.className = "message bot";
loadingMsg.innerText = "Analyzing";
chatBox.appendChild(loadingMsg);

let dots = 0;
const loadingInterval = setInterval(() => {
  dots = (dots + 1) % 4;
  loadingMsg.innerText = "Analyzing" + ".".repeat(dots);
}, 400);


    try {
      const response = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded"
        },
        body: `message=${encodeURIComponent(userText)}`
      });

      const data = await response.json();

      // Remove "Analyzing..."
      clearInterval(loadingInterval);
loadingMsg.remove();


      addMessage(data.reply, "bot");

      // Update side panel
      emotionSpan.innerText = data.emotion;
      riskSpan.innerText = calculateRisk(data.emotion);

    } catch (err) {
      chatBox.lastChild.remove();
      addMessage("System error. Backend not reachable.", "bot");
    }
  }
});

function addMessage(text, sender) {
  const div = document.createElement("div");
  div.className = `message ${sender}`;
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;

  if (sender === "bot") {
    typeEffect(div, text);
  } else {
    div.innerText = text;
  }
}

function typeEffect(element, text) {
  let i = 0;
  element.innerHTML = "";

  const interval = setInterval(() => {
    if (text.charAt(i) === " ") {
      element.innerHTML += "&nbsp;";
    } else {
      element.innerHTML += text.charAt(i);
    }

    i++;
    chatBox.scrollTop = chatBox.scrollHeight;

    if (i >= text.length) {
      clearInterval(interval);
    }
  }, 25);
}



function calculateRisk(emotion) {
  riskSpan.className = "";

  if (emotion === "NEGATIVE") {
    riskSpan.classList.add("high");
    return "HIGH";
  }
  if (emotion === "POSITIVE") {
    riskSpan.classList.add("medium");
    return "MEDIUM";
  }

  riskSpan.classList.add("low");
  return "LOW";
}

