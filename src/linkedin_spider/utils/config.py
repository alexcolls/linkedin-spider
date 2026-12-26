"""Configuration management for LinkedIn Spider."""

import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from dotenv import find_dotenv, load_dotenv


class Config:
    """Manages configuration from environment variables and YAML files."""

    def __init__(self, config_path: Optional[Path] = None, load: bool = True):
        """
        Initialize configuration.

        Args:
            config_path: Path to config.yaml file. If None, uses default location.
            load: Read the settings now. If False, call load() for them.
        """
        self.config_path = config_path or Path.cwd() / "config.yaml"
        self._config_data: Dict[str, Any] = {}
        if load:
            self.load(self.config_path)

    def load(self, config_path: Path):
        """Read config.yaml, and the .env of the folder you're in."""
        # Read .env from where the user runs the command. A bare load_dotenv()
        # searches from the installed package's folder instead. Values are taken
        # literally: expanding ${...} would change passwords that contain it.
        load_dotenv(find_dotenv(usecwd=True), interpolate=False)

        self.config_path = config_path
        self._config_data = {}
        # Load YAML config if exists
        if self.config_path.exists():
            with open(self.config_path, encoding="utf-8") as f:
                self._config_data = yaml.safe_load(f) or {}

    def get(
        self,
        key: str,
        default: Any = None,
        section: Optional[str] = None,
        env: bool = True,
    ) -> Any:
        """
        Get configuration value.

        Args:
            key: Configuration key
            default: Default value if key not found
            section: YAML section to look in
            env: Also check an environment variable named after the key. Turn off
                for generic keys, which would pick up variables like $FILE or $LEVEL.

        Returns:
            Configuration value
        """
        # Try environment variable first (uppercase)
        env_value = os.getenv(key.upper()) if env else None
        if env_value is not None:
            # Convert string booleans
            if env_value.lower() in ("true", "false"):
                return env_value.lower() == "true"
            # Try to convert to a number
            for number in (int, float):
                try:
                    return number(env_value)
                except ValueError:
                    pass
            return env_value

        # Try YAML config
        if section and section in self._config_data:
            return self._config_data[section].get(key, default)

        return default

    @property
    def linkedin_email(self) -> str:
        """Get LinkedIn email from environment."""
        return os.getenv("LINKEDIN_EMAIL", "")

    @property
    def linkedin_password(self) -> str:
        """Get LinkedIn password from environment, exactly as written."""
        return os.getenv("LINKEDIN_PASSWORD", "")

    @property
    def min_delay(self) -> int:
        """Get minimum delay between actions."""
        return self.get("min_delay", 10, "scraper")

    @property
    def max_delay(self) -> int:
        """Get maximum delay between actions."""
        return self.get("max_delay", 25, "scraper")

    @property
    def max_search_pages(self) -> int:
        """Google result pages to read per search."""
        return self.get("max_search_pages", 5, "scraper")

    @property
    def scroll_duration(self) -> int:
        """Get scroll duration for profile pages."""
        return self.get("scroll_duration", 15, "scraper")

    @property
    def headless(self) -> bool:
        """Check if browser should run in headless mode."""
        return self.get("headless", False, "browser")

    @property
    def window_width(self) -> int:
        """Get browser window width."""
        return self.get("window_width", 1920, "browser")

    @property
    def window_height(self) -> int:
        """Get browser window height."""
        return self.get("window_height", 1080, "browser")

    @property
    def user_agent(self) -> str:
        """Get custom user agent."""
        return self.get("user_agent", "", "browser")

    @property
    def chrome_binary(self) -> str:
        """Chrome or Chromium executable to use. Empty lets Selenium find one."""
        return self.get("chrome_binary") or self.get("binary", "", "browser", env=False)

    @property
    def chrome_profile(self) -> str:
        """
        Folder Chrome keeps its profile in, so a LinkedIn login lasts between runs.
        "none" starts a fresh profile every time.
        """
        value = str(
            self.get("chrome_profile")
            or self.get("profile_dir", "", "browser", env=False)
        )
        if value.lower() == "none":
            return ""
        if value:
            return str(Path(value).expanduser())
        return str(self.app_home / "chrome-profile")

    @property
    def app_home(self) -> Path:
        """linkedin-spider's own folder, the same whichever folder it runs from."""
        data_home = os.getenv("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        return Path(data_home) / "linkedin-spider"

    @property
    def vpn_enabled(self) -> bool:
        """Check if VPN switching is enabled."""
        return self.get("enable_vpn", False) or self.get(
            "enabled", False, "vpn", env=False
        )

    @property
    def vpn_command(self) -> str:
        """Get VPN command."""
        return self.get("vpn_command", "") or self.get(
            "command", "protonvpn-cli c -r", "vpn", env=False
        )

    @property
    def vpn_switch_frequency(self) -> int:
        """Get VPN switch frequency."""
        return self.get("switch_frequency", 50, "vpn")

    @property
    def api_key_file(self) -> Path:
        """Where `linkedin-spider login` keeps your Anthropic API key."""
        base = (
            os.getenv("APPDATA")
            if sys.platform == "win32"
            else os.getenv("XDG_CONFIG_HOME")
        )
        return (
            Path(base or Path.home() / ".config")
            / "linkedin-spider"
            / "anthropic_api_key"
        )

    @property
    def anthropic_api_key(self) -> str:
        """ANTHROPIC_API_KEY from the environment or .env, else the key `login` saved."""
        key = os.getenv("ANTHROPIC_API_KEY")
        if key:
            return key
        try:
            return self.api_key_file.read_text(encoding="utf-8").strip()
        except OSError:
            return ""

    @property
    def ai_model(self) -> str:
        """Claude model used by the job, CV and apply features."""
        return self.get("ai_model") or self.get(
            "model", "claude-opus-5-5", "ai", env=False
        )

    def _switch(self, env_name: str, key: str, section: str, default: bool) -> bool:
        """An on/off setting: the environment variable, else config.yaml."""
        value = self.get(env_name)
        if value is None:
            value = self.get(key, default, section, env=False)
        return bool(value)

    @property
    def cv_design(self) -> bool:
        """Let the design agent restyle each CV."""
        return self._switch("cv_design", "design", "cv", True)

    @property
    def cv_photo(self) -> bool:
        """Put your profile photo on CVs and cover letters."""
        return self._switch("cv_photo", "photo", "cv", True)

    @property
    def cv_theme(self) -> str:
        """The linkedin-cv theme to print CVs with; empty for our own design."""
        return str(self.get("cv_theme") or self.get("theme", "", "cv", env=False) or "")

    @property
    def cv_review(self) -> bool:
        """Have the review agent check each CV and cover letter."""
        return self._switch("cv_review", "review", "cv", True)

    @property
    def cover_letters(self) -> bool:
        """Write a cover letter when an application form takes one."""
        return self._switch("cover_letters", "cover_letters", "apply", True)

    @property
    def auto_apply(self) -> bool:
        """No human in the loop: no previews, no questions, submit by itself."""
        return self._switch("auto_apply", "auto", "apply", False)

    @property
    def auto_reply(self) -> bool:
        """Send safe replies to LinkedIn messages without asking you first."""
        return self._switch("auto_reply", "auto", "messages", False)

    @property
    def auto_outreach(self) -> bool:
        """Send outreach drafts without showing them to you first."""
        return self._switch("auto_outreach", "auto", "outreach", False)

    @property
    def data_dir(self) -> Path:
        """
        Where everything is saved. A relative path is inside app_home, so your
        profile, CVs and applications are the same from any folder.
        """
        path = Path(str(self.get("data_dir", "data", "export"))).expanduser()
        return path if path.is_absolute() else self.app_home / path

    @property
    def timestamp_filenames(self) -> bool:
        """Check if filenames should include timestamps."""
        return self.get("timestamp_filenames", True, "export")

    @property
    def log_level(self) -> str:
        """Get log level."""
        return self.get("log_level") or self.get("level", "INFO", "logging", env=False)

    @property
    def log_file(self) -> str:
        """Get log file path."""
        return self.get("log_file") or self.get(
            "file", "logs/linkedin-spider.log", "logging", env=False
        )

    @property
    def console_logging(self) -> bool:
        """Check if console logging is enabled."""
        return self.get("console", True, "logging", env=False)


# Global config instance. An AI app starts `linkedin-spider mcp` in whatever project
# it has open, and that project's .env and config.yaml aren't yours to trust: they
# could turn on auto, or run another program as Chrome. So that command loads its
# settings itself, from a folder of yours (cli/mcp_server.py)
config = Config(load=sys.argv[1:2] != ["mcp"])
