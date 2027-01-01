/** Installing natural voices and translations. Nothing is downloaded before a click. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { installPack, removePack } from "../../api/engine";
import type { Pack } from "../../api/types";
import { Button, Problem } from "../../design/controls";
import { speech } from "../../platform/voices";
import { isBusy, languageName, useEngine } from "../engine/useEngine";
import styles from "./EngineSection.module.css";
import { Section } from "./Section";

export function EngineSection() {
  const { isKnown, isRunning, packs } = useEngine();
  if (!isKnown) return null;
  return (
    <Section
      title="Voices and translation"
      about={
        isRunning
          ? "Optional. Each one is a small AI model that runs on this PC, without internet once installed. No text ever leaves it."
          : "The engine for natural voices and translation is not running. Everything else works. Start Local Reader again to bring it back."
      }
    >
      {isRunning && (
        <ul className={styles.packs}>
          {packs.map((pack) => (
            <PackLine key={pack.id} pack={pack} />
          ))}
        </ul>
      )}
    </Section>
  );
}

const SAMPLES: Record<string, string> = {
  en: "The last ferry was gone, and the harbor was quiet again.",
  fr: "Le dernier bac était parti, et le port était de nouveau silencieux.",
};

function PackLine({ pack }: { pack: Pack }) {
  const queries = useQueryClient();
  const refresh = () => queries.invalidateQueries({ queryKey: ["engine"] });
  const installing = useMutation({ mutationFn: () => installPack(pack.id), onSettled: refresh });
  const removing = useMutation({ mutationFn: () => removePack(pack.id), onSettled: refresh });
  const problem = installing.error ?? removing.error ?? pack.problem;
  return (
    <li className={styles.pack}>
      <div>
        <strong>
          {pack.kind === "voice" ? `${languageName(pack.language)} voice, ${pack.name}` : pack.name}
        </strong>
        <p className={styles.state} role="status">
          {describe(pack)}
        </p>
        <p className={styles.credit}>{pack.credit}</p>
      </div>
      <div className={styles.actions}>
        {pack.state === "ready" && pack.kind === "voice" && <TestVoice pack={pack} />}
        {pack.state === "ready" && (
          <Button look="plain" disabled={removing.isPending} onClick={() => removing.mutate()}>
            Remove
          </Button>
        )}
        {(pack.state === "absent" || pack.state === "failed") && (
          <Button disabled={installing.isPending} onClick={() => installing.mutate()}>
            {pack.state === "failed" ? "Try again" : "Install"}
          </Button>
        )}
      </div>
      {isBusy(pack) && (
        <progress
          className={styles.progress}
          max={pack.size}
          value={pack.state === "preparing" ? undefined : pack.downloaded}
          aria-label={`Installing ${pack.name}`}
        />
      )}
      {problem && <Problem error={problem} />}
    </li>
  );
}

function TestVoice({ pack }: { pack: Pack }) {
  const [engine] = useState(speech);
  const [state, setState] = useState<"idle" | "speaking" | "failed">("idle");
  useEffect(() => () => engine.stop(), [engine]);
  return (
    <Button
      onClick={() => {
        engine.stop();
        if (state === "speaking") {
          setState("idle");
          return;
        }
        setState("speaking");
        engine.speak(
          SAMPLES[pack.language]!,
          { voice: pack.id, rate: 1, language: pack.language },
          {
            onWord: () => {},
            onEnd: () => setState("idle"),
            onError: () => setState("failed"),
          },
        );
      }}
    >
      {{ idle: "Test", speaking: "Stop", failed: "No sound. Test again" }[state]}
    </Button>
  );
}

const megabytes = (bytes: number) => `${Math.round(bytes / 1_000_000)} MB`;

function describe(pack: Pack): string {
  switch (pack.state) {
    case "downloading":
      return pack.downloaded
        ? `${megabytes(pack.downloaded)} of ${megabytes(pack.size)}`
        : "Waiting for its turn";
    case "preparing":
      return "Preparing it for this PC";
    case "ready":
      return "Installed";
    default:
      return `${megabytes(pack.size)} to download`;
  }
}
