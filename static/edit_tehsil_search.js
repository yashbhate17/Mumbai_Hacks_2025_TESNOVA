async function searchTehsil() {
    const tehsil = document.getElementById('tehsilInput').value.trim();
    const docId = document.getElementById('docIdInput').value.trim();

    // Fetch with both tehsil and doc_id as query parameters
    const response = await fetch(`/search_edit_tehsil?tehsil=${encodeURIComponent(tehsil)}&doc_id=${encodeURIComponent(docId)}`);
    const data = await response.json();

    populateTable('tehsilTable', data);
}

function populateTable(tableId, data) {
    const tbody = document.getElementById(tableId).querySelector('tbody');
    tbody.innerHTML = '';

    if (data.length === 0) {
        const tr = document.createElement('tr');
        const td = document.createElement('td');
        td.colSpan = 9;
        td.textContent = 'No records found';
        td.style.textAlign = 'center';
        tr.appendChild(td);
        tbody.appendChild(tr);
        return;
    }

    data.forEach(row => {
        const tr = document.createElement('tr');
        [
            'doc_id', 'claimer_name', 'form_type', 'tehsil_status',
            'state_name', 'district_name', 'tehsil_name', 'gp_name', 'action_date'
        ].forEach(col => {
            const td = document.createElement('td');
            td.textContent = row[col] !== null ? row[col] : '';
            tr.appendChild(td);
        });
        tbody.appendChild(tr);
    });
}
