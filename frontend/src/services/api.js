
import axios from "axios";

// FastAPI backend configuration
const API = axios.create({
  baseURL: "http://127.0.0.1:8001",
});

// Upload X-ray image
export const uploadXray = async (file) => {
  const formData = new FormData();

  formData.append("file", file);

  const response = await API.post("/upload-xray", formData);

  return response.data;
};

// Generate AI description
export const analyzeXray = async (uploadId) => {
  const response = await API.post(`/analyze/${uploadId}`);

  return response.data;
};

// Retrieve one previous analysis
export const getAnalysis = async (uploadId) => {
  const response = await API.get(`/analysis/${uploadId}`);

  return response.data;
};

// Retrieve all analyses from MongoDB
export const getAllAnalyses = async () => {
  const response = await API.get("/analyses");

  return response.data;
};

// Retrieve original X-ray image
export const getXrayImage = async (uploadId) => {
  const response = await API.get(`/image/${uploadId}`, {
    responseType: "blob",
  });

  return response.data;
};

// Export API instance
export default API;
