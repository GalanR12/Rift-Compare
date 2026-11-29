import re
import unicodedata

PLATFORM_TO_CONTINENTAL_REGION = {
    "br1": "americas",
    "eun1": "europe",
    "euw1": "europe",
    "jp1": "asia",
    "kr": "asia",
    "la1": "americas",
    "la2": "americas",
    "na1": "americas",
    "oc1": "sea",
    "ru": "europe",
    "tr1": "europe",
}

PLATFORM_LABELS = {
    "br1": "Brazil",
    "eun1": "EU Nordic & East",
    "euw1": "EU West",
    "jp1": "Japan",
    "kr": "Korea",
    "la1": "Latin America North",
    "la2": "Latin America South",
    "na1": "North America",
    "oc1": "Oceania",
    "ru": "Russia",
    "tr1": "Turkey",
}

SUPPORTED_PLATFORMS = frozenset(PLATFORM_TO_CONTINENTAL_REGION)
_TAGLINE_PATTERN = re.compile(r"^[A-Za-z0-9]{2,8}$")
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")


def continental_region_for_platform(platform: str) -> str:
    normalized = platform.strip().lower()
    try:
        return PLATFORM_TO_CONTINENTAL_REGION[normalized]
    except KeyError as exc:
        raise ValueError("Choose a supported platform.") from exc


def normalize_riot_id(game_name: str, tag_line: str) -> tuple[str, str]:
    normalized_game_name = unicodedata.normalize("NFC", game_name).strip()
    normalized_tag_line = unicodedata.normalize("NFC", tag_line).strip()

    if not normalized_game_name:
        raise ValueError("Enter a game name.")
    if len(normalized_game_name) > 32:
        raise ValueError("Game names must be 32 characters or fewer.")
    if _CONTROL_CHARACTERS.search(normalized_game_name):
        raise ValueError("Game names contain unsupported characters.")
    if "#" in normalized_game_name:
        raise ValueError("Enter the game name and tag line in separate fields.")
    if not _TAGLINE_PATTERN.fullmatch(normalized_tag_line):
        raise ValueError("Tag lines must be 2 to 8 letters or numbers.")
    return normalized_game_name, normalized_tag_line
