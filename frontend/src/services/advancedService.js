import apiClient from "./api";

export async function createInspection(payload) {
  const res = await apiClient.post("/advanced/inspections", payload);
  return res.data?.data;
}

export async function fetchBookingInspections(bookingId) {
  const res = await apiClient.get(`/advanced/inspections/booking/${bookingId}`);
  return res.data?.data || [];
}

export async function uploadInspectionImage(inspectionId, file, caption = "") {
  const formData = new FormData();
  formData.append("file", file);
  if (caption) formData.append("caption", caption);
  const res = await apiClient.post(`/advanced/inspections/${inspectionId}/images`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data?.data;
}

export async function downloadInspectionPdf(inspectionId) {
  const response = await apiClient.get(`/advanced/inspections/${inspectionId}/pdf`, {
    responseType: "blob",
  });
  const url = window.URL.createObjectURL(new Blob([response.data], { type: "application/pdf" }));
  const link = document.createElement("a");
  link.href = url;
  link.setAttribute("download", `inspection-${inspectionId}.pdf`);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}

export async function fetchMyLoyalty() {
  const res = await apiClient.get("/advanced/loyalty/me");
  return res.data?.data;
}

export async function submitReview(payload) {
  const res = await apiClient.post("/advanced/reviews", payload);
  return res.data?.data;
}

export async function createEmergencyRequest(payload) {
  const res = await apiClient.post("/advanced/emergencies", payload);
  return res.data?.data;
}

export async function fetchMyEmergencies() {
  const res = await apiClient.get("/advanced/emergencies/me");
  return res.data?.data || [];
}

export async function adminFetchEmergencies() {
  const res = await apiClient.get("/advanced/emergencies");
  return res.data?.data || [];
}

export async function adminUpdateEmergency(requestId, payload) {
  const res = await apiClient.patch(`/advanced/emergencies/${requestId}`, payload);
  return res.data?.data;
}

export async function fetchMaintenancePredictions() {
  const res = await apiClient.get("/advanced/maintenance-predictions");
  return res.data?.data || [];
}

export async function dispatchSmartReminders() {
  const res = await apiClient.post("/advanced/reminders/dispatch");
  return res.data?.data;
}

export async function fetchWeatherSuggestions(city) {
  const res = await apiClient.get("/advanced/weather-suggestions", { params: { city } });
  return res.data?.data;
}
