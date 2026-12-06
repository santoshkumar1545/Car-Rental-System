import apiClient from "./api";

export async function fetchHealthStatus() {
  const response = await apiClient.get("/health");
  return response.data;
}
