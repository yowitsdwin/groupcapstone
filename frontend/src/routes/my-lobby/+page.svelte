<script>
	import { onDestroy } from 'svelte';
	import { apiGet, apiPost, apiPatch, createJitterPoller } from '$lib/api.js';
	import { getAuth, fetchMe } from '$lib/auth.svelte.js';
	import { toastError, toastSuccess, toastWarning } from '$lib/toast.svelte.js';
	import { getSDG, SDG_LIST } from '$lib/sdg.js';
	import { goto } from '$app/navigation';

	const auth = getAuth();

	/** @type {any} */
	let lobby = $state(null);
	let isLoading = $state(true);
	let actionLoading = $state('');
	let showTrackModal = $state(false);
	let newTrackId = $state(1);

	/** @type {{ stop: () => void } | null} */
	let poller = null;

	const isHost = $derived(lobby && auth.user && lobby.host_id === auth.user.id);
	const isFull = $derived(lobby && lobby.members.length >= 5);
	const allLocked = $derived(lobby && lobby.members.every((/** @type {any} */ m) => m.is_locked_in));
	const myMember = $derived(lobby && auth.user
		? lobby.members.find((/** @type {any} */ m) => m.id === auth.user?.id)
		: null
	);
	const sdg = $derived(lobby ? getSDG(lobby.sdg_track) : null);

	async function fetchLobby() {
		try {
			lobby = await apiGet('/lobbies/my');
		} catch (/** @type {any} */ err) {
			if (err.status === 404) {
				lobby = null;
			}
		} finally {
			isLoading = false;
		}
	}

	async function handleLockIn() {
		actionLoading = 'lockin';
		try {
			const res = await apiPost('/lobbies/lock-in', {});
			toastSuccess(res.status === 'locked_in' ? 'Locked in!' : 'Unlocked.');
			await fetchLobby();
			await fetchMe();
		} catch (/** @type {any} */ err) {
			toastError(err.detail || err.message);
		} finally {
			actionLoading = '';
		}
	}

	async function handleFinalize() {
		actionLoading = 'finalize';
		try {
			await apiPost('/lobbies/finalize', {});
			toastSuccess('🎉 Team finalized! Congratulations!');
			await fetchLobby();
		} catch (/** @type {any} */ err) {
			toastError(err.detail || err.message);
		} finally {
			actionLoading = '';
		}
	}

	async function handleLeave() {
		if (!confirm('Are you sure you want to leave this lobby?')) return;
		actionLoading = 'leave';
		try {
			await apiPost('/lobbies/leave', {});
			toastSuccess('Left the lobby.');
			await fetchMe();
			goto('/lobbies');
		} catch (/** @type {any} */ err) {
			toastError(err.detail || err.message);
		} finally {
			actionLoading = '';
		}
	}

	/**
	 * @param {string} userId
	 * @param {string} displayName
	 */
	async function handleKick(userId, displayName) {
		if (!confirm(`Kick ${displayName} from the lobby?`)) return;
		actionLoading = 'kick';
		try {
			await apiPost('/lobbies/kick', { user_id: userId });
			toastSuccess(`${displayName} was removed.`);
			await fetchLobby();
		} catch (/** @type {any} */ err) {
			toastError(err.detail || err.message);
		} finally {
			actionLoading = '';
		}
	}

	async function handleTrackChange() {
		actionLoading = 'track';
		try {
			await apiPatch('/lobbies/track', { sdg_track: newTrackId });
			toastSuccess('Track updated!');
			showTrackModal = false;
			await fetchLobby();
		} catch (/** @type {any} */ err) {
			if (err.status === 429) {
				const secs = err.retryAfter || '?';
				toastWarning(`Cooldown active. Try again in ${secs}s.`);
			} else {
				toastError(err.detail || err.message);
			}
		} finally {
			actionLoading = '';
		}
	}

	// Start polling on mount
	$effect(() => {
		fetchLobby();
		poller = createJitterPoller(fetchLobby);
		return () => poller?.stop();
	});
</script>

<svelte:head>
	<title>My Lobby — Capstone Group Matcher</title>
</svelte:head>

