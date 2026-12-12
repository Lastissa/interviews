const tabButtons = document.querySelectorAll('.tab-button');
const tabPanels = document.querySelectorAll('.tab-panel');

// This is for changing the page option at the top of the page

tabButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
        tabButtons.forEach((item) => item.classList.remove('active'));
        tabPanels.forEach((panel) => panel.classList.remove('active'));
        btn.classList.add('active');
        // Update the section housing the tab dedicated internal page
        document.getElementById(btn.dataset.tab).classList.add('active');
    });
});

// To sort the value in the dropdown
const dropdownOption = document.querySelectorAll('select');
dropdownOption.forEach((eachDropDown)=>{
    const options = Array.from(eachDropDown.querySelectorAll('option')) ;
    options.sort((a, b) => a.textContent.localeCompare(b.textContent, 'en', { sensitivity: 'base'}));
    options.forEach((_)=>eachDropDown.appendChild(_));
    
});
// Only for creating purpose

const lgaSelect = document.getElementById('create-lga');
const wardSelect = document.getElementById('create-ward');

lgaSelect.addEventListener('change', async () => {
    wardSelect.innerHTML = '<option value="">Select a ward</option>';
    if (!lgaSelect.value) {
        wardSelect.innerHTML = '<option value="">Select an LGA first</option>';
        return;
    }

    wardSelect.innerHTML = '<option value="">Loading wards...</option>';
    try {
        const response = await fetch("{% url 'web:ward-options' %}?lga=" + encodeURIComponent(lgaSelect.value), {
            headers: {'X-Requested-With': 'XMLHttpRequest'}
        });
        const wards = await response.json();
        wardSelect.innerHTML = '<option value="">Select a ward</option>';
        wards.forEach((ward) => {
            const option = document.createElement('option');
            option.value = ward.id;
            option.textContent = ward.name;
            wardSelect.appendChild(option);
        });
    } catch (error) {
        wardSelect.innerHTML = '<option value="">Could not load wards</option>';
    }
});

function debounce(callback, delay) {
    let timeoutId;
    return (...args) => {
        clearTimeout(timeoutId);
        timeoutId = setTimeout(() => callback(...args), delay);
    };
}

const pollingUnitSearch = document.getElementById('polling-unit-search');
const pollingUnitSelect = document.getElementById('polling-unit-select');

pollingUnitSearch.addEventListener('input', debounce(async () => {
    pollingUnitSelect.innerHTML = '<option value="">Searching...</option>';
    try {
        const query = new URLSearchParams({q: pollingUnitSearch.value.trim()});
        const response = await fetch("{% url 'web:polling-unit-options' %}?" + query.toString());
        const pollingUnits = await response.json();
        pollingUnitSelect.innerHTML = '<option value="">Select a polling unit</option>';
        pollingUnits.forEach((unit) => {
            const option = document.createElement('option');
            option.value = unit.id;
            option.textContent = unit.name + ' - ' + unit.number;
            pollingUnitSelect.appendChild(option);
        });
        if (!pollingUnits.length) {
            pollingUnitSelect.innerHTML = '<option value="">No polling unit found</option>';
        }
    } catch (error) {
        pollingUnitSelect.innerHTML = '<option value="">Search failed</option>';
    }
}, 300));

const lgaSearch = document.getElementById('lga-search');
const lgaResultSelect = document.getElementById('lga-select');

lgaSearch.addEventListener('input', debounce(async () => {
    lgaResultSelect.innerHTML = '<option value="">Searching...</option>';
    try {
        const query = new URLSearchParams({q: lgaSearch.value.trim()});
        const response = await fetch("{% url 'web:lga-options' %}?" + query.toString());
        const lgas = await response.json();
        lgaResultSelect.innerHTML = '<option value="">Select an LGA</option>';
        lgas.forEach((lga) => {
            const option = document.createElement('option');
            option.value = lga.id;
            option.textContent = lga.name;
            lgaResultSelect.appendChild(option);
        });
        if (!lgas.length) {
            lgaResultSelect.innerHTML = '<option value="">No LGA found</option>';
        }
    } catch (error) {
        lgaResultSelect.innerHTML = '<option value="">Search failed</option>';
    }
}, 300));

function resultTable(title, subtitle, rows, secondColumn) {
    const container = document.createElement('div');
    const heading = document.createElement('h2');
    heading.textContent = title;
    container.appendChild(heading);

    if (subtitle) {
        const paragraph = document.createElement('p');
        paragraph.textContent = subtitle;
        container.appendChild(paragraph);
    }

    if (!rows.length) {
        const empty = document.createElement('p');
        empty.className = 'empty-state';
        empty.textContent = 'No results available.';
        container.appendChild(empty);
        return container;
    }

    const table = document.createElement('table');
    const thead = document.createElement('thead');
    const headerRow = document.createElement('tr');
    const partyHeader = document.createElement('th');
    partyHeader.textContent = 'Party';
    const scoreHeader = document.createElement('th');
    scoreHeader.textContent = secondColumn;
    headerRow.append(partyHeader, scoreHeader);
    thead.appendChild(headerRow);

    const tbody = document.createElement('tbody');
    rows.forEach((row) => {
        const tr = document.createElement('tr');
        const party = document.createElement('td');
        party.textContent = row.party;
        const score = document.createElement('td');
        score.textContent = row.score ?? row.total;
        tr.append(party, score);
        tbody.appendChild(tr);
    });
    table.append(thead, tbody);
    container.appendChild(table);
    return container;
}

async function fetchJson(form) {
    const query = form.method.toLowerCase() === 'get'? '?' + new URLSearchParams(new FormData(form)).toString(): '';
    const response = await fetch(form.action + query, {
        method: form.method,
        headers: {'X-Requested-With': 'XMLHttpRequest'},
        body: form.method.toLowerCase() === 'post' ? new FormData(form) : undefined
    });
    const data = await response.json();
    if (response.status == 200){return data;}
    else{return (data.error || 'Try again later.');}
}

// For polling unit search
document.getElementById('polling-unit-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const response = document.getElementById('polling-unit-response');
    response.textContent = 'Polling unit is Loading, Please wait...';
    try {
        const data = await fetchJson(event.currentTarget);
        response.replaceChildren(resultTable(
            data.polling_unit.name,
            'Polling unit number: ' + data.polling_unit.number,
            data.results,
            'Score'
        ));
    } catch (error) {
        response.textContent = error.message;
    }
});

// For Lga search
document.getElementById('lga-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const response = document.getElementById('lga-response');
    response.textContent = 'LGA is Loading, Please wait...';
    try {
        const data = await fetchJson(event.currentTarget);
        response.replaceChildren(resultTable(data.lga, '', data.results, 'Total Score'));
    } catch (error) {
        response.textContent = error.message;
    }
});

// Create poll
document.getElementById('create-polling-unit-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const response = document.getElementById('create-response');
    response.textContent = 'Is Saving...';
    try {
        const data = await fetchJson(event.currentTarget);
        response.textContent = data.success;
        event.currentTarget.reset();
        wardSelect.innerHTML = '<option value="">Select an LGA first</option>';
    } catch (error) {
        response.textContent = error.message;
    }
});