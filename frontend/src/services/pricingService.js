import apiClient from "./api";

export async function fetchPricingRules(activeOnly = false) {
  const res = await apiClient.get("/pricing/rules", { params: { active_only: activeOnly } });
  return res.data?.data || [];
}

export async function createPricingRule(payload) {
  const res = await apiClient.post("/pricing/rules", payload);
  return res.data?.data;
}

export async function togglePricingRule(ruleId) {
  const res = await apiClient.patch(`/pricing/rules/${ruleId}/toggle`);
  return res.data?.data;
}

export async function deletePricingRule(ruleId) {
  const res = await apiClient.delete(`/pricing/rules/${ruleId}`);
  return res.data;
}

export async function fetchDynamicQuote(payload) {
  const res = await apiClient.post("/pricing/quote", payload);
  return res.data?.data;
}

export async function calculateTripCost(payload) {
  const res = await apiClient.post("/pricing/trip-calculator", payload);
  return res.data?.data;
}
