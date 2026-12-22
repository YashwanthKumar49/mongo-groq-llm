
import axios from "axios";

// FastAPI backend configuration
const API = axios.create({
  baseURL: "http://127.0.0.1:8001",
});

// ----------------------------------
// JWT token management
// ----------------------------------

const TOKEN_KEY = "pulmovision_access_token";

export const saveToken = (token) => {
  localStorage.setItem(TOKEN_KEY, token);
};

export const getToken = () => {
  return localStorage.getItem(TOKEN_KEY);
};

export const removeToken = () => {
  localStorage.removeItem(TOKEN_KEY);
};

// ----------------------------------
// Automatically attach JWT token
// ----------------------------------

API.interceptors.request.use(
  (config) => {
    const token = getToken();

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  },
  (error) => Promise.reject(error)
);

// ----------------------------------
// Authentication APIs
// ----------------------------------

export const registerUser = async (userData) => {
  const response = await API.post("/auth/register", userData);
  return response.data;
};

export const loginUser = async (credentials) => {
  const response = await API.post("/auth/login", credentials);
  return response.data;
};

export const getCurrentUser = async () => {
  const response = await API.get("/auth/me");
  return response.data;
};

// ----------------------------------
// X-ray APIs
// ----------------------------------

export const uploadXray = async (file) => {
  const formData = new FormData();
  formData.append("file", file);

  const response = await API.post("/upload-xray", formData);
  return response.data;
};

export const analyzeXray = async (uploadId) => {
  const response = await API.post(`/analyze/${uploadId}`);
  return response.data;
};

export const getAnalysis = async (uploadId) => {
  const response = await API.get(`/analysis/${uploadId}`);
  return response.data;
};

export const getAllAnalyses = async () => {
  const response = await API.get("/analyses");
  return response.data;
};

export const getXrayImage = async (uploadId) => {
  const response = await API.get(`/image/${uploadId}`, {
    responseType: "blob",
  });

  return response.data;
};

// Export API instance
export default API;
