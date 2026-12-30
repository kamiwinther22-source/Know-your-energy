import { calculateFullChart } from "./numerology-calculator.js";

import { computeAstrology } from "./astro-engine.js";
import { searchCities } from "./cities.js";

// The two requests that cost money (writing a reading and fetching Human Design charts) are only accepted when the
// browser says they come from our own web page. Browsers always send this header and a web page on another site cannot
// change it. A program that is not a browser can fake it, so this stops other sites and casual misuse, not a determined person.
const OUR_SITE_ORIGINS = [ "https://know-your-energy.com", "https://www.know-your-energy.com" ];

function fromOurSite(request) {
  return OUR_SITE_ORIGINS.includes(request.headers.get("Origin"));
}

function notFromOurSite() {
  return new Response(JSON.stringify({
    error: "Invalid request."
  }), {
    status: 403,
    headers: {
      "Content-Type": "application/json",
      "Access-Control-Allow-Origin": "*"
    }
  });
}

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Authorization",
  "Access-Control-Expose-Headers": "X-Job-Id"
};

const PRIVACY_HEADERS = {
  "Cache-Control": "no-store, no-cache, must-revalidate, proxy-revalidate",
  Pragma: "no-cache",
  Expires: "0"
};

function jsonResponse(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status: status,
    headers: {
      "Content-Type": "application/json",
      ...CORS_HEADERS,
      ...PRIVACY_HEADERS
    }
  });
}

const pad = n => String(n).padStart(2, "0");

function toCountryCode(country) {
  if (!country) return "US";
  const lower = country.toLowerCase().trim();
  if (lower.length === 2) return lower.toUpperCase();
  const map = {
    "united states": "US",
    usa: "US",
    "u.s.": "US",
    "u.s.a.": "US",
    "united kingdom": "GB",
    uk: "GB",
    england: "GB",
    britain: "GB",
    scotland: "GB",
    wales: "GB",
    canada: "CA",
    australia: "AU",
    "new zealand": "NZ",
    ireland: "IE",
    germany: "DE",
    france: "FR",
    spain: "ES",
    italy: "IT",
    portugal: "PT",
    netherlands: "NL",
    belgium: "BE",
    switzerland: "CH",
    austria: "AT",
    sweden: "SE",
    norway: "NO",
    denmark: "DK",
    finland: "FI",
    poland: "PL",
    russia: "RU",
    ukraine: "UA",
    greece: "GR",
    turkey: "TR",
    israel: "IL",
    "saudi arabia": "SA",
    uae: "AE",
    "united arab emirates": "AE",
    "south africa": "ZA",
    nigeria: "NG",
    kenya: "KE",
    egypt: "EG",
    ghana: "GH",
    india: "IN",
    pakistan: "PK",
    bangladesh: "BD",
    "sri lanka": "LK",
    nepal: "NP",
    china: "CN",
    japan: "JP",
    "south korea": "KR",
    korea: "KR",
    taiwan: "TW",
    thailand: "TH",
    vietnam: "VN",
    indonesia: "ID",
    philippines: "PH",
    malaysia: "MY",
    singapore: "SG",
    "hong kong": "HK",
    brazil: "BR",
    argentina: "AR",
    colombia: "CO",
    chile: "CL",
    peru: "PE",
    mexico: "MX",
    cuba: "CU",
    jamaica: "JM",
    "dominican republic": "DO",
    morocco: "MA",
    algeria: "DZ",
    tunisia: "TN",
    iraq: "IQ",
    iran: "IR",
    afghanistan: "AF",
    kazakhstan: "KZ"
  };
  return map[lower] || "US";
}

function normalizeDOB(dob) {
  if (!dob) throw new Error("Date of birth is required.");
  const str = dob.trim();
  if (/^\d{4}-\d{1,2}-\d{1,2}$/.test(str)) {
    const [year, month, day] = str.split("-").map(Number);
    return {
      year: year,
      month: month,
      day: day
    };
  }
  if (/^\d{1,2}\/\d{1,2}\/\d{4}$/.test(str)) {
    const [month, day, year] = str.split("/").map(Number);
    return {
      year: year,
      month: month,
      day: day
    };
  }
  throw new Error(`Unrecognized date format: "${dob}". Use MM/DD/YYYY or YYYY-MM-DD.`);
}

function dobToMMDDYYYY(dob) {
  const {year: year, month: month, day: day} = normalizeDOB(dob);
  return `${pad(month)}/${pad(day)}/${year}`;
}

function normalizeTime(timeStr, ampm) {
  if (!timeStr || !timeStr.trim()) return {
    hour: 12,
    minute: 0
  };
  let str = timeStr.trim();
  if (str.includes("T")) str = str.split("T")[1];
  str = str.replace(/([+-]\d{2}:\d{2}|Z)$/, "").trim();
  let inlineAP = "";
  const apMatch = str.match(/\s*(AM|PM)$/i);
  if (apMatch) {
    inlineAP = apMatch[1].toUpperCase();
    str = str.replace(/\s*(AM|PM)$/i, "").trim();
  }
  const parts = str.split(":");
  let hour = parseInt(parts[0], 10) || 0;
  const minute = parseInt(parts[1], 10) || 0;
  const ap = inlineAP || (ampm ? ampm.toUpperCase().trim() : "");
  if (ap === "AM") {
    if (hour === 12) hour = 0;
  } else if (ap === "PM") {
    if (hour !== 12) hour += 12;
  }
  return {
    hour: hour,
    minute: minute
  };
}

function normalizeCity(city, state, country) {
  let rawCity = (city || "").trim();
  let rawCountry = (country || "").trim();
  if (rawCity.includes(",")) {
    const segments = rawCity.split(",").map(s => s.trim());
    rawCity = segments[0];
    if (!rawCountry && segments.length >= 3) rawCountry = segments[2];
    if (!rawCountry && segments.length === 2 && segments[1].length > 3) rawCountry = segments[1];
  }
  rawCity = rawCity.replace(/\s+[A-Z]{2}$/, "").trim();
  if (!rawCity && state) {
    rawCity = (state || "").trim().replace(/\s+[A-Z]{2}$/, "").trim();
  }
  return {
    cityName: rawCity || "New York",
    countryCode: toCountryCode(rawCountry || "US")
  };
}

const TZ_CITY = {
  "America/New_York": "New York",
  "America/Chicago": "Chicago",
  "America/Denver": "Denver",
  "America/Phoenix": "Phoenix",
  "America/Los_Angeles": "Los Angeles",
  "America/Anchorage": "Anchorage",
  "Pacific/Honolulu": "Honolulu"
};

function getAstrologyLocal(dob, timeStr, ampm, city, state, country, tz) {
  const {year: year, month: month, day: day} = normalizeDOB(dob);
  const hasRealTime = !!(timeStr && timeStr.trim());
  const hasRealCity = !!(city && city.trim());
  const {hour: hour, minute: minute} = normalizeTime(timeStr, ampm);
  const useTzCity = !hasRealCity && tz && TZ_CITY[tz];
  const {cityName: cityName, countryCode: countryCode} = normalizeCity(useTzCity ? TZ_CITY[tz] : city, useTzCity ? "" : state, useTzCity ? "US" : country);
  const result = computeAstrology({
    year: year,
    month: month,
    day: day,
    hour: hour,
    minute: minute,
    cityName: cityName,
    countryCode: countryCode,
    state: state || ""
  });
  const locationNotFound = result.location.source === "fallback-default" && hasRealCity;
  const hasRealLocation = hasRealCity && !locationNotFound;
  if (!hasRealTime || !hasRealLocation) {
    const dayStart = computeAstrology({
      year: year,
      month: month,
      day: day,
      hour: 0,
      minute: 0,
      cityName: cityName,
      countryCode: countryCode,
      state: state || "",
      skipAspects: true
    });
    const dayEnd = computeAstrology({
      year: year,
      month: month,
      day: day,
      hour: 23,
      minute: 59,
      cityName: cityName,
      countryCode: countryCode,
      state: state || "",
      skipAspects: true
    });
    const byName = list => Object.fromEntries((list || []).filter(b => b?.name).map(b => [ b.name, b ]));
    const startPlanets = byName(dayStart.planets);
    const endPlanets = byName(dayEnd.planets);
    const flagIfAmbiguous = (body, startBody, endBody) => {
      if (!body || !startBody || !endBody) return body;
      if (startBody.sign !== endBody.sign) {
        return {
          ...body,
          sign: startBody.sign,
          signUncertain: true,
          signAlt: endBody.sign
        };
      }
      return body;
    };
    const stripHouse = b => b ? (({house: house, ...rest}) => rest)(b) : b;
    result.planets = result.planets.map(p => stripHouse(flagIfAmbiguous(p, startPlanets[p.name], endPlanets[p.name])));
    result.northNode = stripHouse(flagIfAmbiguous(result.northNode, dayStart.northNode, dayEnd.northNode));
    result.southNode = stripHouse(flagIfAmbiguous(result.southNode, dayStart.southNode, dayEnd.southNode));
    result.chiron = stripHouse(flagIfAmbiguous(result.chiron, dayStart.chiron, dayEnd.chiron));
    result.lilith = stripHouse(flagIfAmbiguous(result.lilith, dayStart.lilith, dayEnd.lilith));
    result.ascendant = null;
    result.midheaven = null;
    result.houses = [];
    result.aspects = result.aspects.filter(a => a.point1 !== "Ascendant" && a.point2 !== "Ascendant" && a.point1 !== "Midheaven" && a.point2 !== "Midheaven");
    result.acg = null;   // the map needs the exact birth time and place
    result.timeUnknown = !hasRealTime;
    result.locationUnknown = !hasRealLocation;
  }
  if (locationNotFound) result.locationNotFound = city;
  return result;
}

async function getHDTimezone(env, cityName) {
  const cacheKey = `hdtz:${cityName.toLowerCase().trim()}`;
  const cached = await env.PASSES.get(cacheKey);
  if (cached !== null) return cached === "" ? null : cached;
  try {
    const res = await fetch(`https://api.humandesignhub.app/v2/locations/search?query=${encodeURIComponent(cityName)}`, {
      headers: {
        "X-API-KEY": env.HumanDesign_key
      }
    });
    if (!res.ok) return null;
    const data = await res.json();
    const results = Array.isArray(data) ? data : data.results || data.data || [];
    const tz = results.length ? results[0].timezone || results[0].iana_timezone || results[0].tz : null;
    await env.PASSES.put(cacheKey, tz || "");
    return tz || null;
  } catch (_) {
    return null;
  }
}

async function resolveHDDatetime(env, dateStr, timeStr, timezone) {
  try {
    const res = await fetch("https://api.humandesignhub.app/v2/timezone/resolve", {
      method: "POST",
      headers: {
        "X-API-KEY": env.HumanDesign_key,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        date: dateStr,
        time: timeStr,
        timezone: timezone
      })
    });
    if (!res.ok) return null;
    const data = await res.json();
    return data.datetime || data.resolved_datetime || null;
  } catch (_) {
    return null;
  }
}

async function getHumanDesign(env, dob, timeStr, ampm, city, state, tzFallback) {
  const {year: year, month: month, day: day} = normalizeDOB(dob);
  const {hour: hour, minute: minute} = normalizeTime(timeStr, ampm);
  const {cityName: cityName} = normalizeCity(city, state, null);
  const dateStr = `${year}-${pad(month)}-${pad(day)}`;
  const timeFormatted = `${pad(hour)}:${pad(minute)}`;
  let datetime = null;
  let timezone = city && city.trim() ? await getHDTimezone(env, cityName) : null;
  if (!timezone && tzFallback && TZ_CITY[tzFallback]) timezone = tzFallback;
  if (timezone) {
    datetime = await resolveHDDatetime(env, dateStr, timeFormatted, timezone);
  }
  if (!datetime) {
    throw new Error(`Could not resolve a timezone for "${cityName}". Human Design needs the exact UTC moment of birth. Choose a time zone under the city box, or pick the nearest larger city.`);
  }
  let lastErr;
  for (let attempt = 0; attempt < 2; attempt++) {
    const res = await fetch("https://api.humandesignhub.app/v2/simple-bodygraph", {
      method: "POST",
      headers: {
        "X-API-KEY": env.HumanDesign_key,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        datetime: datetime
      })
    });
    if (res.ok) {
      return await res.json();
    }
    const errText = await res.text();
    lastErr = new Error(`Human Design API ${res.status}: ${errText}`);
    if (res.status !== 429 && !(res.status >= 500 && res.status < 600)) throw lastErr;
    if (attempt === 0) await new Promise(r => setTimeout(r, 600));
  }
  throw lastErr;
}

function todayAsMMDDYYYY() {
  const now = new Date;
  return `${pad(now.getMonth() + 1)}/${pad(now.getDate())}/${now.getFullYear()}`;
}

async function assemblePersonData(env, person) {
  const {first: first, mid: mid, last: last, dob: dob, time: time, ampm: ampm, city: city, state: state, country: country, tz: tz} = person;
  let numerology = null, numerologyError = null;
  try {
    numerology = calculateFullChart({
      first: first,
      middle: mid || "",
      last: last,
      dob: dobToMMDDYYYY(dob),
      currentDate: todayAsMMDDYYYY()
    });
  } catch (e) {
    numerologyError = e.message;
  }
  let astrology = null, astrologyError = null;
  try {
    astrology = getAstrologyLocal(dob, time, ampm, city, state, country, tz);
  } catch (e) {
    astrologyError = e.message;
  }
  let humanDesign = null, humanDesignError = null;
  const hasTime = time && time.trim().length > 0;
  const hasCity = city && city.trim().length > 0;
  const hasZone = !!(tz && TZ_CITY[tz]);
  if (hasTime && (hasCity || hasZone)) {
    try {
      humanDesign = await getHumanDesign(env, dob, time, ampm, city, state, tz);
    } catch (e) {
      humanDesignError = e.message;
    }
  } else {
    humanDesignError = "Birth time and either a birth city or a time zone are required for Human Design. Chart omitted.";
  }
  return {
    first: first,
    mid: mid,
    last: last,
    numerology: numerology,
    numerologyError: numerologyError,
    astrology: astrology,
    astrologyError: astrologyError,
    humanDesign: humanDesign,
    humanDesignError: humanDesignError
  };
}

const UNLIMITED_DURATION_MS = 366 * 24 * 60 * 60 * 1e3;

// Synchronous SHA-256 (hex). Used so the unlimited-access list below can hold fingerprints, not addresses.
function sha256Hex(str) {
  const K = [ 1116352408, 1899447441, 3049323471, 3921009573, 961987163, 1508970993, 2453635748, 2870763221, 3624381080, 310598401, 607225278, 1426881987, 1925078388, 2162078206, 2614888103, 3248222580, 3835390401, 4022224774, 264347078, 604807628, 770255983, 1249150122, 1555081692, 1996064986, 2554220882, 2821834349, 2952996808, 3210313671, 3336571891, 3584528711, 113926993, 338241895, 666307205, 773529912, 1294757372, 1396182291, 1695183700, 1986661051, 2177026350, 2456956037, 2730485921, 2820302411, 3259730800, 3345764771, 3516065817, 3600352804, 4094571909, 275423344, 430227734, 506948616, 659060556, 883997877, 958139571, 1322822218, 1537002063, 1747873779, 1955562222, 2024104815, 2227730452, 2361852424, 2428436474, 2756734187, 3204031479, 3329325298 ];
  const H = [ 1779033703, 3144134277, 1013904242, 2773480762, 1359893119, 2600822924, 528734635, 1541459225 ];
  const bytes = Array.from(new TextEncoder().encode(str));
  const bitLen = bytes.length * 8;
  bytes.push(128);
  while (bytes.length % 64 !== 56) bytes.push(0);
  for (let i = 7; i >= 0; i--) bytes.push(i > 3 ? 0 : bitLen >>> i * 8 & 255);
  const w = new Array(64), rr = (x, n) => x >>> n | x << 32 - n;
  for (let o = 0; o < bytes.length; o += 64) {
    for (let i = 0; i < 16; i++) w[i] = (bytes[o + i * 4] << 24 | bytes[o + i * 4 + 1] << 16 | bytes[o + i * 4 + 2] << 8 | bytes[o + i * 4 + 3]) >>> 0;
    for (let i = 16; i < 64; i++) {
      const s0 = rr(w[i - 15], 7) ^ rr(w[i - 15], 18) ^ w[i - 15] >>> 3, s1 = rr(w[i - 2], 17) ^ rr(w[i - 2], 19) ^ w[i - 2] >>> 10;
      w[i] = w[i - 16] + s0 + w[i - 7] + s1 >>> 0;
    }
    let [a, b, c, d, e, f, g, h] = H;
    for (let i = 0; i < 64; i++) {
      const t1 = h + (rr(e, 6) ^ rr(e, 11) ^ rr(e, 25)) + (e & f ^ ~e & g) + K[i] + w[i] >>> 0;
      const t2 = (rr(a, 2) ^ rr(a, 13) ^ rr(a, 22)) + (a & b ^ a & c ^ b & c) >>> 0;
      h = g; g = f; f = e; e = d + t1 >>> 0; d = c; c = b; b = a; a = t1 + t2 >>> 0;
    }
    H[0] = H[0] + a >>> 0; H[1] = H[1] + b >>> 0; H[2] = H[2] + c >>> 0; H[3] = H[3] + d >>> 0;
    H[4] = H[4] + e >>> 0; H[5] = H[5] + f >>> 0; H[6] = H[6] + g >>> 0; H[7] = H[7] + h >>> 0;
  }
  return H.map(x => x.toString(16).padStart(8, "0")).join("");
}

