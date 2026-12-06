import apiClient from "./api";

export async function fetchCategories() {
  const res = await apiClient.get("/vehicles/categories");
  return res.data?.data || [];
}

export async function fetchLocations() {
  const res = await apiClient.get("/vehicles/locations");
  return res.data?.data || [];
}

export async function fetchFilterMeta() {
  const res = await apiClient.get("/vehicles/filters/meta");
  return res.data?.data;
}

export async function fetchVehicles(params = {}) {
  const cleanParams = Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== "" && v !== null && v !== undefined)
  );
  const res = await apiClient.get("/vehicles", { params: cleanParams });
  return res.data?.data || { items: [], total: 0, page: 1, page_size: 12 };
}

export async function fetchVehicleById(vehicleId) {
  const res = await apiClient.get(`/vehicles/${vehicleId}`);
  return res.data?.data;
}

export async function compareVehicles(vehicleIds, priority = "balanced") {
  const res = await apiClient.get("/vehicles/compare", {
    params: {
      vehicle_ids: vehicleIds.join(","),
      priority,
    },
  });
  return res.data?.data;
}

export async function fetchMyFavouriteIds() {
  const res = await apiClient.get("/vehicles/favourites/me");
  return res.data?.data || [];
}

export async function toggleVehicleFavourite(vehicleId) {
  const res = await apiClient.post(`/vehicles/${vehicleId}/favourite`);
  return res.data?.data?.is_favourite;
}

export async function createVehicle(payload) {
  const res = await apiClient.post("/vehicles", payload);
  return res.data?.data;
}

export async function updateVehicle(vehicleId, payload) {
  const res = await apiClient.put(`/vehicles/${vehicleId}`, payload);
  return res.data?.data;
}

export async function updateVehicleAvailability(vehicleId, availabilityStatus) {
  const res = await apiClient.patch(`/vehicles/${vehicleId}/availability`, {
    availability_status: availabilityStatus,
  });
  return res.data?.data;
}

export async function deleteVehicle(vehicleId) {
  const res = await apiClient.delete(`/vehicles/${vehicleId}`);
  return res.data;
}

export async function uploadVehicleImage(vehicleId, file, isPrimary = false) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("is_primary", String(isPrimary));
  const res = await apiClient.post(`/vehicles/${vehicleId}/images`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data?.data;
}

export async function addVehicleImageUrl(vehicleId, payload) {
  const res = await apiClient.post(`/vehicles/${vehicleId}/images/url`, payload);
  return res.data?.data;
}

export async function deleteVehicleImage(vehicleId, imageId) {
  const res = await apiClient.delete(`/vehicles/${vehicleId}/images/${imageId}`);
  return res.data;
}
