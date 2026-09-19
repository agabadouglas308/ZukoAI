import axios from 'axios';

// IMPORTANT: do NOT set a default Content-Type.
// Axios picks the right one automatically:
//   - JSON object   -> application/json
//   - FormData      -> multipart/form-data with boundary
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
});

export default api;
