/**
 * SDG (Sustainable Development Goals) data and utilities.
 */

/** @type {{ id: number, name: string, color: string, icon: string }[]} */
export const SDG_LIST = [
	{ id: 1,  name: 'No Poverty',                  color: '#e5243b', icon: '🏚️' },
	{ id: 2,  name: 'Zero Hunger',                 color: '#dda63a', icon: '🌾' },
	{ id: 3,  name: 'Good Health & Well-Being',     color: '#4c9f38', icon: '❤️' },
	{ id: 4,  name: 'Quality Education',            color: '#c5192d', icon: '📚' },
	{ id: 5,  name: 'Gender Equality',              color: '#ff3a21', icon: '⚧️' },
	{ id: 6,  name: 'Clean Water & Sanitation',     color: '#26bde2', icon: '💧' },
	{ id: 7,  name: 'Affordable & Clean Energy',    color: '#fcc30b', icon: '⚡' },
	{ id: 8,  name: 'Decent Work & Economic Growth', color: '#a21942', icon: '📈' },
	{ id: 9,  name: 'Industry, Innovation & Infra', color: '#fd6925', icon: '🏗️' },
	{ id: 10, name: 'Reduced Inequalities',         color: '#dd1367', icon: '⚖️' },
	{ id: 11, name: 'Sustainable Cities',           color: '#fd9d24', icon: '🏙️' },
	{ id: 12, name: 'Responsible Consumption',      color: '#bf8b2e', icon: '♻️' },
	{ id: 13, name: 'Climate Action',               color: '#3f7e44', icon: '🌍' },
	{ id: 14, name: 'Life Below Water',             color: '#0a97d9', icon: '🐟' },
	{ id: 15, name: 'Life on Land',                 color: '#56c02b', icon: '🌳' },
	{ id: 16, name: 'Peace, Justice & Institutions', color: '#00689d', icon: '🕊️' },
	{ id: 17, name: 'Partnerships for the Goals',   color: '#19486a', icon: '🤝' },
];

/**
 * Get SDG data by track number.
 * @param {number} id
 */
export function getSDG(id) {
	return SDG_LIST.find((s) => s.id === id) || SDG_LIST[0];
}
