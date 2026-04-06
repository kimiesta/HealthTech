const form = document.getElementById("symptomForm");
const resultSection = document.getElementById("resultSection");
const conditionsList = document.getElementById("conditionsList");
const urgencyBadge = document.getElementById("urgencyBadge");
const stepsList = document.getElementById("stepsList");
const flagsList = document.getElementById("flagsList");
const disclaimerText = document.getElementById("disclaimerText");

form.addEventListener("submit", async function (e) {
  e.preventDefault();

  const age = parseInt(document.getElementById("age").value);
  const gender = document.getElementById("gender").value;
  const symptomsInput = document.getElementById("symptoms").value;
  const duration = document.getElementById("duration").value;
  const medical_history = document.getElementById("medical_history").value;

  const symptoms = symptomsInput.split(",").map(item => item.trim());

  const requestData = {
    age,
    gender,
    symptoms,
    duration,
    medical_history
  };

  try {
    const response = await fetch("http://127.0.0.1:8000/analyze-symptoms", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(requestData)
    });

    const data = await response.json();

    conditionsList.innerHTML = "";
    stepsList.innerHTML = "";
    flagsList.innerHTML = "";

    data.possible_conditions.forEach(condition => {
      const li = document.createElement("li");
      li.textContent = condition;
      conditionsList.appendChild(li);
    });

    data.next_steps.forEach(step => {
      const li = document.createElement("li");
      li.textContent = step;
      stepsList.appendChild(li);
    });

    data.red_flags.forEach(flag => {
      const li = document.createElement("li");
      li.textContent = flag;
      flagsList.appendChild(li);
    });

    urgencyBadge.textContent = data.urgency;
    urgencyBadge.className = "";

    if (data.urgency.toLowerCase() === "low") {
      urgencyBadge.classList.add("low");
    } else if (data.urgency.toLowerCase() === "medium") {
      urgencyBadge.classList.add("medium");
    } else if (data.urgency.toLowerCase() === "high") {
      urgencyBadge.classList.add("high");
    }

    disclaimerText.textContent = data.disclaimer;
    resultSection.classList.remove("hidden");

  } catch (error) {
    alert("Error connecting to backend.");
    console.error(error);
  }
});