<div class="page">
	<div class="container">
		{#if isLoading}
			<div class="loading-state">
				<div class="spinner"></div>
				<p>Loading your lobby...</p>
			</div>
		{:else if !lobby}
			<!-- Not in a lobby -->
			<div class="empty-state card slide-up">
				<div class="empty-icon">🏠</div>
				<h2>You're not in a lobby yet</h2>
				<p>Browse available lobbies or create your own to start forming a team.</p>
				<a href="/lobbies" class="btn btn-primary btn-lg">Browse Lobbies →</a>
			</div>
		{:else}
			<!-- Lobby Detail -->
			<div class="lobby-detail slide-up">
				<!-- Lobby Header -->
				<div class="detail-header" style="--sdg-color: {sdg?.color}">
					<div class="detail-header-top">
						<div>
							<div class="sdg-label">
								<span class="sdg-emoji">{sdg?.icon}</span>
								SDG {lobby.sdg_track}: {sdg?.name}
							</div>
							<h1>
								{#if lobby.status === 'completed'}
									✅ Team Finalized
								{:else}
									Your Lobby
								{/if}
							</h1>
						</div>
						<div class="status-badge badge" class:badge-success={lobby.status === 'active'} class:badge-warning={lobby.status === 'locked'} class:badge-primary={lobby.status === 'completed'}>
							{lobby.status}
						</div>
					</div>

					{#if isHost && lobby.status === 'active'}
						<button class="btn btn-secondary btn-sm" onclick={() => { newTrackId = lobby.sdg_track; showTrackModal = true; }} id="btn-change-track">
							🔄 Change Track
						</button>
					{/if}
				</div>

				<!-- Members List -->
				<div class="members-section">
					<h2 class="section-title">
						Members
						<span class="member-count-badge">{lobby.members.length}/5</span>
					</h2>

					<div class="member-list">
						{#each lobby.members as member, i}
							<div class="member-row card fade-in" style="animation-delay: {i * 80}ms" id="member-{member.id}">
								<div class="member-avatar">
									{member.display_name.charAt(0).toUpperCase()}
								</div>
								<div class="member-info">
									<div class="member-name">
										{member.display_name}
										{#if lobby.host_id === member.id}
											<span class="host-badge">👑 Host</span>
										{/if}
									</div>
									<div class="member-username">@{member.username}</div>
									<a href={member.social_link} target="_blank" rel="noopener" class="member-social">
										🔗 Contact
									</a>
								</div>
								<div class="member-actions">
									{#if member.is_locked_in}
										<span class="badge badge-success">🔒 Locked In</span>
									{:else}
										<span class="badge badge-warning">⏳ Not Locked</span>
									{/if}
									{#if isHost && member.id !== auth.user?.id && lobby.status === 'active'}
										<button
											class="btn btn-danger btn-sm"
											onclick={() => handleKick(member.id, member.display_name)}
											disabled={actionLoading === 'kick'}
										>
											Kick
										</button>
									{/if}
								</div>
							</div>
						{/each}

						<!-- Empty slots -->
						{#each Array(5 - lobby.members.length) as _}
							<div class="member-row card empty-slot">
								<div class="member-avatar empty">?</div>
								<div class="member-info">
									<div class="member-name empty-name">Waiting for member...</div>
								</div>
							</div>
						{/each}
					</div>
				</div>

				<!-- Action Bar -->
				{#if lobby.status !== 'completed'}
					<div class="action-bar">
						{#if isFull}
							<button
								class="btn {myMember?.is_locked_in ? 'btn-secondary' : 'btn-success'} btn-lg"
								onclick={handleLockIn}
								disabled={!!actionLoading}
								id="btn-lock-in"
							>
								{myMember?.is_locked_in ? '🔓 Unlock' : '🔒 Lock In'}
							</button>

							{#if isHost}
								<button
									class="btn btn-primary btn-lg"
									onclick={handleFinalize}
									disabled={!allLocked || !!actionLoading}
									id="btn-finalize"
								>
									{actionLoading === 'finalize' ? 'Finalizing...' : '🎉 Finalize Team'}
								</button>
							{/if}
						{:else}
							<p class="waiting-msg">
								Waiting for {5 - lobby.members.length} more member{5 - lobby.members.length !== 1 ? 's' : ''} to enable Lock-In.
							</p>
						{/if}

						<button
							class="btn btn-danger"
							onclick={handleLeave}
							disabled={!!actionLoading}
							id="btn-leave"
						>
							{isHost ? '🗑️ Dissolve Lobby' : '🚪 Leave Lobby'}
						</button>
					</div>
				{:else}
					<div class="completed-banner card fade-in">
						<h3>🎉 Your team is set!</h3>
						<p>Good luck with your capstone project. You can view your team member contacts above.</p>
					</div>
				{/if}
			</div>
		{/if}
	</div>
</div>

<!-- Track Change Modal -->
{#if showTrackModal}
	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div class="modal-overlay" onclick={() => (showTrackModal = false)} onkeydown={() => {}}>
		<!-- svelte-ignore a11y_no_static_element_interactions -->
		<div class="modal card slide-up" onclick={(e) => e.stopPropagation()} onkeydown={() => {}} id="track-change-modal">
			<h2>Change SDG Track</h2>
			<p class="modal-sub">⚠️ 3-minute cooldown between changes.</p>

			<div class="sdg-picker">
				{#each SDG_LIST as sdg}
					<button
						class="sdg-pick-btn"
						class:selected={newTrackId === sdg.id}
						style="--sdg-color: {sdg.color}"
						onclick={() => (newTrackId = sdg.id)}
					>
						<span class="pick-icon">{sdg.icon}</span>
						<span class="pick-num">{sdg.id}</span>
						<span class="pick-name">{sdg.name}</span>
					</button>
				{/each}
			</div>

			<div class="modal-actions">
				<button class="btn btn-secondary" onclick={() => (showTrackModal = false)}>Cancel</button>
				<button class="btn btn-primary" onclick={handleTrackChange} disabled={actionLoading === 'track'} id="btn-confirm-track">
					{actionLoading === 'track' ? 'Updating...' : 'Update Track'}
				</button>
			</div>
		</div>
	</div>
{/if}

<style>
	/* Loading & Empty */
	.loading-state, .empty-state {
		text-align: center;
		padding: var(--space-3xl) var(--space-xl);
	}

	.empty-icon {
		font-size: 3rem;
		margin-bottom: var(--space-md);
	}

	.empty-state h2 {
		margin-bottom: var(--space-sm);
	}

	.empty-state p {
		color: var(--text-secondary);
		margin-bottom: var(--space-xl);
		max-width: 400px;
		margin-left: auto;
		margin-right: auto;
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

	/* Detail Header */
	.detail-header {
		margin-bottom: var(--space-xl);
		padding-bottom: var(--space-xl);
		border-bottom: 1px solid var(--border);
	}

	.detail-header-top {
		display: flex;
		justify-content: space-between;
		align-items: flex-start;
		margin-bottom: var(--space-md);
	}

	.sdg-label {
		display: flex;
		align-items: center;
		gap: var(--space-sm);
		font-size: var(--font-sm);
		font-weight: 600;
		color: var(--sdg-color);
		margin-bottom: var(--space-sm);
	}

	.sdg-emoji {
		font-size: 1.4rem;
	}

	.detail-header h1 {
		font-size: var(--font-2xl);
		font-weight: 700;
	}

	/* Members */
	.section-title {
		font-size: var(--font-lg);
		font-weight: 600;
		margin-bottom: var(--space-lg);
		display: flex;
		align-items: center;
		gap: var(--space-sm);
	}

	.member-count-badge {
		font-size: var(--font-xs);
		font-weight: 700;
		color: var(--text-muted);
		background: var(--bg-glass);
		padding: 0.15rem 0.5rem;
		border-radius: var(--radius-full);
	}

	.member-list {
		display: flex;
		flex-direction: column;
		gap: var(--space-sm);
		margin-bottom: var(--space-xl);
	}

	.member-row {
		display: flex;
		align-items: center;
		gap: var(--space-md);
		padding: var(--space-md) var(--space-lg);
	}

	.member-avatar {
		width: 44px;
		height: 44px;
		border-radius: 50%;
		background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
		display: flex;
		align-items: center;
		justify-content: center;
		font-weight: 700;
		font-size: var(--font-lg);
		flex-shrink: 0;
		color: white;
	}

	.member-avatar.empty {
		background: var(--bg-input);
		color: var(--text-muted);
	}

	.member-info {
		flex: 1;
		min-width: 0;
	}

	.member-name {
		font-weight: 600;
		font-size: var(--font-sm);
		display: flex;
		align-items: center;
		gap: var(--space-sm);
	}

	.empty-name {
		color: var(--text-muted);
		font-weight: 400;
		font-style: italic;
	}

	.host-badge {
		font-size: var(--font-xs);
		color: var(--warning);
	}

	.member-username {
		font-size: var(--font-xs);
		color: var(--text-muted);
	}

	.member-social {
		font-size: var(--font-xs);
	}

	.member-actions {
		display: flex;
		align-items: center;
		gap: var(--space-sm);
		flex-shrink: 0;
	}

	.empty-slot {
		opacity: 0.4;
		border-style: dashed;
	}

	/* Action Bar */
	.action-bar {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-md);
		align-items: center;
		padding-top: var(--space-lg);
		border-top: 1px solid var(--border);
	}

	.waiting-msg {
		color: var(--text-secondary);
		font-size: var(--font-sm);
		flex: 1;
	}

	.action-bar .btn-danger {
		margin-left: auto;
	}

	/* Completed */
	.completed-banner {
		text-align: center;
		padding: var(--space-xl);
		border: 1px solid rgba(0, 184, 148, 0.3);
		background: rgba(0, 184, 148, 0.05);
	}

	.completed-banner h3 {
		margin-bottom: var(--space-sm);
		font-size: var(--font-lg);
	}

	.completed-banner p {
		color: var(--text-secondary);
		font-size: var(--font-sm);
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

	@media (max-width: 640px) {
		.member-row {
			flex-wrap: wrap;
		}

		.member-actions {
			width: 100%;
			justify-content: flex-end;
		}
	}
</style>
