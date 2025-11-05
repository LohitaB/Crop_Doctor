const fileInput = document.getElementById("fileInput");
const uploadArea = document.getElementById("uploadArea");
const previewWrap = document.getElementById("previewWrap");
const preview = document.getElementById("preview");
const removeBtn = document.getElementById("removeBtn");
const analyzeBtn = document.getElementById("analyzeBtn");
const progressBar = document.getElementById("progressBar");
const progressFill = document.getElementById("progressFill");
const resultCard = document.getElementById("result");
const resTitle = document.getElementById("resTitle");
const resLabel = document.getElementById("resLabel");
const resultIcon = document.getElementById("resultIcon");
const confidenceValue = document.getElementById("confidenceValue");
const confidenceFill = document.getElementById("confidenceFill");
const adviceList = document.getElementById("adviceList");
const scoresDiv = document.getElementById("scores");
const retryBtn = document.getElementById("retryBtn");

let selectedFile = null;

// Drag and drop functionality
uploadArea.addEventListener("click", () => {
  fileInput.click();
});

uploadArea.addEventListener("dragover", (e) => {
  e.preventDefault();
  uploadArea.style.borderColor = "var(--primary-color)";
  uploadArea.style.background = "linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%)";
});

uploadArea.addEventListener("dragleave", () => {
  uploadArea.style.borderColor = "var(--border)";
  uploadArea.style.background = "linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%)";
});

uploadArea.addEventListener("drop", (e) => {
  e.preventDefault();
  uploadArea.style.borderColor = "var(--border)";
  uploadArea.style.background = "linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%)";

  const files = e.dataTransfer.files;
  if (files.length > 0) {
    handleFileSelect(files[0]);
  }
});

fileInput.addEventListener("change", (e) => {
  const f = e.target.files[0];
  if (f) {
    handleFileSelect(f);
  }
});

function handleFileSelect(file) {
  if (!file.type.startsWith('image/')) {
    alert('Please select a valid image file.');
    return;
  }

  selectedFile = file;
  const url = URL.createObjectURL(file);
  preview.src = url;

  uploadArea.classList.add("hidden");
  previewWrap.classList.remove("hidden");
  analyzeBtn.disabled = false;

  // Reset result if visible
  resultCard.classList.add("hidden");
}

removeBtn.addEventListener("click", () => {
  selectedFile = null;
  preview.src = "";
  uploadArea.classList.remove("hidden");
  previewWrap.classList.add("hidden");
  analyzeBtn.disabled = true;
  resultCard.classList.add("hidden");
  progressBar.classList.remove("active");
  progressFill.style.width = "0%";
});

analyzeBtn.addEventListener("click", async () => {
  if (!selectedFile) {
    alert("Please select an image first.");
    return;
  }

  analyzeBtn.disabled = true;
  analyzeBtn.textContent = "Analyzing...";
  progressBar.classList.add("active");

  // Simulate progress
  let progress = 0;
  const progressInterval = setInterval(() => {
    progress += Math.random() * 15;
    if (progress > 90) progress = 90;
    progressFill.style.width = progress + "%";
  }, 200);

  const form = new FormData();
  form.append("file", selectedFile);

  try {
    const res = await fetch("/api/predict", { method: "POST", body: form });
    clearInterval(progressInterval);
    progressFill.style.width = "100%";

    if (!res.ok) {
      const txt = await res.text();
      alert("Server error: " + txt);
      resetAnalysis();
      return;
    }

    const data = await res.json();
    setTimeout(() => showResult(data), 500); // Small delay for UX
  } catch (err) {
    clearInterval(progressInterval);
    alert("Error contacting server: " + err);
    resetAnalysis();
  }
});

function resetAnalysis() {
  analyzeBtn.disabled = false;
  analyzeBtn.textContent = "Analyze Leaf";
  progressBar.classList.remove("active");
  progressFill.style.width = "0%";
}

function showResult(data) {
  // Set result icon based on disease
  const icons = {
    healthy: "🌱",
    yellowing: "🟡",
    brown_spots: "🟤",
    powdery: "❄️",
    holes: "🕳️"
  };
  resultIcon.textContent = icons[data.label] || "🌿";

  resultCard.classList.remove("hidden");
  resTitle.textContent = data.title || data.label;
  resLabel.textContent = `Detected: ${data.label}`;

  // Animate confidence bar
  const confidence = Math.round(data.confidence * 100);
  confidenceValue.textContent = confidence + "%";
  setTimeout(() => {
    confidenceFill.style.width = confidence + "%";
  }, 100);

  // Build advice list
  adviceList.innerHTML = "";
  if (data.advice && data.advice.length) {
    const ul = document.createElement("ul");
    data.advice.forEach(a => {
      const li = document.createElement("li");
      li.textContent = a;
      ul.appendChild(li);
    });
    adviceList.appendChild(ul);
  }

  // Build scores display
  scoresDiv.innerHTML = "<strong>Detection Scores:</strong><br>";
  for (const [key, value] of Object.entries(data.raw_scores)) {
    const score = Math.round(value * 1000) / 1000; // Round to 3 decimal places
    scoresDiv.innerHTML += `<span class="score-item">${key}: ${score}</span> `;
  }

  // Reset button states
  analyzeBtn.disabled = false;
  analyzeBtn.textContent = "Analyze Leaf";
  progressBar.classList.remove("active");
  progressFill.style.width = "0%";

  // Scroll to result
  resultCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

retryBtn.addEventListener("click", () => {
  resultCard.classList.add("hidden");
  confidenceFill.style.width = "0%";
  previewWrap.scrollIntoView({ behavior: 'smooth', block: 'start' });
});

// Add some interactive effects
document.addEventListener("DOMContentLoaded", () => {
  // Add loading animation to hero stats
  const stats = document.querySelectorAll('.stat-number');
  stats.forEach((stat, index) => {
    setTimeout(() => {
      stat.style.animation = 'countUp 2s ease-out forwards';
    }, index * 200);
  });
});

// Add CSS animation for stat counting (if needed)
const style = document.createElement('style');
style.textContent = `
  @keyframes countUp {
    from { transform: translateY(20px); opacity: 0; }
    to { transform: translateY(0); opacity: 1; }
  }
`;
document.head.appendChild(style);