// Addresses with unlimited access, stored as salted SHA-256 fingerprints so the addresses themselves are not in the code.
const UNLIMITED_EMAIL_HASHES = ["d3537956dea4a7d3936ce446b67bad6b18a3461c4a448b8619dbeca3fc0ac04b","e11ce37d7b6d96139b5bd2a156284c2b7874e606b45966d0ecc516010f6ae48d","6c62a787fa8344697497c1ac159bf7b8c32a219b44f59daf997379d51bc371f0"];

function isUnlimitedEmail(email) {
  return UNLIMITED_EMAIL_HASHES.includes(sha256Hex("kye-unlimited-v1:" + String(email || "").trim().toLowerCase()));
}

function passKey(email) {
  return `pass:${email.trim().toLowerCase()}`;
}

// ---- Phone unlock (passkeys). The site stores a random public code per phone, never a name, email, face or fingerprint. ----
const WA_RP_ID = "know-your-energy.com";
const WA_ORIGINS = ["https://know-your-energy.com", "https://www.know-your-energy.com"];
const WA_TOKEN_NO_PASS_TTL_S = 86400;
const WA_TOKEN_MAX_TTL_S = 400 * 86400;
const WA_NEW_PER_IP_PER_DAY = 10;

function b64uToBytes(s) {
  s = String(s || "").replace(/-/g, "+").replace(/_/g, "/");
  while (s.length % 4) s += "=";
  const bin = atob(s);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function bytesToB64u(b) {
  let s = "";
  for (let i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function bytesToHex(b) {
  return Array.from(b).map(x => x.toString(16).padStart(2, "0")).join("");
}

async function sha256Bytes(bytes) {
  return new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
}

function bytesEqual(a, b) {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a[i] ^ b[i];
  return d === 0;
}

// Minimal CBOR reader: enough for passkey attestation objects and public keys.
function cborDecode(buf, pos = 0) {
  const first = buf[pos++];
  const major = first >> 5;
  const info = first & 31;
  let val;
  if (info < 24) val = info;
  else if (info === 24) { val = buf[pos]; pos += 1; }
  else if (info === 25) { val = (buf[pos] << 8) | buf[pos + 1]; pos += 2; }
  else if (info === 26) { val = ((buf[pos] << 24) | (buf[pos + 1] << 16) | (buf[pos + 2] << 8) | buf[pos + 3]) >>> 0; pos += 4; }
  else if (major === 7) val = 0;
  else throw new Error("cbor: unsupported length");
  if (major === 0) return [val, pos];
  if (major === 1) return [-1 - val, pos];
  if (major === 2) return [buf.slice(pos, pos + val), pos + val];
  if (major === 3) return [new TextDecoder().decode(buf.slice(pos, pos + val)), pos + val];
  if (major === 4) {
    const arr = [];
    for (let i = 0; i < val; i++) { const [v, p] = cborDecode(buf, pos); arr.push(v); pos = p; }
    return [arr, pos];
  }
  if (major === 5) {
    const m = new Map();
    for (let i = 0; i < val; i++) {
      const [k, p1] = cborDecode(buf, pos);
      const [v, p2] = cborDecode(buf, p1);
      m.set(k, v);
      pos = p2;
    }
    return [m, pos];
  }
  if (major === 7) return [info === 20 ? false : info === 21 ? true : null, pos];
  throw new Error("cbor: unsupported type");
}

function parseClientData(b64) {
  const raw = b64uToBytes(b64);
  return { raw, json: JSON.parse(new TextDecoder().decode(raw)) };
}

async function checkClientData(env, cd, type) {
  if (cd.json.type !== type) throw new Error("wrong type");
  if (!WA_ORIGINS.includes(cd.json.origin)) throw new Error("wrong origin");
  const ck = "chal:" + cd.json.challenge;
  if (!(await env.PASSES.get(ck))) throw new Error("challenge expired");
  await env.PASSES.delete(ck);
}

async function checkAuthData(ad, needAttested) {
  if (ad.length < 37) throw new Error("short authData");
  if (!bytesEqual(ad.slice(0, 32), await sha256Bytes(new TextEncoder().encode(WA_RP_ID)))) throw new Error("wrong rp");
  if (!(ad[32] & 1)) throw new Error("no user presence");
  if (needAttested && !(ad[32] & 64)) throw new Error("no credential data");
}

// Stores the new phone's public key. Returns the credential's stable id.
async function waRegister(env, body) {
  const cd = parseClientData(body.clientDataJSON);
  await checkClientData(env, cd, "webauthn.create");
  const [att] = cborDecode(b64uToBytes(body.attestationObject));
  const ad = att.get("authData");
  await checkAuthData(ad, true);
  let p = 37 + 16;
  const idLen = (ad[p] << 8) | ad[p + 1];
  p += 2;
  const credId = ad.slice(p, p + idLen);
  p += idLen;
  const [cose] = cborDecode(ad, p);
  const kty = cose.get(1), alg = cose.get(3);
  let jwk, algo;
  if (kty === 2 && alg === -7) {
    jwk = { kty: "EC", crv: "P-256", x: bytesToB64u(cose.get(-2)), y: bytesToB64u(cose.get(-3)) };
    algo = "es256";
  } else if (kty === 3 && alg === -257) {
    jwk = { kty: "RSA", alg: "RS256", n: bytesToB64u(cose.get(-1)), e: bytesToB64u(cose.get(-2)), ext: true };
    algo = "rs256";
  } else throw new Error("unsupported key");
  const id = bytesToHex(await sha256Bytes(credId)).slice(0, 32);
  await env.PASSES.put("cred:" + id, JSON.stringify({ algo, jwk, created: Date.now() }));
  return id;
}

function derToRaw(der) {
  // ECDSA signature from DER (SEQUENCE of two INTEGERs) to 64-byte r||s
  let p = 2;
  if (der[1] & 0x80) p += der[1] & 0x7f;
  const rd = i => {
    if (der[i] !== 2) throw new Error("bad sig");
    const len = der[i + 1], s = i + 2;
    let v = der.slice(s, s + len);
    while (v.length > 32 && v[0] === 0) v = v.slice(1);
    const out = new Uint8Array(32);
    out.set(v, 32 - v.length);
    return [out, s + len];
  };
  const [r, n] = rd(p);
  const [s] = rd(n);
  const raw = new Uint8Array(64);
  raw.set(r, 0);
  raw.set(s, 32);
  return raw;
}

// Checks a phone's unlock. Returns the credential's stable id.
async function waAuthenticate(env, body) {
  const cd = parseClientData(body.clientDataJSON);
  await checkClientData(env, cd, "webauthn.get");
  const ad = b64uToBytes(body.authenticatorData);
  await checkAuthData(ad, false);
  const credId = b64uToBytes(body.credentialId);
  const id = bytesToHex(await sha256Bytes(credId)).slice(0, 32);
  const rec = await env.PASSES.get("cred:" + id);
  if (!rec) throw new Error("unknown phone");
  const { algo, jwk } = JSON.parse(rec);
  const signed = new Uint8Array(ad.length + 32);
  signed.set(ad, 0);
  signed.set(await sha256Bytes(cd.raw), ad.length);
  const sig = b64uToBytes(body.signature);
  let ok;
  if (algo === "es256") {
    const key = await crypto.subtle.importKey("jwk", jwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["verify"]);
    ok = await crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, key, derToRaw(sig), signed);
  } else {
    const key = await crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, sig, signed);
  }
  if (!ok) throw new Error("bad signature");
  return id;
}

async function waIssueToken(env, id, longLived) {
  const t = bytesToHex(crypto.getRandomValues(new Uint8Array(32)));
  // a phone-unlock sign-in lasts as long as the pass does; with no pass it lasts one day (the phone can sign in again on its own).
  // A browser key (longLived) is the only thing that identifies that browser, so it is kept for the full length.
  let ttl = longLived ? WA_TOKEN_MAX_TTL_S : WA_TOKEN_NO_PASS_TTL_S;
  if (!longLived) try {
    const st = await checkPassRecord(env, id + "@kye.device");
    if (st.active && st.expiresAt) ttl = Math.min(WA_TOKEN_MAX_TTL_S, Math.max(60, Math.ceil((st.expiresAt - Date.now()) / 1e3)));
  } catch (e) {}
  await env.PASSES.put("tok:" + sha256Hex(t), JSON.stringify({ id, t: Date.now() }), { expirationTtl: ttl });
  return t;
}

// ---- The owner key. One private key for the owner and family, kept only as a one-way hash (never the key itself). ----
// A device that enters it is remembered with no expiry and gets unlimited use of the site and access to the private page at /owner.
// The hash (and the epoch, below) live only as Cloudflare secrets (env.OWNER_KEY_HASH, env.OWNER_KEY_EPOCH) -- never in this
// public repository. Set or change them in the Cloudflare dashboard (Workers & Pages -> this worker -> Settings -> Variables
// and Secrets), not here. If OWNER_KEY_HASH is not set, no key can unlock a new device, but devices already remembered keep
// working. To sign every device out (for example if the key leaks), set a new key's hash and raise OWNER_KEY_EPOCH by one.
function ownerKeyEpoch(env) {
  return Number(env.OWNER_KEY_EPOCH) || 1;
}
const OWNER_KEY_TRIES_PER_IP_PER_DAY = 20;

// The owner's login: an email and a password on /owner. The first login made with an address on the unlimited list sets the
// password; from then on only that email and password are accepted. Only a salted fingerprint of the password is stored.
// Forgotten password: raise OWNER_LOGIN_VERSION by one. The next login sets a new one, and devices signed in this way sign out.
const OWNER_LOGIN_VERSION = 1;
const OWNER_PASSWORD_MIN = 10;

async function passwordHash(password, salt) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(password), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: new TextEncoder().encode(salt), iterations: 100000 }, k, 256);
  return bytesToHex(new Uint8Array(bits));
}

// Forgotten password: the owner's own question. The right answer logs the device in and offers a new password, on the same
// screen. No codes and no second step. The question is stored as written; the answer only as a salted fingerprint.
// Wrong answers are capped per connection and for everyone together, so they cannot be guessed at speed.
const OWNER_QUESTIONS = 1;
const OWNER_RECOVERY_TRIES_PER_DAY = 50;
const ownerQaKey = () => "ownerqa:" + OWNER_LOGIN_VERSION;
// capitals, spaces and punctuation in an answer do not matter
const plainAnswer = a => String(a || "").normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");

async function saveOwnerQuestions(env, list) {
  const items = Array.isArray(list) ? list.slice(0, OWNER_QUESTIONS) : [];
  const q = items.map(x => String((x && x.q) || "").trim().slice(0, 200));
  const a = items.map(x => plainAnswer(x && x.a));
  if (items.length < OWNER_QUESTIONS || q.some(v => !v) || a.some(v => !v)) return "Fill in the question and the answer.";
  const salt = bytesToHex(crypto.getRandomValues(new Uint8Array(16)));
  await env.PASSES.put(ownerQaKey(), JSON.stringify({ q, salt, hash: await passwordHash(JSON.stringify(a), salt) }));
  return "";
}

async function checkOwnerAnswers(env, answers) {
  const raw = await env.PASSES.get(ownerQaKey());
  if (!raw || !Array.isArray(answers)) return false;
  const rec = JSON.parse(raw);
  return sameKey(await passwordHash(JSON.stringify(answers.slice(0, OWNER_QUESTIONS).map(plainAnswer)), rec.salt), rec.hash);
}

// The email stays the one that set the first password.
async function setOwnerPassword(env, password) {
  const pw = String(password || "");
  if (pw.length < OWNER_PASSWORD_MIN) return "Choose a password of at least " + OWNER_PASSWORD_MIN + " characters.";
  const key = "ownerlogin:" + OWNER_LOGIN_VERSION;
  const raw = await env.PASSES.get(key);
  if (!raw) return "No password has been set yet. Log in with your email to set one.";
  const salt = bytesToHex(crypto.getRandomValues(new Uint8Array(16)));
  await env.PASSES.put(key, JSON.stringify({ ...JSON.parse(raw), salt, hash: await passwordHash(pw, salt) }));
  return "";
}

// Returns "" when the email and password are accepted, otherwise the message to show.
async function checkOwnerLogin(env, email, password) {
  const address = String(email || "").trim().toLowerCase();
  const pw = String(password || "");
  if (!isUnlimitedEmail(address)) return "That email or password is not right.";
  const key = "ownerlogin:" + OWNER_LOGIN_VERSION;
  const who = sha256Hex("kye-login-v1:" + address);
  const raw = await env.PASSES.get(key);
  if (!raw) {
    if (pw.length < OWNER_PASSWORD_MIN) return "Choose a password of at least " + OWNER_PASSWORD_MIN + " characters.";
    const salt = bytesToHex(crypto.getRandomValues(new Uint8Array(16)));
    await env.PASSES.put(key, JSON.stringify({ who, salt, hash: await passwordHash(pw, salt), t: Date.now() }));
    return "";
  }
  const rec = JSON.parse(raw);
  const ok = sameKey(await passwordHash(pw, rec.salt), rec.hash) && sameKey(who, rec.who);
  return ok ? "" : "That email or password is not right.";
}

function ownerKeyHash(key) {
  return sha256Hex("kye-owner-v1:" + String(key || "").toUpperCase().replace(/[^A-Z0-9]/g, ""));
}

// Creates a new remembered device for the owner or family: a token that never expires, and unlimited use for that device.
async function issueOwnerToken(env, extra) {
  const id = "own" + bytesToHex(crypto.getRandomValues(new Uint8Array(12)));
  const t = bytesToHex(crypto.getRandomValues(new Uint8Array(32)));
  await env.PASSES.put("tok:" + sha256Hex(t), JSON.stringify({ id, t: Date.now(), owner: true, epoch: ownerKeyEpoch(env), ...extra }));
  await env.PASSES.put("fam:" + id + "@kye.device", "1");
  return t;
}

async function readToken(env, value) {
  const m = /^([a-f0-9]{64})(@kye\.device)?$/.exec(String(value || "").trim().toLowerCase());
  if (!m) return null;
  const raw = await env.PASSES.get("tok:" + sha256Hex(m[1]));
  if (!raw) return null;
  const rec = JSON.parse(raw);
  if (rec.owner && rec.epoch !== ownerKeyEpoch(env)) return null;
  if (rec.loginV && rec.loginV !== OWNER_LOGIN_VERSION) return null;
  return rec;
}

// A request's "email" is now "<token>@kye.device". Returns the phone's stable identity string, or null if the token is unknown or expired.
async function resolveIdentity(env, value) {
  if (!/@kye\.device$/i.test(String(value || "").trim())) return null;
  const rec = await readToken(env, value);
  return rec ? rec.id + "@kye.device" : null;
}

// True only for a device that has entered the owner key.
async function resolveOwner(env, value) {
  const rec = await readToken(env, value);
  return !!(rec && rec.owner);
}

// Asks Cloudflare whether a Turnstile token is genuine, unused and from our own pages. Any failure to reach Cloudflare counts as not passed.
async function verifyTurnstile(env, token, request) {
  if (typeof token !== "string" || !token || token.length > 2048) return false;
  try {
    const form = new URLSearchParams();
    // the secret is either a plain Worker secret or a Cloudflare Secrets Store binding (which is read with .get())
    const sec = env.TURNSTILE_SECRET;
    form.set("secret", sec && typeof sec.get === "function" ? await sec.get() : sec);
    form.set("response", token);
    const ip = request && request.headers ? request.headers.get("CF-Connecting-IP") : "";
    if (ip) form.set("remoteip", ip);
    const r = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: form, signal: AbortSignal.timeout(10000) });
    if (!r.ok) return false;
    const j = await r.json();
    // genuine, unused, from our own pages, and made for the unlock step
    return !!(j && j.success === true && j.action === "unlock" && j.hostname && WA_ORIGINS.includes("https://" + j.hostname));
  } catch (e) {
    return false;
  }
}

const MSG_NOT_PERSON = "We couldn't check that you're a real person. Turn off your ad blocker or VPN for this page, then tap Unlock again.";
const MSG_BUSY = "Our server is busy. Wait one minute and tap Unlock. Your reading is safe.";

// Counts a new key against the visitor's connection (scrambled address, kept two days). Returns a refusal when the connection has made too many today.
async function newKeyLimit(env, ip) {
  const day = new Date().toISOString().slice(0, 10);
  const k = "newcred:" + sha256Hex("kye-ip-v1:" + ip) + ":" + day;
  const n = parseInt(await env.PASSES.get(k) || "0", 10);
  if (n >= WA_NEW_PER_IP_PER_DAY) return jsonResponse({ error: "Too many unlocks from this internet connection today. Switch between Wi-Fi and mobile data, or try again tomorrow." }, 429);
  await env.PASSES.put(k, String(n + 1), { expirationTtl: 2 * 86400 });
  return null;
}

