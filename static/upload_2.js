// Global variable to hold the extracted annexure data
let currentAnnexureData = null;

// ---------------------
// Upload and Extraction
// ---------------------
document.getElementById("uploadBtn").addEventListener("click", async () => {
    const fileInput = document.getElementById("fileInput");
    const status = document.getElementById("status");
    const jsonOutput = document.getElementById("jsonOutput");
    const uploadSection = document.getElementById("upload-section");
    const resultSection = document.getElementById("result-section");
    const annexureTypeBadge = document.getElementById("annexureTypeBadge");
    const finalStatusMessage = document.getElementById("finalStatusMessage");

    if (!fileInput.files.length) {
        status.textContent = "Please select a file first.";
        status.classList.remove('status-success', 'status-info');
        status.classList.add('status-error');
        return;
    }

    const file = fileInput.files[0];
    const form = new FormData();
    form.append("file", file);

    status.textContent = "Processing and extracting annexure data...";
    status.classList.remove('status-success', 'status-error');
    status.classList.add('status-info');

    try {
        const res = await fetch("/upload_annexure", { method: "POST", body: form });
        const data = await res.json();

        if (res.ok && data.success) {
            // Store data globally
            currentAnnexureData = data.data;
            currentAnnexureData.doc_id = data.doc_id;
            currentAnnexureData.annexure_type = data.annexure_type;

            // Display annexure type badge
            let annexureLabel, badgeClass;
            switch(data.annexure_type) {
                case 'Annexure-2':
                    annexureLabel = 'Annexure II - Title for Forest Land Under Occupation';
                    badgeClass = 'badge-annexure-2';
                    break;
                case 'Annexure-3':
                    annexureLabel = 'Annexure III - Title to Community Forest Rights';
                    badgeClass = 'badge-annexure-3';
                    break;
                case 'Annexure-4':
                    annexureLabel = 'Annexure IV - Title to Community Forest Resources';
                    badgeClass = 'badge-annexure-4';
                    break;
                default:
                    annexureLabel = data.annexure_type;
                    badgeClass = 'badge-annexure-2';
            }
            annexureTypeBadge.textContent = annexureLabel;
            annexureTypeBadge.className = badgeClass;

            // Display extracted data
            jsonOutput.textContent = JSON.stringify(currentAnnexureData, null, 2);

            // Show success message
            finalStatusMessage.textContent = `${annexureLabel} data successfully extracted and stored in database.`;
            finalStatusMessage.classList.remove('status-info', 'status-error');
            finalStatusMessage.classList.add('status-success');

            // Show result section
            uploadSection.classList.add('hidden');
            resultSection.classList.remove('hidden');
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

// New Upload Button
document.getElementById("newUploadBtn").addEventListener("click", () => {
    // Reset form
    document.getElementById("fileInput").value = "";
    document.getElementById("status").textContent = "";
    document.getElementById("jsonOutput").textContent = "";
    currentAnnexureData = null;

    // Show upload section
    document.getElementById("upload-section").classList.remove('hidden');
    document.getElementById("result-section").classList.add('hidden');
});