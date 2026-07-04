<script>
	import { registerUser, getAuth } from '$lib/auth.svelte.js';
	import { toastError, toastSuccess } from '$lib/toast.svelte.js';
	import { goto } from '$app/navigation';

	const auth = getAuth();

	let username = $state('');
	let displayName = $state('');
	let socialLink = $state('');
	let isLoading = $state(false);
	/** @type {string | null} */
	let fieldError = $state(null);

	async function handleRegister() {
		fieldError = null;

		if (!username.match(/^[a-zA-Z0-9_]{3,50}$/)) {
			fieldError = 'Username must be 3-50 alphanumeric characters or underscores.';
			return;
		}
		if (!displayName.trim()) {
			fieldError = 'Display name is required.';
			return;
		}
		if (!socialLink.trim()) {
			fieldError = 'Social link is required.';
			return;
		}

		isLoading = true;
		try {
			await registerUser({
				username,
				display_name: displayName,
				social_link: socialLink,
			});
			toastSuccess('Profile created! Welcome aboard.');
			goto('/lobbies');
		} catch (/** @type {any} */ err) {
			if (err.detail === 'USERNAME_TAKEN') {
				fieldError = 'That username is already taken.';
			} else {
				toastError(err.message || 'Registration failed.');
			}
		} finally {
			isLoading = false;
		}
	}
</script>

<svelte:head>
	<title>Complete Your Profile — Capstone Group Matcher</title>
</svelte:head>

<div class="register-page page">
	<div class="container">
		<div class="register-card card slide-up" id="register-card">
			<div class="register-header">
				<h1>Complete Your Profile</h1>
				<p>Just a few details and you're ready to find a team.</p>
			</div>

			{#if fieldError}
				<div class="field-error" role="alert">{fieldError}</div>
			{/if}

			<form class="register-form" onsubmit={(e) => { e.preventDefault(); handleRegister(); }}>
				<div class="form-group">
					<label class="label" for="reg-username">Username</label>
					<input
						id="reg-username"
						class="input"
						type="text"
						bind:value={username}
						placeholder="e.g. aldwin_t"
						maxlength="50"
					/>
				</div>

				<div class="form-group">
					<label class="label" for="reg-display-name">Display Name</label>
					<input
						id="reg-display-name"
						class="input"
						type="text"
						bind:value={displayName}
						placeholder="e.g. Aldwin Tumulak"
						maxlength="100"
					/>
				</div>

				<div class="form-group">
					<label class="label" for="reg-social-link">Social Link</label>
					<input
						id="reg-social-link"
						class="input"
						type="text"
						bind:value={socialLink}
						placeholder="e.g. https://facebook.com/yourprofile"
					/>
					<span class="hint">Facebook, Discord, or any way your team can reach you.</span>
				</div>

				<button
					class="btn btn-primary btn-lg"
					type="submit"
					disabled={isLoading}
					id="btn-register"
				>
					{isLoading ? 'Creating...' : 'Create Profile'}
				</button>
			</form>
		</div>
	</div>
</div>

<style>
	.register-page {
		display: flex;
		align-items: center;
		justify-content: center;
		min-height: calc(100vh - 64px);
	}

	.register-card {
		max-width: 480px;
		width: 100%;
		margin: 0 auto;
		padding: var(--space-2xl);
	}

	.register-header {
		text-align: center;
		margin-bottom: var(--space-xl);
	}

	.register-header h1 {
		font-size: var(--font-2xl);
		font-weight: 700;
		margin-bottom: var(--space-xs);
	}

	.register-header p {
		color: var(--text-secondary);
		font-size: var(--font-sm);
	}

	.field-error {
		background: rgba(225, 112, 85, 0.1);
		border: 1px solid rgba(225, 112, 85, 0.3);
		color: var(--error);
		padding: 0.6rem 1rem;
		border-radius: var(--radius-sm);
		font-size: var(--font-sm);
		margin-bottom: var(--space-md);
	}

	.register-form {
		display: flex;
		flex-direction: column;
		gap: var(--space-lg);
	}

	.form-group {
		display: flex;
		flex-direction: column;
	}

	.hint {
		margin-top: var(--space-xs);
		font-size: var(--font-xs);
		color: var(--text-muted);
	}
</style>