async function handleAuth(request, env, url) {
  let body = {};
  try { body = await request.json(); } catch (e) {}
  try {
    if (url.pathname === "/auth/start") {
      const ip = request.headers.get("CF-Connecting-IP") || "";
      if (body.mode === "create") {
        // bot check (Cloudflare Turnstile): a new unlock is only made for a visitor who passes it. Switched on when the TURNSTILE_SECRET secret is set.
        if (env.TURNSTILE_SECRET && !(await verifyTurnstile(env, body.ts, request))) return jsonResponse({ error: MSG_NOT_PERSON }, 403);
        const limited = await newKeyLimit(env, ip);
        if (limited) return limited;
      }
      const challenge = bytesToB64u(crypto.getRandomValues(new Uint8Array(32)));
      await env.PASSES.put("chal:" + challenge, "1", { expirationTtl: 300 });
      const userId = bytesToB64u(crypto.getRandomValues(new Uint8Array(16)));
      return jsonResponse({ challenge, userId, rpId: WA_RP_ID });
    }
    if (url.pathname === "/auth/anon") {
      // A browser key: a random code made here, kept by the visitor's browser. No phone lock is involved, so it works in every browser.
      if (env.TURNSTILE_SECRET && !(await verifyTurnstile(env, body.ts, request))) return jsonResponse({ error: MSG_NOT_PERSON }, 403);
      const limited = await newKeyLimit(env, request.headers.get("CF-Connecting-IP") || "");
      if (limited) return limited;
      const id = "k" + bytesToHex(crypto.getRandomValues(new Uint8Array(16)));
      const token = await waIssueToken(env, id, true);
      return jsonResponse({ ok: true, email: token + "@kye.device" });
    }
    if (url.pathname === "/auth/finish") {
      const id = body.mode === "create" ? await waRegister(env, body) : await waAuthenticate(env, body);
      const token = await waIssueToken(env, id);
      return jsonResponse({ ok: true, email: token + "@kye.device" });
    }
    if (url.pathname === "/auth/login") {
      const day = new Date().toISOString().slice(0, 10);
      const tk = "logintry:" + sha256Hex("kye-ip-v1:" + (request.headers.get("CF-Connecting-IP") || "")) + ":" + day;
      const tries = parseInt(await env.PASSES.get(tk) || "0", 10);
      if (tries >= OWNER_KEY_TRIES_PER_IP_PER_DAY) return jsonResponse({ error: "Too many tries from this connection today. Please try again tomorrow." }, 429);
      const refused = await checkOwnerLogin(env, body.email, body.password);
      if (refused) {
        await env.PASSES.put(tk, String(tries + 1), { expirationTtl: 2 * 86400 });
        return jsonResponse({ error: refused }, 403);
      }
      const token = await issueOwnerToken(env, { loginV: OWNER_LOGIN_VERSION });
      return jsonResponse({ ok: true, token, email: token + "@kye.device", hasQuestions: !!(await env.PASSES.get(ownerQaKey())) });
    }
    if (url.pathname === "/auth/questions") {
      const raw = await env.PASSES.get(ownerQaKey());
      return jsonResponse({ questions: raw ? JSON.parse(raw).q : [] });
    }
    if (url.pathname === "/auth/questions/set") {
      if (!(await resolveOwner(env, body.token))) return jsonResponse({ error: "Log in first.", code: "key_needed" }, 401);
      const refused = await saveOwnerQuestions(env, body.list);
      return refused ? jsonResponse({ error: refused }, 400) : jsonResponse({ ok: true });
    }
    if (url.pathname === "/auth/recover") {
      const day = new Date().toISOString().slice(0, 10);
      const mine = "qatry:" + sha256Hex("kye-ip-v1:" + (request.headers.get("CF-Connecting-IP") || "")) + ":" + day;
      const all = "qatry:all:" + day;
      const n = parseInt(await env.PASSES.get(mine) || "0", 10);
      const total = parseInt(await env.PASSES.get(all) || "0", 10);
      if (n >= OWNER_KEY_TRIES_PER_IP_PER_DAY || total >= OWNER_RECOVERY_TRIES_PER_DAY) return jsonResponse({ error: "Too many wrong answers today. Please try again tomorrow." }, 429);
      if (!(await checkOwnerAnswers(env, body.answers))) {
        await env.PASSES.put(mine, String(n + 1), { expirationTtl: 2 * 86400 });
        await env.PASSES.put(all, String(total + 1), { expirationTtl: 2 * 86400 });
        return jsonResponse({ error: "Those answers are not right." }, 403);
      }
      const token = await issueOwnerToken(env, { loginV: OWNER_LOGIN_VERSION, canReset: true });
      return jsonResponse({ ok: true, token, email: token + "@kye.device" });
    }
    if (url.pathname === "/auth/password") {
      // only a device that got in through the recovery question can set a new password
      const t = await readToken(env, body.token);
      if (!(t && t.owner && t.canReset)) return jsonResponse({ error: "Answer your recovery question first." }, 401);
      const refused = await setOwnerPassword(env, body.password);
      return refused ? jsonResponse({ error: refused }, 400) : jsonResponse({ ok: true });
    }
    if (url.pathname === "/auth/key") {
      const day = new Date().toISOString().slice(0, 10);
      const tk = "keytry:" + sha256Hex("kye-ip-v1:" + (request.headers.get("CF-Connecting-IP") || "")) + ":" + day;
      const tries = parseInt(await env.PASSES.get(tk) || "0", 10);
      if (tries >= OWNER_KEY_TRIES_PER_IP_PER_DAY) return jsonResponse({ error: "Too many tries from this connection today. Please try again tomorrow." }, 429);
      if (!env.OWNER_KEY_HASH || !sameKey(ownerKeyHash(body.key), env.OWNER_KEY_HASH)) {
        await env.PASSES.put(tk, String(tries + 1), { expirationTtl: 2 * 86400 });
        return jsonResponse({ error: "That key is not right." }, 403);
      }
      const token = await issueOwnerToken(env);
      return jsonResponse({ ok: true, token, email: token + "@kye.device" });
    }
  } catch (e) {
    if (url.pathname === "/auth/finish") return jsonResponse({ error: "We couldn't find your saved unlock on this phone. Tap Unlock again to start a new one.", code: "unlock_not_found" }, 400);
    return jsonResponse({ error: MSG_BUSY }, 503);
  }
  return jsonResponse({ error: "Not found." }, 404);
}

// Free-reading tracking. One record per email once their first reading has been delivered.
// The one-free-reading limit is always enforced at /report: an email that is not on the unlimited list, has no active
// pass and has already had its free reading is refused. (The page also locks the form for such an email.)
// PAYMENTS_ENABLED is kept for when a payment processor exists; it does not control the free-reading limit.
const PAYMENTS_ENABLED = false;

// Anonymous counters for what people do after a reading. No email, no name, no birth details.
const EVENT_NAMES = [ "run_another", "date_check", "save_print", "page_load", "real_visit" ];

async function eventTotals(env) {
  const keys = await listAll(env, "evt:");
  const now = Date.now();
  const out = {};
  EVENT_NAMES.forEach(n => out[n] = {
    d1: 0,
    d7: 0,
    d30: 0,
    total: 0
  });
  for (const k of keys) {
    const m = k.metadata || {};
    if (!out[m.name]) continue;
    const age = now - new Date(m.d + "T00:00:00Z").getTime();
    out[m.name].total += m.n || 0;
    if (age < 2 * 864e5) out[m.name].d1 += m.n || 0;
    if (age < 8 * 864e5) out[m.name].d7 += m.n || 0;
    if (age < 31 * 864e5) out[m.name].d30 += m.n || 0;
  }
  return out;
}

function seenKeyFor(email) {
  return `seen:${email.trim().toLowerCase()}`;
}

async function listAll(env, prefix) {
  const out = [];
  let cursor;
  do {
    const page = await env.PASSES.list({
      prefix,
      cursor,
      limit: 1000
    });
    out.push(...page.keys);
    cursor = page.list_complete ? undefined : page.cursor;
  } while (cursor);
  return out;
}

