<script>
	import { onMount, onDestroy } from 'svelte';
	import { apiGet, apiPost, createJitterPoller } from '$lib/api.js';
	import { getAuth } from '$lib/auth.svelte.js';
	import { toastError, toastSuccess, toastWarning } from '$lib/toast.svelte.js';
	import { getSDG, SDG_LIST } from '$lib/sdg.js';
	import { goto } from '$app/navigation';

	const auth = getAuth();

	/** @type {any[]} */
	let lobbies = $state([]);
	let isLoading = $state(true);
	let sdgFilter = $state(0); // 0 = all
	let showCreateModal = $state(false);
	let newSdgTrack = $state(1);
	let isCreating = $state(false);

	/** @type {{ stop: () => void } | null} */
	let poller = null;

	async function fetchLobbies() {
		try {
			const params = sdgFilter > 0 ? `?sdg_track=${sdgFilter}` : '';
			lobbies = await apiGet(`/lobbies${params}`);
		} catch (/** @type {any} */ err) {
			if (err.status === 429) {
				toastWarning('Too many requests. Slowing down...');
			} else if (err.status !== 401 && err.status !== 403) {
				console.warn('Failed to fetch lobbies:', err);
			}
		} finally {
			isLoading = false;
		}
	}

	async function handleCreateLobby() {
		isCreating = true;
		try {
			const result = await apiPost('/lobbies', { sdg_track: newSdgTrack });
			toastSuccess('Lobby created!');
			showCreateModal = false;
			goto('/my-lobby');
		} catch (/** @type {any} */ err) {
			if (err.detail === 'USER_ALREADY_IN_A_LOBBY') {
				toastWarning('You are already in a lobby.');
				goto('/my-lobby');
			} else {
				toastError(err.message);
			}
		} finally {
			isCreating = false;
		}
	}

	async function handleJoin(lobbyId) {
		try {
			await apiPost('/lobbies/join', { lobby_id: lobbyId });
			toastSuccess('Joined lobby!');
			goto('/my-lobby');
		} catch (/** @type {any} */ err) {
			if (err.detail === 'LOBBY_FULL_OR_INACTIVE') {
				toastWarning('This lobby is full or no longer active.');
				fetchLobbies();
			} else if (err.detail === 'USER_ALREADY_IN_A_LOBBY') {
				toastWarning('You are already in a lobby.');
				goto('/my-lobby');
			} else {
				toastError(err.message);
			}
		}
	}

	// Restart poller when filter changes
	$effect(() => {
		// Read the reactive value to track it
		const _filter = sdgFilter;

		poller?.stop();
		isLoading = true;
		fetchLobbies();
		poller = createJitterPoller(fetchLobbies);
	});

	onDestroy(() => {
		poller?.stop();
	});
</script>

<svelte:head>
	<title>Browse Lobbies — Capstone Group Matcher</title>
</svelte:head>

