import CommercePage from "./features/commerce/CommercePage";
import {
  UtensilsCrossed,
  Sparkles,
  ShieldCheck,
  Plug,
  CheckCircle2,
} from "lucide-react";

import SystemStatus from "./components/system/SystemStatus";

const modules = [
  {
    title: "Twiggy Commerce",
    description: "Restaurants, menus, carts and orders.",
    icon: UtensilsCrossed,
  },
  {
    title: "Genie AI",
    description: "Intelligent conversational food ordering.",
    icon: Sparkles,
  },
  {
    title: "MCP Integration",
    description: "Connect external AI assistants securely.",
    icon: Plug,
  },
  {
    title: "Safety Guardrails",
    description: "Diet, allergens, budgets and confirmations.",
    icon: ShieldCheck,
  },
];

function App() {
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-6 py-5">
          <div className="rounded-xl bg-orange-500 p-3 text-white">
            <UtensilsCrossed size={24} />
          </div>

          <div>
            <h1 className="text-xl font-bold text-slate-900">
              Twiggy Genie
            </h1>

            <p className="text-sm text-slate-500">
              AI-powered food commerce
            </p>
          </div>
        </div>
      </header>

      <CommercePage />
      <section className="mx-auto max-w-6xl px-6 py-16">
        <div className="mb-8 inline-flex items-center gap-2 rounded-full bg-green-100 px-4 py-2 text-sm text-green-700">
          <CheckCircle2 size={16} />
          Frontend initialized
        </div>

        <h2 className="max-w-3xl text-4xl font-bold tracking-tight text-slate-900 md:text-5xl">
          Your next meal, just a conversation away.
        </h2>

        <p className="mt-5 max-w-2xl text-lg leading-relaxed text-slate-600">
          Discover restaurants, find dishes that match your
          preferences, and order through an intelligent AI
          assistant powered by the Model Context Protocol.
        </p>

        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {modules.map(({ title, description, icon: Icon }) => (
            <article
              key={title}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <div className="mb-4 inline-flex rounded-xl bg-orange-50 p-3 text-orange-600">
                <Icon size={24} />
              </div>

              <h3 className="font-semibold text-slate-900">
                {title}
              </h3>

              <p className="mt-2 text-sm leading-relaxed text-slate-500">
                {description}
              </p>
            </article>
          ))}
        </div>

        {/* Live frontend-backend integration */}
        <div className="mt-10">
          <SystemStatus />
        </div>

        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-sm font-medium text-slate-700">
            Development status
          </p>

          <p className="mt-1 text-sm text-slate-500">
            Phase 4 — Commerce and order simulator
          </p>
        </div>
      </section>
    </div>
  );
}

export default App;