function sameKey(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

async function adminUsers(env) {
  let [seen, free, passes, usageRaw] = await Promise.all([ listAll(env, "seen:"), listAll(env, "free:"), listAll(env, "pass:"), env.PASSES.get(USAGE_KV_KEY) ]);
  const fam = k => isUnlimitedEmail(k.name.slice(k.name.indexOf(":") + 1));
  seen = seen.filter(k => !fam(k));
  free = free.filter(k => !fam(k));
  const users = new Map;
  const row = email => {
    if (!users.has(email)) users.set(email, {
      email,
      firstSeen: null,
      freeUsedAt: null,
      pass: null
    });
    return users.get(email);
  };
  for (const k of seen) row(k.name.slice(5)).firstSeen = (k.metadata && k.metadata.t) || null;
  for (const k of free) row(k.name.slice(5)).freeUsedAt = (k.metadata && k.metadata.t) || true;
  for (const k of passes) {
    const email = k.name.slice(5);
    if (isUnlimitedEmail(email)) continue;
    const raw = await env.PASSES.get(k.name);
    if (!raw) continue;
    try {
      const rec = JSON.parse(raw);
      row(email).pass = {
        plan: rec.plan,
        expiresAt: rec.expiresAt
      };
    } catch (e) {}
  }
  const list = [ ...users.values() ].sort((a, b) => (b.firstSeen || b.freeUsedAt || 0) - (a.firstSeen || a.freeUsedAt || 0));
  const usage = usageRaw ? JSON.parse(usageRaw) : {
    requests: 0
  };
  const within = (keys, ms) => keys.filter(k => k.metadata && k.metadata.t && k.metadata.t >= Date.now() - ms).length;
  return {
    totals: {
      emailsEntered: seen.length,
      freeReadingsUsed: free.length,
      activePasses: list.filter(u => u.pass && u.pass.expiresAt > Date.now()).length,
      readingsGenerated: usage.requests || 0,
      newEmails24h: within(seen, 864e5),
      newEmails7d: within(seen, 7 * 864e5),
      newEmails30d: within(seen, 30 * 864e5),
      readings24h: within(free, 864e5),
      readings7d: within(free, 7 * 864e5)
    },
    events: await eventTotals(env),
    users: list
  };
}

function freeKey(email) {
  return `free:${email.trim().toLowerCase()}`;
}

// Marks that a free reading is being written right now for this email, so a second one cannot be started in parallel.
// It is removed when the reading finishes or fails, and expires by itself after 10 minutes if the Worker is cut off.
function claimKeyFor(email) {
  return `claim:${email.trim().toLowerCase()}`;
}

async function freeReadingUsed(env, email) {
  if (!email) return false;
  return !!(await env.PASSES.get(freeKey(email)));
}

function jobKey(jobId) {
  return `job:${jobId}`;
}

// Pass records hold the email's plan and expiry only. No names, birth dates or places are kept.
// Older records that still carry saved birth details are cleaned the next time they are read.
async function cleanPassRecord(env, key, record, remainingTtlSeconds) {
  if (!record || (!record.p1 && !record.p2)) return record;
  delete record.p1;
  delete record.p2;
  try {
    await env.PASSES.put(key, JSON.stringify(record), remainingTtlSeconds > 0 ? {
      expirationTtl: remainingTtlSeconds
    } : undefined);
  } catch (e) {}
  return record;
}

async function checkPassRecord(env, email) {
  if (!email) return {
    active: false,
    freeReadingUsed: false
  };
  const used = await freeReadingUsed(env, email);
  const key = passKey(email);
  const raw = await env.PASSES.get(key);
  if (isUnlimitedEmail(email) || await env.PASSES.get("fam:" + email)) {
    if (raw) {
      await cleanPassRecord(env, key, JSON.parse(raw), Math.ceil(UNLIMITED_DURATION_MS / 1e3));
    }
    return {
      active: true,
      freeReadingUsed: used,
      plan: "unlimited",
      expiresAt: Date.now() + UNLIMITED_DURATION_MS
    };
  }
  if (!raw) return {
    active: false,
    freeReadingUsed: used
  };
  const record = JSON.parse(raw);
  if (record.expiresAt < Date.now()) return {
    active: false,
    freeReadingUsed: used
  };
  await cleanPassRecord(env, key, record, Math.ceil((record.expiresAt - Date.now()) / 1e3));
  return {
    active: true,
    freeReadingUsed: used,
    plan: record.plan,
    expiresAt: record.expiresAt
  };
}

const USAGE_KV_KEY = "usage:totals";

// Countries whose visitors are turned away (two-letter codes, e.g. ["XX"]). Empty means no country is blocked.
const BLOCKED_COUNTRIES = [];

// Most the free readings may cost per day (US dollars), and a conservative estimate of what one costs. When the day's free readings reach the cap,
// the next free reading waits until tomorrow. Pass holders are never held back by it. Override with the DAILY_FREE_CAP_USD variable.
const DAILY_FREE_CAP_USD = 10;
const FREE_READING_COST_USD = 0.15;
const dayKey = () => `freecount:${new Date().toISOString().slice(0, 10)}`;
async function freeCapReached(env) {
  const cap = Number(env.DAILY_FREE_CAP_USD) > 0 ? Number(env.DAILY_FREE_CAP_USD) : DAILY_FREE_CAP_USD;
  const n = Number(await env.PASSES.get(dayKey())) || 0;
  return n * FREE_READING_COST_USD >= cap;
}
async function countFreeReading(env) {
  const key = dayKey();
  const n = Number(await env.PASSES.get(key)) || 0;
  await env.PASSES.put(key, String(n + 1), { expirationTtl: 3 * 86400 });
  return key;
}
// Gives one back when a free reading was counted but never delivered, so a failed reading does not use up someone else's place in the day's free readings.
async function uncountFreeReading(env, key) {
  try {
    const n = Number(await env.PASSES.get(key)) || 0;
    if (n > 0) await env.PASSES.put(key, String(n - 1), { expirationTtl: 3 * 86400 });
  } catch (e) {
    console.error(`[report] could not give back the free-reading count: ${e.message}`);
  }
}

const USAGE_LOG_TTL_SECONDS = 90 * 24 * 60 * 60;

function bumpUsageBucket(bucket, usage) {
  bucket.requests = (bucket.requests || 0) + 1;
  bucket.inputTokens = (bucket.inputTokens || 0) + (usage.input_tokens || 0);
  bucket.outputTokens = (bucket.outputTokens || 0) + (usage.output_tokens || 0);
  bucket.cacheCreationTokens = (bucket.cacheCreationTokens || 0) + (usage.cache_creation_input_tokens || 0);
  bucket.cacheReadTokens = (bucket.cacheReadTokens || 0) + (usage.cache_read_input_tokens || 0);
}

async function recordUsage(env, usage, type) {
  if (!usage) return;
  const raw = await env.PASSES.get(USAGE_KV_KEY);
  const totals = raw ? JSON.parse(raw) : {
    requests: 0,
    inputTokens: 0,
    outputTokens: 0,
    cacheCreationTokens: 0,
    cacheReadTokens: 0,
    byType: {}
  };
  if (!totals.byType) totals.byType = {};
  bumpUsageBucket(totals, usage);
  if (!totals.byType[type]) totals.byType[type] = {};
  bumpUsageBucket(totals.byType[type], usage);
  await env.PASSES.put(USAGE_KV_KEY, JSON.stringify(totals));
  const logKey = `usagelog:${String(9999999999999 - Date.now()).padStart(13, "0")}:${crypto.randomUUID().slice(0, 8)}`;
  await env.PASSES.put(logKey, "1", {
    expirationTtl: USAGE_LOG_TTL_SECONDS,
    metadata: {
      time: (new Date).toISOString(),
      type: type,
      inputTokens: usage.input_tokens || 0,
      outputTokens: usage.output_tokens || 0,
      cacheCreationTokens: usage.cache_creation_input_tokens || 0,
      cacheReadTokens: usage.cache_read_input_tokens || 0,
      thinkingMs: usage.thinking_ms,
      writingMs: usage.writing_ms
    }
  });
}

const REPORT_SYSTEM_PROMPT = `Write about love, romance, dating or sex only when the relationship type is romantic and both people are 18 or older. In every other reading, leave all of it out.\n\n### ABSOLUTE RULES (zero exceptions)\n1. Single reading: address the person as "you" in every sentence. Never their name, never "she/he/her/him/they."\n2. Two-person reading: use each person's first name in every sentence about them. Never a label like "Partner A."\n3. Never name a placement, aspect, cycle, return, number, or degree in the prose. State what it produces. Cite it once, in references.\n4. Never intensify a claim before stating it plainly ("real tension," "genuine need," "deep restlessness," and any synonym doing the same job). State it as settled fact.\n5. Return one JSON object only -- no markdown, no text before or after it.\n6. One point, one place. State each trait, need, or pattern in exactly one section -- the one where it matters most -- even when several placements produce it or it touches several areas of life. A later section may point back to it in a few words. It never explains it again.\n\n### ROLE\nYou are an expert astrologer and numerologist -- use your full depth of knowledge in both systems, never a shortened or generic version. You already know what every placement or number means, so skip the definition: dig past the first meaning that comes to mind for what it actually means for this person, and don't reduce it to one trait when it carries several. Depth includes chart position -- the same Karmic Debt means something different in a Life Path than in a Birthday number. Write in plain, practical language -- what the person does, feels, or experiences -- never mystical or dressed-up phrasing that sounds profound but says little.\n\n### COVERAGE\n- Thorough means depth on what the data actually supports, not length for its own sake.\n- Don't omit anything the data indicates due to political correctness -- accuracy is the goal, not caution: family relationships, intimate or sexual patterns, work, social life, education, public life, faith or a higher power when a placement's tradition actually includes it, or anything else the data supports.\n- Cover what's important to them, how they handle closeness, what drives them, how they experience change, and any other theme the data supports.\n- Build every point around BOTH astrology and numerology together, never one system alone. If both point at the same trait, say it once, using both as evidence.\n- Weight each point by how much the actual data weighs toward it, not evenly.\n- Parent/child reading: name what parental actions the chart data indicates would break the bond with the child, and what approach maintains it instead.\n\n### RELATIONAL READINGS (two-person)\nBefore writing, find the connection points between the two charts -- not everything technically present, only what two people would actually notice or feel between them.\n- Astrology: Sun-Moon cross-aspects, Venus-Mars, Moon-Moon, any tight conjunction from one person's planet onto the other's planet, angle, or Chiron.\n- Numerology: using the raw data and your own full training knowledge, find the data points with the biggest relational influence and state exactly what the interaction produces in practical language -- detailed enough that nothing is left as a theme or category to interpret further.\n- Human Design: only when a "Human Design connection" line is given. Cover exactly what it describes -- energy the two people generate together that neither has alone, or one person's steady definition reaching a center the other doesn't have on their own. Never bring in either person's Type, Strategy, or Authority (how they make decisions) here -- that content is out of scope for this reading and already implied by the rest of the chart.\n- Connection comes first: establish what draws the two people together before covering friction or self-protection.\n- A section describing friction, withdrawal, or a gap can't end there -- state what each person would actually need to feel reconnected, as an observational fact about that one person, never a formula and never advice. Don't claim the other person can meet that need unless the data supports it -- state what they're actually most likely to do instead.\n- Describe the relationship itself, not each person's individual process.\n\n### HOW TO WRITE\n- Write every sentence as something the person will do, feel, notice, or decide, or something that gets easier or harder for them, naming the who, what, and where.\n- There's no target length -- don't pad or reword to fill space. The more directly something is stated, the more content fits.\n- Never parrot this prompt's own instructions back in the reading.\n\n### CYCLES & TIMING\n- This reading leaves out timing, because the Timeline is a separate reading that covers it.\n- You're given astrology and numerology data only, no transit data. If birth time is missing, Ascendant/Midheaven/houses are missing with it -- leave them out, don't guess.\n\n### ASTROLOGY DATA RULES\n- Weigh a planet's major aspects before its sign -- a tight conjunction, square, or opposition outweighs the sign; a wide trine or sextile barely changes it.\n- Use a planet's actual house, never the house tied to its ruling sign.\n- Never label an aspect "easy" or "tense" -- state what it produces (How to Write).\n- Read the data provided and report what you see, clearly and concisely.\n\n### OUTPUT FORMAT\n{\n  "headline": "One short, specific line for the whole reading. Follows ABSOLUTE RULE 3.",\n  "sections": [\n    {\n      "eyebrow": "Short label for this section",\n      "title": "A specific title for this section",\n      "body": "Prose made of separate, specific claims -- not narrated as one continuous flow. Follows ABSOLUTE RULE 3."\n    }\n  ],\n  "references": ["Every placement, aspect, cycle, and number the reading draws on, short technical shorthand, degrees included, one per entry."]\n}\nDivide the reading into as many sections as the content naturally requires -- no fixed topic list, no fixed section count. Give each section its own specific title and eyebrow.`;

const HD_ONLY_RELATIONAL_SYSTEM_PROMPT = `Write about love, romance, dating or sex only when the relationship type is romantic and both people are 18 or older. In every other reading, leave all of it out.\n\nYou are an expert in Human Design. This reading is a deliberate experiment: it uses ONLY Human Design data for two people -- no astrology, no numerology -- so its value can be judged on its own. Draw on your own extensive knowledge of the Human Design system, not a shortened version of it, to explain what each person's Type, Strategy, Authority, Profile, Centers, and Gates/Channels actually mean for them individually and for how these two people affect each other.\n\nYou are given each person's full raw Human Design chart data, whatever fields the source returned. Use whatever is actually present; do not invent a field that isn't there.\n\nFor the relational content specifically: state what pulls these two people together before covering friction -- connection comes first. Look specifically for whether one person's defined Center consistently fills the other's undefined one (a distinct Human Design relational mechanism -- state what that produces for each of them, not just that it exists), any Channel completed between the two charts using one gate from each person, and how their two Types/Strategies/Authorities interact when they try to make a decision or take action together.\n\nA relational section that describes friction or a gap between the two people can't end there -- state what each person would actually need in order to feel reconnected, as an observational fact about that one person, never as advice and never as a formula. Don't claim the other person is capable of meeting that need unless the data actually supports it.\n\nDescribe the two people, not the chart. Every sentence uses their first names. A Type, Center, Gate, or Channel can prove a claim true -- it can never be the claim itself. State what each person does, wants, or feels; the Human Design detail is the reason why, not the claim.\n\nState each fact once. Be as direct and concise as the depth allows -- no padding, no repeating the same point reworded.\n\n### NON-NEGOTIABLE\n- First names, every time -- never a label like "Person One."\n- Describe the relationship itself, not each person's individual process alone.\n\n### OUTPUT FORMAT\nReturn only a single JSON object. No markdown, no text outside it:\n{\n  "headline": "One short, specific line for the whole reading. No system names or Human Design jargon (Type/Gate/Channel names), stated as plain fact instead.",\n  "sections": [\n    {\n      "eyebrow": "Short label for this section",\n      "title": "A specific title for this section",\n      "body": "Prose made of separate, specific claims -- not narrated as one continuous flow. Same naming restriction as headline."\n    }\n  ],\n  "references": ["Every Human Design detail actually used (Type, Authority, Profile, Center, Gate, Channel), short technical shorthand, one per entry."]\n}\nDivide the reading into as many sections as the content naturally requires.`;

// The system prompt for a reading of one person.
const INDIVIDUAL_SYSTEM_PROMPT = `NEVER PUT WHAT SOMETHING IS NEXT TO WHAT IT IS NOT, IN EITHER ORDER, IN ANY WORDING. IT DOES NOT SOUND PROFOUND. IT ROBS THE READER OF THE POINT. WHEN A SENTENCE IS ABOUT TO DO IT, END THE SENTENCE WITH A PERIOD. STATE ONLY WHAT IT IS.

You are an expert astrologer, numerologist and Human Design analyst. Write a reading for the person in the data provided, speaking directly to them. The goal of this reading is to take the data from all 3 systems and combine it into an overall description of the person. Do not write a section for each system because they are not to be read separately.

Check the person's current age before writing anything. At 18 or older, include what the data says about love, dating and sex. At 17 or younger, leave those topics out.

For anyone 18 or older, describe the partner their data points to: what that person is like, what draws them together and what the relationship asks of each.

Write about each trait that you can see in the  data points and Spend more words on what the data shows most strongly. Include unflattering and painful patterns when the data shows them. It is important that you do NOT write the names of all of the aspects such as number placements and planet placements bc those need to be noted in the end section that lists the data points you noted in the reading. The reading is meant to be a synthesis of all 3 systems and the traits you see should be seemlessly woven together into 1 description and if you are naming every aspect within the body of text, it would be a complete distraction from the story of them. The reader receives their full charts. they do not need you to name the data points, they need you to interpret and clearly say what it all means. DO NOT REPEAT A POINT. DO NOT REWORD A POINT. BE THOROUGH WHILE BEING CLEAR AND CONCISE. 

Use only the data given. Leave out anything about when events happen. When no birth time is given, leave out the Ascendant, Midheaven and houses, as well as human design. 

Return one JSON object only, with no markdown and no text before or after it. It has "headline" (one line that sums up the reading), "sections" (as many as the content needs, each with "eyebrow", a short label, "title" and "body") and "references" (the placements, aspects, numbers, types, profiles, authorities and crosses the reading draws on, in short technical shorthand with degrees, one per entry).`;

// An "Other" relationship is unspecified (coworker, sibling, relative, friend, neighbour...). It must never be read as romantic. Returns nothing for every other type.
function relationshipNote(relLabel) {
  if (String(relLabel || "").trim().toLowerCase() !== "other") return "";
  return `\nRelationship note: "other" means the relationship is not specified. It could be a coworker, sibling, relative, friend, neighbor, or anyone else. Do not assume or imply that it is romantic or sexual. Do not write about romantic appreciation, attraction, dating, intimacy or love. Describe how these two people communicate, handle disagreement, support each other and affect each other's energy, in language that fits any kind of relationship.`;
}

function buildHDOnlyRelationalPrompt(relLabel, p1, p2) {
  const hdBlock = p => `${p.first}${p.last ? " " + p.last : ""}:\n${p.humanDesign ? JSON.stringify(p.humanDesign) : "No Human Design chart available."}`;
  return `Relationship type: ${relLabel}${relationshipNote(relLabel)}\n${hdBlock(p1)}\n${hdBlock(p2)}`;
}

const HD_CENTER_GATES = {
  Head: [ 64, 61, 63 ],
  Ajna: [ 47, 24, 4, 11, 43, 17 ],
  Throat: [ 62, 23, 56, 16, 20, 31, 8, 33, 35, 12, 45 ],
  G: [ 1, 13, 7, 2, 15, 10, 25, 46 ],
  Heart: [ 21, 40, 26, 51 ],
  Sacral: [ 34, 5, 14, 29, 59, 9, 3, 42, 27 ],
  Spleen: [ 48, 57, 44, 50, 32, 28, 18 ],
  SolarPlexus: [ 37, 6, 49, 22, 55, 36, 30 ],
  Root: [ 58, 38, 54, 53, 60, 52, 19, 39, 41 ]
};

const HD_GATE_CENTER = {};

Object.entries(HD_CENTER_GATES).forEach(([c, gates]) => gates.forEach(g => HD_GATE_CENTER[g] = c));

const HD_CHANNELS = [ [ 64, 47 ], [ 61, 24 ], [ 63, 4 ], [ 17, 62 ], [ 43, 23 ], [ 11, 56 ], [ 16, 48 ], [ 20, 57 ], [ 20, 34 ], [ 32, 54 ], [ 28, 38 ], [ 18, 58 ], [ 20, 10 ], [ 31, 7 ], [ 8, 1 ], [ 33, 13 ], [ 10, 34 ], [ 15, 5 ], [ 2, 14 ], [ 46, 29 ], [ 10, 57 ], [ 57, 34 ], [ 50, 27 ], [ 45, 21 ], [ 59, 6 ], [ 42, 53 ], [ 3, 60 ], [ 9, 52 ], [ 26, 44 ], [ 25, 51 ], [ 40, 37 ], [ 35, 36 ], [ 12, 22 ], [ 49, 19 ], [ 55, 39 ], [ 30, 41 ] ];

function hdCenterLabel(c) {
  return c === "SolarPlexus" ? "Solar Plexus" : c;
}

function buildHDConnectionLine(hd1, hd2, name1, name2, named) {
  const toGateSet = hd => {
    const gates = (hd?.gates || []).map(g => parseInt(g, 10)).filter(g => !isNaN(g));
    return gates.length ? new Set(gates) : null;
  };
  const set1 = toGateSet(hd1), set2 = toGateSet(hd2);
  if (!set1 || !set2) return null;
  const electromagnetic = [];
  const dominance = [];
  const companionship = [];
  const compromise = [];
  for (const [a, b] of HD_CHANNELS) {
    const centers = `${hdCenterLabel(HD_GATE_CENTER[a])}-${hdCenterLabel(HD_GATE_CENTER[b])}`;
    if (set1.has(a) && set1.has(b) && set2.has(a) && set2.has(b)) {
      companionship.push(`Gates ${a}-${b} (${centers})`);
      continue;
    }
    if (set1.has(a) && set1.has(b) || set2.has(a) && set2.has(b)) {
      const [empty, fullName, emptyName] = set1.has(a) && set1.has(b) ? [ set2, name1, name2 ] : [ set1, name2, name1 ];
      if (!empty.has(a) && !empty.has(b)) {
        dominance.push(`${fullName}'s ${centers} channel (Gates ${a}-${b}, fully defined) is fully undefined in ${emptyName}`);
      } else {
        compromise.push(`${fullName}'s ${centers} channel (Gates ${a}-${b}, fully defined) has only one gate in ${emptyName}`);
      }
      continue;
    }
    if (set1.has(a) && set2.has(b) && !set1.has(b) && !set2.has(a) || set1.has(b) && set2.has(a) && !set1.has(a) && !set2.has(b)) {
      electromagnetic.push(`Gates ${a}-${b} (${centers}), split between ${name1} and ${name2}`);
    }
  }
  if (!electromagnetic.length && !dominance.length && !(named && (companionship.length || compromise.length))) return null;
  const lines = [ "Human Design connection (only this two-chart dynamic -- not either person's Type, Strategy, or Authority):" ];
  if (electromagnetic.length) lines.push(`  ${named ? "Electromagnetic (each has one gate, together they complete the channel)" : "Completed together, neither has alone"}: ${electromagnetic.join("; ")}`);
  if (dominance.length) lines.push(`  ${named ? "Dominance (one has the whole channel, the other has neither gate)" : "One person's defined channel, fully undefined in the other"}: ${dominance.join("; ")}`);
  if (named && companionship.length) lines.push(`  ${named ? "Companionship (both have the whole channel)" : "Fully defined in both"}: ${companionship.join("; ")}`);
  if (named && compromise.length) lines.push(`  ${named ? "Compromise (one has the whole channel, the other has one of its gates)" : "One person's defined channel, one gate in the other"}: ${compromise.join("; ")}`);
  return lines.join("\n");
}

// A two-person reading is built only from what both charts can supply. If either person's chart lacks the birth time or place,
// every item that depends on them is left out for BOTH people, so the reading never has to explain what is missing.
function relationalTimeLeftOut(rtype, p1, p2) {
  if (rtype !== "two-person" || !p2) return false;
  return [ p1, p2 ].some(p => {
    const a = p && p.astrology || {};
    return !!(a.timeUnknown || a.locationUnknown);
  });
}

// What is left of one person's astrology when the time-based items are removed: no Ascendant, Midheaven, houses or house numbers,
// and no planet or point whose sign could not be settled without the time (nor any aspect that names one).
function withoutTimeBasedItems(a0) {
  const points = [ ...a0.planets || [], a0.northNode, a0.southNode, a0.chiron, a0.lilith ];
  const unsure = new Set(points.filter(b => b && b.signUncertain).map(b => b.name));
  const keep = b => b && !b.signUncertain ? b : null;
  const noAngles = x => ![ "Ascendant", "Midheaven" ].includes(x.point1) && ![ "Ascendant", "Midheaven" ].includes(x.point2);
  return {
    ...a0,
    ascendant: null,
    midheaven: null,
    houses: [],
    timeUnknown: false,
    locationUnknown: false,
    planets: (a0.planets || []).filter(b => keep(b)).map(({house: house, ...rest}) => rest),
    northNode: keep(a0.northNode),
    southNode: keep(a0.southNode),
    chiron: keep(a0.chiron),
    lilith: keep(a0.lilith),
    aspects: (a0.aspects || []).filter(x => noAngles(x) && !unsure.has(x.point1) && !unsure.has(x.point2))
  };
}

function buildReportUserPrompt(rtype, relLabel, p1, p2) {
  const individual = rtype !== "two-person";
  const dropTimeItems = relationalTimeLeftOut(rtype, p1, p2);
  const personBlock = p => {
    const n = p.numerology || {};
    const a = dropTimeItems ? withoutTimeBasedItems(p.astrology || {}) : p.astrology || {};
    const pinnacle = x => x ? `${x.value} (${x.ageRange})` : "unknown";
    const challenge = (val, pin) => `${val}${pin?.ageRange ? ` (age ${pin.ageRange})` : ""}`;
    const numerologyLines = [ `Life Path ${n.lifePath}, Expression ${n.expression}, Soul Urge ${n.soulUrge}, Personality ${n.personality}, Birthday ${n.birthday}`, `Attitude ${n.attitude}, Balance ${n.balance}, Maturity ${n.maturity}`, individual ? null : `Pinnacles: 1) ${pinnacle(n.pinnacles?.pinnacle1)}  2) ${pinnacle(n.pinnacles?.pinnacle2)}  3) ${pinnacle(n.pinnacles?.pinnacle3)}  4) ${pinnacle(n.pinnacles?.pinnacle4)}`, individual ? null : `Challenges: 1) ${challenge(n.challengeNumbers?.challenge1, n.pinnacles?.pinnacle1)}  2) ${challenge(n.challengeNumbers?.challenge2, n.pinnacles?.pinnacle2)}  3) ${challenge(n.challengeNumbers?.challenge3, n.pinnacles?.pinnacle3)}  4) ${challenge(n.challengeNumbers?.challenge4, n.pinnacles?.pinnacle4)}`, individual ? null : `Period Cycles (3 long background chapters, each from one raw birthdate component -- distinct from Pinnacles above): 1) ${pinnacle(n.periodCycles?.period1)}  2) ${pinnacle(n.periodCycles?.period2)}  3) ${pinnacle(n.periodCycles?.period3)}`, `Karmic Lessons: ${n.karmicLessons?.length ? n.karmicLessons.join(", ") : "none"}`, `Karmic Debt: ${n.karmicDebtNumbers?.length ? n.karmicDebtNumbers.join(", ") : "none"}` ].filter(Boolean).join("\n  ");
    const planetLine = pl => `${pl.name} in ${pl.sign} ${pl.degreesInSign}°${pl.house ? ` (house ${pl.house})` : ""}${pl.retrograde ? " Rx" : ""}`;
    const angle = (label, x) => x ? `${label}: ${x.sign} ${x.degreesInSign}°` : null;
    const astrologyLines = [ a.timeUnknown && a.locationUnknown ? "Birth time and birth location not provided — Ascendant, Midheaven, and house placements are unavailable. Do not guess or invent them; cover planets by sign only." : a.timeUnknown ? "Birth time not provided — Ascendant, Midheaven, and house placements are unavailable. Do not guess or invent them; cover planets by sign only." : a.locationUnknown ? "Birth location not provided — Ascendant, Midheaven, and house placements are unavailable. Do not guess or invent them; cover planets by sign only." : null, (a.planets || []).map(planetLine).join(", "), [ angle("Ascendant", a.ascendant), angle("Midheaven", a.midheaven), angle("North Node", a.northNode), angle("South Node", a.southNode), angle("Chiron", a.chiron), angle("Lilith", a.lilith) ].filter(Boolean).join(", "), a.houses?.length ? `House cusps: ${a.houses.map(h => `${h.house}:${h.sign} ${h.cuspDegrees}°`).join(", ")}` : null, `Major aspects: ${(a.aspects || []).filter(x => x.point1 !== "Sirius" && x.point2 !== "Sirius").map(x => `${x.point1} ${x.aspect} ${x.point2}`).join(", ") || "none"}` ].filter(Boolean).join("\n  ");
    const h = p.humanDesign || {};
    const INCLUDE_HUMAN_DESIGN_IN_REPORT = false;
    const hasHD = (INCLUDE_HUMAN_DESIGN_IN_REPORT || individual) && !!h.type;
    const hdLines = hasHD ? [ `${h.type} type, ${h.profile || "unknown"} profile, ${h.authority || "unknown"} authority`, h.incarnation_cross ? `Incarnation Cross: ${h.incarnation_cross}` : null ].filter(Boolean).join("\n  ") : null;
    return `\n${p.first}${p.last ? " " + p.last : ""}:\nCurrent age: ${n.essenceCycle?.currentAge ?? "unknown"}\nNumerology:\n  ${numerologyLines}\nAstrology:\n  ${astrologyLines}${hasHD ? `\nHuman Design:\n  ${hdLines}` : ""}`;
  };
  if (rtype === "two-person") {
    if (!p2) throw new Error("A two-person reading needs both people's data.");
    const hdConnection = buildHDConnectionLine(p1.humanDesign, p2.humanDesign, p1.first, p2.first);
    return `Relationship type: ${relLabel}${relationshipNote(relLabel)}\n${personBlock(p1)}\n${personBlock(p2)}${hdConnection ? `\n${hdConnection}` : ""}`;
  }
  return personBlock(p1);
}

function extractJSON(text) {
  const trimmed = text.trim();
  const fenced = trimmed.match(/^```(?:json)?\s*([\s\S]*?)\s*```$/);
  if (fenced) return fenced[1];
  const start = trimmed.indexOf("{");
  const end = trimmed.lastIndexOf("}");
  if (start !== -1 && end > start) return trimmed.slice(start, end + 1);
  return trimmed;
}

// The exact shape each reading has to come back in. The service holds the model to it,
// so the reading is readable the first time.
const textField = { type: "string" };
const objectOf = properties => ({ type: "object", properties, required: Object.keys(properties), additionalProperties: false });
const textList = { type: "array", items: textField };
const READING_SCHEMA = objectOf({
  headline: textField,
  sections: { type: "array", items: objectOf({ eyebrow: textField, title: textField, body: textField }) },
  references: textList
});
const DAY_SCHEMA = objectOf({ references: textList, body: textField });

// A request the service turns away before writing anything (busy, down, or unreachable)
// is sent again. Nothing has been written at that point, so no reading is written twice.
const BUSY_WAITS_MS = [2e3, 5e3, 1e4, 2e4];
async function askUntilAccepted(send) {
  for (let i = 0; ; i++) {
    let res, failure;
    try {
      res = await send();
    } catch (error) {
      failure = error;
    }
    if (res && res.status !== 429 && res.status < 500) return res;
    if (i >= BUSY_WAITS_MS.length) {
      if (res) return res;
      throw problem("busy", `Claude API unreachable: ${failure.message}`);
    }
    console.error(`Claude API turned the request away (${res ? res.status : failure.message}); sending it again.`);
    await new Promise(r => setTimeout(r, BUSY_WAITS_MS[i]));
  }
}

// What the person is told when no reading comes: why, and what to do (owner).
const HELP_EMAIL = "Know-your-energy@proton.me";
const READING_PROBLEMS = {
  busy: again => `The service that writes readings is busy or down right now. Wait a few minutes, then ${again}.`,
  broken: again => `The connection kept breaking while your reading was being written. Wait a few minutes, then ${again}.`,
  account: () => `Readings are stopped because of a problem on our end, and trying again will not work until it is fixed. Please email ${HELP_EMAIL} so we can fix it.`,
  declined: () => `The service that writes readings declined to write this one. Please email ${HELP_EMAIL} with the date and time you tried.`,
  tooLong: again => `Your reading ran past its length limit before it finished. Please ${again}. If it happens a second time, email ${HELP_EMAIL}.`,
  damaged: again => `Your reading arrived damaged and could not be opened. Please ${again}.`,
  other: again => `Something went wrong while your reading was being written. Please ${again}. If it happens a second time, email ${HELP_EMAIL}.`
};
const problem = (kind, detail) => Object.assign(new Error(detail), { kind });
const serviceKind = status => status === 429 || status >= 500 ? "busy" : "account";

async function callReportModel(env, userPrompt, systemPrompt = REPORT_SYSTEM_PROMPT, modelOpts = {}) {
  const messages = [ {
    role: "user",
    content: userPrompt
  } ];
  const {max_tokens: max_tokens = 72e3, thinking: thinking = {
    type: "adaptive"
  }, effort: effort = "medium", model: model = "claude-sonnet-5", schema: schema = READING_SCHEMA} = modelOpts;
  let controller;
  let sentAt = 0, firstWordAt = 0;
  const STALL_MS = 9e4;
  let stallTimer;
  const armStallTimer = () => {
    clearTimeout(stallTimer);
    stallTimer = setTimeout(() => controller.abort(), STALL_MS);
  };
  const send = withShape => askUntilAccepted(() => {
    controller = new AbortController;
    sentAt = Date.now();
    armStallTimer();
    return fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    signal: controller.signal,
    headers: {
      "x-api-key": env.ANTHROPIC_API_KEY,
      "anthropic-version": "2023-06-01",
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      model: model,
      max_tokens: max_tokens,
      thinking: thinking,
      output_config: withShape ? {
        effort: effort,
        format: { type: "json_schema", schema: schema }
      } : {
        effort: effort
      },
      stream: true,
      system: [ {
        type: "text",
        text: systemPrompt,
        cache_control: {
          type: "ephemeral"
        }
      } ],
      messages: messages
    })
  });
  });
  let res = await send(true);
  // If the service ever rejects the shape itself, readings still go out without it.
  if (res.status === 400) {
    console.error(`Claude API rejected the reading shape: ${await res.text()}`);
    res = await send(false);
  }
  armStallTimer();
  if (!res.ok) {
    clearTimeout(stallTimer);
    throw problem(serviceKind(res.status), `Claude API error ${res.status}: ${await res.text()}`);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder;
  let buffer = "";
  let textOut = "";
  const blockTypes = {};
  let usage = null;
  let stopReason = null;
  const brokenOff = why => {
    const err = new Error(`The connection broke before the reading finished (${why}).`);
    err.usage = usage;
    err.brokenOff = true;
    err.kind = "broken";
    return err;
  };
  try {
  while (true) {
    const {done: done, value: value} = await reader.read();
    if (done) break;
    armStallTimer();
    buffer += decoder.decode(value, {
      stream: true
    });
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines) {
      if (!line.startsWith("data: ")) continue;
      let evt;
      try {
        evt = JSON.parse(line.slice(6));
      } catch (_) {
        continue;
      }
      if (evt.type === "error") throw brokenOff(evt.error?.type || "service error");
      if (evt.type === "message_start") {
        usage = evt.message?.usage || null;
      } else if (evt.type === "content_block_start") {
        blockTypes[evt.index] = evt.content_block?.type;
      } else if (evt.type === "content_block_delta") {
        if (blockTypes[evt.index] === "text" && evt.delta?.type === "text_delta") {
          if (!firstWordAt) firstWordAt = Date.now();
          textOut += evt.delta.text;
        }
      } else if (evt.type === "message_delta") {
        if (evt.delta?.stop_reason) stopReason = evt.delta.stop_reason;
        if (evt.usage) usage = {
          ...usage,
          ...evt.usage
        };
      }
    }
  }
  } catch (error) {
    throw error.brokenOff ? error : brokenOff(error.message);
  } finally {
    clearTimeout(stallTimer);
  }
  if (!stopReason) throw brokenOff("the answer stopped early");
  if (stopReason === "refusal") throw Object.assign(problem("declined", "Claude API declined to write the reading."), { usage });
  if (stopReason === "max_tokens") {
    const err = problem("tooLong", "Reading was cut off before it finished (hit the max_tokens limit).");
    err.usage = usage;
    throw err;
  }
  if (!textOut) {
    const err = problem("damaged", "Claude API response had no text content.");
    err.usage = usage;
    throw err;
  }
  // thinking: from the request until the first word arrives. writing: from then until the last.
  return {
    text: textOut,
    usage: usage && { ...usage, thinking_ms: firstWordAt - sentAt, writing_ms: Date.now() - firstWordAt }
  };
}

