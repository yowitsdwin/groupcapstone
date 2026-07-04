<script>
	import { getToasts, dismissToast } from '$lib/toast.svelte.js';

	const toasts = getToasts();
</script>

{#if toasts.list.length > 0}
	<div class="toast-container" id="toast-container">
		{#each toasts.list as toast (toast.id)}
			<div
				class="toast toast-{toast.type}"
				role="alert"
				id="toast-{toast.id}"
			>
				<span class="toast-icon">
					{#if toast.type === 'success'}✓
					{:else if toast.type === 'error'}✕
					{:else if toast.type === 'warning'}⚠
					{:else}ℹ
					{/if}
				</span>
				<span class="toast-message">{toast.message}</span>
				<button
					class="toast-close"
					onclick={() => dismissToast(toast.id)}
					aria-label="Dismiss"
				>✕</button>
			</div>
		{/each}
	</div>
{/if}

<style>
	.toast-container {
		position: fixed;
		top: var(--space-lg);
		right: var(--space-lg);
		z-index: 9999;
		display: flex;
		flex-direction: column;
		gap: var(--space-sm);
		max-width: 400px;
	}

	.toast {
		display: flex;
		align-items: center;
		gap: var(--space-sm);
		padding: 0.8rem 1rem;
		border-radius: var(--radius-md);
		backdrop-filter: blur(16px);
		border: 1px solid var(--border);
		animation: slideIn 0.3s ease-out;
		font-size: var(--font-sm);
	}

	.toast-success {
		background: rgba(0, 184, 148, 0.15);
		border-color: rgba(0, 184, 148, 0.3);
		color: var(--success);
	}

	.toast-error {
		background: rgba(225, 112, 85, 0.15);
		border-color: rgba(225, 112, 85, 0.3);
		color: var(--error);
	}

	.toast-warning {
		background: rgba(253, 203, 110, 0.15);
		border-color: rgba(253, 203, 110, 0.3);
		color: var(--warning);
	}

	.toast-info {
		background: rgba(108, 92, 231, 0.15);
		border-color: rgba(108, 92, 231, 0.3);
		color: var(--accent-primary);
	}

	.toast-icon {
		font-weight: 700;
		font-size: var(--font-md);
		flex-shrink: 0;
	}

	.toast-message {
		flex: 1;
		color: var(--text-primary);
	}

	.toast-close {
		background: none;
		border: none;
		color: var(--text-muted);
		cursor: pointer;
		font-size: var(--font-sm);
		padding: 2px;
		line-height: 1;
		flex-shrink: 0;
	}

	.toast-close:hover {
		color: var(--text-primary);
	}

	@keyframes slideIn {
		from {
			opacity: 0;
			transform: translateX(30px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}
</style>
