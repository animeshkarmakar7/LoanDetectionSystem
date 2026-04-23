/**
 * LoanSense AI — Frontend Logic
 * Handles form interactions, API calls, and result rendering.
 */

const API_BASE = "";   // Flask serves from same origin

// ──────────────────────────────────────────────
// Live EMI Preview
// ──────────────────────────────────────────────
const incomeInput  = document.getElementById("ApplicantIncome");
const coincInput   = document.getElementById("CoapplicantIncome");
const loanInput    = document.getElementById("LoanAmount");
const termSelect   = document.getElementById("Loan_Amount_Term");
const emiPreview   = document.getElementById("emiPreview");

function fmt(n) {
  if (n === null || isNaN(n)) return "—";
  return "₹" + Math.round(n).toLocaleString("en-IN");
}

function updateEMIPreview() {
  const income  = parseFloat(incomeInput.value) || 0;
  const coint   = parseFloat(coincInput.value)  || 0;
  const loan    = parseFloat(loanInput.value)   || 0;
  const term    = parseFloat(termSelect.value)  || 0;

  if (income > 0 || loan > 0) {
    emiPreview.style.display = "block";
    const emi     = term > 0 ? (loan * 1000) / term : 0;
    const total   = income + coint;
    const balance = total - emi;
    document.getElementById("previewEMI").textContent    = fmt(emi);
    document.getElementById("previewIncome").textContent = fmt(total);
    document.getElementById("previewBalance").textContent = balance < 0
      ? "⚠ " + fmt(balance)
      : fmt(balance);
    document.getElementById("previewBalance").style.color =
      balance < 0 ? "#fb7185" : "#34d399";
  } else {
    emiPreview.style.display = "none";
  }
}

[incomeInput, coincInput, loanInput].forEach(el => el.addEventListener("input", updateEMIPreview));
termSelect.addEventListener("change", updateEMIPreview);

// ──────────────────────────────────────────────
// Form Validation
// ──────────────────────────────────────────────
function validateForm(formData) {
  const errors = {};

  const required = [
    "Gender", "Married", "Dependents", "Education",
    "Self_Employed", "Property_Area", "Loan_Amount_Term"
  ];
  required.forEach(field => {
    if (formData[field] === "" || formData[field] === undefined) {
      errors[field] = "This field is required";
    }
  });

  if (!formData.ApplicantIncome || formData.ApplicantIncome < 1000) {
    errors.ApplicantIncome = "Enter a valid income (min ₹1,000)";
  }
  if (formData.LoanAmount === "" || formData.LoanAmount < 10 || formData.LoanAmount > 700) {
    errors.LoanAmount = "Loan amount must be 10–700 (thousands)";
  }
  if (formData.Credit_History === undefined) {
    errors.Credit_History = "Please select a credit history option";
  }

  return errors;
}

function showErrors(errors) {
  // Clear old errors
  document.querySelectorAll(".field-group").forEach(fg => {
    fg.classList.remove("error");
    const errEl = fg.querySelector(".field-error");
    if (errEl) errEl.textContent = "";
  });
  document.getElementById("credit-error").textContent = "";

  Object.entries(errors).forEach(([field, msg]) => {
    if (field === "Credit_History") {
      document.getElementById("credit-error").textContent = msg;
      return;
    }
    const fg = document.getElementById(`fg-${field}`);
    if (fg) {
      fg.classList.add("error");
      const errEl = fg.querySelector(".field-error");
      if (errEl) errEl.textContent = msg;
    }
  });
}

// ──────────────────────────────────────────────
// Gather Form Data
// ──────────────────────────────────────────────
function getFormData() {
  const creditChecked = document.querySelector('input[name="Credit_History"]:checked');
  return {
    Gender:            document.getElementById("Gender").value,
    Married:           document.getElementById("Married").value,
    Dependents:        document.getElementById("Dependents").value,
    Education:         document.getElementById("Education").value,
    Self_Employed:     document.getElementById("Self_Employed").value,
    ApplicantIncome:   document.getElementById("ApplicantIncome").value,
    CoapplicantIncome: document.getElementById("CoapplicantIncome").value || "0",
    LoanAmount:        document.getElementById("LoanAmount").value,
    Loan_Amount_Term:  document.getElementById("Loan_Amount_Term").value,
    Credit_History:    creditChecked ? creditChecked.value : undefined,
    Property_Area:     document.getElementById("Property_Area").value,
  };
}

