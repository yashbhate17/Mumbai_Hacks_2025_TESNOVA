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
    status.classList.remove('status-success');
    status.classList.add('status-error');
    return;
  }

  const file = fileInput.files[0];
  const form = new FormData();
  form.append("file", file);

  status.textContent = "Processing and extracting Annexure-5 data...";
  status.classList.remove('status-success', 'status-error');
  status.classList.add('status-info');

  try {
    const res = await fetch("/upload_annexure5", { method: "POST", body: form });
    const data = await res.json();
    if (res.ok && data.success) {
      annexureTypeBadge.textContent = 'Annexure V - Quarterly Report';
      jsonOutput.textContent = JSON.stringify(data.data, null, 2);
      finalStatusMessage.textContent = 'Annexure-5 data successfully extracted and stored.';
      finalStatusMessage.classList.remove('status-info', 'status-error');
      finalStatusMessage.classList.add('status-success');
      uploadSection.classList.add('hidden');
      resultSection.classList.remove('hidden');
    } else {
      status.textContent = data.message || 'Server error during extraction.';
      status.classList.remove('status-info', 'status-success');
      status.classList.add('status-error');
      console.error('Server error:', data);
    }
  } catch (err) {
    status.textContent = 'Upload failed (network or server connection).';
    status.classList.remove('status-info', 'status-success');
    status.classList.add('status-error');
    console.error(err);
  }
});

document.getElementById("newUploadBtn").addEventListener("click", () => {
  document.getElementById("fileInput").value = "";
  document.getElementById("status").textContent = "";
  document.getElementById("jsonOutput").textContent = "";
  document.getElementById("upload-section").classList.remove('hidden');
  document.getElementById("result-section").classList.add('hidden');
});