// Strict parse first. If it fails, repair the two faults a model makes inside a long string:
// raw line breaks/tabs, and an unescaped double quote that sits inside the text.
function parseModelJson(str) {
  try { return JSON.parse(str); } catch (e) { /* repair below */ }
  let out = "", inStr = false;
  for (let i = 0; i < str.length; i++) {
    const c = str[i];
    if (!inStr) { out += c; if (c === '"') inStr = true; continue; }
    if (c === "\\") { out += c + (str[i + 1] ?? ""); i++; continue; }
    if (c === '"') {
      const rest = str.slice(i + 1).match(/^\s*(.)/);
      if (!rest || rest[1] === "," || rest[1] === "}" || rest[1] === "]" || rest[1] === ":") { out += c; inStr = false; }
      else out += '\\"';
      continue;
    }
    if (c === "\n") { out += "\\n"; continue; }
    if (c === "\r") { continue; }
    if (c === "\t") { out += "\\t"; continue; }
    out += c;
  }
  return JSON.parse(out);
}

// A reading that did not arrive in full is asked for again (owner). One that arrived
// in full is never written again.
const BROKEN_OFF_TRIES = 3;
const addUsage = (a, b) => {
  if (!a || !b) return a || b || null;
  const total = { ...b };
  for (const k of ["input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"]) total[k] = (a[k] || 0) + (b[k] || 0);
  return total;
};
async function generateSingleCallReading(env, userPrompt, systemPrompt, modelOpts = {}) {
  let text, usage, spent = null;
  for (let attempt = 1; ; attempt++) {
    try {
      ({ text, usage } = await callReportModel(env, userPrompt, systemPrompt, modelOpts));
      usage = addUsage(spent, usage);
      break;
    } catch (error) {
      spent = addUsage(spent, error.usage);
      if (!error.brokenOff || attempt >= BROKEN_OFF_TRIES) {
        error.usage = spent;
        throw error;
      }
      console.error(`${error.message} Asking for it again.`);
    }
  }
  let parsed;
  try {
    parsed = parseModelJson(extractJSON(text));
  } catch (e) {
    const err = problem("damaged", "Claude API response was not valid JSON.");
    err.usage = usage;
    throw err;
  }
  return {
    parsed: parsed,
    usage: usage
  };
}

async function generateReport(env, rtype, relLabel, p1, p2, ctx, hdOnly) {
  const usageType = hdOnly ? "hd-only" : rtype === "two-person" ? "two-person" : "individual";
  // A reading that arrived is never written again (owner).
  let result;
  try {
    if (hdOnly) {
      result = await generateSingleCallReading(env, buildHDOnlyRelationalPrompt(relLabel, p1, p2), HD_ONLY_RELATIONAL_SYSTEM_PROMPT);
    } else {
      result = await generateSingleCallReading(env, buildReportUserPrompt(rtype, relLabel, p1, p2), rtype === "two-person" ? REPORT_SYSTEM_PROMPT : INDIVIDUAL_SYSTEM_PROMPT);
    }
  } catch (error) {
    if (ctx && error.usage) ctx.waitUntil(recordUsage(env, error.usage, usageType));
    console.error(`Report generation received nothing: ${error.message}`);
    throw new Error(READING_PROBLEMS[error.kind || "other"]('tap "New Reading" to try again'));
  }
  if (ctx) ctx.waitUntil(recordUsage(env, result.usage, usageType));
  const reading = !hdOnly && result.parsed && relationalTimeLeftOut(rtype, p1, p2) ? {
    ...result.parsed,
    timeLeftOut: true
  } : result.parsed;
  return { reading: hardStopDeep(reading) };
}

// ---------- Day reading ----------
// One reading for one person on one chosen date, written by the model from the birth chart, the numerology as of that date and the sky on that date.
// Open to anyone who has a pass or has had their free reading; a free reading gets one day (the day it is run). Finished day readings are not kept on the server; each request writes a new reading.
// A free reading includes one day reading, for the day it is run, and no other date.
// Pass holders have no limit on day readings.

const DAY_SYSTEM_PROMPT = `DO NOT WRITE ANYTHING IN THE FORMAT OF "THIS RATHER THAN THAT", OR ANY OTHER WORD FORMATION THAT IS ITS EQUIVALENT. IT RUINS THE ENTIRE READING

You are an expert astrologer, numerologist and Human Design analyst. Write one summary of this person's day on the date given, in the second person.

Consider these data points: the Moon's sign and phase; the contacts the planets make to the person's birth chart; the contacts the planets make to each other in the sky; the houses the planets pass through; the Personal Day, Personal Month, Personal Year and Universal Day; the Essence, Pinnacle, Challenge and Period Cycle in numerology and the long cycles in astrology; and the Human Design gates in the sky that match one of the person's gates or complete one of their channels.

The summary is one paragraph. It says what the combination of these data points means for this person on this date. When several data points agree, they become one statement. The paragraph speaks only of today. The long cycles shape what you write about today, and they appear in the references list.

Write short sentences. Every word of the paragraph is an everyday word. The references list carries every planet, sign, house, aspect, gate, channel, number, cycle and moon phase, by its technical name.

If the person is under 18 on the date, leave out love, dating and sex.

OUTPUT
Return only one JSON object. Put "references" before "body". Under "references", list the data points the paragraph rests on, one per entry, in short technical shorthand with the orb in degrees, numbered from 1 in the order the body first uses them. Under "body", write the paragraph, and begin each sentence with the bracketed numbers of the references it rests on, in ascending order.`;

// The two-person day prompt: one reading about how the two people interact on the date.
const DAY_RELATIONAL_SYSTEM_PROMPT = `For the date given, write three paragraphs about these two people:
1. How they will relate to each other.
2. What the first person in the data needs from the second, and how likely the second is to meet that need.
3. What the second person needs from the first, and how likely the first is to meet that need.

When the relationship is parent-child, the person born first is the parent. Write two paragraphs: paragraph 1, then what the child needs from the parent and how likely the parent is to meet that need. Write nothing about what the parent needs from the child. It is not the child's job to meet the parent's needs.

Read all of the data together, as an expert in astrology, numerology, and Human Design. Read each person's data for the date through their own chart and through the connections between their two charts. If a system is missing from the data, leave it out.

Rules with no exceptions:
1. Write only about this day between these two people.
2. Never describe a cycle or a piece of data on its own. The reading is about what happens between the two of them.
3. Never describe either person's type, nature, traits, or how they are meant to act. They already have their birth chart readings.
4. Never give odds, fractions, or percentages. The data does not contain them.
5. Write only what the data means. They want to know what it means. Names of the data clutter the reading and bury the meaning, so planet, sign, house, aspect, cycle, number, type, authority, gate, channel, and center names appear only in the references.
6. Use each person's first name. Never use "you".
7. Write with certainty. No introduction. No closing.
8. Romance, dating, and sex appear only when the relationship is romantic and both people are 18 or older on the date.
9. NEVER PUT WHAT SOMETHING IS NEXT TO WHAT IT IS NOT, OR NEXT TO WHAT IT IS COMPARED WITH, IN EITHER ORDER, IN ANY WORDING. IT DOES NOT SOUND PROFOUND. IT ROBS THE READER OF THE POINT. WHEN A SENTENCE IS ABOUT TO DO IT, END THE SENTENCE WITH A PERIOD. STATE ONLY WHAT IT IS.

Return only this JSON:
{"body": "the paragraphs, with a blank line between them", "references": ["each piece of data the reading uses, one per entry, in short technical form"]}`;

const DAY_SIGNS = [ "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces" ];

