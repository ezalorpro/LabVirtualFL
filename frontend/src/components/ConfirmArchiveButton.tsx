import { useState } from "react";

type Props = {
  label: string;
  confirmLabel?: string;
  ariaLabel?: string;
  disabled?: boolean;
  onConfirm: () => Promise<void> | void;
};

export default function ConfirmArchiveButton({
  label,
  confirmLabel = "Confirmar",
  ariaLabel,
  disabled = false,
  onConfirm,
}: Props) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);

  if (!confirming) {
    return (
      <button
        type="button"
        className="button-xs button-ghost"
        aria-label={ariaLabel ?? label}
        disabled={disabled || busy}
        onClick={() => setConfirming(true)}
      >
        {label}
      </button>
    );
  }

  return (
    <span className="inline-confirm" role="group" aria-label={`Confirmar ${label}`}>
      <button
        type="button"
        className="button-xs button-danger"
        disabled={busy}
        onClick={async () => {
          setBusy(true);
          try {
            await onConfirm();
          } finally {
            setBusy(false);
            setConfirming(false);
          }
        }}
      >
        {busy ? "Archivando…" : confirmLabel}
      </button>
      <button
        type="button"
        className="button-xs"
        disabled={busy}
        onClick={() => setConfirming(false)}
      >
        Cancelar
      </button>
    </span>
  );
}
