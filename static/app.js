let activeClientId = null;
let jiraFieldsCatalog = [];
let currentBoardMapping = [];
let logTimer = null;

function switchTab(tabId, btn) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
    document.getElementById(tabId).classList.add('active');
    btn.classList.add('active');

    if (tabId === 'tab-logs') {
        loadLogs();
    }
}

function loadAppSettings() {
    fetch('/api/settings').then(r => r.json()).then(d => {
        document.getElementById('app_interval').value = d.interval_minutes;
        document.getElementById('app_port').value = d.server_port;
    }).catch(e => console.error("Error settings:", e));
}

function saveAppSettings() {
    fetch('/api/settings', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            interval_minutes: parseInt(document.getElementById('app_interval').value) || 15,
            server_port: parseInt(document.getElementById('app_port').value) || 8765
        })
    }).then(() => alert('Frecuencia guardada.'));
}

function loadClients() {
    fetch('/api/clients')
        .then(r => r.json())
        .then(data => {
            if (!data || !data.length) {
                document.getElementById('clientslist').innerHTML = '<p>No hay clientes configurados.</p>';
                return;
            }
            let h = '<table><tr><th>Nombre</th><th>Dominio</th><th>Horario</th><th>Intervalo</th><th>Tableros</th><th>Acciones</th></tr>';
            data.forEach(c => {
                const cName = c.name || 'Sin Nombre';
                h += `<tr>
                    <td><strong>${cName}</strong></td>
                    <td>${c.domain || ''}</td>
                    <td><span class="badge">${c.time_window || ''}</span></td>
                    <td>${c.sync_interval_minutes || 60} min</td>
                    <td>${c.boards_count || 0}</td>
                    <td>
                        <button onclick="manageBoards(${c.id}, '${cName}')">Gestionar Tableros</button>
                        <button class="btn-danger" onclick="deleteClient(${c.id})">Eliminar</button>
                    </td>
                </tr>`;
            });
            document.getElementById('clientslist').innerHTML = h + '</table>';
        })
        .catch(err => {
            console.error("Error al cargar clientes:", err);
            document.getElementById('clientslist').innerHTML = '<p style="color:#f87171;">Error al cargar clientes.</p>';
        });
}

function createClient() {
    const name = document.getElementById('c_name').value.trim();
    const domain = document.getElementById('c_domain').value.trim();
    const email = document.getElementById('c_email').value.trim();
    const token = document.getElementById('c_token').value.trim();

    if (!name || !domain || !email || !token) {
        alert('Completa los campos requeridos (Nombre, Dominio, Email y Token).');
        return;
    }

    const payload = {
        name: name, domain: domain, email: email, api_token: token,
        time_window_start: document.getElementById('c_start').value,
        time_window_end: document.getElementById('c_end').value,
        sync_interval_minutes: parseInt(document.getElementById('c_interval').value) || 60,
        vpn_check_host: document.getElementById('c_vpn').value.trim() || null
    };

    fetch('/api/clients', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    })
        .then(r => {
            if (!r.ok) throw new Error("Error al guardar cliente");
            return r.json();
        })
        .then(() => {
            document.getElementById('c_name').value = '';
            document.getElementById('c_domain').value = '';
            document.getElementById('c_email').value = '';
            document.getElementById('c_token').value = '';
            document.getElementById('c_vpn').value = '';
            loadClients();
            alert('Cliente guardado con éxito.');
        })
        .catch(err => alert('No se pudo guardar el cliente: ' + err.message));
}

function deleteClient(id) {
    if (confirm('¿Eliminar este cliente y todos sus tableros?')) {
        fetch('/api/clients/' + id, { method: 'DELETE' }).then(() => {
            if (activeClientId === id) {
                document.getElementById('boardsSection').style.display = 'none';
                activeClientId = null;
            }
            loadClients();
        });
    }
}

function manageBoards(id, name) {
    activeClientId = id;
    document.getElementById('boardsSection').style.display = 'block';
    document.getElementById('currentClientTitle').innerText = '📋 Tableros de: ' + name;
    cancelBoardEdit();
    loadBoards();
    fetchJiraCatalog();
    document.getElementById('boardsSection').scrollIntoView({ behavior: 'smooth' });
}

function loadBoards() {
    fetch(`/api/clients/${activeClientId}/boards`)
        .then(r => r.json())
        .then(boards => {
            if (!boards.length) {
                document.getElementById('boardslist').innerHTML = '<p>Sin tableros configurados para este cliente.</p>';
                return;
            }
            let h = '<table><tr><th>Tablero</th><th>Filtro JQL</th><th>Horas/SP</th><th>Acciones</th></tr>';
            boards.forEach(b => {
                const bStr = encodeURIComponent(JSON.stringify(b));
                h += `<tr>
                    <td><strong>${b.board_name}</strong></td>
                    <td><code>${b.custom_jql}</code></td>
                    <td>${b.hours_per_sp} hs/SP</td>
                    <td>
                        <button class="btn-edit" onclick="editBoard('${bStr}')">✏️ Editar</button>
                        <button class="btn-danger" onclick="deleteBoard(${b.id})">Eliminar</button>
                    </td>
                </tr>`;
            });
            document.getElementById('boardslist').innerHTML = h + '</table>';
        });
}

function fetchJiraCatalog() {
    fetch(`/api/clients/${activeClientId}/jira-boards`)
        .then(r => r.json())
        .then(boards => {
            const sel = document.getElementById('b_select');
            sel.innerHTML = '<option value="">-- Seleccionar --</option>';
            boards.forEach(b => {
                sel.innerHTML += `<option value="${b.id}" data-name="${b.name}">${b.name}</option>`;
            });
        })
        .catch(e => console.error("Error al traer boards:", e));

    fetch(`/api/clients/${activeClientId}/jira-fields`)
        .then(r => r.json())
        .then(fields => {
            jiraFieldsCatalog = fields || [];
            renderFieldsTable();
        })
        .catch(e => console.error("Error al traer fields:", e));
}

