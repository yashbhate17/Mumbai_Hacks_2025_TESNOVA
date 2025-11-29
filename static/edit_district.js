document.addEventListener('DOMContentLoaded', () => {
    const tableBody = document.getElementById('docTableBody');
    const searchInput = document.getElementById('searchDoc');

    // Fetch district claims from Flask API
    async function fetchClaims() {
        const response = await fetch('/api/district_claims');
        const data = await response.json();
        populateTable(data);
    }

    // Populate table
    function populateTable(claims) {
        tableBody.innerHTML = '';

        claims.forEach(claim => {
            const tr = document.createElement('tr');

            tr.innerHTML = `
                <td>${claim.doc_id}</td>
                <td>${claim.claimer_name}</td>
                <td>${claim.form_type}</td>
                <td>${claim.district_status || ''}</td>
                <td>
                    ${!claim.district_status ? `
                        <button class="approveBtn">Approve</button>
                        <button class="rejectBtn">Reject</button>
                        <br>
                        <input type="text" placeholder="Rejection reason" class="rejection-reason hidden">
                    ` : ''}
                </td>
            `;

            // Add event listeners for buttons
            if (!claim.district_status) {
                const approveBtn = tr.querySelector('.approveBtn');
                const rejectBtn = tr.querySelector('.rejectBtn');
                const reasonInput = tr.querySelector('.rejection-reason');

                approveBtn.addEventListener('click', () => updateStatus(claim.doc_id, 'approved', ''));
                rejectBtn.addEventListener('click', () => {
                    reasonInput.classList.remove('hidden');
                    reasonInput.focus();
                    reasonInput.addEventListener('keypress', (e) => {
                        if (e.key === 'Enter' && reasonInput.value.trim() !== '') {
                            updateStatus(claim.doc_id, 'rejected', reasonInput.value.trim());
                        }
                    });
                });
            }

            tableBody.appendChild(tr);
        });
    }

    // Update status via API
    async function updateStatus(docId, action, rejectionReason) {
        const response = await fetch('/api/district_action', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ doc_id: docId, action: action, rejection_reason: rejectionReason })
        });

        const result = await response.json();
        if (response.ok) {
            fetchClaims(); // Refresh table after update
        } else {
            alert(result.error || 'Error updating status');
        }
    }

    // Search functionality
    searchInput.addEventListener('input', () => {
        const filter = searchInput.value.toLowerCase();
        Array.from(tableBody.rows).forEach(row => {
            const docId = row.cells[0].textContent.toLowerCase();
            row.style.display = docId.includes(filter) ? '' : 'none';
        });
    });

    fetchClaims();
});

