const YEAR_FIELD = 'año';

const loginPanel = document.querySelector('#login-panel');
const catalogPanel = document.querySelector('#catalog-panel');
const loginForm = document.querySelector('#login-form');
const movieForm = document.querySelector('#movie-form');
const movieList = document.querySelector('#movie-list');
const emptyState = document.querySelector('#empty-state');
const statusMessage = document.querySelector('#status');
const formTitle = document.querySelector('#form-title');
const saveButton = document.querySelector('#save-button');
const cancelEditButton = document.querySelector('#cancel-edit');

let token = '';
let editingMovieId = null;
let movies = [];

document.querySelector('#api-origin').textContent = window.location.origin;

function showStatus(message, isError = false) {
  statusMessage.textContent = message;
  statusMessage.classList.toggle('error', isError);
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (options.body) {
    headers.set('Content-Type', 'application/json');
  }

  let response;
  try {
    response = await fetch(`${window.location.origin}${path}`, { ...options, headers });
  } catch {
    throw new Error('No se pudo conectar con la API. Revisa la URL y la configuración CORS.');
  }

  const responseText = await response.text();
  let data;
  try {
    data = responseText ? JSON.parse(responseText) : null;
  } catch {
    data = responseText;
  }

  if (!response.ok) {
    const detail = data && typeof data === 'object'
      ? data.detail || data.message
      : data;
    throw new Error(detail || `La API respondió con el estado ${response.status}.`);
  }
  return data;
}

function resetMovieForm() {
  editingMovieId = null;
  movieForm.reset();
  document.querySelector('#year').value = '2023';
  formTitle.textContent = 'Añadir película';
  saveButton.textContent = 'Guardar película';
  cancelEditButton.hidden = true;
}

function renderMovies() {
  movieList.replaceChildren();
  emptyState.hidden = movies.length > 0;

  for (const movie of movies) {
    const row = document.createElement('tr');
    const values = [
      movie.titulo,
      movie[YEAR_FIELD],
      movie.categoria,
      Number(movie.rating).toFixed(1),
    ];

    for (const value of values) {
      const cell = document.createElement('td');
      cell.textContent = value ?? '';
      row.append(cell);
    }

    const actionsCell = document.createElement('td');
    const actions = document.createElement('div');
    actions.className = 'row-actions';

    const editButton = document.createElement('button');
    editButton.type = 'button';
    editButton.className = 'button-secondary';
    editButton.textContent = 'Editar';
    editButton.addEventListener('click', () => startEditing(movie));

    const deleteButton = document.createElement('button');
    deleteButton.type = 'button';
    deleteButton.className = 'delete-button';
    deleteButton.textContent = 'Eliminar';
    deleteButton.addEventListener('click', () => deleteMovie(movie));

    actions.append(editButton, deleteButton);
    actionsCell.append(actions);
    row.append(actionsCell);
    movieList.append(row);
  }
}

async function loadMovies() {
  movies = await request('/movies');
  renderMovies();
}

function startEditing(movie) {
  editingMovieId = movie.id;
  movieForm.elements.titulo.value = movie.titulo ?? '';
  movieForm.elements.descripcion.value = movie.descripcion ?? '';
  movieForm.elements.year.value = movie[YEAR_FIELD] ?? '';
  movieForm.elements.rating.value = movie.rating ?? '';
  movieForm.elements.categoria.value = movie.categoria ?? '';
  formTitle.textContent = `Editar película #${movie.id}`;
  saveButton.textContent = 'Guardar cambios';
  cancelEditButton.hidden = false;
  movieForm.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function moviePayload() {
  const formData = new FormData(movieForm);
  return {
    titulo: formData.get('titulo').trim(),
    descripcion: formData.get('descripcion').trim(),
    [YEAR_FIELD]: Number(formData.get('year')),
    rating: Number(formData.get('rating')),
    categoria: formData.get('categoria').trim(),
  };
}

loginForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  showStatus('');
  const formData = new FormData(loginForm);
  try {
    const result = await request('/login', {
      method: 'POST',
      body: JSON.stringify({
        email: formData.get('email'),
        password: formData.get('password'),
      }),
    });
    token = typeof result === 'string' ? result : result.access_token;
    if (!token) {
      throw new Error('La respuesta de inicio de sesión no incluye un JWT.');
    }
    await loadMovies();
    loginPanel.hidden = true;
    catalogPanel.hidden = false;
    showStatus('Sesión iniciada correctamente.');
  } catch (error) {
    token = '';
    showStatus(error.message, true);
  }
});

movieForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  showStatus('');
  const isEditing = editingMovieId !== null;
  const path = isEditing ? `/movies/${editingMovieId}` : '/movies';
  try {
    await request(path, {
      method: isEditing ? 'PUT' : 'POST',
      body: JSON.stringify(moviePayload()),
    });
    resetMovieForm();
    await loadMovies();
    showStatus(isEditing ? 'Película actualizada.' : 'Película añadida.');
  } catch (error) {
    showStatus(error.message, true);
  }
});

async function deleteMovie(movie) {
  if (!window.confirm(`¿Eliminar "${movie.titulo}"?`)) {
    return;
  }
  showStatus('');
  try {
    await request(`/movies/${movie.id}`, { method: 'DELETE' });
    await loadMovies();
    showStatus('Película eliminada.');
  } catch (error) {
    showStatus(error.message, true);
  }
}

document.querySelector('#refresh-button').addEventListener('click', async () => {
  showStatus('');
  try {
    await loadMovies();
    showStatus('Catálogo actualizado.');
  } catch (error) {
    showStatus(error.message, true);
  }
});

cancelEditButton.addEventListener('click', resetMovieForm);

document.querySelector('#logout-button').addEventListener('click', () => {
  token = '';
  movies = [];
  renderMovies();
  resetMovieForm();
  catalogPanel.hidden = true;
  loginPanel.hidden = false;
  loginForm.reset();
  showStatus('Sesión cerrada.');
});
