const form = document.getElementById('predict-form');
const errorBox = document.getElementById('error');
const results = document.getElementById('results');
const summary = document.getElementById('summary');
const scheduleBody = document.getElementById('schedule-body');
const usersList = document.getElementById('users-list');
const addUserButton = document.getElementById('add-user');

function metric(label, value) {
  const el = document.createElement('div');
  el.className = 'metric';
  el.innerHTML = `<strong>${label}</strong><span>${value}</span>`;
  return el;
}

function addUserRow(user = { name: '', lapTimeSeconds: 105, fuelUsagePerLapLiters: 2.65 }) {
  const row = document.createElement('div');
  row.className = 'user-row';
  row.innerHTML = `
    <input class="user-input" type="text" placeholder="User name" value="${user.name}">
    <input class="user-lap" type="number" min="30" step="0.1" value="${user.lapTimeSeconds}">
    <input class="user-fuel" type="number" min="0.1" step="0.01" value="${user.fuelUsagePerLapLiters}">
    <button type="button" class="secondary remove-user">Remove</button>
  `;

  row.querySelector('.remove-user').addEventListener('click', () => {
    row.remove();
    if (!usersList.children.length) {
      addUserRow({ name: 'User 1', lapTimeSeconds: 105, fuelUsagePerLapLiters: 2.65 });
    }
  });

  usersList.appendChild(row);
}

addUserButton.addEventListener('click', () => addUserRow());

function collectUsers() {
  return Array.from(document.querySelectorAll('.user-row')).map((row) => ({
    name: row.querySelector('.user-input').value.trim(),
    lapTimeSeconds: row.querySelector('.user-lap').value,
    fuelUsagePerLapLiters: row.querySelector('.user-fuel').value,
  }));
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  errorBox.classList.add('hidden');
  results.classList.add('hidden');

  const data = Object.fromEntries(new FormData(form).entries());
  data.users = collectUsers();

  const response = await fetch('/api/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });

  const payload = await response.json();

  if (!payload.ok) {
    errorBox.textContent = payload.error || 'Prediction failed.';
    errorBox.classList.remove('hidden');
    return;
  }

  summary.innerHTML = '';
  scheduleBody.innerHTML = '';

  const s = payload.summary;
  summary.append(
    metric('Total Laps', s.totalLaps),
    metric('Total Stints', s.stintCount),
    metric('Pit Stops', s.pitStops),
    metric('User Count', s.userCount),
    metric('Fuel Capacity', `${s.fuelCapacityLiters} L`),
    metric('Fuel Needed', `${s.totalFuelLiters} L`),
    metric('Pit Time', s.totalPitTime),
    metric('Predicted Time', s.predictedFinishWithoutTraffic)
  );

  payload.schedule.forEach((row) => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${row.stint}</td>
      <td>${row.user}</td>
      <td>${row.lapTimeSeconds}s</td>
      <td>${row.fuelUsagePerLapLiters}L</td>
      <td>${row.laps}</td>
      <td>${row.start}</td>
      <td>${row.end}</td>
      <td>${row.fuelNeededLiters}</td>
      <td>${row.refuelLiters}</td>`;
    scheduleBody.appendChild(tr);
  });

  results.classList.remove('hidden');
});

addUserRow({ name: 'User 1', lapTimeSeconds: 105, fuelUsagePerLapLiters: 2.65 });
addUserRow({ name: 'User 2', lapTimeSeconds: 106.5, fuelUsagePerLapLiters: 2.7 });
form.dispatchEvent(new Event('submit'));
