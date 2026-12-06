import apiClient from "./api";

export async function registerUser(payload) {
  const response = await apiClient.post("/auth/register", payload);
  return response.data;
}

export async function loginUser(payload) {
  const response = await apiClient.post("/auth/login", payload);
  return response.data;
}

export async function fetchGoogleAuthConfig() {
  const response = await apiClient.get("/auth/google/config");
  return response.data;
}

export async function loginWithGoogleToken(idToken) {
  const response = await apiClient.post("/auth/google", { id_token: idToken });
  return response.data;
}

export async function logoutUser() {
  try {
    await apiClient.post("/auth/logout");
  } catch {
    // Ignore network/expired errors on client logout
  }
}

export async function verifyEmailToken(token) {
  const response = await apiClient.post("/auth/verify-email", { token });
  return response.data;
}

export async function resendVerificationEmail(email) {
  const response = await apiClient.post("/auth/resend-verification", { email });
  return response.data;
}

export async function forgotPassword(email) {
  const response = await apiClient.post("/auth/forgot-password", { email });
  return response.data;
}

export async function resetPassword(payload) {
  const response = await apiClient.post("/auth/reset-password", payload);
  return response.data;
}

export async function fetchMyProfile() {
  const response = await apiClient.get("/users/me");
  return response.data;
}

export async function updateMyProfile(payload) {
  const response = await apiClient.put("/users/me/profile", payload);
  return response.data;
}

export async function uploadDrivingLicence(file) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await apiClient.post("/users/me/licence-upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}