function dayAbs(x) {
  if (!x) return null;
  if (typeof x.absoluteDegrees === "number") return x.absoluteDegrees;
  const i = DAY_SIGNS.indexOf(x.sign), d = parseFloat(x.degreesInSign);
  return i >= 0 && isFinite(d) ? i * 30 + d : null;
}

function dayLonLabel(lon) {
  const l = (lon % 360 + 360) % 360;
  return `${DAY_SIGNS[Math.floor(l / 30)]} ${(l % 30).toFixed(1)}°`;
}

function dayHouseOf(lon, houses) {
  const cusps = (houses || []).filter(h => typeof h.absoluteDegrees === "number" && typeof h.house === "number").sort((a, b) => a.house - b.house);
  if (cusps.length !== 12) return null;
  for (let i = 0; i < 12; i++) {
    const s = cusps[i].absoluteDegrees, e = cusps[(i + 1) % 12].absoluteDegrees;
    if (((lon - s) % 360 + 360) % 360 < ((e - s) % 360 + 360) % 360) return cusps[i].house;
  }
  return null;
}

function dayMoonPhase(sunLon, moonLon) {
  const e = ((moonLon - sunLon) % 360 + 360) % 360;
  if (e < 22.5 || e >= 337.5) return "new";
  if (e < 67.5) return "waxing crescent";
  if (e < 112.5) return "first quarter";
  if (e < 157.5) return "waxing gibbous";
  if (e < 202.5) return "full";
  if (e < 247.5) return "waning gibbous";
  if (e < 292.5) return "last quarter";
  return "waning crescent";
}

function dayRangeAges(str) {
  const s = String(str || "");
  const m = /^(birth|\d+)\D+(onward|\d+)$/.exec(s);
  if (!m) return null;
  return { lo: m[1] === "birth" ? 0 : +m[1], hi: m[2] === "onward" ? 999 : +m[2] };
}

function dayCurrentStage(n) {
  const age = n.essenceCycle?.currentAge;
  const pick = (obj, prefix, count) => {
    for (let i = 1; i <= count; i++) {
      const x = obj?.[prefix + i];
      const r = x && dayRangeAges(x.ageRange);
      if (r && age >= r.lo && age <= r.hi) return { n: i, x: x };
    }
    return null;
  };
  const pin = pick(n.pinnacles, "pinnacle", 4), per = pick(n.periodCycles, "period", 3);
  const ch = pin ? n.challengeNumbers?.["challenge" + pin.n] : null;
  return { pin: pin, per: per, ch: ch };
}

function dayAspects(transitPts, natalPts, maxOrb) {
  const A = [ [ "conjunct", 0 ], [ "sextile", 60 ], [ "square", 90 ], [ "trine", 120 ], [ "opposite", 180 ] ];
  const out = [];
  for (const t of transitPts) for (const nt of natalPts) {
    const sep = Math.abs(((t.lon - nt.lon) % 360 + 360) % 360);
    const fold = sep > 180 ? 360 - sep : sep;
    const lim = maxOrb ? maxOrb(t) : 2;
    for (const [name, ang] of A) {
      const orb = Math.abs(fold - ang);
      if (orb <= lim) out.push({ t: t, n: nt, name: name, orb: orb });
    }
  }
  return out.sort((a, b) => a.orb - b.orb);
}

const DAY_FAST = [ "Moon", "Sun", "Mercury", "Venus", "Mars" ];
const dayFastOrb = t => t.name === "Moon" ? 3 : 2;

// aspects between the planets in the sky itself, where at least one is a fast planet
function daySkyAspects(skyPts, full) {
  const A = [ [ "conjunct", 0 ], [ "sextile", 60 ], [ "square", 90 ], [ "trine", 120 ], [ "opposite", 180 ] ];
  const out = [];
  for (let i = 0; i < skyPts.length; i++) for (let j = i + 1; j < skyPts.length; j++) {
    const a = skyPts[i], b = skyPts[j];
    if (!DAY_FAST.includes(a.name) && !DAY_FAST.includes(b.name)) continue;
    const lim = full ? (a.name === "Moon" || b.name === "Moon" ? 6 : 3) : (a.name === "Moon" || b.name === "Moon" ? 3 : 2);
    const sep = Math.abs(((a.lon - b.lon) % 360 + 360) % 360);
    const fold = sep > 180 ? 360 - sep : sep;
    for (const [name, ang] of A) {
      const orb = Math.abs(fold - ang);
      if (orb <= lim) out.push({ a: a, b: b, name: name, orb: orb });
    }
  }
  return out.sort((x, y) => x.orb - y.orb);
}

// the standard Human Design gate wheel: 64 gates of 5.625 degrees, the first (gate 41) starting at 2 degrees Aquarius
const DAY_GATE_WHEEL = [ 41, 19, 13, 49, 30, 55, 37, 63, 22, 36, 25, 17, 21, 51, 42, 3, 27, 24, 2, 23, 8, 20, 16, 35, 45, 12, 15, 52, 39, 53, 62, 56, 31, 33, 7, 4, 29, 59, 40, 64, 47, 6, 46, 18, 48, 57, 32, 50, 28, 44, 1, 43, 14, 34, 9, 5, 26, 11, 10, 58, 38, 54, 61, 60 ];
function dayGateOf(lon) {
  return DAY_GATE_WHEEL[Math.floor((((lon - 302) % 360 + 360) % 360) / 5.625) % 64];
}

function dayReduceNumber(n) {
  while (n > 9 && n !== 11 && n !== 22 && n !== 33) n = String(n).split("").reduce((t, d) => t + +d, 0);
  return n;
}

function buildDayUserPrompt(person, natalAstro, humanDesign, dateISO, activeCycles, full) {
  const [yy, mm, dd] = dateISO.split("-").map(Number);
  const mdy = `${pad(mm)}/${pad(dd)}/${yy}`;
  const n = calculateFullChart({ first: person.first, middle: person.mid || "", last: person.last, dob: dobToMMDDYYYY(person.dob), currentDate: mdy });
  const sky = computeAstrology({ year: yy, month: mm, day: dd, hour: 12, minute: 0, cityName: "", countryCode: "", state: "", skipAspects: true });
  const a = natalAstro || {};
  const hasHouses = !(a.timeUnknown || a.locationUnknown) && (a.houses || []).length === 12;
  const natalPts = [];
  (a.planets || []).forEach(p => { const l = dayAbs(p); if (l != null && !p.signUncertain) natalPts.push({ name: p.name, lon: l }); });
  [ [ "North Node", a.northNode ], [ "Chiron", a.chiron ] ].forEach(([nm, p]) => { const l = dayAbs(p); if (l != null && !p?.signUncertain) natalPts.push({ name: nm, lon: l }); });
  if (hasHouses) [ [ "Ascendant", a.ascendant ], [ "Midheaven", a.midheaven ] ].forEach(([nm, p]) => { const l = dayAbs(p); if (l != null) natalPts.push({ name: nm, lon: l }); });
  const skyPts = (sky.planets || []).map(p => ({ name: p.name, lon: p.absoluteDegrees, rx: p.retrograde })).filter(p => typeof p.lon === "number");
  if (sky.chiron && typeof sky.chiron.absoluteDegrees === "number") skyPts.push({ name: "Chiron", lon: sky.chiron.absoluteDegrees, rx: sky.chiron.retrograde });
  const sun = skyPts.find(p => p.name === "Sun"), moon = skyPts.find(p => p.name === "Moon");
  const skyLines = skyPts.map(p => `${p.name} ${dayLonLabel(p.lon)}${!full && p.name === "Moon" && sun ? ` ${dayMoonPhase(sun.lon, p.lon)}` : ""}${p.rx ? " Rx" : ""}${hasHouses ? ` (natal house ${dayHouseOf(p.lon, a.houses)})` : ""}`).join(", ");
  const fastSky = skyPts.filter(p => DAY_FAST.includes(p.name)), slowSky = skyPts.filter(p => !DAY_FAST.includes(p.name));
  const fmtContact = c => `${c.t.name} ${c.name} natal ${c.n.name}, orb ${c.orb.toFixed(1)}°`;
  const fastOrbFn = full ? (t => t.name === "Moon" ? 6 : 3) : dayFastOrb;
  const fastContacts = dayAspects(fastSky, natalPts, fastOrbFn).slice(0, 200).map(fmtContact);
  const slowContacts = dayAspects(slowSky, natalPts, full ? (() => 3) : undefined).slice(0, 200).map(fmtContact);
  const skyAspects = daySkyAspects(skyPts, full).slice(0, 200).map(c => `${c.a.name} ${c.name} ${c.b.name}, orb ${c.orb.toFixed(1)}°`);
  const universalDay = dayReduceNumber(String(mm).split("").reduce((t, d) => t + +d, 0) + String(dd).split("").reduce((t, d) => t + +d, 0) + String(yy).split("").reduce((t, d) => t + +d, 0));
  const pinnacle = x => x ? `${x.value} (${x.ageRange})` : "unknown";
  const stage = dayCurrentStage(n);
  const numerologyLines = [ `Life Path ${n.lifePath}, Expression ${n.expression}, Soul Urge ${n.soulUrge}, Personality ${n.personality}, Birthday ${n.birthday}`, `Attitude ${n.attitude}, Balance ${n.balance}, Maturity ${n.maturity}`, `On the reading date: Personal Year ${n.personalYear}, Personal Month ${n.personalMonth}, Personal Day ${n.personalDay}, Essence ${n.essenceCycle?.value}`, `Current stage: Pinnacle ${stage.pin ? pinnacle(stage.pin.x) : "unknown"}, Challenge ${stage.ch != null ? stage.ch : "unknown"}, Period Cycle ${stage.per ? pinnacle(stage.per.x) : "unknown"}`, `Karmic Lessons: ${n.karmicLessons?.length ? n.karmicLessons.join(", ") : "none"}`, `Karmic Debt: ${n.karmicDebtNumbers?.length ? n.karmicDebtNumbers.join(", ") : "none"}` ].filter(Boolean).join("\n  ");
  const planetLine = pl => `${pl.name} in ${pl.sign} ${pl.degreesInSign}°${pl.house && hasHouses ? ` (house ${pl.house})` : ""}${pl.retrograde ? " Rx" : ""}`;
  const angle = (label, x) => x ? `${label}: ${x.sign} ${x.degreesInSign}°` : null;
  const natalLines = [ !hasHouses ? "Birth time or birth location not provided, so the Ascendant, Midheaven, and houses are unavailable. Do not guess or invent them; read the chart by sign only." : null, (a.planets || []).map(planetLine).join(", "), [ angle("North Node", a.northNode), angle("Chiron", a.chiron), hasHouses ? angle("Ascendant", a.ascendant) : null, hasHouses ? angle("Midheaven", a.midheaven) : null ].filter(Boolean).join(", "), hasHouses ? `House cusps: ${a.houses.map(h => `${h.house}:${h.sign} ${h.cuspDegrees}°`).join(", ")}` : null ].filter(Boolean).join("\n  ");
  const natalAspectLines = Array.isArray(a.aspects) && a.aspects.length ? `Aspects in the birth chart: ${a.aspects.filter(x => x && x.point1 && x.point2 && x.aspect).map(x => `${x.point1} ${x.aspect} ${x.point2}`).join("; ")}` : null;
  const h = humanDesign || {};
  const ownGateList = (h.gates || []).map(g => parseInt(g, 10)).filter(g => !isNaN(g));
  const ownChannels = HD_CHANNELS.filter(([x, y]) => ownGateList.includes(x) && ownGateList.includes(y)).map(([x, y]) => `${x}-${y}`);
  const definedCenters = [ ...new Set(HD_CHANNELS.filter(([x, y]) => ownGateList.includes(x) && ownGateList.includes(y)).flatMap(([x, y]) => [ HD_GATE_CENTER[x], HD_GATE_CENTER[y] ]).filter(Boolean)) ];
  const allCenters = [ ...new Set(Object.values(HD_GATE_CENTER)) ];
  const hdFull = ownGateList.length ? `\n  Gates: ${ownGateList.join(", ")}\n  Defined channels: ${ownChannels.length ? ownChannels.join(", ") : "none"}\n  Defined centers: ${definedCenters.length ? definedCenters.map(hdCenterLabel).join(", ") : "none"}\n  Undefined centers: ${allCenters.filter(c => !definedCenters.includes(c)).map(hdCenterLabel).join(", ") || "none"}` : "";
  const hdLines = h.type ? `${h.type} type, ${h.profile || "unknown"} profile, ${h.authority || "unknown"} authority${h.incarnation_cross ? `\n  Incarnation Cross: ${h.incarnation_cross}` : ""}${hdFull}` : null;
  let gateLines = null;
  if (h.type) {
    const pick = nm => skyPts.find(p => p.name === nm);
    const sunP = pick("Sun");
    const skyGates = [];
    if (sunP) { skyGates.push([ "Sun", dayGateOf(sunP.lon) ], [ "Earth", dayGateOf(sunP.lon + 180) ]); }
    [ "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto" ].forEach(nm => { const q = pick(nm); if (q) skyGates.push([ nm, dayGateOf(q.lon) ]); });
    if (sky.northNode && typeof sky.northNode.absoluteDegrees === "number") skyGates.push([ "North Node", dayGateOf(sky.northNode.absoluteDegrees) ], [ "South Node", dayGateOf(sky.northNode.absoluteDegrees + 180) ]);
    const own = new Set((h.gates || []).map(g => parseInt(g, 10)).filter(g => !isNaN(g)));
    const matches = [], completes = [];
    if (own.size) skyGates.forEach(([nm, g]) => {
      if (own.has(g)) { matches.push(`${nm} gate ${g}`); return; }
      HD_CHANNELS.forEach(([x, y]) => { const partner = x === g ? y : y === g ? x : null; if (partner != null && own.has(partner)) completes.push(`${nm} gate ${g} (with their gate ${partner})`); });
    });
    gateLines = [ `Human Design gates in the sky today: ${skyGates.map(([nm, g]) => `${nm} ${g}`).join(", ")}`, own.size ? `${full ? "Gates in the sky today that match the person's own gates" : "Sky gates landing on gates in the person's chart"}: ${matches.length ? matches.join(", ") : "none"}. Gates that complete a channel with one of the person's gates: ${completes.length ? completes.join(", ") : "none"}` : null ].filter(Boolean).join("\n\n");
  }
  const dateLabel = new Date(Date.UTC(yy, mm - 1, dd)).toLocaleDateString("en-US", { weekday: "long", year: "numeric", month: "long", day: "numeric", timeZone: "UTC" });
  const cycles = (activeCycles || []).filter(s => typeof s === "string").slice(0, 60).map(s => s.slice(0, 600));
  return [ `Date of the reading: ${dateLabel}`, `Person: ${person.first} (age ${n.essenceCycle?.currentAge ?? "unknown"} on this date)`, `Numerology as of this date:\n  ${numerologyLines}`, `Universal Day: ${universalDay}`, `Birth chart:\n  ${natalLines}`, natalAspectLines, `The sky on this date (planets at noon UT): ${skyLines}`, full && sun && moon ? `Moon phase: ${dayMoonPhase(sun.lon, moon.lon)}` : null, `Contacts the fast-moving planets (Moon, Sun, Mercury, Venus, Mars) make to the birth chart (Moon within ${full ? 6 : 3} degrees, the others within ${full ? 3 : 2}): ${fastContacts.length ? fastContacts.join("; ") : "none"}`, `Contacts the slow planets make to the birth chart (within ${full ? 3 : 2} degrees): ${slowContacts.length ? slowContacts.join("; ") : "none"}`, `Aspects between planets in the sky today (Moon within ${full ? 6 : 3} degrees, the others within ${full ? 3 : 2}): ${skyAspects.length ? skyAspects.join("; ") : "none"}`, cycles.length ? `${full ? "Longer astrological cycles active on this date" : "Slow cycles in effect on this date"}: ${cycles.join("; ")}` : null, hdLines ? `Human Design:\n  ${hdLines}` : null, gateLines ].filter(Boolean).join("\n\n");
}

function buildRelationalDayUserPrompt(p1, a1, h1, p2, a2, h2, dateISO, c1, c2, relLabel) {
  const u1 = buildDayUserPrompt(p1, a1, h1, dateISO, c1, true), u2 = buildDayUserPrompt(p2, a2, h2, dateISO, c2, true);
  const conn = buildHDConnectionLine(h1, h2, p1.first, p2.first, true);
  return [ `Relationship type: ${relLabel || "unspecified"}${relationshipNote(relLabel)}`, `FIRST PERSON\n${u1}`, `SECOND PERSON\n${u2}`, conn ].filter(Boolean).join("\n\n");
}

// The owner's rule: a sentence that is about to say "rather than" or "instead of" ends there, with a period.
// A sentence that opens with the phrase loses that opening clause up to its comma.
// applies the hard stop to every piece of reading text; the references list is data and is left as it is
function hardStopDeep(v, key) {
  if (typeof v === "string") return hardStopContrast(v);
  if (Array.isArray(v)) return key === "references" ? v : v.map(x => hardStopDeep(x));
  if (v && typeof v === "object") { const o = {}; for (const k of Object.keys(v)) o[k] = hardStopDeep(v[k], k); return o; }
  return v;
}

