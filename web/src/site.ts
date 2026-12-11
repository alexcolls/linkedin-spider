// What the pages repeat, from one place
import pyproject from '../../pyproject.toml?raw';

// python-semantic-release bumps this on every release
export const version = pyproject.match(/^version = "(.+)"/m)?.[1] ?? '';

export const site = 'https://linkedin-spider.com';
export const repo = 'https://github.com/alexcolls/linkedin-spider';
export const releases = `${repo}/releases/latest`;
export const pypi = 'https://pypi.org/project/linkedin-spider-package/';
export const changelog = '/docs/changelog/';

export type OsId = 'macos' | 'linux' | 'windows';

export const systems: {
	id: OsId;
	name: string;
	shell: string;
	script: string;
	command: string;
	chrome: string;
	uninstall: string;
	folder: string;
}[] = [
	{
		id: 'macos',
		name: 'macOS',
		shell: 'Terminal',
		script: 'install.sh',
		command: `curl -fsSL ${site}/install.sh | bash`,
		chrome: 'brew install --cask google-chrome',
		uninstall: 'uv tool uninstall linkedin-spider-package',
		folder: 'mkdir -p ~/job-hunt && cd ~/job-hunt',
	},
	{
		id: 'linux',
		name: 'Linux',
		shell: 'a terminal',
		script: 'install.sh',
		command: `curl -fsSL ${site}/install.sh | bash`,
		chrome: 'sudo apt install chromium',
		uninstall: 'uv tool uninstall linkedin-spider-package',
		folder: 'mkdir -p ~/job-hunt && cd ~/job-hunt',
	},
	{
		id: 'windows',
		name: 'Windows',
		shell: 'PowerShell',
		script: 'install.ps1',
		command: `powershell -ExecutionPolicy ByPass -c "irm ${site}/install.ps1 | iex"`,
		chrome: 'winget install Google.Chrome',
		uninstall: 'uv tool uninstall linkedin-spider-package',
		folder: 'mkdir ~\\job-hunt; cd ~\\job-hunt',
	},
];
