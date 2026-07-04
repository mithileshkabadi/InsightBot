export default function StatusBadge({ status, health }) {
  const text =
    status === "online"
      ? "API Online"
      : status === "offline"
        ? "API Offline"
        : "Checking API";
  const detail = health?.domain ? health.domain : "";

  return (
    <div className={`status-badge ${status}`}>
      <span className="status-dot" />
      <span>{text}</span>
      {detail && <small>{detail}</small>}
    </div>
  );
}
