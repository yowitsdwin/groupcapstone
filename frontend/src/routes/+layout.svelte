<script>
	import '../app.css';
	import Navbar from '$lib/components/Navbar.svelte';
	import Toast from '$lib/components/Toast.svelte';
	import { fetchMe } from '$lib/auth.svelte.js';
	import { onMount } from 'svelte';

	let { children } = $props();

	onMount(() => {
		// On app load, attempt to fetch current user
		// (will silently fail if no token is stored)
		if (localStorage.getItem('auth_token')) {
			fetchMe();
		}
	});
</script>

<svelte:head>
	<title>Capstone Group Matcher</title>
</svelte:head>

<Navbar />
<main>
	{@render children()}
</main>
<Toast />