// ──────────────────────────────────────────────
// Render Result
// ──────────────────────────────────────────────
function renderResult(data) {
  const approved   = data.approved;
  const probability = data.probability;
  const rejectProb = data.rejection_prob;

  // Show/hide panels
  document.getElementById("resultIdle").style.display = "none";
  const card = document.getElementById("resultCard");
  card.style.display = "block";

  // ── Verdict Header ──
  const header = document.getElementById("verdictHeader");
  header.className = "verdict-header " + (approved ? "approved" : "rejected");

  document.getElementById("verdictIcon").textContent  = approved ? "✅" : "❌";
  document.getElementById("verdictLabel").textContent = approved
    ? "Loan Approved"
    : "Loan Rejected";
  document.getElementById("verdictSub").textContent   = approved
    ? `High confidence of approval — ${probability}% probability`
    : `Application does not meet the eligibility criteria — ${rejectProb}% rejection probability`;

  // ── Confidence Ring ──
  const circumference = 2 * Math.PI * 50; // r=50 → 314.16
  const pct     = approved ? probability : rejectProb;
  const offset  = circumference - (pct / 100) * circumference;
  const ringFill = document.getElementById("ringFill");
  ringFill.style.stroke = approved ? "#10b981" : "#f43f5e";
  document.getElementById("ringPct").textContent = pct.toFixed(1) + "%";
  document.getElementById("ringPct").style.color = approved ? "#34d399" : "#fb7185";

  // Trigger animation after a tiny delay
  setTimeout(() => { ringFill.style.strokeDashoffset = offset; }, 80);

  // ── Confidence Bars ──
  setTimeout(() => {
    document.getElementById("approveBar").style.width = data.probability + "%";
    document.getElementById("rejectBar").style.width  = data.rejection_prob + "%";
  }, 80);
  document.getElementById("approveVal").textContent = data.probability + "%";
  document.getElementById("approveVal").style.color = "#34d399";
  document.getElementById("rejectVal").textContent  = data.rejection_prob + "%";
  document.getElementById("rejectVal").style.color  = "#fb7185";

  // ── Computed Metrics ──
  const metricsRow = document.getElementById("metricsRow");
  metricsRow.innerHTML = `
    <div class="metric-card">
      <span class="metric-label">Monthly EMI</span>
      <span class="metric-value">${fmt(data.computed.monthly_emi)}</span>
    </div>
    <div class="metric-card">
      <span class="metric-label">Total Income</span>
      <span class="metric-value">${fmt(data.computed.total_income)}</span>
    </div>
    <div class="metric-card">
      <span class="metric-label">Balance Income</span>
      <span class="metric-value" style="color:${data.computed.balance_income < 0 ? '#fb7185' : '#34d399'}">${fmt(data.computed.balance_income)}</span>
    </div>
  `;

  // ── Risk & Positive Factors ──
  const factorsSection = document.getElementById("factorsSection");
  let html = "";

  if (data.positive_factors && data.positive_factors.length > 0) {
    html += `<div class="factors-group">
      <div class="factors-title positive">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>
        Positive Factors
      </div>`;
    data.positive_factors.forEach(f => {
      html += `<div class="factor-item positive-item"><div class="factor-dot"></div><span>${f}</span></div>`;
    });
    html += `</div>`;
  }

  if (data.risk_factors && data.risk_factors.length > 0) {
    html += `<div class="factors-group" style="margin-top:10px">
      <div class="factors-title negative">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
        Risk Factors
      </div>`;
    data.risk_factors.forEach(f => {
      html += `<div class="factor-item negative-item"><div class="factor-dot"></div><span>${f}</span></div>`;
    });
    html += `</div>`;
  }

  if (!html) {
    html = `<div class="factor-item positive-item"><div class="factor-dot"></div><span>No significant risk or positive factors identified.</span></div>`;
  }

  factorsSection.innerHTML = html;
}

// ──────────────────────────────────────────────
// Feature Importance
// ──────────────────────────────────────────────
async function loadFeatureImportance() {
  try {
    const res  = await fetch(`${API_BASE}/api/feature-importance`);
    const data = await res.json();
    const topN = data.features.slice(0, 9);

    const card = document.getElementById("importanceCard");
    card.style.display = "block";

    const container = document.getElementById("importanceBars");
    container.innerHTML = topN.map(f => `
      <div class="imp-row">
        <div class="imp-header">
          <span class="imp-label">${f.label}</span>
          <span class="imp-pct">${f.importance.toFixed(1)}%</span>
        </div>
        <div class="imp-bar-wrap">
          <div class="imp-bar" data-pct="${f.importance}" style="width:0%"></div>
        </div>
      </div>
    `).join("");

    // Animate bars
    setTimeout(() => {
      container.querySelectorAll(".imp-bar").forEach(bar => {
        bar.style.width = bar.dataset.pct + "%";
      });
    }, 100);
  } catch (err) {
    console.warn("Feature importance not available:", err);
  }
}

// ──────────────────────────────────────────────
// Form Submit
// ──────────────────────────────────────────────
document.getElementById("loanForm").addEventListener("submit", async (e) => {
  e.preventDefault();

  const formData = getFormData();
  const errors   = validateForm(formData);

  if (Object.keys(errors).length > 0) {
    showErrors(errors);
    // Scroll to first error
    const firstErrorFG = document.querySelector(".field-group.error");
    if (firstErrorFG) firstErrorFG.scrollIntoView({ behavior: "smooth", block: "center" });
    return;
  }

  // Clear errors
  showErrors({});

  // Loading state
  const submitBtn = document.getElementById("submitBtn");
  submitBtn.disabled = true;
  submitBtn.querySelector(".btn-text").style.display = "none";
  submitBtn.querySelector(".btn-loader").style.display = "flex";

  try {
    const res = await fetch(`${API_BASE}/api/predict`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify(formData),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Server error");
    }

    const data = await res.json();
    renderResult(data);

    // Load feature importance
    await loadFeatureImportance();

    // Scroll to result
    setTimeout(() => {
      document.getElementById("resultCard").scrollIntoView({ behavior: "smooth", block: "nearest" });
    }, 100);

  } catch (err) {
    alert("❌ Error: " + err.message + "\n\nMake sure the Flask server is running.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.querySelector(".btn-text").style.display = "flex";
    submitBtn.querySelector(".btn-loader").style.display = "none";
  }
});

// ──────────────────────────────────────────────
// Health Check on load
// ──────────────────────────────────────────────
window.addEventListener("DOMContentLoaded", async () => {
  try {
    const res  = await fetch(`${API_BASE}/api/health`);
    const data = await res.json();
    if (!data.model_loaded) {
      console.warn("Model not loaded yet, may need time to train.");
    }
  } catch (err) {
    console.warn("Backend not reachable:", err.message);
  }
});
