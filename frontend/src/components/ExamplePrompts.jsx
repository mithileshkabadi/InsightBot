import { useState } from "react";
import { BarChart3, Layers, TrendingUp } from "lucide-react";

const cards = [
  {
    icon: BarChart3,
    title: "Attendance",
    description: "View totals and daily counts.",
    example: "What is the total attendance?",
  },
  {
    icon: Layers,
    title: "Grades & Programs",
    description: "Compare groups and participation.",
    example: "Which grade has the highest attendance?",
  },
  {
    icon: TrendingUp,
    title: "Trends",
    description: "Summarize patterns over time.",
    example: "Summarize attendance trends.",
  },
];

const promptGroups = {
  All: [
    "What is the total attendance?",
    "Which grade has the highest attendance?",
    "What is attendance by program?",
    "What was attendance on 2026-05-24?",
    "Summarize attendance trends.",
    "Give me an attendance overview.",
    "Can you predict next year attendance?",
  ],
  "Quick Facts": [
    "What is the total attendance?",
    "Which grade has the highest attendance?",
    "What is attendance by program?",
    "What was attendance on 2026-05-24?",
  ],
  Summaries: [
    "Summarize attendance trends.",
    "Give me an attendance overview.",
    "What patterns do you notice in attendance?",
  ],
  Trends: [
    "Summarize attendance trends.",
    "What patterns do you notice in attendance?",
    "Give me an attendance overview.",
  ],
  "Try Limits": ["Can you predict next year attendance?"],
};

export default function ExamplePrompts({ onSelect, disabled }) {
  const [activeTab, setActiveTab] = useState("All");
  const prompts = promptGroups[activeTab];

  return (
    <section className="prompt-section">
      <div className="prompt-cards">
        {cards.map(({ icon: Icon, title, description, example }) => (
          <button
            className="prompt-card"
            key={title}
            type="button"
            onClick={() => onSelect(example)}
            disabled={disabled}
          >
            <span className="prompt-card-icon">
              <Icon size={19} />
            </span>
            <strong>{title}</strong>
            <small>{description}</small>
            <em>{example}</em>
          </button>
        ))}
      </div>

      <div className="category-tabs" role="tablist" aria-label="Example prompt categories">
        {Object.keys(promptGroups).map((tab) => (
          <button
            className={tab === activeTab ? "active" : ""}
            key={tab}
            type="button"
            role="tab"
            aria-selected={tab === activeTab}
            onClick={() => setActiveTab(tab)}
          >
            {tab}
          </button>
        ))}
      </div>

      <div className="prompt-strip">
        {prompts.map((prompt) => (
          <button key={prompt} type="button" onClick={() => onSelect(prompt)} disabled={disabled}>
            {prompt}
          </button>
        ))}
      </div>
    </section>
  );
}
