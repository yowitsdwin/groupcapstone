<script>
	import { devLogin, getAuth, fetchMe } from '$lib/auth.svelte.js';
	import { toastError, toastSuccess } from '$lib/toast.svelte.js';
	import { goto } from '$app/navigation';

	const auth = getAuth();
	let devSub = $state('dev-user-001');
	let isLoading = $state(false);

	async function handleDevLogin() {
		isLoading = true;
		try {
			await devLogin(devSub);
			if (auth.needsRegistration) {
				goto('/register');
			} else {
				toastSuccess('Signed in successfully');
				goto('/lobbies');
			}
		} catch (/** @type {any} */ err) {
			toastError(err.message || 'Login failed');
		} finally {
			isLoading = false;
		}
	}

	// TODO: Replace with real Cognito OAuth2 PKCE flow in production
	// function handleGoogleLogin() {
	//   window.location.href = `https://<cognito-domain>/oauth2/authorize?...`;
	// }
</script>

<svelte:head>
	<title>Sign In — Capstone Group Matcher</title>
</svelte:head>

<div class="login-page page">
	<div class="container">
		<div class="login-card card slide-up" id="login-card">
			<div class="login-header">
				<h1>Welcome Back</h1>
				<p>Sign in to find your capstone team</p>
			</div>

			<!-- Production: Google OAuth Button -->
			<button class="btn-google" id="btn-google-login" disabled>
				<svg width="18" height="18" viewBox="0 0 24 24">
					<path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z"/>
					<path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
					<path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
					<path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
				</svg>
				Sign in with Google
				<span class="coming-soon">(Production Only)</span>
			</button>

			<div class="divider">
				<span>Dev Mode</span>
			</div>

			<!-- Dev Mode Login -->
			<form class="dev-login" onsubmit={(e) => { e.preventDefault(); handleDevLogin(); }}>
				<label class="label" for="dev-sub">User Identifier (Sub)</label>
				<input
					id="dev-sub"
					class="input"
					type="text"
					bind:value={devSub}
					placeholder="e.g. dev-user-001"
				/>
				<button
					class="btn btn-primary"
					type="submit"
					disabled={isLoading || !devSub}
					id="btn-dev-login"
				>
					{isLoading ? 'Signing in...' : 'Dev Login'}
				</button>
			</form>
		</div>
	</div>
</div>

<style>
	.login-page {
		display: flex;
		align-items: center;
		justify-content: center;
		min-height: calc(100vh - 64px);
	}

	.login-card {
		max-width: 420px;
		width: 100%;
		margin: 0 auto;
		padding: var(--space-2xl);
	}

	.login-header {
		text-align: center;
		margin-bottom: var(--space-xl);
	}

	.login-header h1 {
		font-size: var(--font-2xl);
		font-weight: 700;
		margin-bottom: var(--space-xs);
	}

	.login-header p {
		color: var(--text-secondary);
		font-size: var(--font-sm);
	}

	.btn-google {
		width: 100%;
		display: flex;
		align-items: center;
		justify-content: center;
		gap: var(--space-sm);
		padding: 0.8rem;
		background: white;
		color: #333;
		border: none;
		border-radius: var(--radius-md);
		font-family: var(--font-family);
		font-size: var(--font-sm);
		font-weight: 500;
		cursor: pointer;
		transition: all var(--transition-fast);
		opacity: 0.5;
	}

	.coming-soon {
		font-size: var(--font-xs);
		color: #999;
	}

	.divider {
		display: flex;
		align-items: center;
		gap: var(--space-md);
		margin: var(--space-xl) 0;
		color: var(--text-muted);
		font-size: var(--font-xs);
		text-transform: uppercase;
		letter-spacing: 0.1em;
	}

	.divider::before,
	.divider::after {
		content: '';
		flex: 1;
		height: 1px;
		background: var(--border);
	}

	.dev-login {
		display: flex;
		flex-direction: column;
		gap: var(--space-md);
	}

	.dev-login .btn {
		margin-top: var(--space-sm);
	}
</style>
