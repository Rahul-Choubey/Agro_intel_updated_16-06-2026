import { useState } from "react";
import { api } from "@/lib/api";
import { X, PaperPlaneTilt, Sparkle, CaretDown } from "@phosphor-icons/react";

const EXAMPLES = [
  "Where should I push Chlorantraniliprole + Thiamethoxam?",
  "Which districts should I target for insecticides?",
  "What's Punjab's pesticide forecast?",
  "Pest risk in Sangrur right now?",
  "Best molecules for sucking pests?",
  "Top molecules in Bathinda",
  "Is Chlorpyriphos EU-safe?",
];

export default function AskAgroIntelPanel({ open, onClose }) {
  const [q, setQ] = useState("");
  const [msgs, setMsgs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showHow, setShowHow] = useState({});

  if (!open) return null;

  async function ask(question) {
    if (!question.trim()) return;
    setLoading(true);
    setMsgs((m) => [...m, { role: "user", text: question }]);
    setQ("");
    try {
      const r = await api.post("/ask", { question });
      setMsgs((m) => [...m, { role: "bot", payload: r.data }]);
    } catch (e) {
      setMsgs((m) => [
        ...m,
        { role: "bot", payload: { answer: "Request failed: " + (e.response?.data?.detail || e.message) } },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div
      className="fixed top-0 right-0 h-full w-[420px] z-50 bg-[#09090b] border-l border-[#C4F135]/30 flex flex-col animate-slide-in-right"
      data-testid="ask-panel"
    >
      <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-800">
        <div className="flex items-center gap-2">
          <Sparkle size={16} weight="fill" className="text-[#C4F135]" />
          <div className="font-display font-bold tracking-tight">Ask AgroIntel</div>
          <span className="overline">terminal</span>
        </div>
        <button onClick={onClose} className="text-zinc-400 hover:text-white" data-testid="ask-close">
          <X size={18} />
        </button>
      </div>

      <div className="flex-1 overflow-auto p-4 space-y-3" data-testid="ask-messages">
        {msgs.length === 0 && (
          <div className="text-xs text-zinc-500">
            <div className="overline mb-2">Try a question</div>
            <div className="flex flex-wrap gap-1.5">
              {EXAMPLES.map((e) => (
                <button
                  key={e}
                  onClick={() => ask(e)}
                  data-testid={`ask-example-${e.slice(0, 12).replace(/\s+/g, "-")}`}
                  className="text-[11px] px-2 py-1 border border-zinc-800 hover:border-[#C4F135]/60 hover:text-[#C4F135] rounded-sm transition-all"
                >
                  {e}
                </button>
              ))}
            </div>
          </div>
        )}

        {msgs.map((m, i) =>
          m.role === "user" ? (
            <div key={i} className="text-sm text-zinc-100 ml-6">
              <div className="overline mb-1">You</div>
              <div className="text-zinc-200">{m.text}</div>
            </div>
          ) : (
            <div key={i} className="border-l-2 border-[#C4F135]/40 pl-3 animate-fade-in-up" data-testid="ask-answer">
              <div className="overline mb-1">AgroIntel</div>
              <div className="text-sm whitespace-pre-wrap text-zinc-100" data-testid={`ask-answer-text-${i}`}>{m.payload.answer}</div>

              {Array.isArray(m.payload.data) && m.payload.data.length > 0 && (
                <div className="mt-3 border border-zinc-800 rounded-sm overflow-hidden">
                  <table className="w-full text-xs">
                    <thead className="bg-zinc-900">
                      <tr>
                        {Object.keys(m.payload.data[0]).slice(0, 5).map((k) => (
                          <th key={k} className="text-left px-2 py-1.5 overline">{k}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {m.payload.data.slice(0, 8).map((row, idx) => (
                        <tr key={idx} className="border-t border-zinc-800">
                          {Object.keys(row).slice(0, 5).map((k) => (
                            <td key={k} className="px-2 py-1.5 font-mono-data text-zinc-300">{String(row[k]).slice(0, 40)}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {m.payload.query_explanation && (
                <button
                  onClick={() => setShowHow((s) => ({ ...s, [i]: !s[i] }))}
                  className="mt-2 flex items-center gap-1 text-[11px] text-zinc-500 hover:text-[#C4F135] font-mono-data"
                  data-testid={`ask-how-${i}`}
                >
                  <CaretDown size={10} className={showHow[i] ? "rotate-180 transition-transform" : "transition-transform"} />
                  How I interpreted this
                </button>
              )}
              {showHow[i] && (
                <div className="mt-1 text-[11px] text-zinc-500 font-mono-data border-l border-zinc-800 pl-2">
                  intent: {m.payload.intent} · {m.payload.query_explanation}
                  <div className="mt-0.5">params: {JSON.stringify(m.payload.params)}</div>
                </div>
              )}
            </div>
          )
        )}
        {loading && <div className="text-xs text-zinc-500 font-mono-data animate-pulse">Thinking…</div>}
      </div>

      <div className="border-t border-zinc-800 p-3">
        <div className="text-[10px] text-zinc-600 font-mono-data mb-2" data-testid="ask-honesty-note">
          District &amp; molecule figures are <span className="text-zinc-400">estimates</span> · modeled from official DPPQS data. State forecast is validated (~4%). Pest risk is live weather.
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask(q);
          }}
          className="flex items-center gap-2"
        >
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Ask anything about pesticides, districts, ESG…"
            data-testid="ask-input"
            className="input-dark text-sm flex-1"
          />
          <button type="submit" disabled={loading} className="btn-primary px-3" data-testid="ask-send">
            <PaperPlaneTilt size={14} weight="fill" />
          </button>
        </form>
      </div>
    </div>
  );
}
