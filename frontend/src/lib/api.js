/**
 * API client for communicating with the FastAPI backend.
 *
 * Handles JWT injection, error normalization, and the jitter
 * polling helper described in the project spec.
 */

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

/**
 * Get the stored auth token.
 * @returns {string | null}
 */
function getToken() {
	return localStorage.getItem('auth_token');
}

/**
 * Store the auth token.
 * @param {string} token
 */
export function setToken(token) {
	localStorage.setItem('auth_token', token);
}

/**
 * Clear the auth token (logout).
 */
export function clearToken() {
	localStorage.removeItem('auth_token');
}

/**
 * Core fetch wrapper. Attaches the JWT Bearer header
 * and normalizes error responses.
 *
 * @param {string} path - API path (e.g. '/users/me')
 * @param {RequestInit} [options]
 * @returns {Promise<any>}
 */
export async function apiFetch(path, options = {}) {
	const token = getToken();
	const headers = {
		'Content-Type': 'application/json',
		...(options.headers || {}),
	};

	if (token) {
		headers['Authorization'] = `Bearer ${token}`;
	}

	const res = await fetch(`${API_BASE}${path}`, {
		...options,
		headers,
	});

	// No content
	if (res.status === 204) return null;

	const body = await res.json().catch(() => null);

	if (!res.ok) {
		const error = new Error(body?.detail || `HTTP ${res.status}`);
		/** @type {any} */
		const enriched = error;
		enriched.status = res.status;
		enriched.detail = body?.detail || '';
		enriched.retryAfter = res.headers.get('Retry-After');
		throw enriched;
	}

	return body;
}

// ── Convenience methods ─────────────────────────────────────

/** @param {string} path */
export const apiGet = (path) => apiFetch(path);

/**
 * @param {string} path
 * @param {any} data
 */
export const apiPost = (path, data) =>
	apiFetch(path, { method: 'POST', body: JSON.stringify(data) });

/**
 * @param {string} path
 * @param {any} data
 */
export const apiPatch = (path, data) =>
	apiFetch(path, { method: 'PATCH', body: JSON.stringify(data) });

// ── Jitter Polling ──────────────────────────────────────────

/**
 * Creates a polling loop with jitter as described in the spec.
 * Interval: 10000 + (Math.random() * 3000 - 1500) ms
 *
 * @param {() => Promise<void>} fn - Async function to poll
 * @returns {{ stop: () => void }} - Call stop() to end polling
 */
export function createJitterPoller(fn) {
	let timeoutId = /** @type {ReturnType<typeof setTimeout> | null} */ (null);
	let active = true;

	async function tick() {
		if (!active) return;
		try {
			await fn();
		} catch (e) {
			console.warn('[Poller] Error:', e);
		}
		if (!active) return;
		const delay = 10000 + (Math.random() * 3000 - 1500);
		timeoutId = setTimeout(tick, delay);
	}

	tick();

	return {
		stop() {
			active = false;
			if (timeoutId !== null) clearTimeout(timeoutId);
		},
	};
}