<div class="page">
	<div class="container">
		<!-- Header -->
		<div class="page-header slide-up">
			<div class="header-left">
				<h1>Browse Lobbies</h1>
				<p class="header-sub">Find an active team to join</p>
			</div>
			<div class="header-right">
				{#if auth.user?.lobby_id}
					<a href="/my-lobby" class="btn btn-secondary" id="btn-go-my-lobby">My Lobby →</a>
				{:else}
					<button class="btn btn-primary" onclick={() => (showCreateModal = true)} id="btn-create-lobby">
						+ Create Lobby
					</button>
				{/if}
			</div>
		</div>

		<!-- SDG Filter -->
		<div class="filter-bar fade-in">
			<button
				class="filter-chip"
				class:active={sdgFilter === 0}
				onclick={() => (sdgFilter = 0)}
			>All</button>
			{#each SDG_LIST as sdg}
				<button
					class="filter-chip"
					class:active={sdgFilter === sdg.id}
					style="--sdg-color: {sdg.color}"
					onclick={() => (sdgFilter = sdg.id)}
					title="SDG {sdg.id}: {sdg.name}"
				>
					{sdg.icon} {sdg.id}
				</button>
			{/each}
		</div>

		<!-- Lobby Grid -->
		{#if isLoading}
			<div class="loading-state">
				<div class="spinner"></div>
				<p>Loading lobbies...</p>
			</div>
		{:else if lobbies.length === 0}
			<div class="empty-state card fade-in">
				<div class="empty-icon">🔍</div>
				<h3>No lobbies found</h3>
				<p>No active lobbies match your filter. Create one to get started!</p>
				{#if !auth.user?.lobby_id}
					<button class="btn btn-primary" onclick={() => (showCreateModal = true)}>
						+ Create Lobby
					</button>
				{/if}
			</div>
		{:else}
			<div class="lobby-grid">
				{#each lobbies as lobby, i}
					{@const sdg = getSDG(lobby.sdg_track)}
					<div
						class="lobby-card card fade-in"
						style="animation-delay: {i * 60}ms; --sdg-color: {sdg.color}"
						id="lobby-{lobby.lobby_id}"
					>
						<div class="lobby-header">
							<div class="sdg-tag" title="SDG {sdg.id}: {sdg.name}">
								<span>{sdg.icon}</span>
								SDG {sdg.id}
							</div>
							<span class="badge badge-success">
								{lobby.slots_remaining} slot{lobby.slots_remaining !== 1 ? 's' : ''} left
							</span>
						</div>

						<h3 class="lobby-host">Hosted by {lobby.host_name}</h3>
						<p class="sdg-name">{sdg.name}</p>

						<div class="lobby-meta">
							<div class="member-dots">
								{#each Array(5) as _, idx}
									<div
										class="dot"
										class:filled={idx < lobby.current_member_count}
									></div>
								{/each}
								<span class="member-count">{lobby.current_member_count}/5</span>
							</div>
						</div>

						<button
							class="btn btn-primary btn-sm lobby-join-btn"
							onclick={() => handleJoin(lobby.lobby_id)}
							disabled={!!auth.user?.lobby_id}
						>
							Join Lobby
						</button>
					</div>
				{/each}
			</div>
		{/if}
	</div>
</div>

<!-- Create Lobby Modal -->
{#if showCreateModal}
	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div class="modal-overlay" onclick={() => (showCreateModal = false)} onkeydown={() => {}}>
		<!-- svelte-ignore a11y_no_static_element_interactions -->
		<div class="modal card slide-up" onclick={(e) => e.stopPropagation()} onkeydown={() => {}} id="create-lobby-modal">
			<h2>Create a Lobby</h2>
			<p class="modal-sub">Pick your SDG track and start forming your team.</p>

			<div class="sdg-picker">
				{#each SDG_LIST as sdg}
					<button
						class="sdg-pick-btn"
						class:selected={newSdgTrack === sdg.id}
						style="--sdg-color: {sdg.color}"
						onclick={() => (newSdgTrack = sdg.id)}
					>
						<span class="pick-icon">{sdg.icon}</span>
						<span class="pick-num">{sdg.id}</span>
						<span class="pick-name">{sdg.name}</span>
					</button>
				{/each}
			</div>

			<div class="modal-actions">
				<button class="btn btn-secondary" onclick={() => (showCreateModal = false)}>Cancel</button>
				<button
					class="btn btn-primary"
					onclick={handleCreateLobby}
					disabled={isCreating}
					id="btn-confirm-create"
				>
					{isCreating ? 'Creating...' : 'Create Lobby'}
				</button>
			</div>
		</div>
	</div>
{/if}

<style>
	.page-header {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: var(--space-md);
		margin-bottom: var(--space-xl);
		flex-wrap: wrap;
	}

	.page-header h1 {
		font-size: var(--font-2xl);
		font-weight: 700;
	}

	.header-sub {
		color: var(--text-secondary);
		font-size: var(--font-sm);
		margin-top: var(--space-xs);
	}

	/* Filter Bar */
	.filter-bar {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-xs);
		margin-bottom: var(--space-xl);
		padding-bottom: var(--space-md);
		border-bottom: 1px solid var(--border);
	}

	.filter-chip {
		padding: 0.35rem 0.75rem;
		border-radius: var(--radius-full);
		border: 1px solid var(--border);
		background: transparent;
		color: var(--text-secondary);
		font-family: var(--font-family);
		font-size: var(--font-xs);
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.filter-chip:hover {
		border-color: var(--border-hover);
		color: var(--text-primary);
	}

	.filter-chip.active {
		background: var(--accent-primary-glow);
		border-color: var(--accent-primary);
		color: var(--accent-primary);
	}

	/* Lobby Grid */
	.lobby-grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
		gap: var(--space-lg);
	}

	.lobby-card {
		display: flex;
		flex-direction: column;
		gap: var(--space-md);
		border-left: 3px solid var(--sdg-color);
	}

	.lobby-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
	}

	.sdg-tag {
		display: flex;
		align-items: center;
		gap: 4px;
		font-size: var(--font-xs);
		font-weight: 700;
		color: var(--sdg-color);
	}

	.lobby-host {
		font-size: var(--font-md);
		font-weight: 600;
	}

	.sdg-name {
		font-size: var(--font-sm);
		color: var(--text-secondary);
	}

	.lobby-meta {
		margin-top: auto;
	}

	.member-dots {
		display: flex;
		align-items: center;
		gap: 6px;
	}

	.dot {
		width: 10px;
		height: 10px;
		border-radius: 50%;
		background: var(--bg-input);
		border: 1px solid var(--border);
		transition: all var(--transition-fast);
	}

	.dot.filled {
		background: var(--accent-secondary);
		border-color: var(--accent-secondary);
		box-shadow: 0 0 6px var(--accent-secondary-glow);
	}

	.member-count {
		margin-left: var(--space-sm);
		font-size: var(--font-xs);
		color: var(--text-muted);
		font-weight: 600;
	}

	.lobby-join-btn {
		width: 100%;
	}

	/* Empty & Loading States */
	.loading-state, .empty-state {
		text-align: center;
		padding: var(--space-3xl) var(--space-xl);
	}

	.empty-icon {
		font-size: 3rem;
		margin-bottom: var(--space-md);
	}

	.empty-state h3 {
		margin-bottom: var(--space-sm);
	}

	.empty-state p {
		color: var(--text-secondary);
		margin-bottom: var(--space-lg);
	}

	.spinner {
		width: 32px;
		height: 32px;
		border: 3px solid var(--border);
		border-top-color: var(--accent-primary);
		border-radius: 50%;
		animation: spin 0.8s linear infinite;
		margin: 0 auto var(--space-md);
	}

	@keyframes spin {
		to { transform: rotate(360deg); }
	}

	/* Modal */
	.modal-overlay {
		position: fixed;
		inset: 0;
		background: rgba(0, 0, 0, 0.6);
		backdrop-filter: blur(4px);
		display: flex;
		align-items: center;
		justify-content: center;
		z-index: 200;
		padding: var(--space-lg);
	}

	.modal {
		max-width: 600px;
		width: 100%;
		max-height: 80vh;
		overflow-y: auto;
	}

	.modal h2 {
		font-size: var(--font-xl);
		font-weight: 700;
		margin-bottom: var(--space-xs);
	}

	.modal-sub {
		color: var(--text-secondary);
		font-size: var(--font-sm);
		margin-bottom: var(--space-xl);
	}

	.sdg-picker {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
		gap: var(--space-sm);
		margin-bottom: var(--space-xl);
	}

	.sdg-pick-btn {
		display: flex;
		align-items: center;
		gap: var(--space-sm);
		padding: 0.6rem 0.8rem;
		background: var(--bg-glass);
		border: 1px solid var(--border);
		border-radius: var(--radius-sm);
		color: var(--text-primary);
		font-family: var(--font-family);
		font-size: var(--font-xs);
		cursor: pointer;
		transition: all var(--transition-fast);
		text-align: left;
	}

	.sdg-pick-btn:hover {
		border-color: var(--sdg-color);
	}

	.sdg-pick-btn.selected {
		background: color-mix(in srgb, var(--sdg-color) 15%, transparent);
		border-color: var(--sdg-color);
		box-shadow: 0 0 12px color-mix(in srgb, var(--sdg-color) 20%, transparent);
	}

	.pick-icon {
		font-size: 1.1rem;
	}

	.pick-num {
		font-weight: 700;
		color: var(--sdg-color);
		min-width: 1.2rem;
	}

	.pick-name {
		flex: 1;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.modal-actions {
		display: flex;
		justify-content: flex-end;
		gap: var(--space-md);
	}
</style>
