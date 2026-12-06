import { useCallback, useEffect, useState } from "react";
import {
  BarChart3,
  Car,
  CheckCircle2,
  CreditCard,
  Loader2,
  ShieldCheck,
  Users,
  Wrench,
} from "lucide-react";
import { Link } from "react-router-dom";
import Navbar from "../components/Navbar";
import { extractApiError } from "../services/api";
import {
  adminFetchEmergencies,
  adminUpdateEmergency,
  dispatchSmartReminders,
  fetchMaintenancePredictions,
} from "../services/advancedService";
import {
  adminRefundPayment,
  fetchAdminAnalytics,
  fetchAdminCustomers,
  fetchAdminFinance,
  fetchCustomerBookingHistory,
  fetchMaintenanceRecords,
  scheduleMaintenance,
  updateCustomerStatus,
  updateMaintenance,
  verifyCustomerLicence,
} from "../services/adminService";
import { fetchVehicles } from "../services/vehicleService";

export default function AdminDashboardPage() {
  const [tab, setTab] = useState("overview");
  const [analytics, setAnalytics] = useState(null);
  const [customers, setCustomers] = useState([]);
  const [finance, setFinance] = useState(null);
  const [maintenance, setMaintenance] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [emergencies, setEmergencies] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [selectedCustomerBookings, setSelectedCustomerBookings] = useState(null);

  const [maintForm, setMaintForm] = useState({
    vehicle_id: "",
    service_type: "Periodic Service",
    odometer_at_service: "15000",
    next_service_km: "25000",
    service_cost: "4500",
    service_date: new Date().toISOString().slice(0, 10),
    status: "Scheduled",
    performed_by: "DriveEase Service Center",
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [ana, custs, fin, maint, carsPage, preds, ems] = await Promise.all([
        fetchAdminAnalytics(),
        fetchAdminCustomers(),
        fetchAdminFinance(),
        fetchMaintenanceRecords(),
        fetchVehicles({ page_size: 50 }),
        fetchMaintenancePredictions().catch(() => []),
        adminFetchEmergencies().catch(() => []),
      ]);
      setAnalytics(ana);
      setCustomers(custs);
      setFinance(fin);
      setMaintenance(maint);
      setPredictions(preds);
      setEmergencies(ems);
      const carItems = carsPage.items || [];
      setVehicles(carItems);
      if (carItems.length && !maintForm.vehicle_id) {
        setMaintForm((p) => ({ ...p, vehicle_id: String(carItems[0].id) }));
      }
    } catch (err) {
      setError(extractApiError(err, "Unable to load admin dashboard."));
    } finally {
      setLoading(false);
    }
  }, [maintForm.vehicle_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleVerifyLicence = async (userId, current) => {
    setError("");
    try {
      await verifyCustomerLicence(userId, !current);
      setNotice("Customer driving licence verification updated.");
      await loadAll();
    } catch (err) {
      setError(extractApiError(err, "Unable to update licence verification."));
    }
  };

  const handleToggleAccount = async (userId, current) => {
    setError("");
    await updateCustomerStatus(userId, !current);
    setNotice("Customer account status updated.");
    await loadAll();
  };

  const handleViewCustomerBookings = async (customer) => {
    const history = await fetchCustomerBookingHistory(customer.id);
    setSelectedCustomerBookings({ customer, history });
  };

  const handleScheduleMaint = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await scheduleMaintenance({
        ...maintForm,
        vehicle_id: Number(maintForm.vehicle_id),
        odometer_at_service: Number(maintForm.odometer_at_service),
        next_service_km: Number(maintForm.next_service_km),
        service_cost: Number(maintForm.service_cost),
      });
      setNotice("Maintenance record scheduled.");
      await loadAll();
    } catch (err) {
      setError(extractApiError(err, "Failed to schedule maintenance."));
    }
  };

  const handleCompleteMaint = async (id) => {
    await updateMaintenance(id, { status: "Completed" });
    setNotice("Maintenance marked completed and vehicle restored to Available.");
    await loadAll();
  };

  const handleRefund = async (paymentId) => {
    setError("");
    try {
      await adminRefundPayment(paymentId, { notes: "Admin dashboard refund" });
      setNotice("Refund processed via Razorpay.");
      await loadAll();
    } catch (err) {
      setError(extractApiError(err, "Unable to process refund."));
    }
  };

  const handleDispatchReminders = async () => {
    const res = await dispatchSmartReminders();
    setNotice(`Dispatched ${res.total_created} smart reminder notifications.`);
  };

  const handleEmergencyStatus = async (id, status) => {
    await adminUpdateEmergency(id, { status, assigned_responder: "DriveEase Roadside Unit" });
    setNotice(`Emergency #${id} marked ${status}.`);
    await loadAll();
  };

  const inputClass =
    "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white";

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100">
        <Navbar />
        <div className="flex items-center justify-center py-24 text-slate-400">
          <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
          Loading Admin Control Center...
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
              DriveEase Operations
            </span>
            <h1 className="mt-1 text-3xl font-bold text-white">Administrator Dashboard</h1>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/admin/vehicles"
              className="rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:border-blue-500"
            >
              Manage Fleet
            </Link>
            <Link
              to="/admin/bookings"
              className="rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:border-blue-500"
            >
              Manage Bookings
            </Link>
            <Link
              to="/admin/pricing"
              className="rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:border-blue-500"
            >
              Pricing Rules
            </Link>
            <Link
              to="/admin/analytics"
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
            >
              <BarChart3 className="h-4 w-4" />
              Analytics Charts
            </Link>
            <button
              type="button"
              onClick={handleDispatchReminders}
              className="rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-500"
            >
              Dispatch Reminders
            </button>
          </div>
        </div>

        {error && (
          <div className="mt-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            {error}
          </div>
        )}
        {notice && (
          <div className="mt-5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
            {notice}
          </div>
        )}

        {analytics && (
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
              <p className="text-xs uppercase text-slate-400">Total Customers</p>
              <p className="mt-2 text-3xl font-extrabold text-white">
                {analytics.total_registered_users}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
              <p className="text-xs uppercase text-slate-400">Available / Total Fleet</p>
              <p className="mt-2 text-3xl font-extrabold text-emerald-400">
                {analytics.available_vehicles}{" "}
                <span className="text-lg font-medium text-slate-400">
                  / {analytics.total_vehicles}
                </span>
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
              <p className="text-xs uppercase text-slate-400">Fleet Utilization</p>
              <p className="mt-2 text-3xl font-extrabold text-blue-400">
                {analytics.vehicle_utilization_percent}%
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
              <p className="text-xs uppercase text-slate-400">Net Revenue</p>
              <p className="mt-2 text-3xl font-extrabold text-white">
                ₹{Number(analytics.net_revenue).toLocaleString("en-IN")}
              </p>
            </div>
          </div>
        )}

        <div className="mt-8 flex flex-wrap gap-2 border-b border-slate-800 pb-4">
          {[
            { id: "overview", label: "Overview", icon: Car },
            { id: "customers", label: "Customers & Licences", icon: Users },
            { id: "finance", label: "Financial Ledger", icon: CreditCard },
            { id: "maintenance", label: "Maintenance & Predictions", icon: Wrench },
            { id: "emergencies", label: `Emergencies (${emergencies.filter((e) => e.status === "Open").length})`, icon: ShieldCheck },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id)}
                className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
                  tab === item.id
                    ? "bg-blue-600 text-white"
                    : "border border-slate-800 bg-slate-900 text-slate-300 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </div>

        {tab === "overview" && analytics && (
          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <h2 className="text-lg font-bold text-white">Most Rented Vehicles</h2>
              {analytics.most_rented_vehicles.length === 0 ? (
                <p className="mt-3 text-sm text-slate-500">No completed or active rentals yet.</p>
              ) : (
                <div className="mt-4 space-y-3">
                  {analytics.most_rented_vehicles.map((item) => (
                    <div
                      key={item.vehicle_id}
                      className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-3 text-sm"
                    >
                      <div>
                        <p className="font-semibold text-white">{item.vehicle_name}</p>
                        <p className="text-xs text-slate-400">{item.registration_number}</p>
                      </div>
                      <div className="text-right">
                        <p className="font-bold text-blue-400">{item.bookings_count} trips</p>
                        <p className="text-xs text-slate-400">
                          ₹{Number(item.revenue).toLocaleString("en-IN")}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <h2 className="text-lg font-bold text-white">Operational Summary</h2>
              <div className="mt-4 space-y-3 text-sm">
                <div className="flex justify-between text-slate-300">
                  <span>Active Rentals</span>
                  <span className="font-bold text-white">{analytics.active_rentals}</span>
                </div>
                <div className="flex justify-between text-slate-300">
                  <span>Completed Rentals</span>
                  <span className="font-bold text-white">{analytics.completed_rentals}</span>
                </div>
                <div className="flex justify-between text-slate-300">
                  <span>Pending Reservations</span>
                  <span className="font-bold text-amber-300">{analytics.pending_bookings}</span>
                </div>
                <div className="flex justify-between text-slate-300">
                  <span>Vehicles in Maintenance</span>
                  <span className="font-bold text-rose-300">{analytics.maintenance_vehicles}</span>
                </div>
              </div>
            </div>
          </div>
        )}

        {tab === "customers" && (
          <div className="mt-6 space-y-6">
            <div className="overflow-x-auto rounded-2xl border border-slate-800 bg-slate-900/70">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 bg-slate-950/70 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Customer</th>
                    <th className="px-4 py-3">Driving Licence</th>
                    <th className="px-4 py-3">Loyalty / Trips</th>
                    <th className="px-4 py-3">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {customers.map((c) => (
                    <tr key={c.id}>
                      <td className="px-4 py-4">
                        <p className="font-semibold text-white">{c.full_name}</p>
                        <p className="text-xs text-slate-400">{c.email}</p>
                      </td>
                      <td className="px-4 py-4 text-xs">
                        <p className="text-slate-200">{c.driving_licence_number || "Not submitted"}</p>
                        <span
                          className={`inline-flex items-center gap-1 ${
                            c.is_licence_verified ? "text-emerald-400" : "text-amber-300"
                          }`}
                        >
                          <ShieldCheck className="h-3.5 w-3.5" />
                          {c.is_licence_verified ? "Verified" : "Unverified"}
                        </span>
                      </td>
                      <td className="px-4 py-4 text-xs text-slate-300">
                        {c.loyalty_tier} ({c.total_loyalty_points} pts) • {c.total_bookings} trips
                      </td>
                      <td className="px-4 py-4">
                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            onClick={() => handleVerifyLicence(c.id, c.is_licence_verified)}
                            className="rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-blue-300 hover:border-blue-500"
                          >
                            {c.is_licence_verified ? "Revoke Licence" : "Verify Licence"}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleToggleAccount(c.id, c.is_active)}
                            className="rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-slate-300"
                          >
                            {c.is_active ? "Deactivate" : "Activate"}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleViewCustomerBookings(c)}
                            className="rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-slate-300"
                          >
                            History
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {selectedCustomerBookings && (
              <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
                <div className="mb-3 flex justify-between">
                  <h3 className="font-bold text-white">
                    Booking History: {selectedCustomerBookings.customer.full_name}
                  </h3>
                  <button
                    type="button"
                    onClick={() => setSelectedCustomerBookings(null)}
                    className="text-xs text-slate-400"
                  >
                    Close
                  </button>
                </div>
                {selectedCustomerBookings.history.length === 0 ? (
                  <p className="text-xs text-slate-500">No bookings for this customer.</p>
                ) : (
                  <div className="space-y-2 text-xs">
                    {selectedCustomerBookings.history.map((b) => (
                      <div key={b.id} className="flex justify-between rounded-lg bg-slate-950 p-3">
                        <span>
                          {b.booking_code} — {b.vehicle?.brand} {b.vehicle?.model} ({b.status})
                        </span>
                        <span className="font-bold text-white">
                          ₹{Number(b.total_amount).toLocaleString("en-IN")}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {tab === "finance" && finance && (
          <div className="mt-6 space-y-6">
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
                <p className="text-xs uppercase text-slate-400">Gross Revenue</p>
                <p className="mt-1 text-2xl font-bold text-white">
                  ₹{Number(finance.total_gross_revenue).toLocaleString("en-IN")}
                </p>
              </div>
              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
                <p className="text-xs uppercase text-slate-400">Refunds Issued</p>
                <p className="mt-1 text-2xl font-bold text-rose-300">
                  ₹{Number(finance.total_refunds).toLocaleString("en-IN")}
                </p>
              </div>
              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
                <p className="text-xs uppercase text-slate-400">Outstanding Pending</p>
                <p className="mt-1 text-2xl font-bold text-amber-300">
                  ₹{Number(finance.outstanding_amount).toLocaleString("en-IN")}
                </p>
              </div>
            </div>

            <div className="overflow-x-auto rounded-2xl border border-slate-800 bg-slate-900/70">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 bg-slate-950/70 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Transaction</th>
                    <th className="px-4 py-3">Method</th>
                    <th className="px-4 py-3">Amount</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {finance.recent_payments.map((p) => (
                    <tr key={p.id}>
                      <td className="px-4 py-3 font-mono text-xs text-slate-200">
                        {p.transaction_id || p.gateway_order_id || `Payment #${p.id}`}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-300">
                        {p.payment_method || p.gateway}
                      </td>
                      <td className="px-4 py-3 font-semibold text-white">
                        ₹{Number(p.amount).toLocaleString("en-IN")}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-300">{p.status}</td>
                      <td className="px-4 py-3">
                        {p.status === "Success" && (
                          <button
                            type="button"
                            onClick={() => handleRefund(p.id)}
                            className="rounded-lg border border-rose-500/40 px-2.5 py-1 text-xs text-rose-300 hover:bg-rose-500/10"
                          >
                            Issue Refund
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {tab === "maintenance" && (
          <div className="mt-6 space-y-6">
            <form
              onSubmit={handleScheduleMaint}
              className="grid gap-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-6 sm:grid-cols-2 lg:grid-cols-4"
            >
              <div>
                <label className="text-xs uppercase text-slate-400">Vehicle</label>
                <select
                  value={maintForm.vehicle_id}
                  onChange={(e) => setMaintForm({ ...maintForm, vehicle_id: e.target.value })}
                  className={inputClass}
                >
                  {vehicles.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.brand} {v.model} ({v.registration_number})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs uppercase text-slate-400">Service Type</label>
                <input
                  type="text"
                  required
                  value={maintForm.service_type}
                  onChange={(e) => setMaintForm({ ...maintForm, service_type: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs uppercase text-slate-400">Service Date</label>
                <input
                  type="date"
                  required
                  value={maintForm.service_date}
                  onChange={(e) => setMaintForm({ ...maintForm, service_date: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs uppercase text-slate-400">Status</label>
                <select
                  value={maintForm.status}
                  onChange={(e) => setMaintForm({ ...maintForm, status: e.target.value })}
                  className={inputClass}
                >
                  <option value="Scheduled">Scheduled</option>
                  <option value="In Progress">In Progress</option>
                </select>
              </div>
              <div className="sm:col-span-2 lg:col-span-4">
                <button
                  type="submit"
                  className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500"
                >
                  Schedule Maintenance
                </button>
              </div>
            </form>

            <div className="space-y-3">
              <h3 className="text-sm font-bold uppercase tracking-wider text-slate-300">
                Predictive Maintenance Alerts
              </h3>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {predictions.map((p) => (
                  <div
                    key={p.vehicle_id}
                    className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-white">{p.vehicle_name}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 font-semibold ${
                          p.urgency === "Overdue"
                            ? "bg-rose-500/20 text-rose-300"
                            : p.urgency === "Due Soon"
                            ? "bg-amber-500/20 text-amber-300"
                            : "bg-emerald-500/15 text-emerald-300"
                        }`}
                      >
                        {p.urgency}
                      </span>
                    </div>
                    <p className="mt-1 text-slate-400">
                      Odometer: {p.odometer_km} km / Due: {p.next_service_due_km} km
                    </p>
                    <p className="mt-1 text-slate-300">{p.recommended_action}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-3">
              {maintenance.map((m) => (
                <div
                  key={m.id}
                  className="flex flex-col gap-3 rounded-2xl border border-slate-800 bg-slate-900/70 p-4 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div>
                    <p className="font-semibold text-white">
                      {m.vehicle_label} — {m.service_type}
                    </p>
                    <p className="text-xs text-slate-400">
                      Date: {m.service_date} • Status: {m.status} • Cost: ₹
                      {Number(m.service_cost).toLocaleString("en-IN")}
                    </p>
                  </div>
                  {m.status !== "Completed" && (
                    <button
                      type="button"
                      onClick={() => handleCompleteMaint(m.id)}
                      className="inline-flex items-center gap-1 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Mark Completed
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "emergencies" && (
          <div className="mt-6 space-y-3">
            {emergencies.length === 0 ? (
              <p className="text-sm text-slate-500">No roadside emergency requests logged.</p>
            ) : (
              emergencies.map((em) => (
                <div
                  key={em.id}
                  className="flex flex-col gap-3 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div>
                    <p className="font-bold text-white">
                      #{em.id} • {em.issue_type.replace("_", " ")} ({em.status})
                    </p>
                    <p className="text-xs text-slate-300">{em.location_text}</p>
                    <p className="text-xs text-slate-400">{em.description}</p>
                  </div>
                  <div className="flex gap-2">
                    {em.status === "Open" && (
                      <button
                        type="button"
                        onClick={() => handleEmergencyStatus(em.id, "Dispatched")}
                        className="rounded-xl bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white"
                      >
                        Dispatch Unit
                      </button>
                    )}
                    {em.status !== "Resolved" && (
                      <button
                        type="button"
                        onClick={() => handleEmergencyStatus(em.id, "Resolved")}
                        className="rounded-xl bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white"
                      >
                        Mark Resolved
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        )}
      </main>
    </div>
  );
}
