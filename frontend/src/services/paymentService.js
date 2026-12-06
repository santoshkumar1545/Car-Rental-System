import apiClient from "./api";

export async function createRazorpayOrder(bookingId, paymentMethod = "UPI") {
  const res = await apiClient.post("/payments/create-order", {
    booking_id: bookingId,
    payment_method: paymentMethod,
  });
  return res.data?.data;
}

export async function verifyRazorpayPayment(payload) {
  const res = await apiClient.post("/payments/verify", payload);
  return res.data?.data;
}

export async function recordPaymentFailure(payload) {
  const res = await apiClient.post("/payments/record-failure", payload);
  return res.data?.data;
}

export async function fetchMyPayments() {
  const res = await apiClient.get("/payments/me");
  return res.data?.data || [];
}

export async function fetchMyInvoices() {
  const res = await apiClient.get("/payments/invoices/me");
  return res.data?.data || [];
}

export async function fetchInvoiceByBooking(bookingId) {
  const res = await apiClient.get(`/payments/invoices/${bookingId}`);
  return res.data?.data;
}

async function triggerBlobDownload(url, fallbackFilename) {
  const response = await apiClient.get(url, { responseType: "blob" });
  const blobUrl = window.URL.createObjectURL(new Blob([response.data], { type: "application/pdf" }));
  const link = document.createElement("a");
  link.href = blobUrl;
  link.setAttribute("download", fallbackFilename);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(blobUrl);
}

export async function downloadInvoicePdf(bookingId, filename = `invoice-${bookingId}.pdf`) {
  await triggerBlobDownload(`/payments/invoices/${bookingId}/pdf`, filename);
}

export async function downloadAgreementPdf(bookingId, filename = `agreement-${bookingId}.pdf`) {
  await triggerBlobDownload(`/payments/agreements/${bookingId}/pdf`, filename);
}
