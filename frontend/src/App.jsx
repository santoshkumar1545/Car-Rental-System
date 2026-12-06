import { Suspense, lazy } from "react";
import { Loader2 } from "lucide-react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import RentalAssistantWidget from "./components/RentalAssistantWidget";
import { AppProvider } from "./context/AppContext";
import { AuthProvider } from "./context/AuthContext";
import { ComparisonProvider } from "./context/ComparisonContext";
import { ThemeProvider } from "./context/ThemeContext";

const AdminAnalyticsPage = lazy(() => import("./pages/AdminAnalyticsPage"));
const AdminBookingsPage = lazy(() => import("./pages/AdminBookingsPage"));
const AdminDashboardPage = lazy(() => import("./pages/AdminDashboardPage"));
const AdminPricingRulesPage = lazy(() => import("./pages/AdminPricingRulesPage"));
const AdminVehiclesPage = lazy(() => import("./pages/AdminVehiclesPage"));
const BookingConfirmationPage = lazy(() => import("./pages/BookingConfirmationPage"));
const BookingHistoryPage = lazy(() => import("./pages/BookingHistoryPage"));
const BookingPage = lazy(() => import("./pages/BookingPage"));
const CustomerDashboardPage = lazy(() => import("./pages/CustomerDashboardPage"));
const CustomerSupportAndLoyaltyPage = lazy(() =>
  import("./pages/CustomerSupportAndLoyaltyPage")
);
const ForgotPasswordPage = lazy(() => import("./pages/ForgotPasswordPage"));
const InspectionPage = lazy(() => import("./pages/InspectionPage"));
const InvoicePage = lazy(() => import("./pages/InvoicePage"));
const LandingPage = lazy(() => import("./pages/LandingPage"));
const LoginPage = lazy(() => import("./pages/LoginPage"));
const PaymentPage = lazy(() => import("./pages/PaymentPage"));
const ProfileCompletionPage = lazy(() => import("./pages/ProfileCompletionPage"));
const ProfileSettingsPage = lazy(() => import("./pages/ProfileSettingsPage"));
const RecommendationsPage = lazy(() => import("./pages/RecommendationsPage"));
const RegisterPage = lazy(() => import("./pages/RegisterPage"));
const ResetPasswordPage = lazy(() => import("./pages/ResetPasswordPage"));
const SetupStatusPage = lazy(() => import("./pages/SetupStatusPage"));
const TripCalculatorPage = lazy(() => import("./pages/TripCalculatorPage"));
const VehicleComparePage = lazy(() => import("./pages/VehicleComparePage"));
const VehicleDetailsPage = lazy(() => import("./pages/VehicleDetailsPage"));
const VehiclesPage = lazy(() => import("./pages/VehiclesPage"));
const VerifyEmailPage = lazy(() => import("./pages/VerifyEmailPage"));

function PageLoader() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-950 text-slate-300">
      <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
      Loading DriveEase...
    </div>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <AppProvider>
      <AuthProvider>
        <ComparisonProvider>
          <BrowserRouter>
            <Suspense fallback={<PageLoader />}>
              <Routes>
                <Route path="/" element={<LandingPage />} />
                <Route path="/status" element={<SetupStatusPage />} />
                <Route path="/cars" element={<VehiclesPage />} />
                <Route path="/cars/:id" element={<VehicleDetailsPage />} />
                <Route path="/compare" element={<VehicleComparePage />} />
                <Route path="/trip-calculator" element={<TripCalculatorPage />} />
                <Route path="/recommendations" element={<RecommendationsPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/forgot-password" element={<ForgotPasswordPage />} />
                <Route path="/reset-password" element={<ResetPasswordPage />} />
                <Route path="/verify-email" element={<VerifyEmailPage />} />
                <Route
                  path="/book/:vehicleId"
                  element={
                    <ProtectedRoute>
                      <BookingPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/bookings/:id/confirmation"
                  element={
                    <ProtectedRoute>
                      <BookingConfirmationPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/bookings/:id/pay"
                  element={
                    <ProtectedRoute>
                      <PaymentPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/bookings/:id/invoice"
                  element={
                    <ProtectedRoute>
                      <InvoicePage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/bookings/:id/inspection"
                  element={
                    <ProtectedRoute>
                      <InspectionPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/rewards-support"
                  element={
                    <ProtectedRoute>
                      <CustomerSupportAndLoyaltyPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/dashboard"
                  element={
                    <ProtectedRoute>
                      <CustomerDashboardPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/bookings"
                  element={
                    <ProtectedRoute>
                      <BookingHistoryPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/complete-profile"
                  element={
                    <ProtectedRoute>
                      <ProfileCompletionPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/profile"
                  element={
                    <ProtectedRoute requireProfileCompleted>
                      <ProfileSettingsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/admin"
                  element={
                    <ProtectedRoute allowedRoles={["admin"]}>
                      <AdminDashboardPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/admin/analytics"
                  element={
                    <ProtectedRoute allowedRoles={["admin"]}>
                      <AdminAnalyticsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/admin/vehicles"
                  element={
                    <ProtectedRoute allowedRoles={["admin"]}>
                      <AdminVehiclesPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/admin/bookings"
                  element={
                    <ProtectedRoute allowedRoles={["admin"]}>
                      <AdminBookingsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/admin/pricing"
                  element={
                    <ProtectedRoute allowedRoles={["admin"]}>
                      <AdminPricingRulesPage />
                    </ProtectedRoute>
                  }
                />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Suspense>
            <RentalAssistantWidget />
          </BrowserRouter>
        </ComparisonProvider>
      </AuthProvider>
    </AppProvider>
    </ThemeProvider>
  );
}