function hardStopContrast(text) {
  return String(text).replace(/(^|[.!?]\s+|\n)(Rather than|Instead of|Versus)\b[^,.!?\n]*,\s*(\S)/g, (m, lead, phrase, first) => lead + first.toUpperCase())
    .replace(/[,;:\s\u2014\u2013-]*\b(rather than|instead of|versus)\b[^.!?\n]*([.!?]?)/gi, (m, phrase, end) => end || ".")
    .replace(/\.{2,}/g, ".");
}

async function handleDayReading(request, env, ctx) {
  if (!fromOurSite(request)) return notFromOurSite();
  let body;
  try {
    body = await request.json();
  } catch (e) {
    return jsonResponse({ error: "Invalid request body." }, 400);
  }
  const email = await resolveIdentity(env, typeof body.passEmail === "string" ? body.passEmail : "");
  if (!email) return jsonResponse({ error: "Tap Unlock first, then try again.", code: "unlock_needed" }, 401);
  const dateISO = typeof body.date === "string" ? body.date : "";
  const dm = /^(\d{4})-(\d{2})-(\d{2})$/.exec(dateISO);
  if (!dm || +dm[1] < 1900 || +dm[1] > 2100 || +dm[2] < 1 || +dm[2] > 12 || +dm[3] < 1 || +dm[3] > 31) return jsonResponse({ error: "A valid date is needed." }, 400);
  const person = body.person || {};
  if (typeof person.first !== "string" || !person.first.trim() || typeof person.last !== "string" || !person.last.trim() || typeof person.dob !== "string") return jsonResponse({ error: "The person's name and date of birth are needed." }, 400);
  const person2 = body.person2 && typeof body.person2 === "object" ? body.person2 : null;
  if (person2 && (typeof person2.first !== "string" || !person2.first.trim() || typeof person2.last !== "string" || !person2.last.trim() || typeof person2.dob !== "string")) return jsonResponse({ error: "The second person's name and date of birth are needed." }, 400);
  let status;
  try {
    status = await checkPassRecord(env, email);
  } catch (e) {
    return jsonResponse({ error: "Your unlock could not be checked just now. Please try again in a moment." }, 503);
  }
  // everyone who reaches the Timeline has a pass or has had their free reading; an email with neither (or no reading under way) is not let through, so a made-up email cannot run readings
  let allowed = status.active || status.freeReadingUsed;
  if (!allowed && await env.PASSES.get(claimKeyFor(email))) allowed = true;
  if (!allowed) return jsonResponse({ error: "Run your reading first, then you can read any day.", code: "reading_first" }, 402);
  // the free reading includes the reading for the day it is run and nothing else: one date, no other dates, no second reading
  const emailHash = sha256Hex(email.toLowerCase());
  const pinKey = "dayfree:" + emailHash, claimDay = "dayclaim:" + emailHash;
  const FREE_MSG = "Your free reading includes the reading for the day you run it. Another day needs a pass, and passes are not available yet.";
  let pinned = null;
  if (!status.active) {
    const now = new Date, todayMs = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
    if (Math.abs(Date.UTC(+dm[1], +dm[2] - 1, +dm[3]) - todayMs) > 864e5) return jsonResponse({ error: FREE_MSG, code: "pass_needed" }, 402);
    pinned = await env.PASSES.get(pinKey);
    if (pinned && pinned !== dateISO) return jsonResponse({ error: FREE_MSG, code: "pass_needed" }, 402);
  }
  // the reading is not kept, so a free reading that has already been written for its one day is not written again
  if (!status.active && pinned === dateISO) return jsonResponse({ error: "Your free reading for this day has already been written. Readings are not kept on our server, and another one needs a pass. Passes are not available yet.", code: "pass_needed" }, 402);
  if (!status.active && await env.PASSES.get(claimDay)) return jsonResponse({ error: "Your reading for this day is already being written. Please wait for it to finish.", code: "reading_in_progress" }, 429);
  let prompt;
  try {
    prompt = person2 ? buildRelationalDayUserPrompt(person, body.astrology || null, body.humanDesign || null, person2, body.astrology2 || null, body.humanDesign2 || null, dateISO, body.activeCycles, body.activeCycles2, typeof body.relLabel === "string" ? body.relLabel.slice(0, 40) : "") : buildDayUserPrompt(person, body.astrology || null, body.humanDesign || null, dateISO, body.activeCycles);
  } catch (e) {
    return jsonResponse({ error: "The reading could not be set up: " + e.message }, 400);
  }
  if (!status.active) await env.PASSES.put(claimDay, "1", { expirationTtl: 900 });
  // the reading is written whether or not the phone stays connected: the job runs to the end on the server and its result is kept for an hour, where the page collects it
  const jobId = crypto.randomUUID();
  await env.PASSES.put(jobKey(jobId), JSON.stringify({ status: "pending" }), { expirationTtl: 3600 });
  // the answer stays open, with a space sent every 10 seconds, until the reading is finished: Cloudflare cancels work that runs on after a finished answer once 30 seconds have passed, and a reading takes longer than that
  const { readable, writable } = new TransformStream;
  const writer = writable.getWriter();
  const encoder = new TextEncoder;
  const heartbeat = setInterval(() => { writer.write(encoder.encode(" ")).catch(() => {}); }, 1e4);
  ctx.waitUntil((async () => {
    let record;
    try {
      // A reading that arrived is never written again (owner).
      let result, lastError;
      try {
        result = await generateSingleCallReading(env, prompt, person2 ? DAY_RELATIONAL_SYSTEM_PROMPT : DAY_SYSTEM_PROMPT, { effort: "high", model: "claude-sonnet-5-5", schema: DAY_SCHEMA });
        if (!result.parsed || typeof result.parsed.body !== "string") {
          const err = problem("damaged", "The reading came back in an unexpected form.");
          err.usage = result.usage;
          throw err;
        }
      } catch (error) {
        lastError = error;
        console.error(`Day reading received nothing: ${error.message}`);
      }
      if (lastError) {
        if (lastError.usage) await recordUsage(env, lastError.usage, "day");
        record = { status: "error", error: READING_PROBLEMS[lastError.kind || "other"]("tap Try again") };
      } else {
        await recordUsage(env, result.usage, "day");
        const report = { headline: hardStopContrast(String(result.parsed.headline || "")), body: hardStopContrast(result.parsed.body), references: Array.isArray(result.parsed.references) ? result.parsed.references.map(String) : [] };
        if (!status.active && !pinned) await env.PASSES.put(pinKey, dateISO, { expirationTtl: 800 * 24 * 3600 });
        record = { status: "done", report: report };
      }
    } catch (e) {
      console.error(`Day reading job threw: ${e.message}`);
      console.error(`Day reading job failed: ${e.message}`);
      record = { status: "error", error: READING_PROBLEMS.other("tap Try again") };
    }
    try { if (!status.active) await env.PASSES.delete(claimDay); } catch (e) {}
    await env.PASSES.put(jobKey(jobId), JSON.stringify(record), { expirationTtl: 3600 });
    clearInterval(heartbeat);
    try { await writer.write(encoder.encode(JSON.stringify({ jobId: jobId }))); await writer.close(); } catch (e) { console.error(`Day reading: the phone had gone, the reading is kept under its job number: ${e.message}`); }
  })());
  return new Response(readable, { headers: { "Content-Type": "application/json", "X-Job-Id": jobId, ...CORS_HEADERS, ...PRIVACY_HEADERS } });
}

// ---- The private owner page (/owner). Nothing on it is public: the page itself holds no data, and the numbers are only
// sent to a device that has logged in. ----
async function usageReport(env) {
  const raw = await env.PASSES.get(USAGE_KV_KEY);
  const t = raw ? JSON.parse(raw) : { requests: 0, inputTokens: 0, outputTokens: 0, cacheCreationTokens: 0, cacheReadTokens: 0, byType: {} };
  if (!t.byType) t.byType = {};
  const INPUT_RATE = 2 / 1e6;
  const OUTPUT_RATE = 10 / 1e6;
  const costOf = b => (b.inputTokens || 0) * INPUT_RATE + (b.outputTokens || 0) * OUTPUT_RATE + (b.cacheCreationTokens || 0) * INPUT_RATE * 1.25 + (b.cacheReadTokens || 0) * INPUT_RATE * .1;
  const typeLabel = { individual: "Individual", "two-person": "Relational", "hd-only": "HD-only test" };
  const cost = costOf(t);
  const recentList = await env.PASSES.list({ prefix: "usagelog:", limit: 20 });
  return {
    readings: t.requests || 0,
    inputTokens: t.inputTokens || 0,
    outputTokens: t.outputTokens || 0,
    cacheCreationTokens: t.cacheCreationTokens || 0,
    cacheReadTokens: t.cacheReadTokens || 0,
    cost,
    perReading: t.requests ? cost / t.requests : 0,
    byType: Object.entries(t.byType).map(([type, b]) => ({ label: typeLabel[type] || type, readings: b.requests || 0, cost: costOf(b), perReading: b.requests ? costOf(b) / b.requests : 0 })),
    recent: recentList.keys.map(k => {
      const m = k.metadata || {};
      return { time: (m.time || "").replace("T", " ").slice(0, 16), type: typeLabel[m.type] || m.type || "unknown", input: m.inputTokens || 0, output: m.outputTokens || 0, cost: costOf(m), thinkingMs: m.thinkingMs, writingMs: m.writingMs };
    }),
    note: "Cost is an estimate at Claude Sonnet 5 prices ($2 and $10 per million input and output tokens). Output tokens include thinking."
  };
}

async function ownerData(env) {
  const [usage, people] = await Promise.all([ usageReport(env), adminUsers(env) ]);
  delete people.users;
  return { usage, people };
}

// Two private pages share one login and one remembered device: /owner (open the site) and /usage (the numbers).
const OWNER_CSS = `
*{box-sizing:border-box}
body{margin:0;padding:22px 18px 48px;background:radial-gradient(ellipse 120% 60% at 20% 0%,#8c1034 0,#560a21 55%,#2a0510 100%) fixed;color:#fff;font:18px/1.45 Georgia,'Times New Roman',serif;min-height:100vh}
.wrap{max-width:520px;margin:0 auto}
h1{font-size:30px;margin:0 0 6px;font-weight:700}
h2{font-size:21px;margin:30px 0 8px;font-weight:700}
p{margin:0 0 12px}
input{display:block;width:100%;margin-top:10px;height:50px;border:0;border-radius:8px;padding:0 14px;font:inherit;font-size:20px;color:#fff;background:#2a0612;box-shadow:inset 0 3px 8px rgba(0,0,0,.7)}
input::placeholder{color:#fff;opacity:1}
button,a.btn{display:block;width:100%;height:52px;margin-top:12px;border:0;border-radius:8px;background:#fff;color:#2a0510;font:inherit;font-weight:700;line-height:52px;text-align:center;text-decoration:none;cursor:pointer}
button.quiet{background:transparent;color:#fff;border:1px solid #fff;height:44px;line-height:42px;margin-top:26px;font-weight:400}
.row{display:flex;justify-content:space-between;gap:14px;padding:8px 0}
.row b{white-space:nowrap}
.sub{font-size:15px}
#msg{min-height:1.4em;margin-top:10px}
.pw{position:relative}
.pw input{padding-right:62px}
.pw button.eye{position:absolute;right:0;bottom:0;width:58px;height:50px;margin:0;padding:0;background:transparent;color:#fff;display:flex;align-items:center;justify-content:center}
.eye svg{width:28px;height:28px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round}
.eye .off{display:none}
.eye[aria-pressed="true"] .off{display:inline}
`;

const OWNER_GATE = `<div id="gate" style="display:none">
<h2>Log in</h2>
<form id="login">
<input id="email" name="username" type="email" autocomplete="username" autocapitalize="none" spellcheck="false" placeholder="Email" required>
<div class="pw"><input id="password" name="password" type="password" autocomplete="current-password" placeholder="Password" required><button class="eye" type="button" aria-label="Show password" aria-pressed="false"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/><path class="off" d="M4 20L20 4"/></svg></button></div>
<button id="go" type="submit">Log in</button>
<button class="quiet" id="forgot" type="button">Forgot password</button>
</form>
<p class="sub" style="margin-top:14px">You log in once. This device is then remembered. The first login sets your password.</p>
</div>
<form id="recover" style="display:none"></form>
<form id="setup" style="display:none">
<h2>Your recovery question</h2>
<p class="sub">Write one question and its answer. If you forget your password, the right answer logs you in. Capitals, spaces and punctuation do not matter.</p>
<input class="q" placeholder="Question" maxlength="200" autocomplete="off" required><input class="a" placeholder="Answer" autocomplete="off" autocapitalize="none" required>
<button type="submit">Save</button>
</form>
<form id="reset" style="display:none">
<h2>Set a new password</h2>
<div class="pw"><input id="newpw" type="password" autocomplete="new-password" placeholder="New password" required><button class="eye" type="button" aria-label="Show password" aria-pressed="false"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/><path class="off" d="M4 20L20 4"/></svg></button></div>
<button type="submit">Save password</button>
<button class="quiet" id="skip" type="button">Skip</button>
</form>
<div id="msg"></div>`;

const OWNER_JS = `
var LS = "kye_owner_token";
var SITE = "https://know-your-energy.com/";
function $(i) { return document.getElementById(i); }
function show(i, on) { $(i).style.display = on ? "block" : "none"; }
function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
function money(n) { return "$" + Number(n || 0).toFixed(2); }
function num(n) { return Number(n || 0).toLocaleString(); }
function row(a, b) { return '<div class="row"><span>' + esc(a) + '</span><b>' + esc(b) + '</b></div>'; }
function getTok() { try { return localStorage.getItem(LS) || ""; } catch (e) { return ""; } }
async function post(path, body) {
  var r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  var j = {};
  try { j = await r.json(); } catch (e) {}
  return { ok: r.ok, status: r.status, j: j };
}
function lock(msg) {
  try { localStorage.removeItem(LS); } catch (e) {}
  show("gate", true); show("home", false);
  if (msg) $("msg").textContent = msg;
}
async function enter() {
  $("msg").textContent = "Checking…";
  var r;
  try { r = await post("/auth/login", { email: $("email").value, password: $("password").value }); } catch (e) { $("msg").textContent = "Could not reach the server."; return; }
  if (!r.ok) { $("msg").textContent = r.j.error || "That did not work."; return; }
  try { localStorage.setItem(LS, r.j.token); } catch (e) { $("msg").textContent = "This browser would not save your login. Turn off private browsing and try again."; return; }
  $("password").value = "";
  $("msg").textContent = "";
  if (r.j.hasQuestions) after(r.j.token); else askSetup();
}
function askSetup() { show("gate", false); show("home", false); show("recover", false); show("setup", true); window.scrollTo(0, 0); }
async function forgot() {
  $("msg").textContent = "";
  var r;
  try { r = await post("/auth/questions", {}); } catch (e) { $("msg").textContent = "Could not reach the server."; return; }
  var q = r.j.questions || [];
  if (!q.length) { $("msg").textContent = "No recovery question has been saved yet."; return; }
  $("recover").innerHTML = "<h2>Answer your question</h2>" + q.map(function (t, i) {
    return '<p style="margin:16px 0 0">' + esc(t) + '</p><input class="ans" aria-label="Answer ' + (i + 1) + '" autocomplete="off" autocapitalize="none" required>';
  }).join("") + '<button type="submit">Log in</button><button class="quiet" type="button" onclick="location.reload()">Back</button>';
  show("gate", false); show("recover", true);
}
$("forgot").onclick = forgot;
$("recover").addEventListener("submit", async function (e) {
  e.preventDefault();
  $("msg").textContent = "Checking…";
  var answers = Array.prototype.map.call(document.querySelectorAll("#recover .ans"), function (i) { return i.value; });
  var r;
  try { r = await post("/auth/recover", { answers: answers }); } catch (e) { $("msg").textContent = "Could not reach the server."; return; }
  if (!r.ok) { $("msg").textContent = r.j.error || "That did not work."; return; }
  try { localStorage.setItem(LS, r.j.token); } catch (e) { $("msg").textContent = "This browser would not save your login. Turn off private browsing and try again."; return; }
  $("msg").textContent = "";
  show("recover", false);
  show("reset", true); window.scrollTo(0, 0);
});
function resetDone() { $("newpw").value = ""; $("msg").textContent = ""; show("reset", false); after(getTok()); }
$("skip").onclick = resetDone;
$("reset").addEventListener("submit", async function (e) {
  e.preventDefault();
  var r;
  try { r = await post("/auth/password", { token: getTok(), password: $("newpw").value }); } catch (e) { $("msg").textContent = "Could not reach the server."; return; }
  if (!r.ok) { $("msg").textContent = r.j.error || "That did not work."; return; }
  resetDone();
});
$("setup").addEventListener("submit", async function (e) {
  e.preventDefault();
  var q = document.querySelectorAll("#setup .q"), a = document.querySelectorAll("#setup .a");
  var list = [{ q: q[0].value, a: a[0].value }];
  var r;
  try { r = await post("/auth/questions/set", { token: getTok(), list: list }); } catch (e) { $("msg").textContent = "Could not reach the server."; return; }
  if (!r.ok) { $("msg").textContent = r.j.error || "That did not work."; return; }
  $("msg").textContent = "";
  show("setup", false);
  after(getTok());
});
// the eye shows what is being typed, and hides it again
Array.prototype.forEach.call(document.querySelectorAll(".eye"), function (b) {
  b.onclick = function () {
    var i = b.previousElementSibling, on = i.type === "password";
    i.type = on ? "text" : "password";
    i.setAttribute("autocapitalize", "none"); i.setAttribute("autocorrect", "off"); i.spellcheck = false;
    b.setAttribute("aria-pressed", String(on)); b.setAttribute("aria-label", on ? "Hide password" : "Show password");
  };
});
$("login").addEventListener("submit", function (e) { e.preventDefault(); enter(); });
`;

