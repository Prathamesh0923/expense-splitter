/** Parse "12.50" into 1250. Returns null for anything that is not a valid amount. */
export function toHundredths(text) {
  const match = /^(\d{1,10})(?:\.(\d{0,2}))?$/.exec(String(text).trim());
  if (!match) return null;
  return Number(match[1]) * 100 + Number((match[2] || "").padEnd(2, "0"));
}

export function formatHundredths(value) {
  const abs = Math.abs(value);
  const fraction = String(abs % 100).padStart(2, "0");
  return `${value < 0 ? "-" : ""}${Math.floor(abs / 100)}.${fraction}`;
}

/** Live hint under the split inputs. The server does the authoritative validation. */
export function splitHint(type, amount, values) {
  if (type === "equal") return `Split equally between ${values.length}.`;
  if (type === "shares") {
    const total = values.reduce((sum, v) => sum + (Number(v) || 0), 0);
    return `${total} shares in total.`;
  }
  const target = type === "percentage" ? 10000 : toHundredths(amount);
  if (target === null) return "Enter the amount first.";
  const used = values.reduce((sum, v) => sum + (toHundredths(v) ?? 0), 0);
  const left = target - used;
  const unit = type === "percentage" ? "%" : "";
  if (left === 0) return "Adds up correctly.";
  return left > 0
    ? `${formatHundredths(left)}${unit} left to assign.`
    : `${formatHundredths(-left)}${unit} too much.`;
}
