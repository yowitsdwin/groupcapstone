<script>
	import { getAuth } from '$lib/auth.svelte.js';
	import { SDG_LIST } from '$lib/sdg.js';

	const auth = getAuth();
</script>

<svelte:head>
	<title>Capstone Group Matcher — Find Your Team</title>
	<meta name="description" content="Find your perfect capstone team aligned with the UN Sustainable Development Goals." />
</svelte:head>

<div class="hero page" id="hero-section">
	<div class="container">
		<div class="hero-content slide-up">
			<div class="hero-badge badge badge-primary">4th Year IT Capstone</div>
			<h1 class="hero-title">
				Find Your Perfect
				<span class="gradient-text">Capstone Team</span>
			</h1>
			<p class="hero-subtitle">
				Match with classmates, pick your SDG track, and lock in
				your 5-member team — all in one place.
			</p>

			<div class="hero-actions">
				{#if auth.isLoggedIn}
					<a href="/lobbies" class="btn btn-primary btn-lg" id="hero-browse">
						Browse Lobbies →
					</a>
				{:else}
					<a href="/login" class="btn btn-primary btn-lg" id="hero-signin">
						Get Started →
					</a>
				{/if}
			</div>
		</div>

		<!-- SDG Track Showcase -->
		<div class="sdg-showcase fade-in">
			<h2 class="section-label">17 SDG Tracks Available</h2>
			<div class="sdg-grid">
				{#each SDG_LIST as sdg}
					<div
						class="sdg-chip"
						style="--sdg-color: {sdg.color}"
						title="SDG {sdg.id}: {sdg.name}"
					>
						<span class="sdg-icon">{sdg.icon}</span>
						<span class="sdg-num">{sdg.id}</span>
					</div>
				{/each}
			</div>
		</div>

	</div>
</div>

<style>
	.hero {
		padding: var(--space-3xl) 0;
		text-align: center;
	}

	.hero-content {
		max-width: 720px;
		margin: 0 auto;
	}

	.hero-badge {
		margin-bottom: var(--space-lg);
	}

	.hero-title {
		font-size: var(--font-4xl);
		font-weight: 800;
		line-height: 1.1;
		margin-bottom: var(--space-lg);
		letter-spacing: -0.03em;
	}

	.gradient-text {
		background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
		-webkit-background-clip: text;
		-webkit-text-fill-color: transparent;
		background-clip: text;
	}

	.hero-subtitle {
		font-size: var(--font-lg);
		color: var(--text-secondary);
		line-height: 1.7;
		max-width: 560px;
		margin: 0 auto var(--space-xl);
	}

	.hero-actions {
		margin-bottom: var(--space-3xl);
	}

	/* SDG Showcase */
	.sdg-showcase {
		margin-bottom: var(--space-3xl);
	}

	.section-label {
		font-size: var(--font-sm);
		text-transform: uppercase;
		letter-spacing: 0.1em;
		color: var(--text-muted);
		margin-bottom: var(--space-lg);
	}

	.sdg-grid {
		display: flex;
		flex-wrap: wrap;
		justify-content: center;
		gap: var(--space-sm);
	}

	.sdg-chip {
		display: flex;
		align-items: center;
		gap: 4px;
		padding: 0.4rem 0.7rem;
		border-radius: var(--radius-full);
		background: color-mix(in srgb, var(--sdg-color) 15%, transparent);
		border: 1px solid color-mix(in srgb, var(--sdg-color) 30%, transparent);
		font-size: var(--font-xs);
		transition: all var(--transition-fast);
		cursor: default;
	}

	.sdg-chip:hover {
		transform: translateY(-2px);
		box-shadow: 0 4px 12px color-mix(in srgb, var(--sdg-color) 20%, transparent);
	}

	.sdg-icon {
		font-size: 0.9rem;
	}

	.sdg-num {
		font-weight: 700;
		color: var(--sdg-color);
	}


	@media (max-width: 640px) {
		.hero-title {
			font-size: var(--font-2xl);
		}

		.hero-subtitle {
			font-size: var(--font-md);
		}
	}
</style>