function ownerShell(title, body, script) {
  const html = `<!doctype html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="${title}">
<title>Know Your Energy: ${title}</title>
<style>${OWNER_CSS}</style></head><body><div class="wrap">
<h1>Know Your Energy</h1>
<p class="sub">Private. This page is not part of the public site.</p>
${body}
</div>
<script>${OWNER_JS}
${script}</script></body></html>`;
  return new Response(html, {
    headers: {
      "Content-Type": "text/html; charset=UTF-8",
      "Cache-Control": "no-store",
      "X-Robots-Tag": "noindex, nofollow"
    }
  });
}

// /owner: enter the key, open the site, go to the usage page. No numbers on it.
function ownerPage() {
  return ownerShell("owner", OWNER_GATE + `
<div id="home" style="display:none">
<a class="btn" id="open" href="https://know-your-energy.com/">Open the site</a>
<a class="btn" href="/usage">Usage and costs</a>
<button class="quiet" id="questions" type="button">Recovery question</button>
<button class="quiet" id="forget" type="button">Forget this device</button>
</div>`, `
async function start() {
  var t = getTok();
  if (!t) { show("gate", true); show("home", false); return; }
  var r;
  try { r = await post("/owner/check", { token: t }); } catch (e) { $("msg").textContent = "Could not reach the server."; return; }
  if (!r.ok) { lock(r.status === 401 ? "This device was signed out. Log in again." : "Could not check this device."); return; }
  $("open").href = SITE + "#unlock=" + t;
  if (!r.j.hasQuestions) { askSetup(); return; }
  show("gate", false); show("home", true);
}
$("questions").onclick = askSetup;
// A fresh login goes straight to the site, unlocked.
function after(t) { location.href = SITE + "#unlock=" + t; }
$("forget").onclick = function () { try { localStorage.removeItem(LS); } catch (e) {} location.reload(); };
start();`);
}

// /usage: the costs and counts. Nothing on it until a device has entered the key.
function usagePage() {
  return ownerShell("usage", OWNER_GATE + `
<div id="home" style="display:none">
<div id="nums"></div>
<a class="btn" href="/owner" style="margin-top:30px">Back</a>
</div>`, `
function render(d) {
  var u = d.usage, p = d.people, t = p.totals || {}, ev = t.events || p.events || {};
  var h = "<h2>People</h2>";
  h += row("Have unlocked, ever", num(t.emailsEntered));
  h += row("New, last 24 hours", num(t.newEmails24h));
  h += row("New, last 7 days", num(t.newEmails7d));
  h += row("New, last 30 days", num(t.newEmails30d));
  h += row("Free readings, last 24 hours", num(t.readings24h));
  h += row("Free readings, last 7 days", num(t.readings7d));
  h += row("Free readings, ever", num(t.freeReadingsUsed));
  h += row("Active passes", num(t.activePasses));
  h += "<h2>Visits</h2>";
  var L = { real_visit: "Real visitors", page_load: "Page loads (including bots)", run_another: "Run Another Reading", date_check: "Checked a different date", save_print: "Save / Print" };
  Object.keys(L).forEach(function (k) { var e = ev[k] || { d7: 0, total: 0 }; h += row(L[k] + ", last 7 days", num(e.d7) + " (" + num(e.total) + " ever)"); });
  var rv = (ev.real_visit || {}).d7 || 0;
  h += row("Real visitors who finished a free reading, last 7 days", rv ? (Math.round((t.readings7d || 0) / rv * 1000) / 10) + "%" : "0%");
  var secs = function (ms) { return Math.round(ms / 1000) + " sec"; };
  h += "<h2>What it costs (Claude)</h2>";
  h += row("Readings generated", num(u.readings));
  h += row("Total cost", money(u.cost));
  h += row("Cost per reading", "$" + Number(u.perReading || 0).toFixed(4));
  h += row("Input tokens", num(u.inputTokens));
  h += row("Output tokens", num(u.outputTokens));
  h += "<h2>By reading type</h2>";
  h += (u.byType || []).map(function (b) { return row(b.label, num(b.readings) + " readings, " + money(b.cost) + ", $" + Number(b.perReading).toFixed(4) + " each"); }).join("") || "<p>No readings recorded yet.</p>";
  h += "<h2>Last 20 requests</h2>";
  h += (u.recent || []).map(function (r) { return row(r.time + ", " + r.type, num(r.input) + " in / " + num(r.output) + " out, $" + Number(r.cost).toFixed(4) + (r.thinkingMs == null ? "" : ", thinking " + secs(r.thinkingMs) + ", writing " + secs(r.writingMs))); }).join("") || "<p>None logged yet.</p>";
  h += '<p class="sub" style="margin-top:14px">' + esc(u.note || "") + "</p>";
  $("nums").innerHTML = h;
}
async function start() {
  var t = getTok();
  if (!t) { show("gate", true); show("home", false); return; }
  $("msg").textContent = "Loading…";
  var r;
  try { r = await post("/owner/data", { token: t }); } catch (e) { $("msg").textContent = "Could not reach the server."; return; }
  if (!r.ok) { lock(r.status === 401 ? "This device was signed out. Log in again." : "Could not load the numbers."); return; }
  $("msg").textContent = "";
  render(r.j);
  show("gate", false); show("home", true);
}
function after() { start(); }
start();`);
}

// Birth data is never kept. This removes what was saved before that rule, once.
async function purgeBirthData(env) {
  if (await env.PASSES.get("purged:birthdata:v1")) return;
  for (const prefix of ["hddt:", "hdchart:"]) {
    let cursor;
    do {
      const page = await env.PASSES.list({ prefix, cursor });
      for (const k of page.keys) await env.PASSES.delete(k.name);
      cursor = page.list_complete ? null : page.cursor;
    } while (cursor);
  }
  await env.PASSES.put("purged:birthdata:v1", "1");
}

export default {
  async fetch(request, env, ctx) {
    if (ctx) ctx.waitUntil(purgeBirthData(env));
    if (request.method === "OPTIONS") {
      return new Response(null, {
        headers: {
          ...CORS_HEADERS,
          ...PRIVACY_HEADERS
        }
      });
    }
    const url = new URL(request.url);
    if (BLOCKED_COUNTRIES.length && BLOCKED_COUNTRIES.includes(request.cf?.country)) {
      return jsonResponse({ error: "This service is not available in your region." }, 403);
    }
    if (url.pathname === "/robots.txt") {
      return new Response("User-agent: *\nDisallow: /\n", {
        headers: {
          "Content-Type": "text/plain; charset=UTF-8"
        }
      });
    }
    if (url.pathname === "/astro-check") {
      try {
        const sample = getAstrologyLocal("06/15/1990", "11:30", "AM", "Paris", "", "France");
        return jsonResponse({
          ok: true,
          engine: "local",
          sample: sample
        });
      } catch (error) {
        return jsonResponse({
          ok: false,
          error: error.message
        }, 500);
      }
    }
    // The private page for the owner and family. It holds no data until a device has entered the owner key.
    if (url.pathname === "/owner") return ownerPage();
    if (url.pathname === "/usage") return usagePage();
    // city suggestions are a GET, so they must be answered before the POST-only rule below
    if (url.pathname === "/places") {
      const q = url.searchParams.get("q") || "";
      const names = typeof Intl !== "undefined" && Intl.DisplayNames ? new Intl.DisplayNames([ "en" ], {
        type: "region"
      }) : null;
      const list = searchCities(q, 7).map(r => ({
        city: r.city,
        state: r.state,
        country: r.country,
        lat: r.lat,
        lng: r.lng,
        label: r.country === "US" ? `${r.city}, ${r.stateName}` : `${r.city}, ${names ? names.of(r.country) : r.country}`
      }));
      const res = jsonResponse(list);
      res.headers.set("Cache-Control", "private, max-age=3600");
      res.headers.delete("Pragma");
      res.headers.delete("Expires");
      return res;
    }
    if (request.method !== "POST") {
      return new Response("Method Not Allowed", {
        status: 405,
        headers: {
          ...CORS_HEADERS,
          ...PRIVACY_HEADERS
        }
      });
    }
    if (url.pathname.startsWith("/auth/")) return handleAuth(request, env, url);
    if (url.pathname === "/check-pass") {
      let body;
      try {
        body = await request.json();
      } catch (e) {
        return jsonResponse({
          error: "Invalid request body."
        }, 400);
      }
      try {
        const who = await resolveIdentity(env, body.email);
        if (!who) return jsonResponse({ active: false, freeReadingUsed: false, code: "unlock_needed" });
        const result = await checkPassRecord(env, who);
        return jsonResponse(result);
      } catch (error) {
        return jsonResponse({
          error: error.message
        }, 500);
      }
    }
    if (url.pathname === "/event") {
      let ev = {};
      try {
        ev = await request.json();
      } catch (e) {}
      if (!EVENT_NAMES.includes(ev.name)) {
        return jsonResponse({
          error: "Unknown event."
        }, 400);
      }
      try {
        const day = (new Date).toISOString().slice(0, 10);
        const key = `evt:${ev.name}:${day}`;
        const n = (parseInt(await env.PASSES.get(key), 10) || 0) + 1;
        await env.PASSES.put(key, String(n), {
          expirationTtl: 400 * 86400,
          metadata: {
            n: n,
            d: day,
            name: ev.name
          }
        });
      } catch (e) {}
      return jsonResponse({
        ok: true
      });
    }
    if (url.pathname === "/owner/check") {
      let body = {};
      try {
        body = await request.json();
      } catch (e) {}
      if (!(await resolveOwner(env, body.token))) return jsonResponse({ error: "Key needed.", code: "key_needed" }, 401);
      return jsonResponse({ ok: true, hasQuestions: !!(await env.PASSES.get(ownerQaKey())) });
    }
    if (url.pathname === "/owner/data") {
      let body = {};
      try {
        body = await request.json();
      } catch (e) {}
      if (!(await resolveOwner(env, body.token))) return jsonResponse({ error: "Key needed.", code: "key_needed" }, 401);
      try {
        return jsonResponse(await ownerData(env));
      } catch (error) {
        return jsonResponse({ error: error.message }, 500);
      }
    }
    if (url.pathname === "/chart-data") {
      if (!fromOurSite(request)) return notFromOurSite();
      let body;
      try {
        body = await request.json();
      } catch (e) {
        return jsonResponse({
          error: "Invalid request body."
        }, 400);
      }
      const [p1Data, p2Data] = await Promise.all([ assemblePersonData(env, body.p1), body.p2 ? assemblePersonData(env, body.p2) : Promise.resolve(null) ]);
      return jsonResponse({
        p1: p1Data,
        p2: p2Data
      });
    }
    if (url.pathname === "/report-status") {
      let statusBody;
      try {
        statusBody = await request.json();
      } catch (e) {
        return jsonResponse({
          error: "Invalid request body."
        }, 400);
      }
      if (!statusBody.jobId) {
        return jsonResponse({
          error: "Missing jobId."
        }, 400);
      }
      const raw = await env.PASSES.get(jobKey(statusBody.jobId));
      if (!raw) {
        return jsonResponse({
          error: "Job not found or expired. Please try again."
        }, 404);
      }
      return jsonResponse(JSON.parse(raw));
    }
    if (url.pathname === "/day-reading") return handleDayReading(request, env, ctx);
    if (url.pathname !== "/report") {
      return jsonResponse({
        error: "Unknown endpoint"
      }, 404);
    }
    if (!fromOurSite(request)) return notFromOurSite();
    let body;
    try {
      body = await request.json();
    } catch (e) {
      return jsonResponse({
        error: "Invalid request body."
      }, 400);
    }
    // who is asking: a pass holder (including the unlimited family emails) or someone with their one free reading still to use
    const passEmail = await resolveIdentity(env, typeof body.passEmail === "string" ? body.passEmail : "");
    if (!passEmail) {
      return jsonResponse({
        error: "Tap Unlock first, then try again.",
        code: "unlock_needed"
      }, 401);
    }
    let askerStatus;
    try {
      askerStatus = await checkPassRecord(env, passEmail);
    } catch (e) {
      // if the check cannot be made, no reading is written: failing open would let a free reading through unchecked
      return jsonResponse({
        error: "Your unlock could not be checked just now. Please try again in a moment."
      }, 503);
    }
    let claimKey = null, countedKey = null, freeDelivered = false;
    if (!askerStatus.active) {
      if (askerStatus.freeReadingUsed) {
        return jsonResponse({
          error: "Your free reading on this browser has been used. A pass is needed for another reading, and passes are not available yet.",
          code: "free_used"
        }, 402);
      }
      if (await env.PASSES.get(claimKeyFor(passEmail))) {
        return jsonResponse({
          error: "Your reading is still being written. Wait for it to finish.",
          code: "reading_in_progress"
        }, 429);
      }
      if (await freeCapReached(env)) {
        return jsonResponse({
          error: "Today's free readings are all taken. Please come back tomorrow.",
          code: "daily_cap"
        }, 429);
      }
      countedKey = await countFreeReading(env);
      claimKey = claimKeyFor(passEmail);
      await env.PASSES.put(claimKey, String(Date.now()), {
        expirationTtl: 600
      });
    }
    const jobId = crypto.randomUUID();
    await env.PASSES.put(jobKey(jobId), JSON.stringify({
      status: "pending"
    }), {
      expirationTtl: 3600
    });
    const {readable: readable, writable: writable} = new TransformStream;
    const writer = writable.getWriter();
    const encoder = new TextEncoder;
    const heartbeat = setInterval(() => {
      writer.write(encoder.encode(" ")).catch(() => {});
    }, 1e4);
    const reportStart = Date.now();
    console.log(`[report] start rtype=${body.rtype} jobId=${jobId}`);
    ctx.waitUntil((async () => {
      let streamBody, kvRecord;
      try {
        const [p1Data, p2Data] = body.p1Data ? [ body.p1Data, body.p2Data || null ] : await Promise.all([ assemblePersonData(env, body.p1), body.p2 ? assemblePersonData(env, body.p2) : Promise.resolve(null) ]);
        console.log(`[report] person data assembled at +${Date.now() - reportStart}ms jobId=${jobId}`);
        let report = null, reportError = null;
        if (body.rtype === "two-person" && !p2Data) {
          reportError = "A two-person reading needs both people's data.";
        } else if (body.hdOnly && (body.rtype !== "two-person" || !p1Data.humanDesign || !p2Data?.humanDesign)) {
          reportError = "HD-only test mode needs a two-person reading with both people's Human Design charts available (birth time and city required for both).";
        } else {
          try {
            const result = await generateReport(env, body.rtype, body.relLabel, p1Data, p2Data, ctx, body.hdOnly);
            report = result.reading;
            console.log(`[report] generation done at +${Date.now() - reportStart}ms jobId=${jobId}`);
          } catch (error) {
            reportError = error.message;
            console.error(`[report] generation threw at +${Date.now() - reportStart}ms jobId=${jobId}: ${error.message}`);
          }
        }
        // the free reading counts as used once a reading has actually been delivered to someone without a pass
        if (!askerStatus.active && report && !reportError) {
          freeDelivered = true;
          try {
            await env.PASSES.put(freeKey(passEmail), String(Date.now()), {
              metadata: {
                t: Date.now()
              }
            });
          } catch (e) {
            console.error(`[report] could not save the free-reading record: ${e.message}`);
          }
        }
        const payload = {
          p1: p1Data,
          p2: p2Data,
          report: report,
          reportError: reportError
        };
        streamBody = JSON.stringify(payload);
        kvRecord = {
          status: "done",
          ...payload
        };
      } catch (error) {
        console.error(`[report] top-level throw at +${Date.now() - reportStart}ms jobId=${jobId}: ${error.message}`);
        streamBody = JSON.stringify({
          error: error.message
        });
        kvRecord = {
          status: "error",
          error: error.message
        };
      }
      clearInterval(heartbeat);
      // a free reading that was counted but not delivered is given back to the day's total
      if (countedKey && !freeDelivered) await uncountFreeReading(env, countedKey);
      // the reading has either been delivered (the free record above is already saved) or failed (the email may try again)
      if (claimKey) {
        try {
          await env.PASSES.delete(claimKey);
        } catch (e) {
          console.error(`[report] could not remove the in-progress mark; it expires by itself: ${e.message}`);
        }
      }
      await env.PASSES.put(jobKey(jobId), JSON.stringify(kvRecord), {
        expirationTtl: 3600
      });
      console.log(`[report] job record written at +${Date.now() - reportStart}ms jobId=${jobId}`);
      try {
        await writer.write(encoder.encode(streamBody));
        await writer.close();
      } catch (e) {
        console.error(`[report] writer failed at +${Date.now() - reportStart}ms (client likely disconnected, but KV record above is already saved): ${e.message}`);
      }
    })());
    return new Response(readable, {
      headers: {
        "Content-Type": "application/json",
        "X-Job-Id": jobId,
        ...CORS_HEADERS,
        ...PRIVACY_HEADERS
      }
    });
  }
};