/** Buttons, fields and messages shared by every screen. */
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";
import styles from "./controls.module.css";

type Look = "outline" | "primary" | "plain" | "danger";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  look?: Look;
}

export function Button({ look = "outline", className = "", ...rest }: ButtonProps) {
  return <button type="button" className={`${buttonClass(look)} ${className}`} {...rest} />;
}

/** For links and labels that must look like buttons. */
export function buttonClass(look: Look = "outline"): string {
  return look === "outline" ? styles.button! : `${styles.button} ${styles[look]}`;
}

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  hideLabel?: boolean;
}

export function Field({ label, hideLabel, ...rest }: FieldProps) {
  return (
    <label className={styles.field}>
      <span className={hideLabel ? "visually-hidden" : undefined}>{label}</span>
      <input className={styles.input} {...rest} />
    </label>
  );
}

export const inputClass = styles.input!;
export const fieldClass = styles.field!;

/** A problem, said plainly, with what to do next. */
export function Problem({ error, children }: { error: unknown; children?: ReactNode }) {
  return (
    <div role="alert" className={styles.message}>
      <p>{error instanceof Error ? error.message : String(error)}</p>
      {children}
    </div>
  );
}
