import apiClient from "./api";

export async function fetchAiRecommendations(payload) {
  const res = await apiClient.post("/ai/recommendations", payload);
  return res.data?.data;
}

export async function askRentalAssistant(payload) {
  const res = await apiClient.post("/ai/assistant", payload);
  return res.data?.data;
}
