export function LockBadge({ label = "Locked master record" }: { label?: string }) {
  return (
    <span className="um-status um-lock-badge" title={label} aria-label={label}>
      <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true" focusable="false">
        <path
          fill="currentColor"
          d="M8 1.75a3.25 3.25 0 0 0-3.25 3.25v1.75H4.5c-.69 0-1.25.56-1.25 1.25v5c0 .69.56 1.25 1.25 1.25h7c.69 0 1.25-.56 1.25-1.25v-5c0-.69-.56-1.25-1.25-1.25h-.25V5A3.25 3.25 0 0 0 8 1.75Zm-1.75 3.25c0-.966.784-1.75 1.75-1.75s1.75.784 1.75 1.75v1.75h-3.5V5ZM8 9.5c.552 0 1 .448 1 1V12a1 1 0 1 1-2 0v-1.5c0-.552.448-1 1-1Z"
        />
      </svg>
      <span className="um-sr-only">Locked</span>
    </span>
  );
}
