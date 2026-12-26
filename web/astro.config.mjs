// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

export default defineConfig({
	site: 'https://linkedin-spider.com',
	integrations: [
		starlight({
			title: 'LinkedIn Spider',
			description:
				'Find jobs and people on LinkedIn, write a tailored CV for every job, and apply, from your terminal or your AI app.',
			logo: { src: './src/assets/spider.svg' },
			favicon: '/favicon.svg',
			social: [
				{ icon: 'github', label: 'GitHub', href: 'https://github.com/alexcolls/linkedin-spider' },
			],
			editLink: { baseUrl: 'https://github.com/alexcolls/linkedin-spider/edit/main/web/' },
			customCss: [
				'@fontsource-variable/space-grotesk',
				'@fontsource-variable/jetbrains-mono',
				'./src/styles/theme.css',
			],
			// src/pages/404.astro is the spider's own
			disable404Route: true,
			sidebar: [
				{ label: 'Start here', items: ['docs', 'docs/install', 'docs/quick-start', 'docs/chat', 'docs/mcp'] },
				{ label: 'Examples', items: ['docs/first-job-hunt', 'docs/recipes'] },
				{ label: 'Job hunter', items: ['docs/jobs', 'docs/cv', 'docs/apply'] },
				{ label: 'People and outreach', items: ['docs/profiles'] },
				{ label: 'Reference', items: ['docs/commands', 'docs/configuration', 'docs/files'] },
				{
					label: 'Help',
					items: [
						'docs/faq',
						'docs/troubleshooting',
						'docs/responsible-use',
						{ label: 'Changelog', link: '/docs/changelog/' },
					],
				},
			],
		}),
	],
});
