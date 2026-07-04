/**
 * Toast notification store using Svelte 5 runes.
 */

/**
 * @typedef {Object} Toast
 * @property {string} id
 * @property {string} message
 * @property {'success' | 'error' | 'warning' | 'info'} type
 * @property {number} duration
 */

/** @type {Toast[]} */
let toasts = $state([]);

let _idCounter = 0;

/**
 * Show a toast notification.
 * @param {string} message
 * @param {'success' | 'error' | 'warning' | 'info'} [type='info']
 * @param {number} [duration=4000]
 */
export function showToast(message, type = 'info', duration = 4000) {
	const id = String(++_idCounter);
	const toast = { id, message, type, duration };
	toasts = [...toasts, toast];

	setTimeout(() => {
		dismissToast(id);
	}, duration);
}

/**
 * Dismiss a specific toast.
 * @param {string} id
 */
export function dismissToast(id) {
	toasts = toasts.filter((t) => t.id !== id);
}

/**
 * Reactive getter for the toast list.
 */
export function getToasts() {
	return {
		get list() { return toasts; },
	};
}

// ── Convenience helpers ─────────────────────────────────────

/** @param {string} msg */
export const toastSuccess = (msg) => showToast(msg, 'success');
/** @param {string} msg */
export const toastError = (msg) => showToast(msg, 'error', 5000);
/** @param {string} msg */
export const toastWarning = (msg) => showToast(msg, 'warning');
