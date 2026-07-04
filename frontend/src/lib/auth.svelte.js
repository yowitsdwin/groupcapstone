/**
 * Reactive auth store using Svelte 5 runes.
 *
 * Manages the current user state and authentication flow.
 * In dev mode, allows setting a raw sub value as the token.
 */

import { apiGet, apiPost, setToken, clearToken } from './api.js';

/**
 * @typedef {Object} User
 * @property {string} id
 * @property {string} username
 * @property {string} display_name
 * @property {string} social_link
 * @property {string | null} lobby_id
 * @property {boolean} is_locked_in
 * @property {string} email
 * @property {string} created_at
 */

/** @type {User | null} */
let user = $state(null);

/** @type {boolean} */
let loading = $state(true);

/** @type {boolean} */
let needsRegistration = $state(false);

/**
 * Attempt to fetch the current user profile.
 * If 403 (registration_required), sets the flag.
 */
export async function fetchMe() {
	loading = true;
	needsRegistration = false;
	try {
		user = await apiGet('/users/me');
	} catch (/** @type {any} */ err) {
		if (err.status === 403 && err.detail === 'registration_required') {
			needsRegistration = true;
		}
		user = null;
	} finally {
		loading = false;
	}
}

/**
 * Register a new user profile.
 * @param {{ username: string, display_name: string, social_link: string }} data
 */
export async function registerUser(data) {
	user = await apiPost('/users/register', data);
	needsRegistration = false;
}

/**
 * Dev-mode login: set a raw sub as the bearer token.
 * @param {string} sub
 */
export function devLogin(sub) {
	setToken(sub);
	return fetchMe();
}

/**
 * Log out and clear state.
 */
export function logout() {
	clearToken();
	user = null;
	needsRegistration = false;
}

/**
 * Reactive getters for components to bind to.
 */
export function getAuth() {
	return {
		get user() { return user; },
		get loading() { return loading; },
		get needsRegistration() { return needsRegistration; },
		get isLoggedIn() { return user !== null; },
	};
}
