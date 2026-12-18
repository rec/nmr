/* Format decoded values for the browser's object display. */
export function describeObject({ type, value }) {
  switch (type) {
    case "string": return JSON.stringify(value);
    case "uuid":
    case "isbn": return `${type}:${value}`;
    case "semver": return `v${value}`;
    case "ip": return value.includes(":") ? `ip6:${expandIPv6(value)}` : `ip4:${value}`;
    default: return value;
  }
}

function expandIPv6(value) {
  // The host parser converts a dotted IPv4 tail into two hexadecimal segments.
  const address = new URL(`http://[${value}]/`).hostname.slice(1, -1);
  const [left, right] = address.split("::");
  if (right === undefined) return address;
  const leading = left ? left.split(":") : [];
  const trailing = right ? right.split(":") : [];
  const zeros = Array(8 - leading.length - trailing.length).fill("0");
  return [...leading, ...zeros, ...trailing].join(":");
}
