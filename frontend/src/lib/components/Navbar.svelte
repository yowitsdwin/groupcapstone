<script>
	import { getAuth, logout } from '$lib/auth.svelte.js';

	const auth = getAuth();
</script>

<nav class="navbar" id="main-nav">
	<div class="nav-inner container">
		<a href="/" class="nav-brand">
			<span class="brand-icon">⬡</span>
			<span class="brand-text">GroupMatcher</span>
		</a>

		<div class="nav-links">
			{#if auth.isLoggedIn}
				<a href="/lobbies" class="nav-link" id="nav-lobbies">Browse</a>
				<a href="/my-lobby" class="nav-link" id="nav-my-lobby">My Lobby</a>
				<div class="nav-user">
					<span class="nav-username">{auth.user?.display_name}</span>
					<button class="btn btn-secondary btn-sm" onclick={logout} id="nav-logout">
						Logout
					</button>
				</div>
			{:else}
				<a href="/login" class="btn btn-primary btn-sm" id="nav-login">Sign In</a>
			{/if}
		</div>
	</div>
</nav>

<style>
	.navbar {
		position: sticky;
		top: 0;
		z-index: 100;
		background: rgba(10, 10, 26, 0.8);
		backdrop-filter: blur(16px);
		border-bottom: 1px solid var(--border);
	}

	.nav-inner {
		display: flex;
		align-items: center;
		justify-content: space-between;
		height: 64px;
	}

	.nav-brand {
		display: flex;
		align-items: center;
		gap: var(--space-sm);
		color: var(--text-primary);
		font-weight: 700;
		font-size: var(--font-lg);
	}

	.nav-brand:hover {
		color: var(--text-primary);
	}

	.brand-icon {
		color: var(--accent-primary);
		font-size: var(--font-xl);
	}

	.brand-text {
		background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
		-webkit-background-clip: text;
		-webkit-text-fill-color: transparent;
		background-clip: text;
	}

	.nav-links {
		display: flex;
		align-items: center;
		gap: var(--space-lg);
	}

	.nav-link {
		color: var(--text-secondary);
		font-size: var(--font-sm);
		font-weight: 500;
		transition: color var(--transition-fast);
	}

	.nav-link:hover {
		color: var(--text-primary);
	}

	.nav-user {
		display: flex;
		align-items: center;
		gap: var(--space-md);
	}

	.nav-username {
		font-size: var(--font-sm);
		color: var(--text-secondary);
		font-weight: 500;
	}
</style>
