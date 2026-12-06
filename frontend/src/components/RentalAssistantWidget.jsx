import { useState } from "react";
import { Bot, Loader2, MessageSquare, Send, Sparkles, X } from "lucide-react";
import { Link } from "react-router-dom";
import { extractApiError } from "../services/api";
import { askRentalAssistant } from "../services/aiService";

const QUICK_PROMPTS = [
  "I need a car for a family trip with five people under ₹3,000 per day.",
  "Automatic electric car in Bengaluru under ₹3,000/day",
  "7 seater SUV for highway road trip",
];

export default function RentalAssistantWidget() {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hi! Ask me for a vehicle by passengers, budget, fuel type, city, or trip purpose. I search our live DriveEase fleet.",
      vehicles: [],
      parsed: null,
    },
  ]);

  const sendMessage = async (textToSend) => {
    const trimmed = (textToSend || input).trim();
    if (!trimmed || loading) return;

    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setInput("");
    setLoading(true);
    try {
      const res = await askRentalAssistant({ message: trimmed });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.reply,
          vehicles: res.recommended_vehicles || [],
          parsed: res.parsed_constraints,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: extractApiError(err, "Sorry, I could not query the fleet right now."),
          vehicles: [],
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {!open && (
        <button
          type="button"
          onClick={() => setOpen(true)}
          aria-label="Open AI Rental Assistant"
          className="fixed bottom-5 right-5 z-50 inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-3 text-sm font-semibold text-white shadow-2xl shadow-blue-900/50 transition hover:scale-105"
        >
          <Bot className="h-5 w-5" />
          <span className="hidden sm:inline">AI Rental Assistant</span>
        </button>
      )}

      {open && (
        <div className="fixed bottom-5 right-5 z-50 flex h-[520px] w-[92vw] max-w-md flex-col overflow-hidden rounded-3xl border border-slate-700 bg-slate-900 shadow-2xl">
          <div className="flex items-center justify-between border-b border-slate-800 bg-slate-950 px-4 py-3.5">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-blue-600 text-white">
                <Sparkles className="h-4 w-4" />
              </div>
              <div>
                <p className="text-sm font-bold text-white">DriveEase AI Assistant</p>
                <p className="text-[11px] text-emerald-400">Live fleet inventory grounded</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto p-4 text-sm">
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex flex-col ${
                  msg.role === "user" ? "items-end" : "items-start"
                }`}
              >
                <div
                  className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                    msg.role === "user"
                      ? "bg-blue-600 text-white"
                      : "border border-slate-800 bg-slate-950 text-slate-200"
                  }`}
                >
                  {msg.text}
                </div>

                {msg.vehicles?.length > 0 && (
                  <div className="mt-2 w-full space-y-2">
                    {msg.vehicles.map((rec) => (
                      <Link
                        key={rec.vehicle.id}
                        to={`/cars/${rec.vehicle.id}`}
                        onClick={() => setOpen(false)}
                        className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/90 px-3 py-2 text-xs hover:border-blue-500"
                      >
                        <div>
                          <p className="font-bold text-white">
                            {rec.vehicle.brand} {rec.vehicle.model}
                          </p>
                          <p className="text-[11px] text-slate-400">
                            {rec.vehicle.seating_capacity} seats • {rec.vehicle.fuel_type} •{" "}
                            {rec.vehicle.location?.city}
                          </p>
                        </div>
                        <span className="font-bold text-blue-400">
                          ₹{Number(rec.vehicle.daily_rate).toLocaleString("en-IN")}/d
                        </span>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-blue-400" />
                Searching live fleet...
              </div>
            )}
          </div>

          <div className="border-t border-slate-800 bg-slate-950/80 px-3 py-2">
            <div className="mb-2 flex gap-1.5 overflow-x-auto pb-1">
              {QUICK_PROMPTS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => sendMessage(q)}
                  className="shrink-0 rounded-full border border-slate-700 bg-slate-900 px-2.5 py-1 text-[10px] text-slate-300 hover:border-blue-500"
                >
                  <MessageSquare className="mr-1 inline h-2.5 w-2.5 text-blue-400" />
                  {q.slice(0, 34)}...
                </button>
              ))}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendMessage();
              }}
              className="flex items-center gap-2"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask e.g. 'SUV for 6 under 3500'..."
                className="flex-1 rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading}
                className="rounded-xl bg-blue-600 p-2 text-white hover:bg-blue-500 disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
