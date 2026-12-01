import fs from "node:fs";

const requestId = process.env.REQUEST_ID || "";
const operation = process.env.OPERATION || "";
const payloadRaw = process.env.PAYLOAD_JSON || "{}";
const allowed = new Set(["sum", "mean", "sort_numbers", "text_stats"]);

function assertNumbers(value) {
  if (!Array.isArray(value) || value.length < 1 || value.length > 1000) {
    throw new Error("numbers must be an array containing 1 to 1000 values");
  }
  if (!value.every(n => typeof n === "number" && Number.isFinite(n))) {
    throw new Error("all numbers must be finite numeric values");
  }
  return value;
}

function run(op, payload) {
  switch (op) {
    case "sum": {
      const numbers = assertNumbers(payload.numbers);
      return numbers.reduce((a, b) => a + b, 0);
    }
    case "mean": {
      const numbers = assertNumbers(payload.numbers);
      return numbers.reduce((a, b) => a + b, 0) / numbers.length;
    }
    case "sort_numbers": {
      const numbers = assertNumbers(payload.numbers);
      return [...numbers].sort((a, b) => a - b);
    }
    case "text_stats": {
      if (typeof payload.text !== "string" || payload.text.length > 10000) {
        throw new Error("text must be a string of at most 10000 characters");
      }
      const text = payload.text;
      const trimmed = text.trim();
      return {
        character_count: [...text].length,
        word_count: trimmed ? trimmed.split(/\s+/u).length : 0,
        line_count: text.length ? text.split(/\r\n|\r|\n/).length : 0
      };
    }
    default:
      throw new Error("operation is not allowed");
  }
}

let result;
try {
  if (!/^[A-Za-z0-9_-]{8,64}$/.test(requestId)) {
    throw new Error("invalid request_id");
  }
  if (!allowed.has(operation)) throw new Error("operation is not allowed");
  const payload = JSON.parse(payloadRaw);
  result = {
    request_id: requestId,
    ok: true,
    operation,
    result: run(operation, payload),
    completed_at: new Date().toISOString()
  };
} catch (error) {
  result = {
    request_id: requestId || "invalid",
    ok: false,
    operation,
    result: null,
    error: String(error.message || error),
    completed_at: new Date().toISOString()
  };
}

fs.mkdirSync("runtime/results", { recursive: true });
fs.writeFileSync(
  `runtime/results/${requestId || "invalid"}.json`,
  JSON.stringify(result, null, 2) + "\n",
  "utf8"
);
console.log(`Computation finished: ${result.ok ? "success" : "error"} (${operation})`);
