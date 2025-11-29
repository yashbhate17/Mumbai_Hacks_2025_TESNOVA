// Global variable to hold the extracted claim data
let currentClaimData = null;

// ---------------------
// Step 1: Upload and Extraction
// ---------------------
document.getElementById("uploadBtn").addEventListener("click", async () => {
    const fileInput = document.getElementById("fileInput");
    const status = document.getElementById("status");
    const jsonOutput = document.getElementById("jsonOutput");
    const uploadSection = document.getElementById("upload-section");
    const vettingSection = document.getElementById("vetting-section");

    if (!fileInput.files.length) {
        status.textContent = "Please select a file first.";
        status.classList.remove('status-success', 'status-info');
        status.classList.add('status-error');
        return;
    }

    const file = fileInput.files[0];
    const form = new FormData();
    form.append("file", file);

    status.textContent = "Processing and extracting data...";
    status.classList.remove('status-success', 'status-error');
    status.classList.add('status-info');
    jsonOutput.textContent = "";

    try {
        const res = await fetch("/upload", { method: "POST", body: form });
        const data = await res.json();

        if (res.ok && data.success) {
            status.textContent = "Data extracted successfully. Please review below.";
            status.classList.remove('status-info', 'status-error');
            status.classList.add('status-success');

            // Store data globally and display it
            currentClaimData = data.data;
            currentClaimData.doc_id = data.doc_id;
            currentClaimData.form_type = data.form_type || "A";  // Store form type

            // Display extracted data with form type indicator
            const formTypeLabel = currentClaimData.form_type === 'A' ? 'IFR (Individual)' : 
                                 currentClaimData.form_type === 'B' ? 'CFR (Community)' : 
                                 'CFR (Community with Map)';
            jsonOutput.textContent = `Form Type: ${currentClaimData.form_type} - ${formTypeLabel}\n\n` + 
                                    JSON.stringify(currentClaimData, null, 2);

            // Show vetting section
            uploadSection.classList.add('hidden');
            vettingSection.classList.remove('hidden');
        } else {
            status.textContent = data.message || "Server error during extraction.";
            status.classList.remove('status-info', 'status-success');
            status.classList.add('status-error');
            console.error("Server error:", data);
        }
    } catch (err) {
        status.textContent = "Upload failed (network or server connection).";
        status.classList.remove('status-info', 'status-success');
        status.classList.add('status-error');
        console.error(err);
    }
});

// ---------------------
// Step 2: Vetting and Decision
// ---------------------

// Accept Button
document.getElementById("acceptBtn").addEventListener("click", () => {
    currentClaimData.document_status = "approved";
    finalizeClaim();
});

// Reject Button
document.getElementById("rejectBtn").addEventListener("click", () => {
    document.getElementById("rejection-modal").classList.remove("hidden");
});

// Cancel Rejection
document.getElementById("cancelRejectBtn").addEventListener("click", () => {
    document.getElementById("rejection-modal").classList.add("hidden");
    document.getElementById("rejection-reason").value = "";
});

// Submit Rejection
document.getElementById("submitRejectBtn").addEventListener("click", () => {
    const reason = document.getElementById("rejection-reason").value.trim();
    if (reason.length < 10) {
        alert("Please provide a detailed reason (at least 10 characters) for rejection.");
        return;
    }

    currentClaimData.document_status = "rejected";
    currentClaimData.rejection_reason = reason;

    document.getElementById("rejection-modal").classList.add("hidden");
    finalizeClaim();
});

// ---------------------
// Finalize function to send decision to server
// ---------------------
async function finalizeClaim() {
    const vettingSection = document.getElementById("vetting-section");
    const resultSection = document.getElementById("result-section");
    const finalStatusMessage = document.getElementById("finalStatusMessage");

    vettingSection.classList.add('hidden');
    resultSection.classList.remove('hidden');
    finalStatusMessage.textContent = `Submitting final status (${currentClaimData.document_status})...`;
    finalStatusMessage.classList.remove('status-success', 'status-error');
    finalStatusMessage.classList.add('status-info');

    try {
        const res = await fetch("/finalize_claim", {
            method: "POST",
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(currentClaimData)
        });
        const data = await res.json();

        if (res.ok && data.success) {
            finalStatusMessage.textContent = `Claim successfully marked as ${currentClaimData.document_status}.`;
            finalStatusMessage.classList.remove('status-info', 'status-error');
            finalStatusMessage.classList.add('status-success');
        } else {
            finalStatusMessage.textContent = `Finalization failed: ${data.message || 'Server error.'}`;
            finalStatusMessage.classList.remove('status-info', 'status-success');
            finalStatusMessage.classList.add('status-error');
            console.error("Finalize error:", data);
        }
    } catch (err) {
        finalStatusMessage.textContent = "Finalization failed due to a network error.";
        finalStatusMessage.classList.remove('status-info', 'status-success');
        finalStatusMessage.classList.add('status-error');
        console.error(err);
    }
}