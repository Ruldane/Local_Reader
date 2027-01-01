/** The options menu: who writes summaries and who translates. This PC, a key, or an agent. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import type { Writer, WriterChoice, WriterOptions } from "../../api/types";
import { chooseWriters } from "../../api/writing";
import { price, type Way, wayOf } from "../../core/writers";
import { Button, inputClass, Problem } from "../../design/controls";
import { useOptions } from "../writing/useOptions";
import { Section } from "./Section";
import styles from "./WritersSection.module.css";

type Task = keyof WriterChoice;

const WAYS: Record<Way, string> = { this_pc: "This PC", key: "API key", agent: "MCP" };
const LOCAL: Record<Task, string> = {
  summarize_with: "Key sentences picked by rules. Nothing is sent, nothing is paid.",
  translate_with:
    "The translation installed below. Fast and free, but it gets technical terms and fine writing wrong.",
};

export function WritersSection() {
  const options = useOptions(true);
  if (!options) return null;
  return (
    <Section
      title="Who writes"
      about="Choosing here sends nothing. Each summary and each chapter starts with a click, and its price is shown first."
    >
      <TaskChoice task="summarize_with" label="Summaries" options={options} />
      <TaskChoice task="translate_with" label="Translations" options={options} />
    </Section>
  );
}

function TaskChoice(props: { task: Task; label: string; options: WriterOptions }) {
  const { task, label, options } = props;
  const queries = useQueryClient();
  const chosen = options.writers.find((writer) => writer.id === options[task])!;
  const [shown, setShown] = useState<Way | null>(null);
  const way = shown ?? wayOf(chosen);
  const offered = options.writers.filter((writer) => wayOf(writer) === way);
  const choosing = useMutation({
    mutationFn: (id: string) =>
      chooseWriters({
        translate_with: options.translate_with,
        summarize_with: options.summarize_with,
        [task]: id,
      }),
    onSuccess: (saved) => {
      queries.setQueryData(["options"], saved);
      setShown(null);
    },
  });
  const show = (next: Way) => {
    setShown(next);
    const candidates = options.writers.filter((writer) => wayOf(writer) === next);
    // An agent can be chosen before its helper runs. A key has to be there first.
    const first =
      candidates.find((writer) => writer.is_ready) ?? (next === "agent" ? candidates[0] : null);
    if (next === wayOf(chosen)) setShown(null);
    else if (first) choosing.mutate(first.id);
  };
  return (
    <div className={styles.task} role="group" aria-label={label}>
      <h4>{label}</h4>
      <div className={styles.ways}>
        {(Object.keys(WAYS) as Way[]).map((name) => (
          <Button
            key={name}
            className={styles.way}
            aria-pressed={way === name}
            disabled={choosing.isPending}
            onClick={() => show(name)}
          >
            {WAYS[name]}
          </Button>
        ))}
      </div>
      {way === "this_pc" && <p className={styles.explain}>{LOCAL[task]}</p>}
      {way !== "this_pc" && offered.some((writer) => writer.is_ready || way === "agent") && (
        <select
          className={inputClass}
          aria-label={`${label}, ${way === "key" ? "model" : "agent"}`}
          value={wayOf(chosen) === way ? chosen.id : ""}
          onChange={(event) => choosing.mutate(event.target.value)}
        >
          {wayOf(chosen) !== way && <option value="">Choose</option>}
          {offered.map((writer) => (
            <option key={writer.id} value={writer.id} disabled={way === "key" && !writer.is_ready}>
              {writer.name}
              {way === "key" &&
                ` · ${cost(writer, task)}${writer.is_ready ? "" : " · needs a key"}`}
            </option>
          ))}
        </select>
      )}
      {way === "key" && <KeyHelp writers={offered} />}
      {way === "agent" && <AgentHelp options={options} writers={offered} />}
      {choosing.isError && <Problem error={choosing.error} />}
    </div>
  );
}

const PAGES_300 = 0.54; // million characters

const cost = (writer: Writer, task: Task) =>
  task === "summarize_with"
    ? `${price(writer.summary_price)} for 20 pages`
    : `${price(writer.translation_price * PAGES_300)} for 300 pages`;

function KeyHelp({ writers }: { writers: Writer[] }) {
  const has = (service: string) => writers.some((w) => w.service === service && w.is_ready);
  const missing = [
    !has("anthropic") && { name: "Anthropic", line: "ANTHROPIC_API_KEY=" },
    !has("openai") && { name: "OpenAI", line: "OPENAI_API_KEY=" },
  ].filter((service) => !!service);
  return (
    <div className={styles.explain}>
      {has("anthropic") && <p>Anthropic key found.</p>}
      {has("openai") && <p>OpenAI key found.</p>}
      {missing.map(({ name, line }) => (
        <p key={name}>
          For {name}, open the file <code>.env</code> in the Local_Reader folder, or create it. Add{" "}
          <code>{line}</code> followed by your key, then start Local Reader again.
        </p>
      ))}
      <p>A key stays on this PC. It is never shown here, and never saved with your books.</p>
    </div>
  );
}

function AgentHelp({ options, writers }: { options: WriterOptions; writers: Writer[] }) {
  const found = writers.filter((writer) => writer.is_ready).map((writer) => writer.name);
  return (
    <div className={styles.explain}>
      <p>
        Your own Claude Code or Codex does the work, connected to this app through MCP. It counts in
        your subscription, with no extra bill. One click starts it.
      </p>
      {options.helper_is_running ? (
        <p>The helper is running. Found on this PC: {found.join(" and ") || "no agent"}.</p>
      ) : (
        <p>
          The helper that starts them is not running: neither was found when Local Reader started,
          or it runs in Docker. Install one and sign in, then run <code>npm run agents</code> in the
          Local_Reader folder and leave its window open.
        </p>
      )}
    </div>
  );
}