function renderFieldsTable() {
    const tbody = document.getElementById('fieldsTbody');
    if (!jiraFieldsCatalog.length) {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;">No se cargaron campos de Jira todavía.</td></tr>';
        return;
    }

    let h = '';
    jiraFieldsCatalog.forEach(f => {
        const existing = currentBoardMapping.find(m => m.field_id === f.id);
        const role = existing ? existing.role : 'none';
        const checked = existing && existing.include_in_body ? 'checked' : '';
        const fNameSafe = (f.name || '').toLowerCase();

        h += `<tr class="field-row" data-name="${fNameSafe}">
            <td><strong>${f.name}</strong></td>
            <td><code>${f.id}</code></td>
            <td>
                <select class="field-role-select" data-fid="${f.id}" data-fname="${f.name}">
                    <option value="none" ${role === 'none' ? 'selected' : ''}>-- No usar para cálculo --</option>
                    <option value="real_start" ${role === 'real_start' ? 'selected' : ''}>🟢 Fecha Inicio Real (Start date)</option>
                    <option value="real_end" ${role === 'real_end' ? 'selected' : ''}>🔴 Fecha Fin Real (End date)</option>
                    <option value="exp_start" ${role === 'exp_start' ? 'selected' : ''}>📅 Fecha Inicio Esperada</option>
                    <option value="exp_end" ${role === 'exp_end' ? 'selected' : ''}>📅 Fecha Fin Esperada</option>
                    <option value="story_points" ${role === 'story_points' ? 'selected' : ''}>🔢 Story Points / Puntos</option>
                </select>
            </td>
            <td style="text-align:center;">
                <input type="checkbox" class="field-body-check" data-fid="${f.id}" ${checked}>
            </td>
        </tr>`;
    });
    tbody.innerHTML = h;
}

function filterFieldsTable() {
    const q = (document.getElementById('fieldSearch').value || '').toLowerCase();
    document.querySelectorAll('.field-row').forEach(tr => {
        const rowName = tr.getAttribute('data-name') || '';
        tr.style.display = rowName.includes(q) ? '' : 'none';
    });
}

function onBoardSelect() {
    const sel = document.getElementById('b_select');
    const opt = sel.options[sel.selectedIndex];
    if (opt && opt.value) {
        document.getElementById('b_name').value = opt.getAttribute('data-name') || '';
    }
}

function editBoard(bJsonStr) {
    const b = JSON.parse(decodeURIComponent(bJsonStr));
    document.getElementById('edit_board_db_id').value = b.id;
    document.getElementById('boardFormTitle').innerText = '✏️ Editando Tablero: ' + b.board_name;
    document.getElementById('b_name').value = b.board_name;
    document.getElementById('b_jql').value = b.custom_jql;
    document.getElementById('b_hours').value = b.hours_per_sp;
    document.getElementById('b_select').value = b.board_id || '';

    currentBoardMapping = b.fields_mapping || [];
    renderFieldsTable();
    document.getElementById('boardFormTitle').scrollIntoView({ behavior: 'smooth' });
}

function cancelBoardEdit() {
    document.getElementById('edit_board_db_id').value = '';
    document.getElementById('boardFormTitle').innerText = '➕ Configurar Tablero';
    document.getElementById('b_name').value = '';
    document.getElementById('b_jql').value = 'assignee = currentUser() AND statusCategory != Done';
    document.getElementById('b_hours').value = 4;
    currentBoardMapping = [];
    renderFieldsTable();
}

function saveBoardConfig() {
    const mapping = [];
    document.querySelectorAll('.field-role-select').forEach(sel => {
        const fid = sel.getAttribute('data-fid');
        const fname = sel.getAttribute('data-fname');
        const role = sel.value;
        const chk = document.querySelector(`.field-body-check[data-fid="${fid}"]`);
        const inc = chk ? chk.checked : false;

        if (role !== 'none' || inc) {
            mapping.push({ field_id: fid, field_name: fname, role: role, include_in_body: inc });
        }
    });

    const bName = document.getElementById('b_name').value.trim();
    if (!bName) {
        alert('Debes ingresar un nombre para el tablero.');
        return;
    }

    const editId = document.getElementById('edit_board_db_id').value;
    const payload = {
        id: editId ? parseInt(editId) : null,
        client_id: activeClientId,
        board_id: parseInt(document.getElementById('b_select').value) || null,
        board_name: bName,
        custom_jql: document.getElementById('b_jql').value,
        hours_per_sp: parseInt(document.getElementById('b_hours').value) || 4,
        fields_mapping: mapping
    };

    fetch('/api/boards', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
    }).then(() => {
        alert('Configuración del tablero guardada correctamente.');
        cancelBoardEdit();
        loadBoards();
    });
}

function deleteBoard(id) {
    if (confirm('¿Eliminar tablero?')) {
        fetch('/api/boards/' + id, { method: 'DELETE' }).then(() => loadBoards());
    }
}

function loadLogs() {
    const filterVal = document.getElementById('logFilter').value;
    fetch(`/api/logs?filter=${encodeURIComponent(filterVal)}`)
        .then(r => r.json())
        .then(data => {
            const box = document.getElementById('logBox');
            box.textContent = data.logs.join('');
            box.scrollTop = box.scrollHeight;
        })
        .catch(e => console.error("Error al cargar logs:", e));
}

function filterLogs() {
    clearTimeout(logTimer);
    logTimer = setTimeout(loadLogs, 300);
}

window.onload = function () {
    loadAppSettings();
    loadClients();
};